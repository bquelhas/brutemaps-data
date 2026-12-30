#!/usr/bin/env python3
"""Personal (unofficial) GTFS for the Guarda urban network (STUG / ETUG, U01-U06).

Sources archived in raw/:
- official municipal passenger-information site https://transportes.mun-guarda.pt/
  (service tables imported from ETUG operation data, valid 07/09/2026-31/12/2026);
- public Eleven Systems API of the ETUG tracking portal
  https://etug.elevensystems.pt/api (stops, routes, journeys by day and trip details).

The weekday/weekend/holiday and Wednesday-only (U06 "Só à quarta") service patterns
were verified against the official HTML tables and the API day queries for Dec 2026.
The 2027 calendar keeps the same timetable on the same day-type rules as a modelling
assumption (the official page only states validity through 31/12/2026).
"""
import json, os, sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gtfs_common as G

OUT = os.path.join(ROOT, "out")
RAW = os.path.join(ROOT, "raw", "api")
os.makedirs(OUT, exist_ok=True)

ROUTES = {
    "201": ("U01", "Linha Verde — CBA / Lameirinhas"),
    "202": ("U02", "Linha Azul — Sequeira / Liceu"),
    "203": ("U03", "Linha Vermelha — PLIE/RP / IPG"),
    "204": ("U04", "Linha Amarela — Jardim José Lemos / Bombeiros"),
    "205": ("U05", "Linha Rosa — Jardim José Lemos / Hospital"),
    "206": ("U06", "Linha Laranja — B. Pinheiro / B. Luz / Jardim José Lemos (circular)"),
}


def load(name):
    with open(os.path.join(RAW, name), encoding="utf-8") as f:
        return json.load(f)


def build():
    feed = G.Feed("ETUG")
    feed.agency("ETUG", "ETUG — Empresa de Transportes Urbanos da Guarda",
                "https://transportes.mun-guarda.pt/")
    manifest = load("manifest.json")
    routes_meta = {str(r["id"]): r for r in load("routes.json")}

    # Date classes within the feed window (2026-12-30 .. 2027-12-31)
    all_days = list(G.all_days())
    weekday = {d for d in all_days if d.weekday() < 5 and d not in G.HOLIDAYS}
    wednesday = {d for d in weekday if d.weekday() == 2}
    weekend = {d for d in all_days if d.weekday() >= 5 and d not in G.HOLIDAYS}
    holiday = {d for d in all_days if d in G.HOLIDAYS}

    svc_cache = {}

    def get_service(dates):
        dates = frozenset(dates)
        if not dates:
            return None
        if dates not in svc_cache:
            sid = f"S{len(svc_cache) + 1:02d}"
            feed.service(sid, set(dates))
            svc_cache[dates] = sid
        return svc_cache[dates]

    stop_ids = {}

    def get_stop(stage):
        sid = "STUG_" + str(stage["id"])
        if sid not in stop_ids:
            pos = stage["position"]
            la, lo = float(pos["lat"]), float(pos["lon"])
            name = (stage.get("name") or "").strip()
            code = str(stage.get("nameShort") or "").strip()
            desc = (stage.get("description") or "").strip()
            feed.stop(sid, name, la, lo, desc=desc, code=code)
            stop_ids[sid] = stage["id"]
        return sid

    for rid, (short, long_name) in ROUTES.items():
        feed.route("STUG_" + short, short, long_name)
        journey_ids = {}  # jid -> set of date classes
        for cls, dates in (("weekday", weekday), ("weekend", weekend), ("holiday", holiday)):
            key = f"{rid}_{cls}"
            for jid in manifest.get(key, {}).get("ids", []):
                journey_ids.setdefault(str(jid), set()).update(dates)
        if rid == "206":
            # Wednesday-only extra journeys ("Só à quarta"): present on Wednesdays but not on a normal Friday
            base = {str(x) for x in manifest["206_weekday"]["ids"]}
            for jid in manifest.get("206_wednesday", {}).get("ids", []):
                jid = str(jid)
                if jid not in base:
                    journey_ids.setdefault(jid, set()).update(wednesday)
        for jid in sorted(journey_ids, key=lambda x: int(x) if x.isdigit() else x):
            dates = journey_ids[jid]
            if not dates:
                continue
            svc = get_service(dates)
            detail = load(f"{rid}_journey_{jid}.json")
            circs = sorted(detail["circulations"], key=lambda c: c["sequence"])
            stops = []
            direction = int(detail.get("direction") or 0)
            for c in circs:
                stage = c["stage"]
                sec = int(c.get("departureTime", c.get("arrivalTime", 0)))
                arr = int(c.get("arrivalTime", sec))
                h1, m1 = divmod(sec // 60, 60) if sec >= 3600 else divmod(sec // 60, 60)
                # Eleven API returns seconds since midnight; GTFS accepts 24:xx+
                h, m = divmod(sec // 60, 60)
                arr_h, arr_m = divmod(arr // 60, 60)
                stops.append((get_stop(stage), f"{arr_h:02d}:{arr_m:02d}", f"{h:02d}:{m:02d}"))
            if len(stops) < 2:
                continue
            feed.trip("STUG_" + short, direction, svc, stops)

    out_zip = os.path.join(OUT, "guarda-stug.zip")
    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — Guarda STUG/ETUG (horários oficiais do Município da Guarda + API Eleven)",
        "feed_publisher_url": "https://transportes.mun-guarda.pt/",
        "feed_lang": "pt",
        "feed_start_date": "20261230",
        "feed_end_date": "20271231",
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://transportes.mun-guarda.pt/",
    }
    attr = [{"attribution_id": "STUG", "agency_id": "ETUG",
             "organization_name": "ETUG — Empresa de Transportes Urbanos da Guarda / Município da Guarda (recolha pessoal não oficial)",
             "attribution_url": "https://transportes.mun-guarda.pt/",
             "is_producer": 1, "is_operator": 1, "is_authority": 0}]
    stats = feed.write(out_zip, feed_info, attr)
    stats["routes_list"] = sorted(ROUTES.values())
    with open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print("WROTE", out_zip, stats)


if __name__ == "__main__":
    build()
