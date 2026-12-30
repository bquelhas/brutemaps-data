#!/usr/bin/env python3
"""Personal (unofficial, experimental) GTFS for Atlânticoline inter-island ferries (Azores).

Source: official public timetable query on the operator's booking site,
https://booking.atlanticoline.pt/pt/horarios/ (collected 30/12/2026 for every
route offered in the site's route selector and every day from 2026-12-30 to
2027-05-31, the period published by the operator at that date; June 2027 was not
yet published). Data is stored in data/schedule.json as identical daily patterns
per directed route; see README.

IMPORTANT TERMS: https://www.atlanticoline.pt/termos-e-condicoes/ states that site
materials are subject to copyright and that no licence is granted for reproduction,
copying, distribution or modification without prior written authorisation. This
feed is an experimental personal collection published by decision of the project
author; it is not official, not endorsed by Atlânticoline and may be withdrawn if
the operator requests it. No times are invented.
"""
import hashlib
import json
import os
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G

G.FEED_START = date(2026, 12, 30)
G.FEED_END = date(2027, 5, 31)
OUT = os.path.join(ROOT, "out")
os.makedirs(OUT, exist_ok=True)

# Ports/terminals: coordinates from OSM ferry terminals (Overpass, checked 30/12/2026).
PORTS = {
    "ADH": ("Angra do Heroísmo (Terceira)", 38.651765, -27.214810, "OSM node/1700628104"),
    "CAL": ("Calheta (São Jorge)", 38.600264, -28.010224, "OSM node/3154887481"),
    "CPD": ("Cais do Pico / São Roque (Pico)", 38.531311, -28.321026, "OSM node/3279265326; Terminal Marítimo de São Roque way/658670073"),
    "HOR": ("Horta (Faial)", 38.540772, -28.620894, "OSM node/4369800182; Terminal Marítimo de Passageiros do Porto da Horta relation/7409574"),
    "MAD": ("Madalena (Pico)", 38.535211, -28.530077, "OSM node/5302098555; Terminal Marítimo João Quaresma way/373906543"),
    "PRG": ("Vila da Praia (Graciosa)", 39.053357, -27.969385, "OSM node/1427596849"),
    "PRV": ("Praia da Vitória (Terceira)", 38.711353, -27.052464, "OSM node/255598965"),
    "SCF": ("Santa Cruz das Flores (Flores)", 39.451413, -31.125946, "OSM node/5673782969"),
    "VEL": ("Velas (São Jorge)", 38.678963, -28.203602, "OSM node/7840729214; Terminal Marítimo de Velas way/688487531"),
    "VNC": ("Vila Nova do Corvo (Corvo)", 39.671909, -31.109928, "OSM node/2614552611"),
    "LAJ": ("Lajes das Flores (Flores)", 39.378103, -31.168389, "OSM node/3258797956"),
}


def code_from_route(part):
    # "P~HOR" -> "HOR"
    return part.split("~")[-1]


def main():
    with open(os.path.join(ROOT, "data", "schedule.json"), encoding="utf-8") as f:
        data = json.load(f)

    feed = G.Feed("AC")
    feed.agency("AC", "Atlânticoline — Açores (recolha pessoal experimental não oficial)",
                "https://www.atlanticoline.pt", tz="Atlantic/Azores", lang="pt")
    routes = data["routes"]  # directed key "P~ORIG-P~DEST" -> list of patterns
    used_codes = set()
    for rkey in routes:
        a, b = rkey.split("-")
        used_codes.add(code_from_route(a))
        used_codes.add(code_from_route(b))
    for code in sorted(used_codes):
        name, lat, lon, desc = PORTS[code]
        feed.stop("AC_" + code, name, lat, lon, desc=desc)
    # Build unordered route ids for each pair of ports.
    pairs = {}
    for rkey in routes:
        a, b = rkey.split("-")
        ca, cb = code_from_route(a), code_from_route(b)
        pair = tuple(sorted((ca, cb)))
        pairs.setdefault(pair, (ca, cb))
    for pair, (ca, cb) in sorted(pairs.items()):
        short = f"{ca}–{cb}"
        long_name = f"{PORTS[ca][0]} — {PORTS[cb][0]}"
        feed.route("AC_" + "_".join(pair), short, long_name, rtype=4)

    # Gather dates per (unordered route, direction, departure, arrival).
    trips = {}
    for rkey, patterns in routes.items():
        a, b = rkey.split("-")
        ca, cb = code_from_route(a), code_from_route(b)
        pair = tuple(sorted((ca, cb)))
        rid = "AC_" + "_".join(pair)
        direction = 0 if ca == pair[0] else 1
        for pat in patterns:
            dates = {date.fromisoformat(d) for d in pat["dates"]}
            dates = {d for d in dates if G.FEED_START <= d <= G.FEED_END}
            if not dates:
                continue
            for dep, arr in pat["trips"]:
                key = (rid, direction, ca, cb, dep, arr)
                trips.setdefault(key, set()).update(dates)

    # service_id from the set of dates
    svc_cache = {}
    for (rid, direction, ca, cb, dep, arr), dates in sorted(trips.items()):
        dkey = tuple(sorted(d.isoformat() for d in dates))
        if dkey not in svc_cache:
            tag = hashlib.sha1(",".join(dkey).encode()).hexdigest()[:8]
            svc = f"AC_{tag}"
            feed.service(svc, dates)
            svc_cache[dkey] = svc
        svc = svc_cache[dkey]
        feed.trip(rid, direction, svc,
                  [("AC_" + ca, dep, dep), ("AC_" + cb, arr, arr)])

    feed_info = {
        "feed_publisher_name": "Recolha pessoal experimental não oficial — Atlânticoline (horários públicos do site)",
        "feed_publisher_url": "https://www.atlanticoline.pt/horarios/",
        "feed_lang": "pt",
        "feed_start_date": G.FEED_START.strftime("%Y%m%d"),
        "feed_end_date": G.FEED_END.strftime("%Y%m%d"),
        "feed_version": "2026-12-30-2027-05-31-recolha-pessoal-experimental",
        "feed_contact_url": "https://www.atlanticoline.pt/contactos/",
    }
    attributions = [{
        "attribution_id": "AC",
        "agency_id": "AC",
        "organization_name": "Atlânticoline — horários públicos do site (recolha pessoal experimental não oficial)",
        "attribution_url": "https://www.atlanticoline.pt/horarios/",
        "is_producer": 1, "is_operator": 1, "is_authority": 0,
    }]
    out_zip = os.path.join(ROOT, "atlanticoline.zip")
    stats = feed.write(out_zip, feed_info, attributions)
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
