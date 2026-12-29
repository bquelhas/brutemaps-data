#!/usr/bin/env python3
"""Build personal/unofficial GTFS feed for TUViana (Viana do Castelo).

Sources (saved under raw/tuviana/):
  - CM Viana TuViana page + 12 regular PDFs (effective 2026-03-02)
  - 12 special "24 e 31 de dezembro" PDFs (Dec 2026)
  - https://transportesviana.pt/assets/index-Cx_Oe99X.js (stops, coordinates,
    regular schedules, holiday calendar logic)
"""
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import unicodedata
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from pdf_table import parse_pdf  # noqa: E402

OUT_DIR = os.path.join(ROOT, "out", "tuviana")
ZIP_PATH = os.path.join(ROOT, "tuviana.zip")
JS_PATH = os.path.join(ROOT, "raw", "tuviana", "site", "index-Cx_Oe99X.js")
PDF_DIR = os.path.join(ROOT, "raw", "tuviana", "pdf")

ROUTES = [
    # key in JS, short name, long name, PDF number
    ("ET", "1", "Centro Histórico", 1),
    ("CT", "2", "Cidade Este / Oeste", 2),
    ("RT", "4", "Areosa / Meadela", 4),
    ("ZT", "6", "Meadela (via Abelheira e Cova)", 6),
    ("VT", "7", "Santa Marta (via Samonde)", 7),
    ("FT", "8", "Perre", 8),
    ("tS", "9", "Carreço", 9),
    ("iS", "10", "Cabedelo", 10),
    ("rS", "11", "Darque", 11),
    ("pS", "12", "Mazarefes", 12),
    ("fS", "13", "Vila Fria", 13),
    ("bS", "14", "Vila Nova de Anha", 14),
]

FEED_START = dt.date(2026, 3, 2)
FEED_END = dt.date(2027, 3, 1)
SPECIAL_DATES = [dt.date(2026, 12, 24), dt.date(2026, 12, 31)]


def extract_js_data():
    src = open(JS_PATH, encoding="utf-8", errors="ignore").read()
    start = src.find("const Xb=")
    end = src.find(',Yp="Linha 1')
    if start < 0 or end < 0:
        raise RuntimeError("Could not locate JS data chunk")
    chunk = src[start:end]
    keys = ["cs"] + [r[0] for r in ROUTES]
    code = chunk + ";\nconsole.log(JSON.stringify({" + ",".join(keys) + "}));"
    proc = subprocess.run(["node"], input=code, capture_output=True, text=True, check=True)
    return json.loads(proc.stdout)


def norm_name(s):
    s = unicodedata.normalize("NFKC", s).replace("\u2011", "-").lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r" [12]$", "", s)
    return s


def easter(year):
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return dt.date(year, month, day)


def is_sunday_schedule_holiday(d):
    """Mirror ZS(t) in transportesviana.pt JS bundle."""
    fixed = {
        (1, 1),
        (4, 25),
        (5, 1),
        (6, 10),
        (8, 15),
        (8, 20),
        (10, 5),
        (11, 1),
        (12, 1),
        (12, 8),
        (12, 25),
    }
    if (d.month, d.day) in fixed:
        return True
    e = easter(d.year)
    return d in {e - dt.timedelta(days=47), e - dt.timedelta(days=2), e, e + dt.timedelta(days=60)}


def gtfs_time(t, day_offset=0):
    h, m = map(int, t.split(":"))
    mins = h * 60 + m
    return f"{mins // 60:02d}:{mins % 60:02d}:00"


def build_stop_times(raw_stops, stop_id_map=None):
    """Return list of (stop_id, time_str) skipping null/blank cells; wraps midnight."""
    out = []
    prev = -1
    for i, st in enumerate(raw_stops):
        if isinstance(st, dict):
            sid = st["stopId"]
            t = st["time"]
        else:
            sid = stop_id_map[i]
            t = st
        if not t or t in ("-", ""):
            continue
        h, m = map(int, t.split(":"))
        mins = h * 60 + m
        if prev >= 0:
            while mins < prev:
                mins += 1440
        prev = mins
        out.append((sid, f"{mins // 60:02d}:{mins % 60:02d}:00"))
    return out


def parse_holiday_trips(pdf_path, js_weekday):
    secs = parse_pdf(pdf_path)
    if len(secs) != 1:
        raise RuntimeError(f"Expected 1 section in {pdf_path}, got {len(secs)}")
    line_no, day, mat = secs[0]
    if day != "DIAS ÚTEIS":
        raise RuntimeError(f"Unexpected day section {day} in {pdf_path}")
    ncols = len(mat[0][1])
    first_trip = js_weekday[0]["stops"]
    if len(mat) != len(first_trip):
        raise RuntimeError(
            f"Stop row count mismatch in {pdf_path}: pdf={len(mat)} js={len(first_trip)}"
        )
    stop_ids = [s["stopId"] for s in first_trip]
    # Validate stop name sequence against JS (normalised)
    cs = extract_js_data()["cs"]
    for i, (name, _) in enumerate(mat):
        if norm_name(name) != norm_name(cs[stop_ids[i]]["name"]):
            raise RuntimeError(f"Stop mismatch row {i} in {pdf_path}: {name!r}")
    trips = []
    for c in range(ncols):
        cells = []
        for r in range(len(mat)):
            v = mat[r][1][c]
            cells.append(None if v in ("-", "") else v)
        trips.append(build_stop_times(cells, stop_ids))
    return trips, [mat[0][1][c] for c in range(ncols)]


def write_csv(path, fieldnames, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def main():
    data = extract_js_data()
    cs = data["cs"]
    os.makedirs(OUT_DIR, exist_ok=True)
    for fn in os.listdir(OUT_DIR):
        os.remove(os.path.join(OUT_DIR, fn))

    # Build trips: (service_id, route_id, trip_id, headsign, stop_times)
    trips = []
    calendars = {}
    calendar_dates = []
    used_stops = set()

    def add_service(service_id, weekdays=None, start=FEED_START, end=FEED_END):
        if service_id in calendars:
            return
        row = {
            "service_id": service_id,
            "monday": 0,
            "tuesday": 0,
            "wednesday": 0,
            "thursday": 0,
            "friday": 0,
            "saturday": 0,
            "sunday": 0,
            "start_date": start.strftime("%Y%m%d"),
            "end_date": end.strftime("%Y%m%d"),
        }
        for d in weekdays or []:
            row[d] = 1
        calendars[service_id] = row

    for key, short, long_name, pdf_num in ROUTES:
        route_id = f"L{short}"
        for js_day, day_tag, weekdays in [
            ("weekday", "WKD", ["monday", "tuesday", "wednesday", "thursday", "friday"]),
            ("saturday", "SAT", ["saturday"]),
            ("sunday", "SUN", ["sunday"]),
        ]:
            day_trips = data[key][js_day]
            if not day_trips:
                continue
            service_id = f"{route_id}_{day_tag}"
            add_service(service_id, weekdays)
            for idx, tr in enumerate(day_trips):
                st = build_stop_times(tr["stops"])
                if not st:
                    continue
                for sid, _ in st:
                    used_stops.add(sid)
                start_t = st[0][1]
                trip_id = f"{route_id}_{day_tag}_{start_t[:5].replace(':', '')}_{idx + 1}"
                trips.append(
                    {
                        "route_id": route_id,
                        "service_id": service_id,
                        "trip_id": trip_id,
                        "trip_headsign": cs[st[-1][0]]["name"],
                        "direction_id": 0,
                        "stop_times": st,
                    }
                )

        # Special 24 and 31 December 2026 schedules from PDFs
        hol_pdf = os.path.join(PDF_DIR, f"linha_{pdf_num}___24_e_31_de_dezembro.pdf")
        hol_trips, hol_starts = parse_holiday_trips(hol_pdf, data[key]["weekday"])
        special_service = f"{route_id}_DEC24_31"
        # Both dates are Thursdays in 2026; calendar range covers only that week.
        add_service(
            special_service,
            ["thursday"],
            start=dt.date(2026, 12, 24),
            end=dt.date(2026, 12, 31),
        )
        for idx, st in enumerate(hol_trips):
            if not st:
                continue
            for sid, _ in st:
                used_stops.add(sid)
            start_t = st[0][1]
            trip_id = f"{route_id}_DEC24_31_{start_t[:5].replace(':', '')}_{idx + 1}"
            trips.append(
                {
                    "route_id": route_id,
                    "service_id": special_service,
                    "trip_id": trip_id,
                    "trip_headsign": cs[st[-1][0]]["name"],
                    "direction_id": 0,
                    "stop_times": st,
                }
            )

        # Remove normal weekday service on 24 & 31 Dec 2026 (special service runs instead)
        for d in SPECIAL_DATES:
            if f"{route_id}_WKD" in calendars:
                calendar_dates.append(
                    {
                        "service_id": f"{route_id}_WKD",
                        "date": d.strftime("%Y%m%d"),
                        "exception_type": 2,
                    }
                )

        # Holidays -> Sunday schedule; remove weekday/saturday service on those dates
        d = FEED_START
        while d <= FEED_END:
            if d in SPECIAL_DATES:
                d += dt.timedelta(days=1)
                continue
            if is_sunday_schedule_holiday(d):
                wd = d.weekday()
                if wd < 5:
                    remove = f"{route_id}_WKD"
                elif wd == 5:
                    remove = f"{route_id}_SAT"
                else:
                    remove = None
                if remove and remove in calendars:
                    calendar_dates.append(
                        {
                            "service_id": remove,
                            "date": d.strftime("%Y%m%d"),
                            "exception_type": 2,
                        }
                    )
                if f"{route_id}_SUN" in calendars and wd != 6:
                    calendar_dates.append(
                        {
                            "service_id": f"{route_id}_SUN",
                            "date": d.strftime("%Y%m%d"),
                            "exception_type": 1,
                        }
                    )
            d += dt.timedelta(days=1)

    # De-duplicate calendar_dates (same service/date/type)
    seen = set()
    uniq_cd = []
    for r in calendar_dates:
        k = (r["service_id"], r["date"], r["exception_type"])
        if k not in seen:
            seen.add(k)
            uniq_cd.append(r)
    calendar_dates = sorted(uniq_cd, key=lambda r: (r["service_id"], r["date"], r["exception_type"]))

    # stop.txt: only stops used in stop_times
    stops_rows = []
    for sid in sorted(used_stops, key=lambda x: cs[x]["name"].casefold()):
        s = cs[sid]
        stops_rows.append(
            {
                "stop_id": sid,
                "stop_name": s["name"],
                "stop_lat": f"{s['lat']:.7f}",
                "stop_lon": f"{s['lng']:.7f}",
                "location_type": 0,
                "stop_timezone": "Europe/Lisbon",
            }
        )

    routes_rows = []
    for i, (key, short, long_name, pdf_num) in enumerate(ROUTES, 1):
        routes_rows.append(
            {
                "route_id": f"L{short}",
                "agency_id": "TUV",
                "route_short_name": short,
                "route_long_name": long_name,
                "route_type": 3,
                "route_sort_order": i,
            }
        )

    trips_rows = []
    stop_times_rows = []
    for tr in sorted(trips, key=lambda t: (int(re.sub(r"\D", "", t["route_id"])), t["service_id"], t["trip_id"])):
        trips_rows.append(
            {
                "route_id": tr["route_id"],
                "service_id": tr["service_id"],
                "trip_id": tr["trip_id"],
                "trip_headsign": tr["trip_headsign"],
                "direction_id": tr["direction_id"],
            }
        )
        for seq, (sid, t) in enumerate(tr["stop_times"], 1):
            stop_times_rows.append(
                {
                    "trip_id": tr["trip_id"],
                    "arrival_time": t,
                    "departure_time": t,
                    "stop_id": sid,
                    "stop_sequence": seq,
                    "pickup_type": 0,
                    "drop_off_type": 0,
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
        ],
        [
            {
                "agency_id": "TUV",
                "agency_name": "TUViana - Transportes Urbanos de Viana do Castelo",
                "agency_url": "https://www.cm-viana-castelo.pt/areas-de-atividade/ordenamento-do-territorio-e-mobilidade/mobilidade/transportes/tuviana",
                "agency_timezone": "Europe/Lisbon",
                "agency_lang": "pt",
                "agency_phone": "",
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
        ["route_id", "agency_id", "route_short_name", "route_long_name", "route_type", "route_sort_order"],
        routes_rows,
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
        calendar_dates,
    )
    write_csv(
        os.path.join(OUT_DIR, "trips.txt"),
        ["route_id", "service_id", "trip_id", "trip_headsign", "direction_id"],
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
                "feed_publisher_name": "Recolha pessoal nao oficial (dados publicos TUViana/CM Viana do Castelo)",
                "feed_publisher_url": "https://www.cm-viana-castelo.pt/areas-de-atividade/ordenamento-do-territorio-e-mobilidade/mobilidade/transportes/tuviana",
                "feed_lang": "pt",
                "feed_start_date": FEED_START.strftime("%Y%m%d"),
                "feed_end_date": FEED_END.strftime("%Y%m%d"),
                "feed_version": "2026-12-29 personal-unofficial",
                "feed_contact_url": "https://transportesviana.pt/",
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
                "attribution_id": "tuviana_sources",
                "agency_id": "TUV",
                "organization_name": "TUViana / Câmara Municipal de Viana do Castelo / transportesviana.pt",
                "is_producer": 1,
                "is_operator": 1,
                "is_authority": 1,
                "attribution_url": "https://www.cm-viana-castelo.pt/areas-de-atividade/ordenamento-do-territorio-e-mobilidade/mobilidade/transportes/tuviana",
            }
        ],
    )

    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(OUT_DIR)):
            z.write(os.path.join(OUT_DIR, fn), fn)

    print(
        f"TUViana GTFS built: routes={len(routes_rows)} stops={len(stops_rows)} "
        f"trips={len(trips_rows)} stop_times={len(stop_times_rows)} "
        f"calendar={len(calendars)} calendar_dates={len(calendar_dates)} -> {ZIP_PATH}"
    )


if __name__ == "__main__":
    main()
