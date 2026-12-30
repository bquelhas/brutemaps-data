#!/usr/bin/env python3
"""Gera shapes.txt aproximados com OSRM para um GTFS sem shapes.

Uso (na pasta do feed):
  python3 add_shapes_osrm.py fetch [--cache-dir DIR] [--zip FICHEIRO] [--raw-dir raw]
  python3 add_shapes_osrm.py build [--zip FICHEIRO] [--raw-dir raw]

`fetch` pede o traçado OSRM (router.project-osrm.org, fallback routing.openstreetmap.de)
para cada sequência única de paragens, um pedido de cada vez com pausa >= 1 s, e guarda a
resposta em raw/osrm_<hash>.json (cache local, reutilizável via --cache-dir).
`build` constrói shapes.txt (inserindo as coordenadas exactas das paragens no traçado) e
acrescenta shape_id a trips.txt, reescrevendo o zip de forma determinística. Sem cache
OSRM (ou se o OSRM falhou) usa uma linha recta entre paragens e regista o fallback em
raw/failures.json. Viagens com route_type=4 (ferry) usam sempre linha recta.

Os shapes são aproximados (snapping OSRM; paragens com coordenadas aproximadas podem
originar desvios/espigões) e não substituem shapes oficiais.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

UA = "brutemaps-data-gtfs-shapes/1.0 (personal unofficial GTFS; github.com/bquelhas/brutemaps-data)"
PROVIDERS = [
    ("osrm", "https://router.project-osrm.org/route/v1/driving/"),
    ("osmde", "https://routing.openstreetmap.de/routed-car/route/v1/driving/"),
]
CHUNK = 45  # paragens por pedido (coordenadas por pedido)
PAUSE = 1.05  # segundos entre pedidos de rede
FIXED_ZIP_TIME = (2026, 12, 30, 0, 0, 0)


def norm_text(name):
    return name.lower().replace("\\", "/")


def read_csv_bytes(data):
    text = data.decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text, newline="")))


def read_zip_tables(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        names = {norm_text(n): n for n in z.namelist()}
        def table(n):
            return read_csv_bytes(z.read(names[n]))
        stops = {s["stop_id"]: s for s in table("stops.txt")}
        trips = table("trips.txt")
        routes = table("routes.txt")
        st = defaultdict(list)
        for row in table("stop_times.txt"):
            st[row["trip_id"]].append((int(float(row["stop_sequence"])), row["stop_id"]))
        for v in st.values():
            v.sort()
        return stops, trips, routes, st


def trip_patterns(stops, trips, routes, st):
    """Devolve lista de (shape_id, coords, trip_ids, route_type) por sequência única."""
    rtype = {r["route_id"]: (r.get("route_type") or "").strip() for r in routes}
    by_key = {}
    order = []
    for t in trips:
        tid = t["trip_id"]
        sts = st.get(tid) or []
        ids = [sid for _, sid in sts]
        coords = []
        for sid in ids:
            s = stops[sid]
            lat, lon = round(float(s["stop_lat"]), 5), round(float(s["stop_lon"]), 5)
            if not coords or coords[-1] != (lat, lon):
                coords.append((lat, lon))
        if len(coords) < 2:
            continue
        rt = rtype.get(t["route_id"], "")
        raw = json.dumps([[rt == "4"], coords], separators=(",", ":"))
        key = hashlib.sha1(raw.encode()).hexdigest()[:12]
        if key not in by_key:
            by_key[key] = {
                "key": key,
                "shape_id": "SH_" + key[:10],
                "coords": coords,
                "trips": [],
                "water": rt == "4",
                "route_types": set(),
            }
            order.append(key)
        by_key[key]["trips"].append(tid)
        by_key[key]["route_types"].add(rt)
    # ordena por shape_id para determinismo (mantendo tripos já recolhidos)
    return sorted((by_key[k] for k in order), key=lambda x: x["shape_id"])


def cache_path(raw_dir, key):
    return raw_dir / f"osrm_{key}.json"


def fetch_chunk(coords, pause_state):
    lonlat = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in coords)
    last_err = None
    for provider, base in PROVIDERS:
        for attempt in range(3):
            if pause_state["last"] is not None:
                wait = PAUSE - (time.monotonic() - pause_state["last"])
                if wait > 0:
                    time.sleep(wait)
            url = base + lonlat + "?overview=full&geometries=polyline&steps=false"
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            try:
                pause_state["last"] = time.monotonic()
                with urllib.request.urlopen(req, timeout=90) as r:
                    data = json.loads(r.read().decode())
                pause_state["last"] = time.monotonic()
                if data.get("code") != "Ok" or not data.get("routes"):
                    last_err = f"{provider}: {data.get('code')} {data.get('message', '')}"
                    # NoRoute/NoSegment: não vale a pena repetir no mesmo provider
                    break
                geom = data["routes"][0].get("geometry")
                if not geom:
                    last_err = f"{provider}: geometria ausente"
                    break
                # cache compacto: só a polyline OSRM (sem waypoints/legs)
                return {"code": "Ok", "geometry": geom, "_provider": provider,
                        "_coords": [[lat, lon] for lat, lon in coords]}
            except urllib.error.HTTPError as e:
                pause_state["last"] = time.monotonic()
                last_err = f"{provider}: HTTP {e.code}"
                if e.code in (429, 503, 504, 500, 502):
                    ra = e.headers.get("Retry-After")
                    try:
                        delay = float(ra)
                    except (TypeError, ValueError):
                        delay = 5 * (attempt + 1)
                    time.sleep(min(max(delay, 2), 60))
                    continue
                break
            except Exception as e:
                pause_state["last"] = time.monotonic()
                last_err = f"{provider}: {e}"
                time.sleep(3 * (attempt + 1))
                continue
        # próximo provider
    raise RuntimeError(last_err or "sem resposta")


def fetch_pattern(coords, pause_state):
    all_resp = []
    i = 0
    n = len(coords)
    while i < n - 1:
        chunk = coords[i:min(i + CHUNK, n)]
        all_resp.append(fetch_chunk(chunk, pause_state))
        if i + CHUNK >= n:
            break
        i += CHUNK - 1
    if len(all_resp) == 1:
        return all_resp[0]
    return {"_multichunk": all_resp}


def decode_polyline(s):
    """Polyline Google (precisão 5) -> [(lat, lon)]."""
    pts = []
    idx = lat = lon = 0
    n = len(s)
    while idx < n:
        for which in (0, 1):
            shift = result = 0
            while True:
                b = ord(s[idx]) - 63
                idx += 1
                result |= (b & 0x1f) << shift
                shift += 5
                if b < 0x20:
                    break
            delta = ~(result >> 1) if result & 1 else result >> 1
            if which == 0:
                lat += delta
            else:
                lon += delta
        pts.append((lat / 1e5, lon / 1e5))
    return pts


def geometry_from_response(resp):
    """(lat, lon) do traçado; None se inválido."""
    if not resp:
        return None
    if "_multichunk" in resp:
        pts = []
        for part in resp["_multichunk"]:
            p = geometry_from_response(part)
            if not p:
                return None
            if pts and abs(pts[-1][0] - p[0][0]) < 1e-6 and abs(pts[-1][1] - p[0][1]) < 1e-6:
                p = p[1:]
            pts.extend(p)
        return pts or None
    try:
        if resp.get("code") != "Ok":
            return None
        geom = resp.get("geometry")
        if isinstance(geom, str):
            pts = decode_polyline(geom)
        elif isinstance(geom, dict):
            pts = [(float(c[1]), float(c[0])) for c in geom["coordinates"]]
        else:
            coords = resp["routes"][0]["geometry"]["coordinates"]
            pts = [(float(c[1]), float(c[0])) for c in coords]
        return pts if len(pts) >= 2 else None
    except (KeyError, IndexError, TypeError, ValueError):
        return None


def dist2(a, b):
    # graus → m² (escala local)
    dy = (a[0] - b[0]) * 111320.0
    dx = (a[1] - b[1]) * 111320.0 * math.cos(math.radians((a[0] + b[0]) / 2))
    return dx * dx + dy * dy


MAX_STOP_OFFSET = 300.0  # m: paragens mais longe que isto do traçado não são inseridas (evita espigões)


def project_segment(stop, a, b):
    """Distância (m) e parâmetro t∈[0,1] da projecção de stop no segmento a-b."""
    coslat = math.cos(math.radians((a[0] + stop[0]) / 2))
    ax = a[1] * 111320.0 * coslat
    ay = a[0] * 111320.0
    bx = b[1] * 111320.0 * coslat
    by = b[0] * 111320.0
    sx = stop[1] * 111320.0 * coslat
    sy = stop[0] * 111320.0
    dx, dy = bx - ax, by - ay
    den = dx * dx + dy * dy
    t = 0.0 if den < 1e-9 else max(0.0, min(1.0, ((sx - ax) * dx + (sy - ay) * dy) / den))
    px, py = ax + t * dx, ay + t * dy
    return math.hypot(sx - px, sy - py), t


def simplify(pts, tol=0.00004):
    """Douglas-Peucker iterativo (~4 m) para não inchar shapes.txt.
    Trata segmentos degenerados (circuitos fechados, início == fim)."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (y1, x1), (y2, x2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        if dx * dx + dy * dy < 1e-18:
            best, idx = 0.0, -1
            for i in range(a + 1, b):
                d = math.hypot(pts[i][1] - x1, pts[i][0] - y1)
                if d > best:
                    best, idx = d, i
            if best > tol and idx >= 0:
                keep[idx] = True
                stack += [(a, idx), (idx, b)]
            continue
        n = math.hypot(dx, dy)
        best, idx = 0.0, -1
        for i in range(a + 1, b):
            y, x = pts[i]
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / n
            if d > best:
                best, idx = d, i
        if best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def insert_stops(geom, coords, stats=None):
    """Projecta cada paragem no traçado (segmentos, em ordem) e insere a sua coordenada
    exacta no ponto projectado. Paragens a mais de MAX_STOP_OFFSET m não são inseridas
    (evita espigões de coordenadas aproximadas; o validador pode avisar
    stop_too_far_from_shape). Devolve (pontos, nº de paragens não inseridas)."""
    inserts = defaultdict(list)  # segmento -> [(t, ordem, stop)]
    cursor = 0
    n = len(geom)
    skipped = 0
    for k, stop in enumerate(coords):
        best = None  # (dist, seg, t)
        for i in range(cursor, n - 1):
            d, t = project_segment(stop, geom[i], geom[i + 1])
            if best is None or d < best[0]:
                best = (d, i, t)
        if best is None:
            continue
        min_d = best[0]
        if min_d > MAX_STOP_OFFSET:
            skipped += 1
            continue
        # escolhe o primeiro segmento (no sentido do percurso) próximo o suficiente:
        # evita saltar para a passagem de volta num percurso de ida e volta
        tol = min(min_d + 8.0, MAX_STOP_OFFSET)
        chosen = best
        for i in range(cursor, n - 1):
            d, t = project_segment(stop, geom[i], geom[i + 1])
            if d <= tol:
                chosen = (d, i, t)
                break
        _, seg, t = chosen
        inserts[seg].append((t, k, stop))
        cursor = seg
    out = []
    for i, p in enumerate(geom):
        if not out or (abs(out[-1][0] - p[0]) > 1e-7 or abs(out[-1][1] - p[1]) > 1e-7):
            out.append(p)
        if i < n - 1:
            for t, _, s in sorted(inserts.get(i, ())):
                if not out or (abs(out[-1][0] - s[0]) > 1e-7 or abs(out[-1][1] - s[1]) > 1e-7):
                    out.append(s)
    if stats is not None:
        stats["skipped_stops"] = stats.get("skipped_stops", 0) + skipped
    return out


def straight(coords):
    out = []
    for c in coords:
        if not out or (abs(out[-1][0] - c[0]) > 1e-7 or abs(out[-1][1] - c[1]) > 1e-7):
            out.append(c)
    return out


def cmd_fetch(args, feed_dir):
    raw_dir = Path(args.raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    stops, trips, routes, st = read_zip_tables(Path(args.zip))
    pats = trip_patterns(stops, trips, routes, st)
    shared = Path(args.cache_dir) if args.cache_dir else None
    if shared:
        shared.mkdir(parents=True, exist_ok=True)
    todo = []
    reused = 0
    for p in pats:
        if p["water"]:
            continue
        cp = cache_path(raw_dir, p["key"])
        if cp.exists() and geometry_from_response(json.loads(cp.read_text())):
            reused += 1
            continue
        if shared:
            sp = cache_path(shared, p["key"])
            if sp.exists() and geometry_from_response(json.loads(sp.read_text())):
                cp.write_bytes(sp.read_bytes())
                reused += 1
                continue
        todo.append((p, cp, shared and cache_path(shared, p["key"])))
    print(f"{feed_dir.name}: {len(pats)} padrões, {reused} em cache, {len(todo)} a pedir OSRM", flush=True)
    failures = {}
    pause_state = {"last": None}
    for idx, (p, cp, sp) in enumerate(todo, 1):
        coords = p["coords"]
        try:
            resp = fetch_pattern(coords, pause_state)
            geom = geometry_from_response(resp)
            if not geom:
                raise RuntimeError("geometria inválida")
            data = json.dumps(resp, separators=(",", ":"), ensure_ascii=False).encode()
            cp.write_bytes(data)
            if sp:
                sp.write_bytes(data)
            prov = resp.get("_provider") or resp.get("_multichunk", [{}])[0].get("_provider", "?")
            print(f"  [{idx}/{len(todo)}] {p['shape_id']} {len(coords)}p {len(geom)}pts {prov}", flush=True)
        except Exception as e:
            failures[p["shape_id"]] = str(e)
            print(f"  [{idx}/{len(todo)}] {p['shape_id']} FALHOU: {e}", flush=True)
    if failures:
        old = {}
        fp = raw_dir / "failures.json"
        if fp.exists():
            try:
                old = json.loads(fp.read_text())
            except Exception:
                old = {}
        old.update(failures)
        fp.write_text(json.dumps(old, indent=1, ensure_ascii=False) + "\n")
    print(f"{feed_dir.name}: {len(todo) - len(failures)} obtidos, {len(failures)} falharam", flush=True)


def rewrite_zip(zip_path, new_files, replace_names):
    entries = []
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            if norm_text(info.filename) in replace_names:
                continue
            entries.append((info.filename, z.read(info.filename)))
    entries.extend(new_files)
    entries.sort(key=lambda x: x[0])
    tmp = zip_path.with_suffix(zip_path.suffix + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data in entries:
            zi = zipfile.ZipInfo(name, date_time=FIXED_ZIP_TIME)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            z.writestr(zi, data)
    os.replace(tmp, zip_path)


def cmd_build(args, feed_dir):
    zip_path = Path(args.zip)
    raw_dir = Path(args.raw_dir)
    stops, trips, routes, st = read_zip_tables(zip_path)
    pats = trip_patterns(stops, trips, routes, st)
    shapes_lines = ["shape_id,shape_pt_lat,shape_pt_lon,shape_pt_sequence"]
    trip_shape = {}
    total_pts = 0
    fallbacks = {}
    stats = {"skipped_stops": 0}
    for p in pats:
        pts = None
        if p["water"]:
            pts = straight(p["coords"])
            fallbacks[p["shape_id"]] = "ferry (route_type=4): linha recta"
        else:
            cp = cache_path(raw_dir, p["key"])
            if cp.exists():
                try:
                    resp = json.loads(cp.read_text())
                    geom = geometry_from_response(resp)
                    if geom:
                        pts = insert_stops(simplify(geom), p["coords"], stats)
                except Exception:
                    pts = None
            if pts is None:
                pts = straight(p["coords"])
                fallbacks[p["shape_id"]] = "sem cache OSRM válida: linha recta"
        # remove duplicados consecutivos
        clean = []
        for lat, lon in pts:
            if not clean or abs(clean[-1][0] - lat) > 1e-7 or abs(clean[-1][1] - lon) > 1e-7:
                clean.append((lat, lon))
        if len(clean) < 2:
            continue
        for seq, (lat, lon) in enumerate(clean, 1):
            shapes_lines.append(f"{p['shape_id']},{lat:.6f},{lon:.6f},{seq}")
        total_pts += len(clean)
        for tid in p["trips"]:
            trip_shape[tid] = p["shape_id"]

    # trips.txt: acrescenta (ou actualiza) shape_id
    with zipfile.ZipFile(zip_path) as z:
        names = {norm_text(n): n for n in z.namelist()}
        raw_trips = z.read(names["trips.txt"])
    text = raw_trips.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text, newline=""))
    fieldnames = list(reader.fieldnames or [])
    rows = list(reader)
    if "shape_id" not in fieldnames:
        fieldnames.append("shape_id")
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=fieldnames, lineterminator="\n")
    w.writeheader()
    for r in rows:
        r["shape_id"] = trip_shape.get(r["trip_id"], r.get("shape_id") or "")
        w.writerow(r)
    trips_bytes = out.getvalue().encode("utf-8")
    shapes_bytes = ("\n".join(shapes_lines) + "\n").encode("utf-8")
    rewrite_zip(zip_path, [("trips.txt", trips_bytes), ("shapes.txt", shapes_bytes)],
                {"trips.txt", "shapes.txt"})
    # falhas atuais (substitui)
    if fallbacks:
        (raw_dir / "failures.json").write_text(json.dumps(fallbacks, indent=1, ensure_ascii=False) + "\n")
    elif (raw_dir / "failures.json").exists():
        (raw_dir / "failures.json").unlink()
    print(f"{feed_dir.name}: {len(pats)} shapes, {total_pts} pontos, {len(fallbacks)} fallbacks "
          f"({sum(1 for v in fallbacks.values() if 'ferry' in v)} ferry), {len(trip_shape)} viagens, "
          f"{stats['skipped_stops']} paragens longe do traçado não inseridas", flush=True)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("fetch", "build"):
        sp = sub.add_parser(name)
        sp.add_argument("--zip", default=None)
        sp.add_argument("--raw-dir", default="raw")
        if name == "fetch":
            sp.add_argument("--cache-dir", default=None)
    args = ap.parse_args()
    here = Path(__file__).resolve().parent
    os.chdir(here)
    if not args.zip:
        args.zip = f"{here.name}.zip"
    if args.cmd == "fetch":
        cmd_fetch(args, here)
    else:
        cmd_build(args, here)


if __name__ == "__main__":
    main()
