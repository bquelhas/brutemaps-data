#!/usr/bin/env python3
"""Build the personal, unofficial Barraqueiro Oeste interurban GTFS feed.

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
import barraqueiro_pdf as P

PREFIX = "BQ_"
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


def service_dates(period, cats, days):
    cats = set(cats)
    sets = []
    if "UTIL" in cats:
        s = {d for d in G.weekdays() if d.weekday() in days}
        sets.append(s)
    if "SAT" in cats:
        s = {d for d in G.all_days() if d.weekday() == 5
             and (d not in G.HOLIDAYS or "HOL" in cats)}
        sets.append(s)
    if "SUN" in cats:
        s = {d for d in G.all_days() if d.weekday() == 6}
        sets.append(s)
    if "HOL" in cats:
        sets.append(set(d for d in G.HOLIDAYS if FEED_START <= d <= FEED_END))
    base = set().union(*sets) if sets else set()
    if period == "annual":
        allowed = base
    elif period == "school":
        allowed = base & G.school_days()
    elif period == "nonschool":
        allowed = base & G.non_school_weekdays()
    elif period == "summer":
        allowed = base & G.summer_weekdays()
    else:
        raise ValueError(f"unknown period {period}")
    return {d for d in allowed if FEED_START <= d <= FEED_END}


def service_id(period, cats, days):
    c = "".join(sorted(cats))
    d = "".join(str(x) for x in days)
    return f"{PREFIX}SVC_{period.upper()}_{c}_{d}"


def origin_matches(stop, title):
    parts = re.split(r"\s+[–-]\s+", title)
    origin = P._norm_key(parts[0])
    s = P._norm_key(stop)
    if not origin or not s:
        return False
    return s in origin or origin in s or bool(set(s.split()) & set(origin.split()))


def main():
    out_zip = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "barraqueiro-oeste-interurbano.zip")
    pdf_dir = os.path.join(ROOT, "raw", "pdf")
    with open(os.path.join(ROOT, "raw", "geocode_cache.json"), encoding="utf-8") as f:
        geo = json.load(f)

    routes, legends, titles = P.parse_all(pdf_dir)

    # Canonical stop names (collapse cosmetic variants by normalised key)
    raw_names = []
    for r in routes.values():
        for tr in r["trips"]:
            for lab, _ in tr["stops"]:
                raw_names.append(lab)
    groups = defaultdict(Counter)
    for name in raw_names:
        groups[P._norm_key(name)][name] += 1
    canon = {}
    for key, cnt in groups.items():
        if key in P.ALIASES:
            canon[key] = P.ALIASES[key]
        else:
            canon[key] = cnt.most_common(1)[0][0]

    def cname(name):
        return canon[P._norm_key(name)]

    feed = G.Feed(PREFIX)
    feed.agency("BO", "Barraqueiro Oeste, Lda. — carreiras interurbanas (recolha pessoal não oficial)",
                "https://barraqueiro-oeste.pt/")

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

    def get_service(period, cats, days):
        sid = service_id(period, cats, days)
        if sid not in services:
            dates = service_dates(period, cats, days)
            if not dates:
                raise ValueError(f"empty service {sid}")
            feed.service(sid, dates)
            services[sid] = dates
        return sid

    route_stats = []
    total_trips = 0
    for rnum in sorted(routes, key=int):
        r = routes[rnum]
        title = r["title"] or f"Carreira {rnum}"
        if rnum == "723":
            title = "Lourinhã – Lourinhã via Atalaia"
        rid = PREFIX + rnum
        feed.route(rid, rnum, title, agency_id="BO")
        # normalize times already stored as minutes; direction from title origin
        trips = []
        for tr in r["trips"]:
            stops = []
            for lab, mins in tr["stops"]:
                if mins >= 24 * 60:
                    t = _fmt(mins)
                else:
                    t = _fmt(mins)
                stops.append((lab, t))
            trips.append((tr, stops))
        # sort deterministically by first departure time then stop sequence
        trips.sort(key=lambda x: (x[1][0][1], x[1][-1][1], x[0]["file"], x[0]["page"], x[0]["table"], x[0]["col"]))
        n_ok = 0
        for tr, stops in trips:
            first = stops[0][0]
            direction = 0 if origin_matches(cname(first), title) else 1
            svc = get_service(tr["period"], tr["cats"], tr["days"])
            st = []
            ok = True
            for raw_name, t in stops:
                sid = get_stop(rnum, raw_name)
                if sid is None:
                    ok = False
                    break
                st.append((sid, t))
            if not ok:
                continue
            feed.trip(rid, direction, svc, st, headsign=cname(stops[-1][0]))
            n_ok += 1
        total_trips += n_ok
        route_stats.append((rnum, n_ok))

    if missing:
        raise SystemExit("Missing coordinates for stops: " + "; ".join(sorted(missing)))
    for fn, leg in legends.items():
        pass

    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Barraqueiro Oeste interurbano (PDFs oficiais barraqueiro-oeste.pt)",
        "feed_publisher_url": "https://barraqueiro-oeste.pt/",
        "feed_lang": "pt",
        "feed_start_date": FEED_START.strftime("%Y%m%d"),
        "feed_end_date": FEED_END.strftime("%Y%m%d"),
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://barraqueiro-oeste.pt/",
    }
    attribution = [{
        "attribution_id": "BO",
        "agency_id": "BO",
        "organization_name": "Barraqueiro Oeste, Lda. — carreiras interurbanas; horários publicados em barraqueiro-oeste.pt/ (recolha pessoal não oficial, sem licença aberta declarada)",
        "attribution_url": "https://barraqueiro-oeste.pt/",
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
