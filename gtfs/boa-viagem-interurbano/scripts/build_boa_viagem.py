#!/usr/bin/env python3
"""Build the personal, unofficial Boa Viagem interurban GTFS feed.

Requires pdftotext and the PDFs in raw/pdf/.  Coordinates come from
raw/geocode_cache.json (STePP 2024 / OSM-Nominatim / curated approximations;
see raw/SOURCES.md and README.md).  No times are invented.
"""
import json
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G
import boa_viagem_pdf as P

PREFIX = "BV_"
FEED_START = G.FEED_START
FEED_END = G.FEED_END


def _slug(name):
    s = unicodedata.normalize("NFD", name).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")
    return s[:60]


def _fmt(mins):
    return f"{mins // 60:02d}:{mins % 60:02d}"


def _dist_km(a, b):
    import math
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


CODE_DEF = {
    "AU": ("annual", "UTIL"),
    "EU": ("school", "UTIL"),
    "FEU": ("nonschool", "UTIL"),
    "AS": ("annual", "SAT"),
    "ADF": ("annual", "SUNHOL"),
    "E4": ("school", "UTIL", {2}),
    "E6": ("school", "UTIL", {4}),
    "E2345": ("school", "UTIL", {0, 1, 2, 3}),
    "E2356": ("school", "UTIL", {0, 1, 3, 4}),
    "E46": ("school", "UTIL", {2, 4}),
}


def service_dates(code):
    if code not in CODE_DEF:
        raise ValueError(f"unknown code {code}")
    d = CODE_DEF[code]
    period, kind = d[0], d[1]
    days = d[2] if len(d) > 2 else set(range(5))
    if code == "AU":
        s = set(G.weekdays())
    elif code == "EU":
        s = set(G.school_days())
    elif code == "FEU":
        s = set(G.non_school_weekdays())
    elif code == "AS":
        s = {x for x in G.all_days() if x.weekday() == 5 and x not in G.HOLIDAYS}
    elif code == "ADF":
        s = {x for x in G.all_days() if x.weekday() == 6} | {x for x in G.HOLIDAYS if FEED_START <= x <= FEED_END}
    else:
        s = {x for x in G.school_days() if x.weekday() in days}
    return {x for x in s if FEED_START <= x <= FEED_END}


def service_id(code):
    return f"{PREFIX}SVC_{code}"


def main():
    out_zip = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "boa-viagem-interurbano.zip")
    pdf_dir = os.path.join(ROOT, "raw", "pdf")
    ocr_dir = os.path.join(ROOT, "raw", "ocr")
    with open(os.path.join(ROOT, "raw", "geocode_cache.json"), encoding="utf-8") as f:
        geo = json.load(f)

    routes = P.parse_all(pdf_dir, ocr_dir)

    raw_names = []
    for r in routes.values():
        for tr in r["trips"]:
            for lab, _ in tr["stops"]:
                raw_names.append(lab)
    groups = defaultdict(Counter)
    for name in raw_names:
        groups[P._norm_key(name)][name] += 1
    canon = {k: cnt.most_common(1)[0][0] for k, cnt in groups.items()}

    def cname(name):
        return canon[P._norm_key(name)]

    feed = G.Feed(PREFIX)
    feed.agency("BV", "Boa Viagem, Lda. — carreiras interurbanas (recolha pessoal não oficial)",
                "https://boa-viagem.pt/")

    stop_entities = defaultdict(list)
    stop_cache = {}
    missing = set()

    def get_stop(rnum, raw_label):
        key = (rnum, raw_label)
        if key in stop_cache:
            return stop_cache[key]
        name = cname(raw_label)
        g = geo.get(f"{rnum}|{raw_label}") or geo.get(raw_label)
        if not g:
            missing.add(f"{rnum}|{raw_label}")
            return None
        lat, lon = float(g["lat"]), float(g["lon"])
        for ent in stop_entities[name]:
            if _dist_km((lat, lon), (ent["lat"], ent["lon"])) <= 2.0:
                stop_cache[key] = ent["sid"]
                return ent["sid"]
        sid = PREFIX + _slug(name)
        k = 1
        base = sid
        while sid in feed.stops:
            k += 1
            sid = f"{base}_{k}"
        desc = g.get("desc", "")
        if g.get("approx"):
            desc = ("APROXIMADA — " + desc).strip(" —")
        feed.stop(sid, name, lat, lon, desc=desc)
        stop_entities[name].append({"sid": sid, "lat": lat, "lon": lon})
        stop_cache[key] = sid
        return sid

    services = {}

    def get_service(code):
        sid = service_id(code)
        if sid not in services:
            dates = service_dates(code)
            if not dates:
                raise ValueError(f"empty service {sid}")
            feed.service(sid, dates)
            services[sid] = dates
        return sid

    route_stats = []
    total_trips = 0
    for num in sorted(routes, key=int):
        r = routes[num]
        title = r["title"] or f"Carreira {num}"
        rid = PREFIX + num
        feed.route(rid, num, title, agency_id="BV")
        trips = []
        for tr in r["trips"]:
            stops = [(lab, _fmt(mins)) for lab, mins in tr["stops"]]
            trips.append((tr, stops))
        trips.sort(key=lambda x: (x[1][0][0], x[1][0][1], x[1][-1][0], x[0]["file"], x[0].get("block", 0), x[0]["col"]))
        # direction: dominant first stop -> 0, other patterns -> 1
        first_counts = Counter(s[0][0] for _, s in trips)
        if first_counts:
            dom = sorted(first_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        else:
            dom = None
        n_ok = 0
        for tr, stops in trips:
            direction = 0 if stops[0][0] == dom else 1
            svc = get_service(tr["code"])
            st = []
            ok = True
            for raw_name, t in stops:
                sid = get_stop(num, raw_name)
                if sid is None:
                    ok = False
                    break
                st.append((sid, t))
            if not ok:
                continue
            feed.trip(rid, direction, svc, st, headsign=cname(stops[-1][0]))
            n_ok += 1
        total_trips += n_ok
        route_stats.append((num, n_ok))

    if missing:
        raise SystemExit("Missing coordinates for stops: " + "; ".join(sorted(missing)))

    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Boa Viagem interurbano (PDFs oficiais boa-viagem.pt)",
        "feed_publisher_url": "https://boa-viagem.pt/",
        "feed_lang": "pt",
        "feed_start_date": FEED_START.strftime("%Y%m%d"),
        "feed_end_date": FEED_END.strftime("%Y%m%d"),
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://boa-viagem.pt/",
    }
    attribution = [{
        "attribution_id": "BV",
        "agency_id": "BV",
        "organization_name": "Boa Viagem, Lda. — carreiras interurbanas; horários publicados em boa-viagem.pt/ (recolha pessoal não oficial, sem licença aberta declarada)",
        "attribution_url": "https://boa-viagem.pt/",
        "is_producer": 1, "is_operator": 1, "is_authority": 0,
    }]
    stats = feed.write(out_zip, feed_info, attribution)
    stats.update({
        "routes": len(routes),
        "trips_built": total_trips,
        "per_route": {k: v for k, v in route_stats},
        "services": len(services),
    })
    with open(os.path.join(ROOT, "raw", "build_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print("WROTE", out_zip)
    print(json.dumps({k: stats[k] for k in ("agencies", "stops", "routes", "trips", "stop_times", "services", "service_exceptions")}, ensure_ascii=False))
    print("per_route", route_stats)


if __name__ == "__main__":
    main()
