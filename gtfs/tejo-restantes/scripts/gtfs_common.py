#!/usr/bin/env python3
"""Small deterministic GTFS writer with calendar_dates exceptions.

All feeds built in this worktree are personal, unofficial collections of
public timetables.  Times are copied from the source PDFs; no times are
invented.  Calendars are modelled over a fixed window (2026-12-29..2027-12-31)
with national public holidays of mainland Portugal removed from weekday
services and, where the source says so, explicit day patterns.
"""
import csv, io, os, zipfile
from datetime import date, timedelta

FEED_START = date(2026, 12, 30)
FEED_END = date(2027, 12, 31)

# National public holidays in mainland Portugal inside the window.
HOLIDAYS = {
    date(2027, 1, 1), date(2027, 3, 26), date(2027, 3, 28), date(2027, 4, 25),
    date(2027, 5, 1), date(2027, 5, 27), date(2027, 6, 10), date(2027, 8, 15),
    date(2027, 10, 5), date(2027, 11, 1), date(2027, 12, 1), date(2027, 12, 8),
    date(2027, 12, 25),
}
CARNIVAL_TUE = date(2027, 2, 9)
EASTER_MON = date(2027, 3, 29)


def all_days(start=FEED_START, end=FEED_END):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def weekdays(start=FEED_START, end=FEED_END, exclude_holidays=True):
    return {d for d in all_days(start, end)
            if d.weekday() < 5 and (not exclude_holidays or d not in HOLIDAYS)}


def saturdays(start=FEED_START, end=FEED_END):
    return {d for d in all_days(start, end) if d.weekday() == 5}


def sundays_and_holidays(start=FEED_START, end=FEED_END):
    return {d for d in all_days(start, end)
            if d.weekday() == 6 or d in HOLIDAYS}


def school_days(start=FEED_START, end=FEED_END):
    """Approximate school days (same approximation used by the sibling
    Alentejo/Oeste work: official 2026/27 periods; Sep-Dec 2027 approximated
    to 13 Sep-17 Dec because the 2027/28 calendar was not yet published)."""
    periods = [(date(2027, 1, 4), date(2027, 3, 19)),
               (date(2027, 4, 5), date(2027, 6, 30)),
               (date(2027, 9, 13), date(2027, 12, 17))]
    breaks = {date(2027, 2, 8) + timedelta(days=i) for i in range(3)}
    out = set()
    for d in all_days(start, end):
        if any(a <= d <= b for a, b in periods) and d.weekday() < 5 \
                and d not in HOLIDAYS and d not in breaks:
            out.add(d)
    return out


def non_school_weekdays(start=FEED_START, end=FEED_END):
    """Weekdays outside the school calendar (national holidays excluded)."""
    school = school_days(start, end)
    return {d for d in weekdays(start, end) if d not in school}


def summer_weekdays(start=FEED_START, end=FEED_END):
    """Approximate 'Período de Verão' weekdays (2027 summer school break)."""
    a, b = date(2027, 7, 1), date(2027, 9, 12)
    return {d for d in weekdays(start, end) if a <= d <= b}


def _csv(rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


class Feed:
    def __init__(self, prefix):
        self.prefix = prefix
        self.agencies = []
        self.stops = {}          # stop_id -> dict
        self.stop_order = []
        self.routes = []
        self.route_ids = set()
        self.trips = []
        self.trip_ids = set()
        self.stop_times = []
        self.service_dates = {}  # service_id -> set[date]
        self._trip_counter = {}
        self.notes = []
        self.stats = {}

    # ------------------------------------------------------------------ data
    def agency(self, aid, name, url, tz="Europe/Lisbon", lang="pt"):
        self.agencies.append({"agency_id": aid, "agency_name": name,
                              "agency_url": url, "agency_timezone": tz,
                              "agency_lang": lang})

    def stop(self, sid, name, lat, lon, desc="", code=""):
        if sid in self.stops:
            return sid
        if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (abs(lat) < 1 and abs(lon) < 1):
            raise ValueError(f"bad coordinate for {sid}: {lat},{lon}")
        self.stops[sid] = {"stop_id": sid, "stop_name": name,
                           "stop_lat": f"{lat:.6f}", "stop_lon": f"{lon:.6f}",
                           "stop_code": code, "stop_desc": desc}
        self.stop_order.append(sid)
        return sid

    def route(self, rid, short, long_name, rtype=3, agency_id=None):
        if rid in self.route_ids:
            return rid
        self.route_ids.add(rid)
        self.routes.append({"route_id": rid,
                            "agency_id": agency_id or self.agencies[0]["agency_id"],
                            "route_short_name": short, "route_long_name": long_name,
                            "route_type": rtype})
        return rid

    def service(self, sid, dates):
        dates = {d for d in dates if FEED_START <= d <= FEED_END}
        if not dates:
            raise ValueError(f"empty service {sid}")
        if sid in self.service_dates:
            if self.service_dates[sid] != dates:
                raise ValueError(f"service {sid} redefined with different dates")
        else:
            self.service_dates[sid] = dates
        return sid

    @staticmethod
    def _parse_time(t):
        h, m = t.split(":")
        h, m = int(h), int(m)
        return h * 60 + m

    @staticmethod
    def _fmt_time(mins):
        return f"{mins // 60:02d}:{mins % 60:02d}"

    def trip(self, rid, direction, sid, stops, headsign=None):
        """stops: list of (stop_id, time) or (stop_id, arrival, departure).
        Items with time None are skipped (stop not served on this pattern)."""
        norm = []
        for item in stops:
            if item is None:
                continue
            if len(item) == 2:
                st, t = item
                if t is None:
                    continue
                arr = dep = t
            else:
                st, arr, dep = item
                if arr is None and dep is None:
                    continue
                if arr is None:
                    arr = dep
                if dep is None:
                    dep = arr
            norm.append((st, arr, dep))
        if len(norm) < 2:
            raise ValueError(f"trip with <2 stops on {rid}")
        prev = -1
        for st, arr, dep in norm:
            a, d = self._parse_time(arr), self._parse_time(dep)
            if a > d:
                raise ValueError(f"arrival>departure {rid} {st} {arr} {dep}")
            if a < prev:
                raise ValueError(f"decreasing time {rid} {st}: {arr} < {self._fmt_time(prev)}")
            prev = d
        key = (rid, direction)
        self._trip_counter[key] = self._trip_counter.get(key, 0) + 1
        tid = f"{rid}_{'G' if direction == 0 else 'R'}_{self._trip_counter[key]:03d}"
        while tid in self.trip_ids:
            tid += "x"
        self.trip_ids.add(tid)
        if headsign is None:
            headsign = self.stops[norm[-1][0]]["stop_name"]
        self.trips.append({"route_id": rid, "service_id": sid, "trip_id": tid,
                           "trip_headsign": headsign, "direction_id": direction})
        for seq, (st, arr, dep) in enumerate(norm, 1):
            self.stop_times.append({
                "trip_id": tid, "arrival_time": self._fmt_time(self._parse_time(arr)) + ":00",
                "departure_time": self._fmt_time(self._parse_time(dep)) + ":00",
                "stop_id": st, "stop_sequence": seq,
                "pickup_type": 0, "drop_off_type": 0,
                "timepoint": 1 if seq in (1, len(norm)) else 0,
            })
        return tid

    # ------------------------------------------------------------------ write
    def write(self, out_path, feed_info, attribution_rows):
        # calendar.txt + calendar_dates.txt from date sets
        cal_rows, caldate_rows = [], []
        for sid, dates in sorted(self.service_dates.items()):
            ds = sorted(dates)
            a, b = ds[0], ds[-1]
            flags = []
            for wd in range(7):
                flags.append(1 if any(d.weekday() == wd for d in ds) else 0)
            cal_rows.append({
                "service_id": sid,
                "monday": flags[0], "tuesday": flags[1], "wednesday": flags[2],
                "thursday": flags[3], "friday": flags[4], "saturday": flags[5],
                "sunday": flags[6],
                "start_date": a.strftime("%Y%m%d"), "end_date": b.strftime("%Y%m%d"),
            })
            d = a
            while d <= b:
                flag_on = flags[d.weekday()] == 1
                in_set = d in dates
                if flag_on and not in_set:
                    caldate_rows.append({"service_id": sid, "date": d.strftime("%Y%m%d"),
                                         "exception_type": 2})
                elif not flag_on and in_set:
                    caldate_rows.append({"service_id": sid, "date": d.strftime("%Y%m%d"),
                                         "exception_type": 1})
                d += timedelta(days=1)

        stop_rows = [self.stops[s] for s in self.stop_order]
        files = {
            "agency.txt": _csv(self.agencies, ["agency_id", "agency_name", "agency_url",
                                               "agency_timezone", "agency_lang"]),
            "stops.txt": _csv(stop_rows, ["stop_id", "stop_name", "stop_lat", "stop_lon",
                                          "stop_code", "stop_desc"]),
            "routes.txt": _csv(self.routes, ["route_id", "agency_id", "route_short_name",
                                            "route_long_name", "route_type"]),
            "trips.txt": _csv(self.trips, ["route_id", "service_id", "trip_id",
                                           "trip_headsign", "direction_id"]),
            "stop_times.txt": _csv(self.stop_times, ["trip_id", "arrival_time", "departure_time",
                                                     "stop_id", "stop_sequence", "pickup_type",
                                                     "drop_off_type", "timepoint"]),
            "calendar.txt": _csv(cal_rows, ["service_id", "monday", "tuesday", "wednesday",
                                            "thursday", "friday", "saturday", "sunday",
                                            "start_date", "end_date"]),
            "calendar_dates.txt": _csv(caldate_rows, ["service_id", "date", "exception_type"]),
            "feed_info.txt": _csv([feed_info], ["feed_publisher_name", "feed_publisher_url",
                                                "feed_lang", "feed_start_date", "feed_end_date",
                                                "feed_version", "feed_contact_url"]),
            "attributions.txt": _csv(attribution_rows,
                                     ["attribution_id", "agency_id", "organization_name",
                                      "attribution_url", "is_producer", "is_operator",
                                      "is_authority"]),
        }
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, content in files.items():
                zi = zipfile.ZipInfo(name, date_time=(2026, 12, 29, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                z.writestr(zi, content.encode("utf-8"))
        self.stats = {
            "agencies": len(self.agencies), "stops": len(stop_rows),
            "routes": len(self.routes), "trips": len(self.trips),
            "stop_times": len(self.stop_times), "services": len(self.service_dates),
            "service_exceptions": len(caldate_rows),
        }
        return self.stats
