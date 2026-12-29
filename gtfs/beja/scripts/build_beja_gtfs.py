#!/usr/bin/env python3
"""Build personal/unofficial GTFS feed for Urbanas de Beja (6 routes).

Sources saved in raw/beja/ from the official site https://www.urbanasbeja.pt/
(Ubirider BFF external-website-bff.api.ubirider.com, operatorID BEJA,
agencyID 140): network.json, route_<id>.json, sched_route<id>.json.
Daily calendar activity was probed from network/getRouteSchedules for route 6
(line 1) and route 4 (line 3) and saved in data/beja_calendar_daily*.json.
"""
import csv
import datetime as dt
import json
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw", "beja")
DATA = os.path.join(ROOT, "data")
OUT_DIR = os.path.join(ROOT, "out", "beja")
ZIP_PATH = os.path.join(ROOT, "beja.zip")

FEED_START = dt.date(2025, 12, 15)
FEED_END = dt.date(2027, 12, 31)

# BFF route id -> shortName / patternID (from route_details files)
BFF_ROUTES = {
    1: ("5A", 2),
    2: ("5B", 2),
    3: ("4", 5),
    4: ("3", 3),
    5: ("2", 2),
    6: ("1", 2),
}

CAL_NAMES = {2: "AU", 3: "EU", 4: "AS", 5: "FEU", 7: "EDF"}
WEEKDAY_OK = {
    2: {0, 1, 2, 3, 4},
    3: {0, 1, 2, 3, 4},
    4: {5},
    5: {0, 1, 2, 3, 4},
    7: {6},
}


def decode_polyline(s):
    coords = []
    index = 0
    lat = 0
    lng = 0
    while index < len(s):
        for is_lng in (False, True):
            shift = 0
            result = 0
            while True:
                b = ord(s[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            d = ~(result >> 1) if (result & 1) else (result >> 1)
            if is_lng:
                lng += d
            else:
                lat += d
        coords.append((lng / 1e5, lat / 1e5))
    return coords


def write_csv(path, fieldnames, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main():
    net = json.load(open(os.path.join(RAW, "network.json"), encoding="utf-8"))
    stops_by_id = {s["id"]: s for s in net["stops"]}
    net_routes = {r["id"]: r for r in net["routes"]}
    probe6 = json.load(open(os.path.join(DATA, "beja_calendar_daily.json"), encoding="utf-8"))
    probe4 = json.load(open(os.path.join(DATA, "beja_calendar_daily_route4.json"), encoding="utf-8"))

    all_dates = sorted(probe6.keys())
    active_by_date = {}
    for dstr in all_dates:
        d = dt.date.fromisoformat(dstr)
        if probe6[dstr].get("isExceptionDate"):
            # BFF returns only calendar 7 on exception dates; routes without cal 7 run nothing.
            active_by_date[dstr] = {"7"}
            continue
        flags = dict(probe6[dstr]["cals"])
        if dstr in probe4:
            flags.update(probe4[dstr]["cals"])
        active = set()
        for cid in (2, 3, 4, 5, 7):
            if flags.get(str(cid)) is True and d.weekday() in WEEKDAY_OK[cid]:
                active.add(str(cid))
        # One anomalous date (2025-12-17) has EU and FEU both active; EU times are a superset.
        if "3" in active and "5" in active:
            active.discard("5")
        active_by_date[dstr] = active

    os.makedirs(OUT_DIR, exist_ok=True)
    for fn in os.listdir(OUT_DIR):
        os.remove(os.path.join(OUT_DIR, fn))

    routes_rows = []
    stops_used = set()
    trips_rows = []
    stop_times_rows = []
    calendars = {}
    calendar_dates = []
    shapes_rows = []

    sorted_routes = sorted(BFF_ROUTES.items(), key=lambda kv: (int(kv[1][0][0]), kv[1][0]))
    for sort_idx, (bff_id, (short, pattern_id)) in enumerate(sorted_routes, 1):
        route_id = f"B{short}"
        net_r = net_routes[bff_id]
        det = json.load(open(os.path.join(RAW, f"route_{bff_id}.json"), encoding="utf-8"))
        pat = det["patterns"]["entities"][str(pattern_id)]
        seq = pat["stopSequence"]
        sch = json.load(open(os.path.join(RAW, f"sched_route{bff_id}.json"), encoding="utf-8"))

        routes_rows.append(
            {
                "route_id": route_id,
                "agency_id": "BEJA",
                "route_short_name": short,
                "route_long_name": net_r.get("name", f"Urbana {short}"),
                "route_type": 3,
                "route_color": net_r.get("color", "").lstrip("#"),
                "route_text_color": net_r.get("textColor", "").lstrip("#"),
                "route_sort_order": sort_idx,
            }
        )

        shape_id = f"{route_id}_shape"
        pts = decode_polyline(net_r["shape"])
        for i, (lon, lat) in enumerate(pts, 1):
            shapes_rows.append(
                {
                    "shape_id": shape_id,
                    "shape_pt_lat": f"{lat:.6f}",
                    "shape_pt_lon": f"{lon:.6f}",
                    "shape_pt_sequence": i,
                }
            )

        for cal_key, cal_def in sorted(sch.get("calendars", {}).items(), key=lambda kv: int(kv[0])):
            cid = int(cal_key)
            cal_trips = sch.get("schedules", {}).get(cal_key, [])
            if not cal_trips:
                continue
            cal_name = CAL_NAMES[cid]
            service_id = f"{route_id}_{cal_name}"

            active_dates = []
            for dstr in all_dates:
                if cal_key in active_by_date[dstr]:
                    active_dates.append(dt.date.fromisoformat(dstr))
            active_set = set(active_dates)
            if not active_set:
                continue

            weekdays = {d.weekday() for d in active_dates}
            row = {
                "service_id": service_id,
                "monday": int(0 in weekdays),
                "tuesday": int(1 in weekdays),
                "wednesday": int(2 in weekdays),
                "thursday": int(3 in weekdays),
                "friday": int(4 in weekdays),
                "saturday": int(5 in weekdays),
                "sunday": int(6 in weekdays),
                "start_date": FEED_START.strftime("%Y%m%d"),
                "end_date": FEED_END.strftime("%Y%m%d"),
            }
            calendars[service_id] = row

            d = FEED_START
            while d <= FEED_END:
                wd = d.weekday()
                expected = any(
                    row[name]
                    for name, w in [
                        ("monday", 0),
                        ("tuesday", 1),
                        ("wednesday", 2),
                        ("thursday", 3),
                        ("friday", 4),
                        ("saturday", 5),
                        ("sunday", 6),
                    ]
                    if w == wd
                )
                actual = d in active_set
                if actual and not expected:
                    calendar_dates.append(
                        {"service_id": service_id, "date": d.strftime("%Y%m%d"), "exception_type": 1}
                    )
                elif expected and not actual:
                    calendar_dates.append(
                        {"service_id": service_id, "date": d.strftime("%Y%m%d"), "exception_type": 2}
                    )
                d += dt.timedelta(days=1)

            for idx, times in enumerate(cal_trips):
                if len(times) != len(seq):
                    raise RuntimeError(f"Trip length mismatch route {short} cal {cid} trip {idx}")
                st = []
                for stop_id_num, t in zip(seq, times):
                    if not t:
                        continue
                    stops_used.add(stop_id_num)
                    st.append((str(stop_id_num), t))
                if not st:
                    continue
                start = times[0].replace(":", "")
                trip_id = f"{route_id}_{cal_name}_{start}_{idx + 1}"
                trips_rows.append(
                    {
                        "route_id": route_id,
                        "service_id": service_id,
                        "trip_id": trip_id,
                        "trip_headsign": stops_by_id[seq[-1]]["name"],
                        "direction_id": 0,
                        "shape_id": shape_id,
                    }
                )
                for sseq, (sid, t) in enumerate(st, 1):
                    stop_times_rows.append(
                        {
                            "trip_id": trip_id,
                            "arrival_time": t,
                            "departure_time": t,
                            "stop_id": sid,
                            "stop_sequence": sseq,
                            "pickup_type": 0,
                            "drop_off_type": 0,
                        }
                    )

    stops_rows = []
    for sid in sorted(stops_used):
        s = stops_by_id[sid]
        stops_rows.append(
            {
                "stop_id": str(sid),
                "stop_name": s["name"],
                "stop_lat": f"{s['lat']:.6f}",
                "stop_lon": f"{s['lng']:.6f}",
                "location_type": 0,
                "stop_timezone": "Europe/Lisbon",
            }
        )

    write_csv(
        os.path.join(OUT_DIR, "agency.txt"),
        [
            "agency_id",
            "agency_name",
            "agency_url",
            "agency_timezone",
            "agency_lang",
            "agency_phone",
            "agency_email",
        ],
        [
            {
                "agency_id": "BEJA",
                "agency_name": "Urbanas de Beja (Rodoviária do Alentejo)",
                "agency_url": "https://www.urbanasbeja.pt/",
                "agency_timezone": "Europe/Lisbon",
                "agency_lang": "pt",
                "agency_phone": "+351 284 313 620",
                "agency_email": "geral@rodalentejo.pt",
            }
        ],
    )
    write_csv(
        os.path.join(OUT_DIR, "stops.txt"),
        ["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type", "stop_timezone"],
        stops_rows,
    )
    write_csv(
        os.path.join(OUT_DIR, "routes.txt"),
        [
            "route_id",
            "agency_id",
            "route_short_name",
            "route_long_name",
            "route_type",
            "route_color",
            "route_text_color",
            "route_sort_order",
        ],
        routes_rows,
    )
    write_csv(
        os.path.join(OUT_DIR, "shapes.txt"),
        ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"],
        shapes_rows,
    )
    write_csv(
        os.path.join(OUT_DIR, "calendar.txt"),
        [
            "service_id",
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday",
            "start_date",
            "end_date",
        ],
        [calendars[k] for k in sorted(calendars)],
    )
    write_csv(
        os.path.join(OUT_DIR, "calendar_dates.txt"),
        ["service_id", "date", "exception_type"],
        sorted(calendar_dates, key=lambda r: (r["service_id"], r["date"], r["exception_type"])),
    )
    write_csv(
        os.path.join(OUT_DIR, "trips.txt"),
        ["route_id", "service_id", "trip_id", "trip_headsign", "direction_id", "shape_id"],
        trips_rows,
    )
    write_csv(
        os.path.join(OUT_DIR, "stop_times.txt"),
        [
            "trip_id",
            "arrival_time",
            "departure_time",
            "stop_id",
            "stop_sequence",
            "pickup_type",
            "drop_off_type",
        ],
        stop_times_rows,
    )
    write_csv(
        os.path.join(OUT_DIR, "feed_info.txt"),
        [
            "feed_publisher_name",
            "feed_publisher_url",
            "feed_lang",
            "feed_start_date",
            "feed_end_date",
            "feed_version",
            "feed_contact_url",
        ],
        [
            {
                "feed_publisher_name": "Recolha pessoal nao oficial (dados publicos Urbanas de Beja)",
                "feed_publisher_url": "https://www.urbanasbeja.pt/",
                "feed_lang": "pt",
                "feed_start_date": FEED_START.strftime("%Y%m%d"),
                "feed_end_date": FEED_END.strftime("%Y%m%d"),
                "feed_version": "2026-12-29 personal-unofficial",
                "feed_contact_url": "https://www.urbanasbeja.pt/",
            }
        ],
    )
    write_csv(
        os.path.join(OUT_DIR, "attributions.txt"),
        [
            "attribution_id",
            "agency_id",
            "organization_name",
            "is_producer",
            "is_operator",
            "is_authority",
            "attribution_url",
        ],
        [
            {
                "attribution_id": "beja_sources",
                "agency_id": "BEJA",
                "organization_name": "Urbanas de Beja / Rodoviária do Alentejo / Câmara Municipal de Beja / plataforma Ubirider",
                "is_producer": 1,
                "is_operator": 1,
                "is_authority": 1,
                "attribution_url": "https://www.urbanasbeja.pt/",
            }
        ],
    )

    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(OUT_DIR)):
            z.write(os.path.join(OUT_DIR, fn), fn)

    print(
        f"Beja GTFS built: routes={len(routes_rows)} stops={len(stops_rows)} "
        f"trips={len(trips_rows)} stop_times={len(stop_times_rows)} "
        f"shapes_pts={len(shapes_rows)} calendar={len(calendars)} "
        f"calendar_dates={len(calendar_dates)} -> {ZIP_PATH}"
    )


if __name__ == "__main__":
    main()
