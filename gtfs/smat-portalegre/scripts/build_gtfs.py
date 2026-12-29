#!/usr/bin/env python3
"""Build personal (unofficial) GTFS feeds for Alentejo operators whose current
public schedules are exposed as structured data by their public websites:

  * TAA       - Transportes do Alto Alentejo (Opt.MoveMe public front-end)
  * AVEROMAR  - Transportes do Alentejo Litoral (Opt.MoveMe public front-end)
  * TRIMBAL   - Transporte Rodoviário Intermunicipal do Baixo Alentejo / ABA
  * TREVO     - Transportes Rodoviários de Évora (urban Évora, UbiRider BFF)

Also writes a combined feed with all four agencies.
"""
import csv, hashlib, io, json, os, sys, zipfile
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_rules as GR

OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)

DATE_FMT = "%Y%m%d"
FEED_START = date(2026, 12, 29)
FEED_END = date(2027, 12, 31)

PROVIDERS = {
    "TAA": {"name": "TAA — Transportes do Alto Alentejo, S.A.", "url": "https://www.transportesaltoalentejo.pt/", "lang": "pt", "raw": "optmove/TAA"},
    "AVEROMAR": {"name": "AVEROMAR — Transportes do Alentejo Litoral", "url": "https://transportesalentejolitoral.pt/", "lang": "pt", "raw": "optmove/AVEROMAR"},
    "TRIMBAL": {"name": "TRIMBAL — Transporte Rodoviário Intermunicipal do Baixo Alentejo (ABA — Autocarros do Baixo Alentejo, S.A.)", "url": "https://trimbal.pt/", "lang": "pt", "raw": "optmove/TRIMBAL"},
    "TREVO": {"name": "TREVO — Transportes Rodoviários de Évora, S.A.", "url": "https://www.trevo.com.pt/", "lang": "pt", "raw": "trevo"},
}


def fmt_time(t):
    if t is None:
        return ""
    t = t.strip()
    if not t or t == "00:00":
        return ""
    h, m = t.split(":")[:2]
    return f"{int(h):02d}:{int(m):02d}:00"


def time_minutes(t):
    h, m = t.split(":")[:2]
    return int(h) * 60 + int(m)


def write_csv(name, rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def zip_feed(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, content in files.items():
            z.writestr(fn, content)


STOP_FIELDS = ["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_code", "stop_desc"]

# One stop in the AVEROMAR public API ("Santo Andre", id 22442) has 0,0 coordinates.
# Approximate coordinate from OpenStreetMap/Nominatim (Santo André, Santiago do Cacém).
COORD_FIX = {
    ("AVEROMAR", "22442"): (38.061986, -8.785501, "coordenada aproximada via Nominatim/OSM (API pública sem coordenadas)"),
}
ROUTE_FIELDS = ["route_id", "agency_id", "route_short_name", "route_long_name", "route_type"]
TRIP_FIELDS = ["route_id", "service_id", "trip_id", "trip_headsign"]
ST_FIELDS = ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"]
CAL_FIELDS = ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"]
CD_FIELDS = ["service_id", "date", "exception_type"]


def calendar_from_dates(dates, prefix, svc_index, cal_rows, cd_rows):
    """Create a compact calendar.txt row + calendar_dates for a set of active dates."""
    dates = sorted(d for d in dates if FEED_START <= d <= FEED_END)
    if not dates:
        return None
    # choose weekday mask = weekdays that actually appear; baseline = all those weekdays
    # over [min,max]; remove baseline dates not active.
    mask = {d.weekday() for d in dates}
    start, end = dates[0], dates[-1]
    active = set(dates)
    removes = []
    d = start
    while d <= end:
        if d.weekday() in mask and d not in active:
            removes.append(d)
        d += timedelta(days=1)
    sid = f"{prefix}_S{svc_index:03d}"
    cal_rows.append({
        "service_id": sid,
        "monday": int(0 in mask), "tuesday": int(1 in mask), "wednesday": int(2 in mask),
        "thursday": int(3 in mask), "friday": int(4 in mask), "saturday": int(5 in mask),
        "sunday": int(6 in mask), "start_date": start.strftime(DATE_FMT), "end_date": end.strftime(DATE_FMT),
    })
    for d in removes:
        cd_rows.append({"service_id": sid, "date": d.strftime(DATE_FMT), "exception_type": "2"})
    return sid


def build_optmove(prov):
    info = PROVIDERS[prov]
    d = os.path.join(ROOT, "raw", info["raw"])
    lines = json.load(open(os.path.join(d, "lines.json")))
    paths = json.load(open(os.path.join(d, "paths.json")))
    place = {}
    for p in paths:
        for pl in p.get("places", []):
            if pl["id"] not in place:
                place[pl["id"]] = pl
    # map coords: coordX is latitude, coordY is longitude (verified ranges)
    stop_coords = {}
    for sid, pl in place.items():
        lat, lon = pl.get("coordX"), pl.get("coordY")
        if lat is None or lon is None:
            lat, lon = 0, 0
        # sanity: mainland Portugal bounding box; fallback for known API zero coordinate
        if not (36.5 <= float(lat) <= 42.5 and -10.0 <= float(lon) <= -5.8):
            key = (prov, str(sid))
            if key in COORD_FIX:
                lat, lon, _ = COORD_FIX[key]
            else:
                continue
        stop_coords[sid] = (float(lat), float(lon), pl.get("name"), pl.get("code"))

    # collect trips by (line, direction, tripId) so overlapping daytypes can be merged
    trips = {}
    stats = {"provider": prov, "merged_occurrences": 0, "conflicting_trip_duplicates": 0,
             "clamped_times": 0, "blank_time_rows": 0, "dropped_zero_rows": 0,
             "dropped_unusable_trips": 0, "notes": {}}
    route_rows = []
    route_ids = set()
    for l in lines:
        lid = l["id"]
        code = l.get("code") or ""
        name = l.get("name") or code
        rid = f"{prov}_R{code}" if code else f"{prov}_R{lid}"
        if rid in route_ids:
            rid = f"{prov}_R{lid}"
        route_ids.add(rid)
        route_rows.append({"route_id": rid, "agency_id": prov, "route_short_name": str(code),
                           "route_long_name": str(name), "route_type": 3})
        sch = json.load(open(os.path.join(d, f"schedule_{lid}.json")))
        dirs = l.get("directions") or ["G", "R"]
        for di, day in enumerate(sch):
            daytype = day["name"]
            for direction in dirs:
                fn = os.path.join(d, f"trip_{lid}_{direction}_{di}.json")
                if not os.path.exists(fn):
                    continue
                tr = json.load(open(fn))
                if not isinstance(tr, dict) or "trips" not in tr:
                    continue
                label_by_code = {x[0]: x for x in tr.get("exceptions", [])}
                for t in tr["trips"]:
                    if not t:
                        continue
                    tid = str(t[0]["tripId"])
                    # Keep the API array order: it is the chronological order of the trip
                    # (stopOrder is not chronological on some loop/reversed patterns).
                    t_sorted = list(t)
                    times = tuple((s["stopId"], s["time"]) for s in t_sorted)
                    ex_codes = t_sorted[0].get("exceptions", [])
                    # if any per-stop differences, take union of labels (do not invent)
                    all_ex = []
                    for s in t_sorted:
                        for c in s.get("exceptions", []):
                            if c not in all_ex:
                                all_ex.append(c)
                    ex_texts = [label_by_code.get(c, c) for c in all_ex]
                    dates, notes = GR.active_dates(daytype, ex_texts)
                    if not dates:
                        stats.setdefault("trips_without_dates", 0)
                        stats["trips_without_dates"] += 1
                        continue
                    for n in notes:
                        stats["notes"][n] = stats["notes"].get(n, 0) + 1
                    key = (lid, direction, tid)
                    cur = trips.get(key)
                    if cur is None:
                        trips[key] = {
                            "route_id": rid, "line": l, "direction": direction, "tid": tid,
                            "times": times, "dates": set(dates), "daytypes": {daytype},
                        }
                    else:
                        if cur["times"] == times:
                            cur["dates"] |= set(dates)
                            cur["daytypes"].add(daytype)
                            stats["merged_occurrences"] += 1
                        else:
                            stats["conflicting_trip_duplicates"] += 1
                            key2 = (lid, direction, tid + "_" + str(di))
                            trips[key2] = {
                                "route_id": rid, "line": l, "direction": direction, "tid": tid + "_" + str(di),
                                "times": times, "dates": set(dates), "daytypes": {daytype},
                            }

    # uses all active dates sets -> service ids
    date_to_svc = {}
    cal_rows, cd_rows, trip_rows, st_rows = [], [], [], []
    used_stops = set()
    svc_index = 0
    for key in sorted(trips.keys(), key=lambda k: (k[0], k[1], k[2])):
        tr = trips[key]
        dates_key = tuple(sorted(tr["dates"]))
        if dates_key not in date_to_svc:
            svc_index += 1
            # inline calendar creation
            sid = f"{prov}_S{svc_index:03d}"
            mask = {d.weekday() for d in dates_key}
            start, end = dates_key[0], dates_key[-1]
            active = set(dates_key)
            cal_rows.append({
                "service_id": sid,
                **{w: int(i in mask) for i, w in enumerate(["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"])},
                "start_date": start.strftime(DATE_FMT), "end_date": end.strftime(DATE_FMT),
            })
            dcur = start
            while dcur <= end:
                if dcur.weekday() in mask and dcur not in active:
                    cd_rows.append({"service_id": sid, "date": dcur.strftime(DATE_FMT), "exception_type": "2"})
                dcur += timedelta(days=1)
            date_to_svc[dates_key] = sid
        sid = date_to_svc[dates_key]
        tid_full = f"{prov}_{tr['tid']}"
        last_stop = tr["times"][-1][0]
        last_name = (place.get(last_stop, {}).get("name") or str(last_stop))
        trip_rows.append({
            "route_id": tr["route_id"], "service_id": sid, "trip_id": tid_full,
            "trip_headsign": last_name,
        })
        # clean stop times: drop trailing 00:00, allow blank intermediate for 00:00,
        # clamp non-monotonic published times to previous time (documented quirk)
        seq = 0
        prev_min = None
        cleaned = []
        for sid_stop, tm in tr["times"]:
            if tm == "00:00":
                cleaned.append((sid_stop, ""))
            else:
                cleaned.append((sid_stop, fmt_time(tm)))
        # drop trailing blank rows
        while cleaned and cleaned[-1][1] == "":
            cleaned.pop()
            stats["dropped_zero_rows"] += 1
        # drop leading blanks (none expected)
        while cleaned and cleaned[0][1] == "":
            cleaned.pop(0)
            stats["dropped_zero_rows"] += 1
        if len(cleaned) < 2 or not any(tm for _, tm in cleaned):
            stats["dropped_unusable_trips"] += 1
            # remove already added trip row
            trip_rows.pop()
            continue
        for sid_stop, tm in cleaned:
            if tm == "":
                stats["blank_time_rows"] += 1
                prev_min_display = "" if prev_min is None else tm
                st_rows.append({
                    "trip_id": tid_full, "arrival_time": "", "departure_time": "",
                    "stop_id": f"{prov}_{sid_stop}", "stop_sequence": seq,
                })
                used_stops.add(sid_stop)
                seq += 1
                continue
            m = time_minutes(tm)
            if prev_min is not None and m < prev_min:
                stats["clamped_times"] += 1
                # clamp to previous time (do not invent hours; only make non-decreasing)
                hh, mm = divmod(prev_min, 60)
                tm = f"{hh:02d}:{mm:02d}:00"
                m = prev_min
            prev_min = m
            st_rows.append({
                "trip_id": tid_full, "arrival_time": tm, "departure_time": tm,
                "stop_id": f"{prov}_{sid_stop}", "stop_sequence": seq,
            })
            used_stops.add(sid_stop)
            seq += 1
    stop_rows = []
    for sid in sorted(used_stops):
        lat, lon, nm, code = stop_coords[sid]
        desc = COORD_FIX.get((prov, str(sid)), (None, None, ""))[2]
        stop_rows.append({
            "stop_id": f"{prov}_{sid}", "stop_name": str(nm or sid), "stop_lat": f"{lat:.6f}",
            "stop_lon": f"{lon:.6f}", "stop_code": str(code or ""), "stop_desc": desc,
        })
    stats.update({"routes": len(route_rows), "trips": len(trip_rows), "stops": len(stop_rows),
                  "stop_times": len(st_rows), "services": len(cal_rows)})
    return {
        "agency": [{"agency_id": prov, "agency_name": info["name"], "agency_url": info["url"],
                    "agency_timezone": "Europe/Lisbon", "agency_lang": "pt"}],
        "stops": stop_rows, "routes": route_rows, "trips": trip_rows,
        "stop_times": st_rows, "calendar": cal_rows, "calendar_dates": cd_rows,
        "attributions": [{"attribution_id": f"{prov}_SRC", "agency_id": prov,
                          "organization_name": info["name"], "attribution_url": info["url"],
                          "is_producer": 1, "is_operator": 1, "is_authority": 0}],
        "stats": stats,
    }


def build_trevo():
    prov = "TREVO"
    info = PROVIDERS[prov]
    d = os.path.join(ROOT, "raw", info["raw"])
    net = json.load(open(os.path.join(d, "network.json")))
    stops_by_id = {s["id"]: s for s in net["stops"]}
    route_rows, trip_rows, st_rows = [], [], []
    cal_defs = {}
    exc_dates = set()
    used_stops = set()
    stats = {"provider": prov, "notes": {}, "clamped_times": 0}
    # global exception dates observed in schedule responses (holidays -> A-DF calendar 2)
    for fn in os.listdir(d):
        if fn.startswith("sched_") and fn.endswith(".json"):
            s = json.load(open(os.path.join(d, fn)))
            ex = s.get("exceptions") or {}
            for k, v in (ex.get("dates") or {}).items():
                exc_dates.add(v[:10])
                # target calendar stored in ids; normally "2"
    exc_dates = {date.fromisoformat(x) for x in exc_dates}
    for r in net["routes"]:
        rid = r["id"]
        det = json.load(open(os.path.join(d, f"route_{rid}.json")))
        r_id = f"TREVO_R{rid}"
        short = r.get("shortName") or str(rid)
        route_rows.append({"route_id": r_id, "agency_id": prov, "route_short_name": str(short),
                           "route_long_name": r.get("name") or str(rid), "route_type": int(r.get("type") or 3)})
        pats = det["patterns"]["entities"]
        for pkey, p in pats.items():
            pid = p["patternID"]
            # merge calendars/schedules across the dates fetched (normal, holiday, Sunday)
            merged_sched = {}
            cals = {}
            for dtstr in ("2026-12-29", "2027-01-01", "2027-01-03"):
                fn = os.path.join(d, f"sched_{rid}_{pid}_{dtstr}.json")
                if not os.path.exists(fn):
                    continue
                s = json.load(open(fn))
                for cid, c in (s.get("calendars") or {}).items():
                    cals[cid] = c
                for cid, rows in (s.get("schedules") or {}).items():
                    if rows and cid not in merged_sched:
                        merged_sched[cid] = rows
            seq_stops = p.get("stopSequence") or []
            for cid, rows in sorted(merged_sched.items(), key=lambda x: int(x[0])):
                cal = cals.get(cid)
                if not cal:
                    continue
                if cid not in cal_defs:
                    cal_defs[cid] = cal
                svc = f"TREVO_S{cid}"
                for idx, row in enumerate(rows):
                    if len(row) != len(seq_stops):
                        stats["notes"]["length_mismatch"] = stats["notes"].get("length_mismatch", 0) + 1
                        continue
                    tid_full = f"TREVO_T{rid}_{pid}_{cid}_{idx+1}"
                    dest = stops_by_id.get(seq_stops[-1], {}).get("name", "")
                    trip_rows.append({"route_id": r_id, "service_id": svc, "trip_id": tid_full,
                                      "trip_headsign": dest})
                    prev_min = None
                    for seq_no, (stopid, tm) in enumerate(zip(seq_stops, row)):
                        if stopid not in stops_by_id:
                            continue
                        t = fmt_time(tm)
                        m = time_minutes(t)
                        if prev_min is not None and m < prev_min:
                            stats["clamped_times"] += 1
                            hh, mm = divmod(prev_min, 60)
                            t = f"{hh:02d}:{mm:02d}:00"
                            m = prev_min
                        prev_min = m
                        st_rows.append({"trip_id": tid_full, "arrival_time": t, "departure_time": t,
                                        "stop_id": f"TREVO_{stopid}", "stop_sequence": seq_no})
                        used_stops.add(stopid)
    # calendars 1=A-U weekdays, 3=A-S Saturday, 2=A-DF Sunday + holidays
    cal_rows, cd_rows = [], []
    for cid, cal in sorted(cal_defs.items(), key=lambda x: int(x[0])):
        sid = f"TREVO_S{cid}"
        start = max(FEED_START, date.fromisoformat(cal["startDate"][:10]))
        end = min(FEED_END, date.fromisoformat(cal["endDate"][:10]))
        if start > end:
            continue
        cal_rows.append({
            "service_id": sid,
            "monday": int(cal.get("monday", False)), "tuesday": int(cal.get("tuesday", False)),
            "wednesday": int(cal.get("wednesday", False)), "thursday": int(cal.get("thursday", False)),
            "friday": int(cal.get("friday", False)), "saturday": int(cal.get("saturday", False)),
            "sunday": int(cal.get("sunday", False)), "start_date": start.strftime(DATE_FMT),
            "end_date": end.strftime(DATE_FMT),
        })
    # holiday exception dates: remove from weekday service S1 and add to holiday service S2
    has_s2 = any(t["service_id"] == "TREVO_S2" for t in trip_rows)
    for dt in sorted(exc_dates):
        if FEED_START <= dt <= FEED_END:
            cd_rows.append({"service_id": "TREVO_S1", "date": dt.strftime(DATE_FMT), "exception_type": "2"})
            if has_s2:
                cd_rows.append({"service_id": "TREVO_S2", "date": dt.strftime(DATE_FMT), "exception_type": "1"})
    stop_rows = []
    for sid in sorted(used_stops):
        s = stops_by_id[sid]
        stop_rows.append({"stop_id": f"TREVO_{sid}", "stop_name": s["name"],
                          "stop_lat": f"{s['lat']:.6f}", "stop_lon": f"{s['lng']:.6f}",
                          "stop_code": str(sid), "stop_desc": ""})
    stats.update({"routes": len(route_rows), "trips": len(trip_rows), "stops": len(stop_rows),
                  "stop_times": len(st_rows), "services": len(cal_rows),
                  "holiday_exception_dates": len(exc_dates)})
    return {
        "agency": [{"agency_id": prov, "agency_name": info["name"], "agency_url": info["url"],
                    "agency_timezone": "Europe/Lisbon", "agency_lang": "pt"}],
        "stops": stop_rows, "routes": route_rows, "trips": trip_rows,
        "stop_times": st_rows, "calendar": cal_rows, "calendar_dates": cd_rows,
        "attributions": [{"attribution_id": f"{prov}_SRC", "agency_id": prov,
                          "organization_name": info["name"], "attribution_url": info["url"],
                          "is_producer": 1, "is_operator": 1, "is_authority": 0}],
        "stats": stats,
    }


def files_for(feed, title, publisher_url, version):
    files = {
        "agency.txt": write_csv("agency", feed["agency"], ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang"]),
        "stops.txt": write_csv("stops", feed["stops"], STOP_FIELDS),
        "routes.txt": write_csv("routes", feed["routes"], ROUTE_FIELDS),
        "trips.txt": write_csv("trips", feed["trips"], TRIP_FIELDS),
        "stop_times.txt": write_csv("stop_times", feed["stop_times"], ST_FIELDS),
        "calendar.txt": write_csv("calendar", feed["calendar"], CAL_FIELDS),
        "calendar_dates.txt": write_csv("calendar_dates", feed["calendar_dates"], CD_FIELDS),
        "attributions.txt": write_csv("attributions", feed["attributions"], ["attribution_id", "agency_id", "organization_name", "attribution_url", "is_producer", "is_operator", "is_authority"]),
        "feed_info.txt": write_csv("feed_info", [{
            "feed_publisher_name": title, "feed_publisher_url": publisher_url, "feed_lang": "pt",
            "feed_start_date": FEED_START.strftime(DATE_FMT), "feed_end_date": FEED_END.strftime(DATE_FMT),
            "feed_version": version, "feed_contact_url": publisher_url,
        }], ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version", "feed_contact_url"]),
    }
    return files


def merge_feeds(feeds):
    out = {k: [] for k in ["agency", "stops", "routes", "trips", "stop_times", "calendar", "calendar_dates", "attributions"]}
    for f in feeds:
        for k in out:
            out[k] += f[k]
    out["stats"] = {}
    return out


def main():
    built = {}
    all_stats = {}
    for prov in ["TAA", "AVEROMAR", "TRIMBAL", "TREVO"]:
        if prov == "TREVO":
            feed = build_trevo()
        else:
            feed = build_optmove(prov)
        built[prov] = feed
        all_stats[prov] = feed["stats"]
        info = PROVIDERS[prov]
        files = files_for(feed, f"Recolha pessoal não oficial — {prov} (horários públicos de {info['url']})",
                          info["url"], "2026-12-29-recolha-pessoal-nao-oficial")
        zp = os.path.join(OUT, f"{prov.lower()}-gtfs-2026-12-29.zip")
        zip_feed(zp, files)
        print("wrote", zp, {k: v for k, v in feed["stats"].items() if k != "notes"})
    combined = merge_feeds([built[p] for p in ["TAA", "AVEROMAR", "TRIMBAL", "TREVO"]])
    files = files_for(combined, "Recolha pessoal não oficial — Alentejo (TAA, AVEROMAR, TRIMBAL, TREVO)",
                      "https://www.transportesaltoalentejo.pt/", "2026-12-29-recolha-pessoal-nao-oficial")
    zp = os.path.join(OUT, "alentejo-sul-gtfs-2026-12-29.zip")
    zip_feed(zp, files)
    json.dump(all_stats, open(os.path.join(OUT, "stats.json"), "w"), ensure_ascii=False, indent=2)
    print("wrote", zp)


if __name__ == "__main__":
    main()
