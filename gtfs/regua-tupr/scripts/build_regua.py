#!/usr/bin/env python3
"""Personal (unofficial) GTFS for TUPR — Transportes Urbanos do Peso da Régua
(Linha Verde / Linha Vermelha, Municipality of Peso da Régua).

Sources archived in raw/:
- official municipal page https://cm-pesoregua.pt/municipio/transportes-urbanos
  and the 2025 timetable PDF (horarios_tupr_2025.pdf) / stop maps;
- public Eleven Systems API https://tupr.elevensystems.pt/api (stops, routes,
  journeys by day and trip details) used for stop coordinates/sequences and times.

Service: Monday-Friday full timetable (08:00-19:00, including public holidays as
returned by the operator API); Saturday reduced (08:00-17:00); no Sunday service.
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
    "1": ("1", "Linha Verde (circular)"),
    "2": ("2", "Linha Vermelha (circular)"),
}


def load(name):
    with open(os.path.join(RAW, name), encoding="utf-8") as f:
        return json.load(f)


def build():
    feed = G.Feed("TUPR")
    feed.agency("TUPR", "TUPR — Transportes Urbanos do Peso da Régua (Município do Peso da Régua)",
                "https://cm-pesoregua.pt/municipio/transportes-urbanos")

    all_days = list(G.all_days())
    weekday = {d for d in all_days if d.weekday() < 5}
    saturday = {d for d in all_days if d.weekday() == 5}
    feed.service("WEEKDAY", weekday)
    feed.service("SATURDAY", saturday)

    manifest = load("manifest.json")
    stop_ids = {}

    def get_stop(stage):
        sid = "TUPR_" + str(stage["id"])
        if sid not in stop_ids:
            pos = stage["position"]
            name = (stage.get("name") or "").strip()
            code = str(stage.get("nameShort") or "").strip()
            desc = (stage.get("description") or "").strip()
            feed.stop(sid, name, float(pos["lat"]), float(pos["lon"]), desc=desc, code=code)
            stop_ids[sid] = stage["id"]
        return sid

    for rid, (short, long_name) in ROUTES.items():
        feed.route("TUPR_" + short, short, long_name)
        for cls, svc in (("weekday", "WEEKDAY"), ("saturday", "SATURDAY")):
            for x in manifest.get(f"{rid}_{cls}", {}).get("ids", []):
                jid = str(x)
                detail = load(f"{rid}_journey_{jid}.json")
                circs = sorted(detail["circulations"], key=lambda c: c["sequence"])
                direction = int(detail.get("direction") or 0)
                stops = []
                for c in circs:
                    stage = c["stage"]
                    sec = int(c.get("departureTime", c.get("arrivalTime", 0)))
                    arr = int(c.get("arrivalTime", sec))
                    h, m = divmod(sec // 60, 60)
                    ah, am = divmod(arr // 60, 60)
                    stops.append((get_stop(stage), f"{ah:02d}:{am:02d}", f"{h:02d}:{m:02d}"))
                if len(stops) < 2:
                    continue
                feed.trip("TUPR_" + short, direction, svc, stops)

    out_zip = os.path.join(OUT, "regua-tupr.zip")
    feed_info = {
        "feed_publisher_name": "Recolha pessoal não oficial — TUPR Peso da Régua (PDF municipal 2025 + API Eleven)",
        "feed_publisher_url": "https://cm-pesoregua.pt/municipio/transportes-urbanos",
        "feed_lang": "pt",
        "feed_start_date": "20261230",
        "feed_end_date": "20271231",
        "feed_version": "2026-12-30-recolha-pessoal-nao-oficial",
        "feed_contact_url": "https://cm-pesoregua.pt/municipio/transportes-urbanos",
    }
    attr = [{"attribution_id": "TUPR", "agency_id": "TUPR",
             "organization_name": "TUPR — Transportes Urbanos do Peso da Régua / Município do Peso da Régua (recolha pessoal não oficial)",
             "attribution_url": "https://cm-pesoregua.pt/municipio/transportes-urbanos",
             "is_producer": 1, "is_operator": 0, "is_authority": 1}]
    stats = feed.write(out_zip, feed_info, attr)
    stats["routes_list"] = sorted(ROUTES.values())
    with open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=1)
    print("WROTE", out_zip, stats)


if __name__ == "__main__":
    build()
