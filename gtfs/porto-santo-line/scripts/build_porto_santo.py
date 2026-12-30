#!/usr/bin/env python3
"""Personal (unofficial) GTFS for Porto Santo Line (Funchal – Porto Santo, Lobo Marinho).

Source: monthly timetables published by the operator at
https://reservasc.portosantoline.pt/pt/horarios/ (pages linked there for December 2026
and January/March–December 2027, collected 30/12/2026). February 2027 is not published
(ship maintenance; last trip 3 Jan 2027). Each page is a table with one row per day and
the departure times FNC/PXO and PXO/FNC. The official FAQ
(https://portosantoline.pt/pt/faqs) states the crossing takes about 2h15; arrival times
are therefore departure + 2h15 (documented approximation, not published per trip).
No departure time is invented.

Only dates from 2026-12-30 to 2027-12-31 are included. Data is in data/schedule.json
(parsed from the official monthly pages; see README).
"""
import hashlib
import json
import os
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G

G.FEED_START = date(2026, 12, 30)
G.FEED_END = date(2027, 12, 31)
OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)

TRIP_MIN = 135  # official FAQ: duration about 2h15

STOPS = {
    "PSL_FNC": ("Funchal — Cais Sul do Porto do Funchal", 32.641388, -16.916663,
                "OSM node/1194667341 (Porto Santo Line ferry terminal)"),
    "PSL_PXO": ("Porto Santo — Porto de Porto Santo", 33.058950, -16.311419,
                "OSM node/1571568721 (Porto Santo Line ferry terminal)"),
}


def tmin(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def fmt(mins):
    return f"{mins // 60:02d}:{mins % 60:02d}"


def main():
    with open(os.path.join(ROOT, "data", "schedule.json"), encoding="utf-8") as f:
        sched = json.load(f)

    feed = G.Feed("PSL")
    feed.agency("PSL", "Porto Santo Line — Lobo Marinho (recolha pessoal não oficial)",
                "https://www.portosantoline.pt", tz="Atlantic/Madeira", lang="pt")
    for sid, (name, lat, lon, desc) in STOPS.items():
        feed.stop(sid, name, lat, lon, desc=desc)

    routes = {
        "PSL_FNC_PXO": ("FNC–PXO", "Funchal — Porto Santo (Lobo Marinho)", "PSL_FNC", "PSL_PXO", 0),
        "PSL_PXO_FNC": ("PXO–FNC", "Porto Santo — Funchal (Lobo Marinho)", "PSL_PXO", "PSL_FNC", 1),
    }
    for rid, (short, long_name, _a, _b, _d) in routes.items():
        feed.route(rid, short, long_name, rtype=4)

    # Group dates by exact departure time in each direction.
    by_dir_time = {"FNC_PXO": {}, "PXO_FNC": {}}
    for ds, info in sched.items():
        d = date.fromisoformat(ds)
        if not (G.FEED_START <= d <= G.FEED_END):
            continue
        for key in ("FNC_PXO", "PXO_FNC"):
            for t in info.get(key, []):
                by_dir_time[key].setdefault(t, set()).add(d)

    for key, times in by_dir_time.items():
        rid = "PSL_" + key
        _short, _long, orig, dest, direction = routes[rid]
        for t in sorted(times, key=tmin):
            dates = times[t]
            svc = f"S_{key}_{t.replace(':', '')}"
            feed.service(svc, dates)
            dep = tmin(t)
            arr = dep + TRIP_MIN
            feed.trip(rid, direction, svc,
                      [(orig, t, t), (dest, fmt(arr), fmt(arr))])

    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Porto Santo Line (horários públicos mensais)",
        "feed_publisher_url": "https://reservasc.portosantoline.pt/pt/horarios/",
        "feed_lang": "pt",
        "feed_start_date": G.FEED_START.strftime("%Y%m%d"),
        "feed_end_date": G.FEED_END.strftime("%Y%m%d"),
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://www.portosantoline.pt/pt/contactos/",
    }
    attributions = [{
        "attribution_id": "PSL",
        "agency_id": "PSL",
        "organization_name": "Porto Santo Line — horários públicos mensais (recolha pessoal não oficial)",
        "attribution_url": "https://reservasc.portosantoline.pt/pt/horarios/",
        "is_producer": 1, "is_operator": 1, "is_authority": 0,
    }]
    out_zip = os.path.join(ROOT, "porto-santo-line.zip")
    stats = feed.write(out_zip, feed_info, attributions)
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
