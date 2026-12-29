#!/usr/bin/env python3
"""Build personal (unofficial) GTFS feed for SMAT Portalegre from the current
PDF timetables (urban/interurban from 21/12/2026; CP shuttle from 15/09/2026)."""
import csv, io, json, os, re, sys, unicodedata, zipfile
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import portalegre_data as D

OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)

FEED_START = date(2026, 12, 29)
FEED_END = date(2027, 12, 31)

# National public holidays (mainland Portugal) within the modelling window.
HOLIDAYS_2027 = [
    date(2027, 1, 1), date(2027, 3, 26), date(2027, 4, 25), date(2027, 5, 1),
    date(2027, 5, 27), date(2027, 6, 10), date(2027, 8, 15), date(2027, 10, 5),
    date(2027, 11, 1), date(2027, 12, 1), date(2027, 12, 8), date(2027, 12, 25),
]
WEEKDAY_HOLIDAYS = [d for d in HOLIDAYS_2027 if d.weekday() < 5]
HOLIDAYS_WEEKEND = [d for d in HOLIDAYS_2027 if d.weekday() >= 5]


def sid(name):
    s = unicodedata.normalize("NFD", name)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")
    return "SMAT_" + s


def write_csv(rows, fields):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


def main():
    used = set()
    route_rows, trip_rows, st_rows = [], [], []
    trip_no = 0
    for r in D.ROUTES:
        route_rows.append({
            "route_id": r["route_id"], "agency_id": "SMAT", "route_short_name": r["short"],
            "route_long_name": r["long"], "route_type": 3,
        })
        for p in r["patterns"]:
            stops = p["stops"]
            used.update(stops)
            if "rows_with_dwell" in p:
                for row in p["rows_with_dwell"]:
                    trip_no += 1
                    tid = f"SMAT_T{trip_no:04d}"
                    last = stops[-1]
                    trip_rows.append({
                        "route_id": r["route_id"], "service_id": p["service"], "trip_id": tid,
                        "trip_headsign": last,
                    })
                    # stops: Tarro, Navio, Assentos, Estação CP, Assentos, Navio, Tarro
                    # row:   Tarro, Navio, Assentos, CP arr, CP dep, Assentos, Navio, Tarro
                    assert len(row) == 8 and len(stops) == 7
                    for seq, name in enumerate(stops):
                        if seq < 3:
                            tm = row[seq]
                            arr = dep = tm
                        elif seq == 3:
                            arr, dep = row[3], row[4]
                        else:
                            tm = row[seq + 1]
                            arr = dep = tm
                        st_rows.append({
                            "trip_id": tid, "arrival_time": arr + ":00", "departure_time": dep + ":00",
                            "stop_id": sid(name), "stop_sequence": seq,
                        })
            else:
                for row in p["rows"]:
                    assert len(row) == len(stops)
                    served = [(name, tm) for name, tm in zip(stops, row) if tm is not None]
                    if len(served) < 2:
                        raise ValueError(f"trip with <2 stops: {r['route_id']} {p['name']} {row}")
                    # sanity: times non-decreasing
                    prev = None
                    for name, tm in served:
                        h, m = map(int, tm.split(":"))
                        cur = h * 60 + m
                        if prev is not None and cur < prev:
                            raise ValueError(f"decreasing time in {r['route_id']} {p['name']} {row}")
                        prev = cur
                    trip_no += 1
                    tid = f"SMAT_T{trip_no:04d}"
                    trip_rows.append({
                        "route_id": r["route_id"], "service_id": p["service"], "trip_id": tid,
                        "trip_headsign": served[-1][0],
                    })
                    for seq, (name, tm) in enumerate(served):
                        st_rows.append({
                            "trip_id": tid, "arrival_time": tm + ":00", "departure_time": tm + ":00",
                            "stop_id": sid(name), "stop_sequence": seq,
                        })

    stop_rows = []
    missing = used - set(D.STOPS)
    if missing:
        raise KeyError(f"stops without coordinates: {missing}")
    for name in sorted(used):
        lat, lon, note = D.STOPS[name]
        stop_rows.append({
            "stop_id": sid(name), "stop_name": name, "stop_lat": f"{lat:.6f}",
            "stop_lon": f"{lon:.6f}", "stop_code": "", "stop_desc": note,
        })

    cal_rows = [
        {"service_id": D.WEEKDAY_SERVICE, "monday": 1, "tuesday": 1, "wednesday": 1, "thursday": 1,
         "friday": 1, "saturday": 0, "sunday": 0, "start_date": FEED_START.strftime("%Y%m%d"),
         "end_date": FEED_END.strftime("%Y%m%d")},
        {"service_id": D.WEEKEND_SERVICE, "monday": 0, "tuesday": 0, "wednesday": 0, "thursday": 0,
         "friday": 0, "saturday": 1, "sunday": 1, "start_date": FEED_START.strftime("%Y%m%d"),
         "end_date": FEED_END.strftime("%Y%m%d")},
    ]
    cd_rows = []
    for d in WEEKDAY_HOLIDAYS:
        ds = d.strftime("%Y%m%d")
        cd_rows.append({"service_id": D.WEEKDAY_SERVICE, "date": ds, "exception_type": "2"})
        cd_rows.append({"service_id": D.WEEKEND_SERVICE, "date": ds, "exception_type": "1"})

    url = "https://www.cm-portalegre.pt/municipes/servicos-municipalizados/transportes/horarios/"
    agency = [{
        "agency_id": "SMAT", "agency_name": "SMAT Portalegre — Serviços Municipalizados de Águas e Transportes de Portalegre",
        "agency_url": url, "agency_timezone": "Europe/Lisbon", "agency_lang": "pt",
    }]
    attributions = [{
        "attribution_id": "SMAT_SRC", "agency_id": "SMAT",
        "organization_name": "SMAT Portalegre — Serviços Municipalizados de Águas e Transportes de Portalegre",
        "attribution_url": url, "is_producer": 1, "is_operator": 1, "is_authority": 0,
    }]
    feed_info = [{
        "feed_publisher_name": "Recolha pessoal não oficial — SMAT Portalegre (horários públicos de cm-portalegre.pt)",
        "feed_publisher_url": url, "feed_lang": "pt",
        "feed_start_date": FEED_START.strftime("%Y%m%d"), "feed_end_date": FEED_END.strftime("%Y%m%d"),
        "feed_version": "2026-12-29-recolha-pessoal-nao-oficial", "feed_contact_url": url,
    }]

    files = {
        "agency.txt": write_csv(agency, ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang"]),
        "stops.txt": write_csv(stop_rows, ["stop_id", "stop_name", "stop_lat", "stop_lon", "stop_code", "stop_desc"]),
        "routes.txt": write_csv(route_rows, ["route_id", "agency_id", "route_short_name", "route_long_name", "route_type"]),
        "trips.txt": write_csv(trip_rows, ["route_id", "service_id", "trip_id", "trip_headsign"]),
        "stop_times.txt": write_csv(st_rows, ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence"]),
        "calendar.txt": write_csv(cal_rows, ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"]),
        "calendar_dates.txt": write_csv(cd_rows, ["service_id", "date", "exception_type"]),
        "attributions.txt": write_csv(attributions, ["attribution_id", "agency_id", "organization_name", "attribution_url", "is_producer", "is_operator", "is_authority"]),
        "feed_info.txt": write_csv(feed_info, ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version", "feed_contact_url"]),
    }
    zp = os.path.join(OUT, "smat-portalegre.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, content in files.items():
            z.writestr(fn, content)
    stats = {"routes": len(route_rows), "trips": len(trip_rows), "stops": len(stop_rows),
             "stop_times": len(st_rows), "services": len(cal_rows), "route_patterns": sum(len(r["patterns"]) for r in D.ROUTES)}
    print("wrote", zp, stats)
    json.dump(stats, open(os.path.join(OUT, "stats_smat_portalegre.json"), "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
