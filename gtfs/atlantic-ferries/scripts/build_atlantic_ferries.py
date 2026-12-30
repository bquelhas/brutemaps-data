#!/usr/bin/env python3
"""Personal (unofficial) GTFS for Atlantic Ferries (Setúbal – Tróia, rio Sado).

Timetables transcribed from the official seasonal PDFs linked at
https://www.atlanticferries.pt/horarios-e-tarifas (collected 30/12/2026):
  Ferries:  EpocaBaixa 2026 (1 Jan–29 May, 14 Sep–31 Dec), EpocaIntermedia 2026
            (30 May–18 Jun), EpocaAlta 2026 (19 Jun–13 Sep)
  Catamaran: EpocaBaixa 2026 (1 Jan–3 Jul, 7 Sep–31 Dec), EpocaAlta 2026
            (4 Jul–6 Sep)
The 2026 PDFs only specify the 2026 calendar year; the 2027 timetables were not yet
published on 30/12/2026, so the feed covers 2026-01-01..2026-12-31 only.
The PDFs publish departure times only. Arrival times are departure + the official
average crossing time shown on the same page (25 min ferries, 15 min catamarans).
Times after midnight in the PDF (00:xx..04:xx) are modelled as 24:xx..28:xx of the
same service day, matching the PDF columns. On dates that are national holidays in
mainland Portugal, the PDF's "Fridays, weekends and holidays" column is used.
No times are invented.
"""
import json
import os
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G

G.FEED_START = date(2026, 1, 1)
G.FEED_END = date(2026, 12, 31)
OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)

# National public holidays in mainland Portugal, 2026.
HOLIDAYS_2026 = {
    date(2026, 1, 1), date(2026, 4, 3), date(2026, 4, 5), date(2026, 4, 25),
    date(2026, 5, 1), date(2026, 6, 4), date(2026, 6, 10), date(2026, 8, 15),
    date(2026, 10, 5), date(2026, 11, 1), date(2026, 12, 1), date(2026, 12, 8),
    date(2026, 12, 25),
}

# Stops: coordinates from OSM ferry terminals (checked 30/12/2026).
# Ferries use Doca do Comércio (Setúbal) and Cais Sul (Tróia);
# catamarans use Rua Teotónio Banha (Cais 3, Setúbal) and Marina de Tróia.
STOPS = {
    "AF_SET_FERRY": ("Setúbal — Terminal Ferries (Doca do Comércio)", 38.521419, -8.885183,
                     "OSM node/196097292; Atlantic Ferries ferries terminal"),
    "AF_TRO_FERRY": ("Tróia — Cais Sul (Ferries)", 38.467326, -8.863070,
                     "OSM node/4379292994 / way/1545501483; Atlantic Ferries ferries terminal"),
    "AF_SET_CAT": ("Setúbal — Terminal Catamarans (Cais 3)", 38.520357, -8.889280,
                   "OSM node/3808916844 / way/1545501477; Atlantic Ferries catamarans terminal"),
    "AF_TRO_CAT": ("Tróia — Marina de Tróia (Catamarans)", 38.494816, -8.900965,
                   "OSM node/196102709 / way/1545501482; Atlantic Ferries catamarans terminal"),
}

# Departure times transcribed from the PDFs (hours as printed, wrapped over midnight).
FERRY_LOW = {
    "SET": ["07:30", "08:30", "09:30", "10:30", "11:30", "12:30", "13:30", "14:30",
            "15:30", "16:30", "17:30", "18:30", "19:30", "20:40", "22:00"],
    "TRO": ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00",
            "16:00", "17:00", "18:00", "19:00", "20:00", "21:15", "22:40"],
}
FERRY_MID_MT = {
    "SET": ["07:30", "08:30", "09:30", "10:30", "11:30", "12:30", "13:30", "14:30",
            "15:30", "16:30", "17:30", "18:30", "19:30", "20:40", "22:00"],
    "TRO": ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00",
            "16:00", "17:00", "18:00", "19:00", "20:00", "21:15", "22:40"],
}
FERRY_MID_WE = {
    "SET": ["07:30", "08:30", "09:30", "10:00", "10:30", "11:00", "11:30", "12:00",
            "12:30", "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00",
            "16:30", "17:00", "17:30", "18:00", "18:30", "19:00", "19:30", "20:00",
            "20:30", "21:00", "21:30", "22:00", "23:10", "00:20"],
    "TRO": ["08:00", "09:00", "10:00", "10:30", "11:00", "11:30", "12:00", "12:30",
            "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00", "16:30",
            "17:00", "17:30", "18:00", "18:30", "19:00", "19:30", "20:00", "20:30",
            "21:00", "21:30", "22:00", "22:35", "23:45", "00:55"],
}
FERRY_HIGH_MT = {
    "SET": ["07:30", "08:30", "09:30", "10:00", "10:30", "11:00", "11:30", "12:00",
            "12:30", "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00",
            "16:30", "17:00", "17:30", "18:00", "18:30", "19:00", "19:30", "20:00",
            "21:00", "22:00", "23:10"],
    "TRO": ["08:00", "09:00", "10:00", "10:30", "11:00", "11:30", "12:00", "12:30",
            "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00", "16:30",
            "17:00", "17:30", "18:00", "18:30", "19:00", "19:30", "20:00", "20:30",
            "21:30", "22:35", "23:45"],
}
FERRY_HIGH_WE = {
    "SET": ["07:30", "08:30", "09:30", "10:00", "10:30", "11:00", "11:30", "12:00",
            "12:30", "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00",
            "16:30", "17:00", "17:30", "18:00", "18:30", "19:00", "19:30", "20:00",
            "20:30", "21:00", "21:30", "22:00", "23:10", "00:20"],
    "TRO": ["08:00", "09:00", "10:00", "10:30", "11:00", "11:30", "12:00", "12:30",
            "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00", "16:30",
            "17:00", "17:30", "18:00", "18:30", "19:00", "19:30", "20:00", "20:30",
            "21:00", "21:30", "22:00", "22:35", "23:45", "00:55"],
}
CAT_LOW = {
    "SET": ["06:20", "07:10", "08:15", "09:05", "10:00", "11:00", "12:00", "13:00",
            "14:00", "15:00", "16:00", "17:00", "18:00", "19:00", "20:00", "21:00",
            "22:00", "23:00", "00:00", "01:00", "02:00", "03:00", "04:00"],
    "TRO": ["06:45", "07:35", "08:40", "09:30", "10:30", "11:30", "12:30", "13:30",
            "14:30", "15:30", "16:30", "17:30", "18:30", "19:30", "20:30", "21:30",
            "22:30", "23:30", "00:30", "01:30", "02:30", "03:30", "04:30"],
}
CAT_HIGH_WD = {
    "SET": ["06:20", "07:10", "08:15", "09:05", "10:00", "10:40", "11:20", "12:00",
            "13:00", "14:00", "15:00", "16:00", "16:40", "17:20", "18:00", "18:40",
            "19:20", "20:00", "21:00", "22:00", "23:00", "00:00", "01:00", "02:00",
            "03:00", "04:00"],
    "TRO": ["06:45", "07:35", "08:40", "09:30", "10:20", "11:00", "11:40", "12:20",
            "13:30", "14:30", "15:30", "16:20", "17:00", "17:40", "18:20", "19:00",
            "19:40", "20:30", "21:30", "22:30", "23:30", "00:30", "01:30", "02:30",
            "03:30", "04:30"],
}
CAT_HIGH_WE = {
    "SET": ["06:20", "07:10", "08:15", "09:05", "10:00", "10:30", "11:00", "11:30",
            "12:00", "12:30", "13:00", "13:30", "14:00", "14:30", "15:00", "15:30",
            "16:00", "16:30", "17:00", "17:30", "18:00", "18:30", "19:00", "19:30",
            "20:00", "21:00", "22:00", "23:00", "00:00", "01:00", "02:00", "03:00",
            "04:00"],
    "TRO": ["06:45", "07:35", "08:40", "09:30", "10:30", "11:00", "11:30", "12:00",
            "12:30", "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00",
            "16:30", "17:00", "17:30", "18:00", "18:30", "19:00", "19:30", "20:00",
            "20:30", "21:30", "22:30", "23:30", "00:30", "01:30", "02:30", "03:30",
            "04:30"],
}


def norm_time(t):
    """Times 00:xx..04:xx at the end of a service-day column become 24:xx..28:xx."""
    h, m = map(int, t.split(":"))
    if h < 5:
        h += 24
    return f"{h:02d}:{m:02d}"


def add(mins):
    return f"{mins // 60:02d}:{mins % 60:02d}"


def days(start, end):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def is_weekend_or_holiday(d):
    return d.weekday() >= 5 or d in HOLIDAYS_2026


def main():
    feed = G.Feed("AF")
    feed.agency("AF", "Atlantic Ferries — Setúbal/Tróia (recolha pessoal não oficial)",
                "https://www.atlanticferries.pt", tz="Europe/Lisbon", lang="pt")
    for sid, (name, lat, lon, desc) in STOPS.items():
        feed.stop(sid, name, lat, lon, desc=desc)

    routes = [
        # route_id, short, long, origin, dest, duration, direction
        ("AF_FERRY_SET_TRO", "Ferry S→T", "Ferry — Setúbal (Doca do Comércio) → Tróia (Cais Sul)",
         "AF_SET_FERRY", "AF_TRO_FERRY", 25, 0),
        ("AF_FERRY_TRO_SET", "Ferry T→S", "Ferry — Tróia (Cais Sul) → Setúbal (Doca do Comércio)",
         "AF_TRO_FERRY", "AF_SET_FERRY", 25, 1),
        ("AF_CAT_SET_TRO", "Catamarã S→T", "Catamarã — Setúbal (Cais 3) → Tróia (Marina)",
         "AF_SET_CAT", "AF_TRO_CAT", 15, 0),
        ("AF_CAT_TRO_SET", "Catamarã T→S", "Catamarã — Tróia (Marina) → Setúbal (Cais 3)",
         "AF_TRO_CAT", "AF_SET_CAT", 15, 1),
    ]
    for rid, short, long_name, *_ in routes:
        feed.route(rid, short, long_name, rtype=4)

    def add_service_days(rid, direction, orig, dest, dur, dates, times):
        svc_dates = sorted(set(dates))
        if not svc_dates:
            return
        # service id from dates set (shared for identical calendars across times)
        tag = __import__("hashlib").sha1(
            ",".join(d.isoformat() for d in svc_dates).encode()).hexdigest()[:8]
        svc = f"AF_{tag}"
        feed.service(svc, set(svc_dates))
        for t in times:
            nt = norm_time(t)
            dep = int(nt[:2]) * 60 + int(nt[3:])
            arr = dep + dur
            feed.trip(rid, direction, svc,
                      [(orig, nt, nt), (dest, add(arr), add(arr))])

    # ---- accumulate dates per identical timetable pattern
    ferry_dates = {k: set() for k in ("LOW", "MID_MT", "MID_WE", "HIGH_MT", "HIGH_WE")}
    for d in days(date(2026, 1, 1), date(2026, 12, 31)):
        if date(2026, 1, 1) <= d <= date(2026, 5, 29) or date(2026, 9, 14) <= d <= date(2026, 12, 31):
            ferry_dates["LOW"].add(d)
        elif date(2026, 5, 30) <= d <= date(2026, 6, 18):
            ferry_dates["MID_WE" if is_weekend_or_holiday(d) else "MID_MT"].add(d)
        else:
            ferry_dates["HIGH_WE" if is_weekend_or_holiday(d) else "HIGH_MT"].add(d)
    ferry_times = {"LOW": FERRY_LOW, "MID_MT": FERRY_MID_MT, "MID_WE": FERRY_MID_WE,
                   "HIGH_MT": FERRY_HIGH_MT, "HIGH_WE": FERRY_HIGH_WE}
    for pat, dates in ferry_dates.items():
        times = ferry_times[pat]
        for rid, direction, orig, dest, dur, times_key in (
                ("AF_FERRY_SET_TRO", 0, "AF_SET_FERRY", "AF_TRO_FERRY", 25, "SET"),
                ("AF_FERRY_TRO_SET", 1, "AF_TRO_FERRY", "AF_SET_FERRY", 25, "TRO")):
            add_service_days(rid, direction, orig, dest, dur, dates, times[times_key])

    # ---- Catamaran seasonal windows (PDF dates, 2026): all day every day
    cat_dates = {k: set() for k in ("LOW", "HIGH_WD", "HIGH_WE")}
    for d in days(date(2026, 1, 1), date(2026, 12, 31)):
        high = date(2026, 7, 4) <= d <= date(2026, 9, 6)
        if not high:
            cat_dates["LOW"].add(d)
        else:
            cat_dates["HIGH_WE" if is_weekend_or_holiday(d) else "HIGH_WD"].add(d)
    cat_times = {"LOW": CAT_LOW, "HIGH_WD": CAT_HIGH_WD, "HIGH_WE": CAT_HIGH_WE}
    for pat, dates in cat_dates.items():
        times = cat_times[pat]
        for rid, direction, orig, dest, dur, times_key in (
                ("AF_CAT_SET_TRO", 0, "AF_SET_CAT", "AF_TRO_CAT", 15, "SET"),
                ("AF_CAT_TRO_SET", 1, "AF_TRO_CAT", "AF_SET_CAT", 15, "TRO")):
            add_service_days(rid, direction, orig, dest, dur, dates, times[times_key])

    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Atlantic Ferries (PDFs oficiais 2026)",
        "feed_publisher_url": "https://www.atlanticferries.pt/horarios-e-tarifas",
        "feed_lang": "pt",
        "feed_start_date": G.FEED_START.strftime("%Y%m%d"),
        "feed_end_date": G.FEED_END.strftime("%Y%m%d"),
        "feed_version": "2026-01-01-2026-12-31-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://www.atlanticferries.pt/horarios-e-tarifas",
    }
    attributions = [{
        "attribution_id": "AF",
        "agency_id": "AF",
        "organization_name": "Atlantic Ferries — horários públicos 2026 (recolha pessoal não oficial)",
        "attribution_url": "https://www.atlanticferries.pt/horarios-e-tarifas",
        "is_producer": 1, "is_operator": 1, "is_authority": 0,
    }]
    out_zip = os.path.join(ROOT, "atlantic-ferries.zip")
    stats = feed.write(out_zip, feed_info, attributions)
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
