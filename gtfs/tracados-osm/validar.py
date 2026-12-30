#!/usr/bin/env python3
"""Validação interna (sem Java; shapely opcional) dos GTFS derivados com traçados OSM.

Verifica:
  * ficheiros e colunas obrigatórias;
  * IDs referenciados (agency/routes/trips/stops/services/shapes);
  * sequências crescentes em shapes e stop_times;
  * atribuição ODbL (© OpenStreetMap contributors) + CC BY 4.0 no feed;
  * distância de cada paragem GTFS ao shape ≤ limiar (150 m), por padrão único.

Uso:
  python3 validar.py --zip ../metro-lisboa/metro-lisboa.zip [--json relatorio-validacao.json]
"""
import argparse
import csv
import io
import json
import math
import re
import sys
import zipfile
from collections import defaultdict

THRESHOLD_M = 150.0
LAT0, LON0 = 39.5, -8.0
KX = 111320.0 * math.cos(math.radians(LAT0))
KY = 110540.0
REQ = ["agency.txt", "stops.txt", "routes.txt", "trips.txt", "stop_times.txt",
       "shapes.txt", "feed_info.txt", "attributions.txt"]
TIME = re.compile(r"^\d+:[0-5]\d:[0-5]\d$")
DATE = re.compile(r"^\d{8}$")


def _xy(lat, lon):
    return ((lon - LON0) * KX, (lat - LAT0) * KY)


def _seg_dist(p, a, b):
    ky = 110540.0
    kx = 111320.0 * math.cos(math.radians((a[0] + b[0] + p[0]) / 3))
    ax, ay = a[1] * kx, a[0] * ky
    bx, by = b[1] * kx, b[0] * ky
    px, py = p[1] * kx, p[0] * ky
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _max_dist_pure(pts, poly):
    mx = 0.0
    for p in pts:
        d = min(_seg_dist(p, poly[i], poly[i + 1]) for i in range(len(poly) - 1)) if len(poly) > 1 else 0.0
        if d > mx:
            mx = d
    return mx


def _max_dist_shapely(pts, poly):
    from shapely.geometry import LineString, Point
    line = LineString([_xy(la, lo) for la, lo in poly])
    return max(line.distance(Point(_xy(la, lo))) for la, lo in pts)


def validar_zip(path, threshold=THRESHOLD_M):
    erros, avisos = [], []
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        for n in REQ:
            if n not in names:
                erros.append(f"falta {n}")

        def rows(name):
            if name not in names:
                return []
            return list(csv.DictReader(io.TextIOWrapper(z.open(name), "utf-8-sig")))

        agency = rows("agency.txt")
        stops_rows = rows("stops.txt")
        routes = rows("routes.txt")
        trips = rows("trips.txt")
        st = rows("stop_times.txt")
        shapes_rows = rows("shapes.txt")
        cal = rows("calendar.txt")
        cd = rows("calendar_dates.txt")
        info = rows("feed_info.txt")
        attrib = rows("attributions.txt")

    ag_ids = {a.get("agency_id", "") for a in agency}
    if not agency or len(agency) != len([a for a in agency]):
        erros.append("agency.txt vazio")
    route_ids = set()
    for r in routes:
        rid = r.get("route_id", "")
        if not rid or rid in route_ids:
            erros.append(f"route_id inválido/duplicado: {rid!r}")
        route_ids.add(rid)
        if not r.get("route_short_name") and not r.get("route_long_name"):
            erros.append(f"rota {rid} sem nome")
        if r.get("agency_id", "") not in ag_ids and not (len(agency) == 1 and "" in ag_ids):
            erros.append(f"rota {rid}: agency_id {r.get('agency_id')!r} inexistente")
    stops = {}
    for s in stops_rows:
        sid = s.get("stop_id", "")
        if not sid or sid in stops:
            erros.append(f"stop_id inválido/duplicado: {sid!r}")
            continue
        try:
            lat, lon = float(s["stop_lat"]), float(s["stop_lon"])
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError
        except Exception:
            erros.append(f"paragem {sid}: coordenadas inválidas")
            continue
        stops[sid] = {"name": s.get("stop_name", ""), "lat": lat, "lon": lon}
    trip_service, trip_shape = {}, {}
    for t in trips:
        tid = t.get("trip_id", "")
        if not tid or tid in trip_service:
            erros.append(f"trip_id inválido/duplicado: {tid!r}")
            continue
        if t.get("route_id") not in route_ids:
            erros.append(f"viagem {tid}: rota {t.get('route_id')!r} inexistente")
        trip_service[tid] = t.get("service_id", "")
        trip_shape[tid] = t.get("shape_id", "")
    services = {c.get("service_id") for c in cal} | {c.get("service_id") for c in cd}
    for tid, sid in trip_service.items():
        if sid not in services:
            erros.append(f"viagem {tid}: service_id {sid!r} inexistente")
    for c in cal:
        if not DATE.match(c.get("start_date", "")) or not DATE.match(c.get("end_date", "")):
            erros.append(f"calendar inválido: {c.get('service_id')}")
        for d in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"):
            if c.get(d) not in ("0", "1"):
                erros.append(f"calendar {c.get('service_id')}: {d} inválido")
    for c in cd:
        if not DATE.match(c.get("date", "")) or c.get("exception_type") not in ("1", "2"):
            erros.append(f"calendar_dates inválido: {c}")
    shapes = defaultdict(list)
    for sh in shapes_rows:
        try:
            lat, lon = float(sh["shape_pt_lat"]), float(sh["shape_pt_lon"])
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError
            seq = int(float(sh["shape_pt_sequence"]))
        except Exception:
            erros.append(f"shape {sh.get('shape_id')}: ponto inválido")
            continue
        shapes[sh.get("shape_id", "")].append((seq, (lat, lon)))
    shape_polys = {}
    for sid, pts in shapes.items():
        if not sid:
            erros.append("shape_id vazio em shapes.txt")
        pts.sort()
        if any(b[0] <= a[0] for a, b in zip(pts, pts[1:])):
            erros.append(f"shape {sid}: sequência não crescente")
        poly = []
        for _, p in pts:
            if not poly or p != poly[-1]:
                poly.append(p)
        if len(poly) < 2:
            erros.append(f"shape {sid}: menos de 2 pontos")
        shape_polys[sid] = poly
    for t in trips:
        sh = t.get("shape_id", "")
        if sh and sh not in shape_polys:
            erros.append(f"viagem {t.get('trip_id')}: shape {sh!r} inexistente")

    st_by_trip = defaultdict(list)
    for r in st:
        tid = r.get("trip_id", "")
        if tid not in trip_service:
            erros.append(f"stop_time: viagem {tid!r} inexistente")
            continue
        stop = r.get("stop_id", "")
        if stop not in stops:
            erros.append(f"stop_time {tid}: paragem {stop!r} inexistente")
            continue
        if not TIME.match(r.get("arrival_time", "")) or not TIME.match(r.get("departure_time", "")):
            erros.append(f"stop_time {tid}: hora inválida")
            continue
        try:
            seq = int(float(r["stop_sequence"]))
        except Exception:
            erros.append(f"stop_time {tid}: stop_sequence inválida")
            continue
        st_by_trip[tid].append((seq, stop, r["arrival_time"], r["departure_time"]))
    for tid, arr in st_by_trip.items():
        arr.sort()
        if len(arr) < 2:
            erros.append(f"viagem {tid}: menos de 2 stop_times")
        if any(b[0] <= a[0] for a, b in zip(arr, arr[1:])):
            erros.append(f"viagem {tid}: stop_sequence repetida/não crescente")

    # atribuição explícita ODbL + CC BY 4.0
    att_txt = " ".join(
        " ".join(str(v or "") for v in r.values()) for r in attrib
    ).lower()
    if "openstreetmap" not in att_txt or "odbl" not in att_txt:
        erros.append("attributions.txt sem atribuição ODbL © OpenStreetMap contributors")
    if "cc by 4.0" not in att_txt and "cc-by-4.0" not in att_txt:
        erros.append("attributions.txt sem atribuição CC BY 4.0 do operador")
    info_txt = " ".join(" ".join(str(v or "") for v in r.values()) for r in info).lower()
    if "openstreetmap" not in info_txt or "odbl" not in info_txt:
        erros.append("feed_info.txt sem menção a OpenStreetMap/ODbL")
    if "cc by 4.0" not in info_txt and "cc-by-4.0" not in info_txt:
        erros.append("feed_info.txt sem menção a CC BY 4.0")

    # distância das paragens ao shape: por (shape, sequência única de paragens)
    try:
        from shapely.geometry import LineString, Point  # noqa: F401
        use_shapely = True
    except Exception:
        use_shapely = False
    geo = {"threshold_m": threshold, "patterns_checked": 0, "stops_checked": 0, "max_m": 0.0,
           "over_threshold": 0, "worst": None}
    seen = set()
    for tid, sid in trip_shape.items():
        if not sid or sid not in shape_polys:
            continue
        seq_stops = tuple(s for _, s, _, _ in st_by_trip.get(tid, []))
        key = (sid, seq_stops)
        if key in seen:
            continue
        seen.add(key)
        pts = [(stops[s]["lat"], stops[s]["lon"]) for s in seq_stops if s in stops]
        if not pts or len(shape_polys[sid]) < 2:
            continue
        if use_shapely:
            mx = _max_dist_shapely(pts, shape_polys[sid])
        else:
            mx = _max_dist_pure(pts, shape_polys[sid])
        geo["patterns_checked"] += 1
        geo["stops_checked"] += len(pts)
        if mx > geo["max_m"]:
            geo["max_m"] = round(mx, 1)
            geo["worst"] = {"shape_id": sid, "pattern_stops": len(pts)}
        if mx > threshold:
            geo["over_threshold"] += 1
            erros.append(f"shape {sid}: paragem a {mx:.1f} m > {threshold:.0f} m")
    geo["max_m"] = round(geo["max_m"], 1)
    counts = {
        "agency": len(agency), "routes": len(routes), "trips": len(trips), "stops": len(stops_rows),
        "stop_times": len(st), "calendar": len(cal), "calendar_dates": len(cd),
        "shapes": len(shape_polys), "shape_pts": len(shapes_rows),
    }
    return {"zip": str(path), "ok": not erros, "erros": erros, "avisos": avisos,
            "contagens": counts, "geometria": geo}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True)
    ap.add_argument("--json", default=None)
    ap.add_argument("--threshold", type=float, default=THRESHOLD_M)
    args = ap.parse_args()
    res = validar_zip(args.zip, args.threshold)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
