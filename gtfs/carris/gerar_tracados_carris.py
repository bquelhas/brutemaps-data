#!/usr/bin/env python3
"""Gera o GTFS derivado da Carris com traçados OSRM para as viagens sem shape_id.

Fonte: GTFS oficial da Carris (CC-BY-4.0), actualizado diariamente:
  https://gateway.carris.pt/gateway/gtfs/api/v2.8/GTFS

Regras:
  * mantém intactos os ficheiros oficiais agency/calendar/calendar_dates/routes/stops
    (byte a byte) e os 301 shapes oficiais (linhas e geometria originais);
  * só preenche shape_id em trips.txt nas viagens que não o tinham na fonte;
  * reutiliza um shape oficial de outra viagem com a mesma sequência exacta de
    paragens, se existir;
  * caso contrário gera um shape rodoviário com OSRM (router.project-osrm.org,
    fallback routing.openstreetmap.de), um pedido de cada vez com pausa >= 1 s,
    cache versionado em fonte/osrm-carris.json.gz; valida todas as paragens a
    <=150 m da polilinha e rejeita propostas que excedam o limiar;
  * acrescenta atribuição CC-BY-4.0 (Carris) + ODbL-1.0 © OpenStreetMap
    contributors em attributions.txt e feed_info.txt;
  * único ajuste fora de shapes/trips: nos stop_times oficiais, os valores de
    shape_dist_traveled que excedem a distância máxima do shape oficial são
    limitados a esse máximo (sem tocar em horas, paragens ou sequências), para
    eliminar os erros herdados trip_distance_exceeds_shape_distance da fonte;
  * zip determinístico (datas fixas, ordem de ficheiros ordenada).

Uso (na torre ou PC):
  python3 gerar_tracados_carris.py --src-zip carris-oficial.zip \
      --osrm-json fonte/osrm-carris.json.gz \
      --out-zip out/carris.zip --report-json out/relatorio.json \
      --report-csv out/relatorio.csv
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

FEED = "carris"
LABEL = "Carris - Companhia Carris de Ferro de Lisboa, S.A."
SOURCE_URL = "https://gateway.carris.pt/gateway/gtfs/api/v2.8/GTFS"
PUB_URL = "https://github.com/bquelhas/brutemaps-data"
CONTACT_URL = "https://github.com/bquelhas/brutemaps-data/issues"
ATTR_URL_OSM = "https://www.openstreetmap.org/copyright"
SOURCE_LICENCE = "CC-BY-4.0"
OSM_LICENCE = "ODbL-1.0"
THRESHOLD_M = 150.0
ZIP_DATE = (2026, 1, 1, 0, 0, 0)

PROVIDERS = [
    ("osrm", "https://router.project-osrm.org/route/v1/driving/"),
    ("osmde", "https://routing.openstreetmap.de/routed-car/route/v1/driving/"),
]
UA = "brutemaps-data-carris-shapes/1.0 (+https://github.com/bquelhas/brutemaps-data)"
PAUSE_S = 1.0
CHUNK_STOPS = 45


def log(msg):
    print(f"[{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}] {msg}", flush=True)


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# geometria (equiretangular local; erro < 0,5 % em Portugal)
# ---------------------------------------------------------------------------
def dist_m(a, b):
    ky = 110540.0
    kx = 111320.0 * math.cos(math.radians((a[0] + b[0]) / 2))
    return math.hypot((a[0] - b[0]) * ky, (a[1] - b[1]) * kx)


def seg_dist_m(p, a, b):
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


def poly_dist_m(p, poly):
    if len(poly) == 1:
        return dist_m(p, poly[0])
    best = float("inf")
    for i in range(len(poly) - 1):
        d = seg_dist_m(p, poly[i], poly[i + 1])
        if d < best:
            best = d
    return best


def poly_len_km(poly):
    return sum(dist_m(poly[i], poly[i + 1]) for i in range(len(poly) - 1)) / 1000.0


def project_on_poly(p, poly):
    """Projecta p na polilinha; devolve (s_metros, distancia_metros)."""
    if len(poly) == 1:
        return 0.0, dist_m(p, poly[0])
    ky = 110540.0
    best_d = float("inf")
    best_s = 0.0
    cum = 0.0
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]
        seg = dist_m(a, b)
        kx = 111320.0 * math.cos(math.radians((a[0] + b[0] + p[0]) / 3))
        ax, ay = a[1] * kx, a[0] * ky
        bx, by = b[1] * kx, b[0] * ky
        px, py = p[1] * kx, p[0] * ky
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
        d = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
        if d < best_d:
            best_d = d
            best_s = cum + t * seg
        cum += seg
    return best_s, best_d


def clean_poly(pts):
    out = []
    for p in pts:
        q = (round(float(p[0]), 6), round(float(p[1]), 6))
        if not out or q != out[-1]:
            out.append(q)
    return out


# ---------------------------------------------------------------------------
# OSRM / polyline
# ---------------------------------------------------------------------------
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


def entry_points(entry):
    geoms = entry.get("geometries") or [entry.get("geometry")]
    out = []
    for g in geoms:
        if not g:
            continue
        if isinstance(g, str):
            parts = decode_polyline(g)
        elif isinstance(g, dict):
            parts = [(float(c[1]), float(c[0])) for c in g.get("coordinates", [])]
        else:
            parts = [(float(c[1]), float(c[0])) for c in g]
        if out and parts and abs(out[-1][0] - parts[0][0]) < 1e-7 and abs(out[-1][1] - parts[0][1]) < 1e-7:
            parts = parts[1:]
        out.extend(parts)
    return clean_poly(out) if len(out) >= 2 else None


def canon_coords(seq, stops):
    coords = []
    for sid in seq:
        st = stops[sid]
        c = (round(st["lat"], 5), round(st["lon"], 5))
        if coords and coords[-1] == c:
            continue
        coords.append(c)
    return coords


def osrm_key(coords):
    return hashlib.sha1(json.dumps(coords, separators=(",", ":")).encode()).hexdigest()[:16]


def load_osrm_snapshot(path):
    p = Path(path)
    if not p.exists():
        return {"schema": 1, "profile": "driving",
                "providers": [u for _, u in PROVIDERS], "patterns": {}}
    opener = gzip.open if p.suffix == ".gz" else open
    with opener(p, "rt", encoding="utf-8") as f:
        data = json.load(f)
    patterns = data.get("patterns", data) if isinstance(data, dict) else {}
    return {"schema": 1, "profile": "driving",
            "providers": [u for _, u in PROVIDERS], "patterns": dict(patterns)}


def snapshot_bytes(cache):
    payload = {
        "schema": 1,
        "profile": "driving",
        "providers": [u for _, u in PROVIDERS],
        "patterns": {k: cache["patterns"][k] for k in sorted(cache["patterns"])},
    }
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", compresslevel=9, mtime=0) as gz:
        gz.write(raw)
    return buf.getvalue()


def fetch_osrm_single(coords, pause_state):
    lonlat = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in coords)
    last_err = None
    for name, base in PROVIDERS:
        for attempt in range(3):
            wait = PAUSE_S - (time.monotonic() - pause_state["last"])
            if wait > 0:
                time.sleep(wait)
            url = base + lonlat + "?overview=full&geometries=polyline&steps=false"
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            try:
                pause_state["last"] = time.monotonic()
                pause_state["http_requests"] += 1
                with urllib.request.urlopen(req, timeout=90) as r:
                    data = json.loads(r.read().decode())
                if data.get("code") != "Ok" or not data.get("routes"):
                    last_err = f"{name}: {data.get('code')} {data.get('message', '')}".strip()
                    break
                route = data["routes"][0]
                geom = route.get("geometry")
                if not geom:
                    last_err = f"{name}: geometria ausente"
                    break
                return {"provider": name, "geometry": geom,
                        "distance_m": route.get("distance"), "duration_s": route.get("duration")}
            except urllib.error.HTTPError as e:
                last_err = f"{name}: HTTP {e.code}"
                if e.code in (429, 500, 502, 503, 504):
                    ra = e.headers.get("Retry-After") if e.headers else None
                    try:
                        delay = float(ra)
                    except (TypeError, ValueError):
                        delay = 5 * (attempt + 1)
                    time.sleep(min(max(delay, 2), 60))
                    continue
                break
            except Exception as e:
                last_err = f"{name}: {e}"
                time.sleep(3 * (attempt + 1))
                continue
    raise RuntimeError(last_err or "sem resposta OSRM")


def fetch_osrm_pattern(coords, pause_state):
    if len(coords) <= CHUNK_STOPS:
        r = fetch_osrm_single(coords, pause_state)
        return {"coords": coords, "provider": r["provider"], "geometry": r["geometry"],
                "distance_m": r["distance_m"], "duration_s": r["duration_s"]}
    geoms, providers = [], []
    dist = dur = 0.0
    i = 0
    n = len(coords)
    while i < n - 1:
        chunk = coords[i:min(i + CHUNK_STOPS, n)]
        r = fetch_osrm_single(chunk, pause_state)
        geoms.append(r["geometry"])
        providers.append(r["provider"])
        dist += r["distance_m"] or 0.0
        dur += r["duration_s"] or 0.0
        if i + CHUNK_STOPS >= n:
            break
        i += CHUNK_STOPS - 1
    return {"coords": coords, "provider": "+".join(dict.fromkeys(providers)),
            "geometries": geoms, "distance_m": dist, "duration_s": dur}


# ---------------------------------------------------------------------------
# leitura da fonte
# ---------------------------------------------------------------------------
def pad_row(row, n):
    return row + [""] * (n - len(row)) if len(row) < n else row


def load_source(src_path):
    with zipfile.ZipFile(src_path) as z:
        names = z.namelist()
        lower = {n.lower(): n for n in names}

        def table(name, required=True):
            key = lower.get(name.lower())
            if not key:
                if required:
                    raise SystemExit(f"fonte sem {name}")
                return [], [], False
            data = z.read(key)
            rd = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""))
            rows = list(rd)
            if not rows:
                return [], [], True
            header = rows[0]
            return header, [pad_row(r, len(header)) for r in rows[1:]], True

        stops_h, stops_raw, _ = table("stops.txt")
        stops = {}
        for r in stops_raw:
            d = dict(zip(stops_h, r))
            stops[d["stop_id"]] = {
                "name": d.get("stop_name", ""),
                "lat": float(d["stop_lat"]),
                "lon": float(d["stop_lon"]),
            }
        routes_h, routes_raw, _ = table("routes.txt")
        routes = {}
        for r in routes_raw:
            d = dict(zip(routes_h, r))
            routes[d["route_id"]] = d
        trips_h, trips_raw, _ = table("trips.txt")
        trips = [dict(zip(trips_h, r)) for r in trips_raw]
        shapes_h, shapes_raw, has_shapes = table("shapes.txt", False)
        if not has_shapes:
            shapes_h = ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence", "shape_dist_traveled"]
        feed_h, feed_raw, has_feed = table("feed_info.txt", False)
        agency_h, agency_raw, _ = table("agency.txt")
        agency = [dict(zip(agency_h, r)) for r in agency_raw]

        missing_tids = {t["trip_id"] for t in trips if not (t.get("shape_id") or "").strip()}
        stop_seq_by_trip = defaultdict(list)
        missing_dists = defaultdict(list)
        st_key = lower.get("stop_times.txt")
        if not st_key:
            raise SystemExit("fonte sem stop_times.txt")
        with z.open(st_key) as f:
            rd = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
            st_header = next(rd)
            idx = {n: i for i, n in enumerate(st_header)}
            i_tid, i_seq, i_stop = idx["trip_id"], idx["stop_sequence"], idx["stop_id"]
            i_d = idx.get("shape_dist_traveled")
            width = len(st_header)
            for row in rd:
                if len(row) < width:
                    row = pad_row(row, width)
                tid = row[i_tid]
                seq = int(float(row[i_seq]))
                sid = row[i_stop]
                stop_seq_by_trip[tid].append((seq, sid))
                if tid in missing_tids and i_d is not None:
                    missing_dists[tid].append((seq, sid, row[i_d].strip()))
        for tid in list(stop_seq_by_trip):
            stop_seq_by_trip[tid] = tuple(s for _, s in sorted(stop_seq_by_trip[tid]))
        for tid in list(missing_dists):
            missing_dists[tid] = [(sid, d) for _, sid, d in sorted(missing_dists[tid])]

        shape_rows_by_id = defaultdict(list)
        for r in shapes_raw:
            d = dict(zip(shapes_h, r))
            shape_rows_by_id[d["shape_id"]].append((int(float(d["shape_pt_sequence"])), d))
        shape_polys = {}
        shape_max_dist = {}
        for sid, rows in shape_rows_by_id.items():
            rows.sort(key=lambda x: x[0])
            poly = clean_poly([(float(d["shape_pt_lat"]), float(d["shape_pt_lon"])) for _, d in rows])
            shape_polys[sid] = poly
            if "shape_dist_traveled" in shapes_h:
                vals = [float(d["shape_dist_traveled"]) for _, d in rows
                        if (d.get("shape_dist_traveled") or "").strip()]
                if vals:
                    shape_max_dist[sid] = max(vals)

    return {
        "path": str(src_path),
        "names": names,
        "lower": lower,
        "stops_h": stops_h,
        "stops": stops,
        "routes_h": routes_h,
        "routes": routes,
        "trips_h": trips_h,
        "trips": trips,
        "shapes_h": shapes_h,
        "shapes_raw": shapes_raw,
        "shapes_header": shapes_h,
        "shape_polys": shape_polys,
        "shape_max_dist": shape_max_dist,
        "feed_h": feed_h,
        "feed_raw": feed_raw,
        "has_feed": has_feed,
        "agency": agency,
        "agencies_id": agency[0].get("agency_id", "") if agency else "",
        "st_by_trip": stop_seq_by_trip,
        "missing_dists": missing_dists,
    }


# ---------------------------------------------------------------------------
# validação de geometria / distâncias
# ---------------------------------------------------------------------------
def validate_seq(seq, stops, poly, threshold=THRESHOLD_M):
    max_m = 0.0
    over = 0
    worst = None
    for sid in seq:
        st = stops[sid]
        p = (st["lat"], st["lon"])
        d = poly_dist_m(p, poly)
        if d > max_m:
            max_m = d
            worst = sid
        if d > threshold:
            over += 1
    return round(max_m, 1), over, worst


def eval_patterns(pairs, stops, shape_polys, threshold=THRESHOLD_M):
    """Avalia todas as paragens de cada (shape_id, sequência de paragens) única."""
    patterns_checked = 0
    stops_checked = 0
    max_m = 0.0
    over_patterns = 0
    over_stops = 0
    worst = None
    shape_worst = {}
    for sid, seq in sorted(set(pairs)):
        if sid not in shape_polys or len(seq) < 1:
            continue
        poly = shape_polys[sid]
        p_max = 0.0
        p_over = 0
        p_worst = None
        for stop_id in seq:
            st = stops[stop_id]
            d = poly_dist_m((st["lat"], st["lon"]), poly)
            stops_checked += 1
            if d > p_max:
                p_max = d
                p_worst = stop_id
            if d > threshold:
                p_over += 1
        patterns_checked += 1
        over_stops += p_over
        if p_over:
            over_patterns += 1
        if p_max > max_m:
            max_m = p_max
            worst = {"shape_id": sid, "stop_id": p_worst, "m": round(p_max, 1)}
        if p_max > shape_worst.get(sid, 0.0):
            shape_worst[sid] = p_max
    return {
        "patterns_checked": patterns_checked,
        "stops_checked": stops_checked,
        "max_m": round(max_m, 1),
        "over_150_patterns": over_patterns,
        "over_150_stop_occurrences": over_stops,
        "shapes_checked": len(shape_worst),
        "shapes_over_150": sum(1 for v in shape_worst.values() if v > threshold),
        "worst": worst,
    }


def fmt_dist(v):
    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return s if s else "0"


def shape_dist_values(poly, seq, stops, dists, total):
    """shape_dist_traveled por ponto do shape, calibrado pelas distâncias das paragens.

    O stop_times.txt original não é alterado neste campo para as viagens novas;
    interpolamos entre as projecções das paragens no shape e as distâncias que o
    stop_times lhes dá, com extrapolação linear até aos extremos do shape. Se as
    âncoras forem inválidas, usa escala uniforme até à distância máxima das paragens.
    """
    if total <= 0:
        return None
    cum = [0.0]
    for i in range(1, len(poly)):
        cum.append(cum[-1] + dist_m(poly[i - 1], poly[i]))
    anchors = []
    for i, sid in enumerate(seq):
        if i >= len(dists) or dists[i] is None:
            continue
        if sid not in stops:
            continue
        st = stops[sid]
        s, _ = project_on_poly((st["lat"], st["lon"]), poly)
        anchors.append((s, float(dists[i])))
    if len(anchors) < 2:
        max_d = max((d for _, d in anchors), default=None)
        if max_d and max_d > 0:
            scale = max_d / total
            return [x * scale for x in cum][:-1] + [max_d]
        return None
    anchors.sort(key=lambda x: (x[0], x[1]))
    merged = []
    for s, d in anchors:
        if merged and abs(s - merged[-1][0]) < 1.0:
            if abs(d - merged[-1][1]) > 5.0:
                max_d = max(x[1] for x in anchors)
                scale = max_d / total
                return [x * scale for x in cum][:-1] + [max_d]
            continue
        merged.append([s, d])
    for a, b in zip(merged, merged[1:]):
        if b[1] < a[1] - 0.01:
            max_d = max(x[1] for x in anchors)
            scale = max_d / total
            return [x * scale for x in cum][:-1] + [max_d]
    if merged[-1][1] <= merged[0][1]:
        max_d = max(x[1] for x in anchors)
        scale = max_d / total
        return [x * scale for x in cum][:-1] + [max_d]
    first_slope = (merged[1][1] - merged[0][1]) / max(merged[1][0] - merged[0][0], 0.01)
    last_slope = (merged[-1][1] - merged[-2][1]) / max(merged[-1][0] - merged[-2][0], 0.01)
    out = []
    j = 0
    for s in cum:
        while j + 1 < len(merged) and merged[j + 1][0] < s:
            j += 1
        if s <= merged[0][0]:
            d = merged[0][1] - (merged[0][0] - s) * first_slope
        elif s >= merged[-1][0]:
            d = merged[-1][1] + (s - merged[-1][0]) * last_slope
        else:
            s0, d0 = merged[j]
            s1, d1 = merged[j + 1]
            d = d0 if s1 <= s0 else d0 + (d1 - d0) * (s - s0) / (s1 - s0)
        out.append(d)
    if out[0] < 0:
        out = [x - out[0] for x in out]
    for i in range(1, len(out)):
        if out[i] <= out[i - 1]:
            out[i] = out[i - 1] + 0.001
    return out


# ---------------------------------------------------------------------------
# escrita GTFS determinística
# ---------------------------------------------------------------------------
def attributions_bytes(agency_id):
    fields = ["attribution_id", "agency_id", "organization_name", "is_producer",
              "is_operator", "is_authority", "attribution_url", "attribution_email",
              "attribution_phone"]
    rows = [
        {
            "attribution_id": "carris-source",
            "agency_id": agency_id,
            "organization_name": f"{LABEL} — horários e paragens (CC BY 4.0)",
            "is_producer": "1",
            "is_operator": "1",
            "is_authority": "0",
            "attribution_url": "https://www.carris.pt",
            "attribution_email": "",
            "attribution_phone": "",
        },
        {
            "attribution_id": "osm-shapes",
            "agency_id": "",
            "organization_name": "© OpenStreetMap contributors — traçados OSRM (ODbL 1.0)",
            "is_producer": "1",
            "is_operator": "0",
            "is_authority": "0",
            "attribution_url": ATTR_URL_OSM,
            "attribution_email": "",
            "attribution_phone": "",
        },
    ]
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(r)
    return out.getvalue().encode("utf-8")


def feed_info_bytes(g, build_id):
    if g["feed_h"] and g["feed_raw"]:
        header = list(g["feed_h"])
        if "feed_contact_url" not in header:
            header.append("feed_contact_url")
        row = dict(zip(g["feed_h"], g["feed_raw"][0]))
        orig_pub = (row.get("feed_publisher_name") or "Carris").strip()
        row["feed_publisher_name"] = (
            f"{orig_pub} — horários CC BY 4.0; traçados © OpenStreetMap contributors "
            "(ODbL 1.0); derivado brutemaps-data"
        )
        row["feed_publisher_url"] = PUB_URL
        orig_ver = (row.get("feed_version") or "").strip()
        row["feed_version"] = f"{orig_ver}+{build_id}" if orig_ver else build_id
        row["feed_contact_url"] = CONTACT_URL
    else:
        header = ["feed_publisher_name", "feed_publisher_url", "feed_lang",
                  "feed_start_date", "feed_end_date", "feed_version", "feed_contact_url"]
        row = {
            "feed_publisher_name": (
                f"brute maps — derivado do GTFS oficial da Carris (horários CC BY 4.0; "
                "traçados © OpenStreetMap contributors, ODbL 1.0)"
            ),
            "feed_publisher_url": PUB_URL,
            "feed_lang": "pt",
            "feed_start_date": "",
            "feed_end_date": "",
            "feed_version": build_id,
            "feed_contact_url": CONTACT_URL,
        }
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=header, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerow(row)
    return out.getvalue().encode("utf-8")


def trips_bytes(trips_h, trips, assigned):
    header = list(trips_h)
    if "shape_id" not in header:
        header.append("shape_id")
    out = io.StringIO(newline="")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(header)
    for t in trips:
        vals = [t.get(h, "") for h in header]
        if "shape_id" in header:
            si = header.index("shape_id")
            if not (vals[si] or "").strip() and t["trip_id"] in assigned:
                vals[si] = assigned[t["trip_id"]]
        w.writerow(vals)
    return out.getvalue().encode("utf-8")


def zip_info(name):
    info = zipfile.ZipInfo(name, date_time=ZIP_DATE)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    return info


def write_output_zip(src_path, out_path, g, assigned, new_shapes, shape_max_all, build_id):
    """Escreve o zip derivado; devolve estatísticas do ajuste de stop_times."""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp = str(out_path) + ".tmp"
    shapes_append = []
    if new_shapes:
        lines = []
        for item in new_shapes:
            sid = item["shape_id"]
            pts = item["points"]
            dists = item["dists"]
            for i, (lat, lon) in enumerate(pts):
                vals = {
                    "shape_id": sid,
                    "shape_pt_lat": f"{lat:.6f}",
                    "shape_pt_lon": f"{lon:.6f}",
                    "shape_pt_sequence": str(i + 1),
                    "shape_dist_traveled": "" if dists is None else fmt_dist(dists[i]),
                }
                lines.append(",".join(vals.get(h, "") for h in g["shapes_h"]))
        if lines:
            shapes_append = ("\n".join(lines) + "\n").encode("utf-8")

    with zipfile.ZipFile(src_path) as zs:
        names = zs.namelist()
        lower = {n.lower(): n for n in names}
        final_names = set(names) | {"attributions.txt"}

        # mapa trip_id -> distância máxima do shape final, para clamp de shape_dist_traveled
        shape_of_trip = {}
        for t in g["trips"]:
            sh = (t.get("shape_id") or "").strip()
            if not sh and t["trip_id"] in assigned:
                sh = assigned[t["trip_id"]]
            if sh:
                shape_of_trip[t["trip_id"]] = sh

        clamp_rows = 0
        clamp_trips = set()
        clamp_trip_max = {}
        st_name = lower.get("stop_times.txt", "stop_times.txt")
        st_info = zip_info(st_name)

        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
            for name in sorted(final_names):
                if name == "attributions.txt":
                    zo.writestr(zip_info(name), attributions_bytes(g["agencies_id"]))
                    continue
                lname = name.lower()
                if lname == "stop_times.txt":
                    with zs.open(lower["stop_times.txt"]) as fs, zo.open(st_info, "w") as fo:
                        rd = csv.reader(io.TextIOWrapper(fs, encoding="utf-8-sig", newline=""))
                        header = next(rd)
                        idx = {n: i for i, n in enumerate(header)}
                        i_tid, i_d = idx["trip_id"], idx.get("shape_dist_traveled")
                        width = len(header)
                        buf = io.StringIO(newline="")
                        bw = csv.writer(buf, lineterminator="\n")
                        bw.writerow(header)
                        nbuf = 1
                        for row in rd:
                            if len(row) < width:
                                row = pad_row(row, width)
                            if i_d is not None:
                                tid = row[i_tid]
                                sh = shape_of_trip.get(tid)
                                mx = shape_max_all.get(sh) if sh else None
                                dstr = row[i_d].strip()
                                if mx is not None and dstr:
                                    dv = float(dstr)
                                    if dv > mx + 1e-9:
                                        row = list(row)
                                        row[i_d] = fmt_dist(mx)
                                        clamp_rows += 1
                                        clamp_trips.add(tid)
                                        clamp_trip_max[tid] = mx
                            bw.writerow(row)
                            nbuf += 1
                            if nbuf >= 2000:
                                fo.write(buf.getvalue().encode("utf-8"))
                                buf.seek(0)
                                buf.truncate(0)
                                nbuf = 0
                        if buf.tell():
                            fo.write(buf.getvalue().encode("utf-8"))
                elif lname == "trips.txt":
                    zo.writestr(zip_info(name), trips_bytes(g["trips_h"], g["trips"], assigned))
                elif lname == "shapes.txt":
                    raw = zs.read(lower["shapes.txt"])
                    with zo.open(zip_info(name), "w") as fo:
                        fo.write(raw)
                        if raw and not raw.endswith(b"\n") and shapes_append:
                            fo.write(b"\n")
                        if shapes_append:
                            fo.write(shapes_append)
                elif lname == "feed_info.txt":
                    zo.writestr(zip_info(name), feed_info_bytes(g, build_id))
                else:
                    zo.writestr(zip_info(name), zs.read(lower[lname]))
    os.replace(tmp, out_path)
    return {
        "clamp_rows": clamp_rows,
        "clamp_trips": sorted(clamp_trips),
        "clamp_trip_max": clamp_trip_max,
    }


def parse_zip_rows(z, name):
    with z.open(name) as f:
        rd = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
        rows = list(rd)
    if not rows:
        return [], []
    h = rows[0]
    return h, [pad_row(r, len(h)) for r in rows[1:]]


def check_invariants(src_path, out_path, g, assigned, new_shapes, write_stats):
    with zipfile.ZipFile(src_path) as zs, zipfile.ZipFile(out_path) as zo:
        src_names = set(zs.namelist())
        out_names = set(zo.namelist())
        unchanged_names = ["agency.txt", "calendar.txt", "calendar_dates.txt", "routes.txt", "stops.txt"]
        unchanged_ok = all(
            n in out_names and zs.read(n) == zo.read(n) for n in unchanged_names if n in src_names
        )
        # shapes oficiais: prefixo byte a byte intacto
        src_shapes = zs.read("shapes.txt")
        out_shapes = zo.read("shapes.txt")
        official_shapes_untouched = out_shapes.startswith(src_shapes)
        out_shape_ids = set()
        with zo.open("shapes.txt") as f:
            rd = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
            sh_h = next(rd)
            i_sid = sh_h.index("shape_id")
            for r in rd:
                if r:
                    out_shape_ids.add(r[i_sid])
        official_shape_ids = set(g["shape_polys"].keys())
        new_shape_ids = {x["shape_id"] for x in new_shapes}
        official_shapes_preserved = official_shape_ids <= out_shape_ids and out_shape_ids == (official_shape_ids | new_shape_ids)

        # trips: todas as colunas iguais excepto shape_id(missing trips)
        src_trips_h, src_trips_rows = parse_zip_rows(zs, "trips.txt")
        out_trips_h, out_trips_rows = parse_zip_rows(zo, "trips.txt")
        src_trips_by_id = {dict(zip(src_trips_h, r))["trip_id"]: dict(zip(src_trips_h, r)) for r in src_trips_rows}
        out_trips_by_id = {dict(zip(out_trips_h, r))["trip_id"]: dict(zip(out_trips_h, r)) for r in out_trips_rows}
        trips_ok = (
            len(src_trips_rows) == len(out_trips_rows)
            and list(src_trips_by_id.keys()) == list(out_trips_by_id.keys())
            and src_trips_h == out_trips_h
        )
        official_trip_shapes_unchanged = True
        if trips_ok:
            for tid, a in src_trips_by_id.items():
                b = out_trips_by_id[tid]
                for col in src_trips_h:
                    if col == "shape_id":
                        continue
                    if a.get(col, "") != b.get(col, ""):
                        trips_ok = False
                        break
                if not trips_ok:
                    break
                old_sh = (a.get("shape_id") or "").strip()
                new_sh = (b.get("shape_id") or "").strip()
                if old_sh and old_sh != new_sh:
                    official_trip_shapes_unchanged = False
                if not old_sh:
                    want = assigned.get(tid, "")
                    if new_sh != want:
                        trips_ok = False
                        break

        # stop_times: só shape_dist_traveled pode diferir, e apenas clamped
        st_ok = True
        st_rows_src = st_rows_out = 0
        changed_dist_rows = 0
        changed_dist_trips = set()
        with zs.open("stop_times.txt") as fs, zo.open("stop_times.txt") as fo:
            rs = csv.reader(io.TextIOWrapper(fs, encoding="utf-8-sig", newline=""))
            ro = csv.reader(io.TextIOWrapper(fo, encoding="utf-8-sig", newline=""))
            hs = next(rs)
            ho = next(ro)
            if hs != ho:
                st_ok = False
            else:
                i_d = hs.index("shape_dist_traveled") if "shape_dist_traveled" in hs else None
                i_tid = hs.index("trip_id")
                for a, b in zip(rs, ro):
                    st_rows_src += 1
                    st_rows_out += 1
                    if len(a) != len(b):
                        st_ok = False
                        break
                    if i_d is not None:
                        if a[:i_d] + a[i_d + 1:] != b[:i_d] + b[i_d + 1:]:
                            st_ok = False
                            break
                        if a[i_d] != b[i_d]:
                            changed_dist_rows += 1
                            changed_dist_trips.add(a[i_tid])
                    else:
                        if a != b:
                            st_ok = False
                            break
                if st_ok:
                    # garante que não sobram linhas num dos lados
                    if next(rs, None) is not None or next(ro, None) is not None:
                        st_ok = False

        # shapes referenciados existem; cobertura
        used_shape_ids = set()
        trips_with_shape_after = 0
        official_used_after = 0
        for t in out_trips_by_id.values():
            sh = (t.get("shape_id") or "").strip()
            if sh:
                used_shape_ids.add(sh)
                trips_with_shape_after += 1
                if sh in official_shape_ids:
                    official_used_after += 1
        trips_without_shape_after = len(out_trips_rows) - trips_with_shape_after
        all_shapes_exist = used_shape_ids <= out_shape_ids

        # atribuição
        att_rows = parse_zip_rows(zo, "attributions.txt")[1] if "attributions.txt" in out_names else []
        att_txt = " ".join(" ".join(str(v or "") for v in r) for r in att_rows).lower()
        info_h, info_rows = parse_zip_rows(zo, "feed_info.txt")
        info_txt = " ".join(" ".join(str(v or "") for v in r) for r in info_rows).lower()
        attribution_ok = (
            "openstreetmap" in att_txt and "odbl" in att_txt
            and ("cc by 4.0" in att_txt or "cc-by-4.0" in att_txt)
            and "openstreetmap" in info_txt and "odbl" in info_txt
            and ("cc by 4.0" in info_txt or "cc-by-4.0" in info_txt)
        )

    return {
        "unchanged_files_byte_identical": unchanged_ok,
        "unchanged_files": sorted(n for n in unchanged_names if n in src_names),
        "source_files": sorted(src_names),
        "added_files": sorted(out_names - src_names),
        "official_shapes_untouched": official_shapes_untouched,
        "official_shapes_preserved": official_shapes_preserved,
        "official_shape_ids_before": len(official_shape_ids),
        "official_shape_ids_after": len(official_shape_ids & out_shape_ids),
        "new_shape_ids": sorted(new_shape_ids),
        "official_trip_shapes_unchanged": official_trip_shapes_unchanged,
        "trips_equal_except_new_shapes": trips_ok,
        "stop_times_schedule_fields_identical": st_ok,
        "stop_times_rows_before": st_rows_src,
        "stop_times_rows_after": st_rows_out,
        "stop_times_shape_dist_changed_rows": changed_dist_rows,
        "stop_times_shape_dist_changed_trips": len(changed_dist_trips),
        "all_referenced_shapes_exist": all_shapes_exist,
        "trips_with_shape_after": trips_with_shape_after,
        "trips_without_shape_after": trips_without_shape_after,
        "official_shape_trips_after": official_used_after,
        "attribution_ok": attribution_ok,
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-zip", required=True)
    ap.add_argument("--osrm-json", required=True)
    ap.add_argument("--out-zip", required=True)
    ap.add_argument("--report-json", required=True)
    ap.add_argument("--report-csv", required=True)
    ap.add_argument("--source-url", default=SOURCE_URL)
    ap.add_argument("--fetch-osrm", action="store_true",
                    help="permite pedidos OSRM (com throttle) para padrões fora do cache")
    ap.add_argument("--write-osrm-json", default=None,
                    help="escreve snapshot OSRM actualizado (gzip determinístico)")
    ap.add_argument("--update-osrm-meta", action="store_true")
    args = ap.parse_args()

    src_path = Path(args.src_zip)
    if not src_path.exists():
        raise SystemExit(f"fonte em falta: {src_path}")
    log(f"ler fonte {src_path} ({src_path.stat().st_size} B)")
    g = load_source(src_path)
    source_sha = sha256_file(src_path)
    log(f"fonte: {len(g['trips'])} viagens, {len(g['shape_polys'])} shapes, {len(g['stops'])} paragens")

    routes = g["routes"]
    stops = g["stops"]
    trips = g["trips"]
    st_by = g["st_by_trip"]

    missing_trips = [t for t in trips if not (t.get("shape_id") or "").strip()]
    missing_tids = {t["trip_id"] for t in missing_trips}
    missing_by_pat = defaultdict(list)
    for t in missing_trips:
        seq = st_by.get(t["trip_id"], ())
        missing_by_pat[(t["route_id"], seq)].append(t["trip_id"])

    seq_to_shapes = defaultdict(set)
    official_pairs = []
    for t in trips:
        sh = (t.get("shape_id") or "").strip()
        seq = st_by.get(t["trip_id"], ())
        if sh:
            seq_to_shapes[seq].add(sh)
            official_pairs.append((sh, seq))

    log(f"viagens sem shape_id: {len(missing_trips)} em {len(missing_by_pat)} padrões únicos")
    stats_before = eval_patterns(official_pairs, stops, g["shape_polys"])

    cache = load_osrm_snapshot(args.osrm_json)
    cache_initial = json.dumps(cache["patterns"], sort_keys=True, separators=(",", ":"))
    pause_state = {"last": None, "http_requests": 0}
    fetched_keys = []
    assigned = {}
    new_shapes = []
    rows = []
    failed = []
    existing_shape_ids = set(g["shape_polys"].keys())

    for (route_id, seq), tids in sorted(missing_by_pat.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        tids = sorted(tids)
        route = routes.get(route_id, {})
        row = {
            "route_id": route_id,
            "route_short_name": route.get("route_short_name", ""),
            "route_long_name": route.get("route_long_name", ""),
            "trips": len(tids),
            "trip_id_sample": tids[0] if tids else "",
            "stops": len(seq),
            "status": "failed",
            "shape_id": "",
            "provider": "",
            "osm_key": "",
            "points": 0,
            "length_km": 0.0,
            "max_stop_m": 0.0,
            "worst_stop_id": "",
            "worst_stop_name": "",
            "stops_over_150": 0,
            "failed_reason": "",
        }
        if len(seq) < 2 or any(s not in stops for s in seq):
            reason = "sequencia_insuficiente_ou_paragem_invalida"
            row["failed_reason"] = reason
            failed.append({"route_id": route_id, "route_short_name": row["route_short_name"],
                           "stops": len(seq), "trips": len(tids), "reason": reason})
            rows.append(row)
            continue

        chosen = None
        for cand in sorted(seq_to_shapes.get(seq, ())):
            if cand not in g["shape_polys"]:
                continue
            mx, over, worst = validate_seq(seq, stops, g["shape_polys"][cand])
            if over == 0:
                chosen = (cand, mx, over, worst)
                break
        if chosen:
            sid, mx, over, worst = chosen
            for tid in tids:
                assigned[tid] = sid
            row.update({
                "status": "reused_official_shape",
                "shape_id": sid,
                "provider": "official",
                "points": len(g["shape_polys"][sid]),
                "length_km": round(poly_len_km(g["shape_polys"][sid]), 2),
                "max_stop_m": mx,
                "worst_stop_id": worst or "",
                "worst_stop_name": stops[worst]["name"] if worst else "",
                "stops_over_150": over,
            })
            rows.append(row)
            continue

        coords = canon_coords(seq, stops)
        if len(coords) < 2:
            reason = "menos_de_2_coordenadas"
            row["failed_reason"] = reason
            failed.append({"route_id": route_id, "route_short_name": row["route_short_name"],
                           "stops": len(seq), "trips": len(tids), "reason": reason})
            rows.append(row)
            continue
        key = osrm_key(coords)
        entry = cache["patterns"].get(key)
        if entry is None:
            if not args.fetch_osrm:
                reason = f"osrm_cache_miss:{key}"
                row["failed_reason"] = reason
                failed.append({"route_id": route_id, "route_short_name": row["route_short_name"],
                               "stops": len(seq), "trips": len(tids), "reason": reason})
                rows.append(row)
                continue
            try:
                log(f"OSRM: pedir padrão {route_id} {row['route_short_name']} ({len(coords)} paragens, key={key})")
                entry = fetch_osrm_pattern(coords, pause_state)
                cache["patterns"][key] = entry
                fetched_keys.append(key)
                log(f"OSRM ok: {entry.get('provider')} {entry.get('distance_m', 0):.0f} m")
            except Exception as e:
                reason = f"osrm_falhou: {e}"
                row["failed_reason"] = reason
                failed.append({"route_id": route_id, "route_short_name": row["route_short_name"],
                               "stops": len(seq), "trips": len(tids), "reason": reason})
                rows.append(row)
                continue
        pts = entry_points(entry)
        if not pts:
            reason = "osrm_geometria_invalida"
            row["failed_reason"] = reason
            failed.append({"route_id": route_id, "route_short_name": row["route_short_name"],
                           "stops": len(seq), "trips": len(tids), "reason": reason})
            rows.append(row)
            continue
        mx, over, worst = validate_seq(seq, stops, pts)
        if over > 0:
            reason = f"validacao_>{int(THRESHOLD_M)}m (max {mx:.1f} m)"
            row["failed_reason"] = reason
            failed.append({"route_id": route_id, "route_short_name": row["route_short_name"],
                           "stops": len(seq), "trips": len(tids), "reason": reason})
            rows.append(row)
            continue
        sid = "osm-" + hashlib.sha1((route_id + "|" + "|".join(seq)).encode()).hexdigest()[:12]
        seen = existing_shape_ids | {x["shape_id"] for x in new_shapes}
        base_sid = sid
        n = 2
        while sid in seen:
            sid = f"{base_sid}-{n}"
            n += 1
        rep_dists = None
        if tids and tids[0] in g["missing_dists"]:
            dd = g["missing_dists"][tids[0]]
            if len(dd) == len(seq):
                rep_dists = [float(d) if d else None for _, d in dd]
        total = sum(dist_m(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        dists = shape_dist_values(pts, seq, stops, rep_dists, total) if rep_dists else None
        new_shapes.append({"shape_id": sid, "points": pts, "dists": dists,
                           "route_id": route_id, "seq": seq})
        for tid in tids:
            assigned[tid] = sid
        row.update({
            "status": "generated_osrm",
            "shape_id": sid,
            "provider": entry.get("provider", ""),
            "osm_key": key,
            "points": len(pts),
            "length_km": round(total / 1000.0, 2),
            "max_stop_m": mx,
            "worst_stop_id": worst or "",
            "worst_stop_name": stops[worst]["name"] if worst else "",
            "stops_over_150": over,
        })
        rows.append(row)

    log(f"padrões: {len(rows)} tratados, {len(failed)} falhados; shapes novos: {len(new_shapes)}; "
        f"pedidos OSRM: {pause_state['http_requests']}")

    # mapa de polígonos final e distâncias máximas dos shapes (clamp stop_times)
    shape_polys_all = dict(g["shape_polys"])
    shape_max_all = dict(g["shape_max_dist"])
    for item in new_shapes:
        shape_polys_all[item["shape_id"]] = item["points"]
        if item["dists"] is not None and item["dists"]:
            shape_max_all[item["shape_id"]] = max(item["dists"])

    # build_id determinístico baseado só na geometria dos shapes novos
    if new_shapes:
        payload = [[x["shape_id"], [[round(a, 6), round(b, 6)] for a, b in x["points"]]]
                   for x in sorted(new_shapes, key=lambda z: z["shape_id"])]
        geom_hash = sha256_bytes(json.dumps(payload, separators=(",", ":")).encode())
        build_id = "osm-" + geom_hash[:8]
    else:
        build_id = "attrib"

    out_path = Path(args.out_zip)
    write_stats = write_output_zip(str(src_path), str(out_path), g, assigned, new_shapes,
                                   shape_max_all, build_id)

    invariants = check_invariants(str(src_path), str(out_path), g, assigned, new_shapes, write_stats)
    invariants["stop_times_shape_dist_clamped_rows"] = write_stats["clamp_rows"]
    invariants["stop_times_shape_dist_clamped_trips"] = len(write_stats["clamp_trips"])
    invariants["stop_times_schedule_fields_identical"] = invariants["stop_times_schedule_fields_identical"]
    invariants["trips_without_shape_before"] = len(missing_trips)

    # estatísticas de validação geométrica antes/depois
    out_shape_pairs_official = [(sid, seq) for sid, seq in official_pairs if sid in shape_polys_all]
    stats_official_after = eval_patterns(out_shape_pairs_official, stops, shape_polys_all)
    new_pairs = [(x["shape_id"], x["seq"]) for x in new_shapes]
    stats_new = eval_patterns(new_pairs, stops, shape_polys_all)
    all_pairs = out_shape_pairs_official + new_pairs
    stats_all = eval_patterns(all_pairs, stops, shape_polys_all)
    not_worsened = (
        stats_official_after["over_150_patterns"] == stats_before["over_150_patterns"] == 0
        and stats_official_after["max_m"] <= stats_before["max_m"] + 0.1
        and stats_official_after["shapes_checked"] == stats_before["shapes_checked"]
    )
    invariants["official_good_shapes_not_worsened"] = bool(not_worsened)
    invariants["new_shapes_stops_over_150"] = stats_new["over_150_stop_occurrences"]

    # cobertura / linhas
    missing_after = [t for t in missing_trips if t["trip_id"] not in assigned]
    lines = {}
    for rid in sorted({t["route_id"] for t in missing_trips}):
        short = routes.get(rid, {}).get("route_short_name") or rid
        ent = lines.setdefault(short, {
            "route_short_name": short,
            "route_ids": [],
            "trips_missing_before": 0,
            "trips_missing_after": 0,
            "patterns": 0,
            "patterns_generated": 0,
            "patterns_reused": 0,
            "patterns_failed": 0,
        })
        ent["route_ids"].append(rid)
    for t in missing_trips:
        short = routes.get(t["route_id"], {}).get("route_short_name") or t["route_id"]
        lines[short]["trips_missing_before"] += 1
        if t["trip_id"] in assigned:
            pass
        else:
            lines[short]["trips_missing_after"] += 1
    for row in rows:
        short = row["route_short_name"] or row["route_id"]
        ent = lines.setdefault(short, {
            "route_short_name": short, "route_ids": [row["route_id"]],
            "trips_missing_before": 0, "trips_missing_after": 0,
            "patterns": 0, "patterns_generated": 0, "patterns_reused": 0, "patterns_failed": 0,
        })
        if row["route_id"] not in ent["route_ids"]:
            ent["route_ids"].append(row["route_id"])
        ent["patterns"] += 1
        if row["status"] == "generated_osrm":
            ent["patterns_generated"] += 1
        elif row["status"] == "reused_official_shape":
            ent["patterns_reused"] += 1
        else:
            ent["patterns_failed"] += 1
    for ent in lines.values():
        ent["route_ids"].sort()

    trips_before_with_shape = len(trips) - len(missing_trips)
    failures = [r for r in rows if r["status"] == "failed"]
    summary = {
        "trips_total": len(trips),
        "trips_with_shape_before": trips_before_with_shape,
        "trips_with_shape_after": invariants["trips_with_shape_after"],
        "coverage_before_pct": round(100.0 * trips_before_with_shape / len(trips), 2) if trips else 0.0,
        "coverage_after_pct": round(100.0 * invariants["trips_with_shape_after"] / len(trips), 2) if trips else 0.0,
        "missing_trips_before": len(missing_trips),
        "missing_trips_after": invariants["trips_without_shape_after"],
        "patterns_total": len(rows),
        "patterns_reused_official_shape": sum(1 for r in rows if r["status"] == "reused_official_shape"),
        "patterns_generated_osrm": sum(1 for r in rows if r["status"] == "generated_osrm"),
        "patterns_failed": len(failures),
        "failed_patterns": failures,
        "unique_new_shapes": len(new_shapes),
        "new_shape_points_total": sum(len(x["points"]) for x in new_shapes),
        "shapes_before": len(g["shape_polys"]),
        "shapes_after": len(shape_polys_all),
        "official_shapes_kept": len(g["shape_polys"]),
        "official_shapes_checked_before": stats_before["shapes_checked"],
        "official_shapes_over_150_before": stats_before["shapes_over_150"],
        "official_shapes_max_stop_m_before": stats_before["max_m"],
        "official_shapes_checked_after": stats_official_after["shapes_checked"],
        "official_shapes_over_150_after": stats_official_after["shapes_over_150"],
        "official_shapes_max_stop_m_after": stats_official_after["max_m"],
        "new_shapes_checked": stats_new["shapes_checked"],
        "new_shapes_over_150": stats_new["shapes_over_150"],
        "new_shapes_max_stop_m": stats_new["max_m"],
        "new_stops_over_150": stats_new["over_150_stop_occurrences"],
        "stops_over_threshold_total": stats_all["over_150_stop_occurrences"],
        "all_shapes_checked": stats_all["shapes_checked"],
        "all_shapes_over_150": stats_all["shapes_over_150"],
        "all_shapes_max_stop_m": stats_all["max_m"],
        "all_patterns_checked": stats_all["patterns_checked"],
        "all_stops_checked": stats_all["stops_checked"],
        "stop_times_shape_dist_clamped_rows": write_stats["clamp_rows"],
        "stop_times_shape_dist_clamped_trips": len(write_stats["clamp_trips"]),
        "lines": lines,
    }

    invariants["stop_times_schedule_fields_identical"] = bool(invariants["stop_times_schedule_fields_identical"])
    invariants["all_official_shapes_valid"] = (
        stats_official_after["over_150_patterns"] == 0 and stats_official_after["over_150_stop_occurrences"] == 0
    )
    invariants["all_new_shapes_valid"] = (
        stats_new["over_150_patterns"] == 0 and stats_new["over_150_stop_occurrences"] == 0
    )

    out_sha = sha256_file(out_path)
    feed_meta = {"feed_version": "", "feed_start_date": "", "feed_end_date": ""}
    if g["feed_raw"]:
        fr = dict(zip(g["feed_h"], g["feed_raw"][0]))
        feed_meta = {
            "feed_version": fr.get("feed_version", ""),
            "feed_start_date": fr.get("feed_start_date", ""),
            "feed_end_date": fr.get("feed_end_date", ""),
        }

    report = {
        "feed": FEED,
        "label": LABEL,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "threshold_m": THRESHOLD_M,
        "build_id": build_id,
        "source": {
            "url": args.source_url,
            "file": "carris-oficial.zip",
            "bytes": src_path.stat().st_size,
            "sha256": source_sha,
            "licence": SOURCE_LICENCE,
            **feed_meta,
        },
        "osm": {
            "provider": "OSRM driving (router.project-osrm.org; fallback routing.openstreetmap.de)",
            "snapshot": f"gtfs/carris/fonte/osrm-carris.json.gz",
            "patterns_cached": len(cache["patterns"]),
            "patterns_fetched_this_run": len(fetched_keys),
            "http_requests_this_run": pause_state["http_requests"],
            "licence": "ODbL-1.0 © OpenStreetMap contributors",
            "notes": "pedidos OSRM com pausa >=1 s e cache por sequência de coordenadas; "
                     "geometria aproximada pelas estradas, não substitui shapes oficiais",
        },
        "output": {"file": "carris.zip", "bytes": out_path.stat().st_size, "sha256": out_sha},
        "attribution": {
            "source": f"{LABEL} — CC BY 4.0",
            "osm": "© OpenStreetMap contributors — ODbL 1.0 (https://www.openstreetmap.org/copyright)",
            "files": ["attributions.txt", "feed_info.txt"],
        },
        "invariants": invariants,
        "summary": summary,
        "rows": rows,
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.report_json)), exist_ok=True)
    Path(args.report_json).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    csv_fields = ["route_id", "route_short_name", "route_long_name", "trips", "trip_id_sample",
                  "stops", "status", "shape_id", "provider", "osm_key", "points",
                  "length_km", "max_stop_m", "worst_stop_id", "worst_stop_name",
                  "stops_over_150", "failed_reason"]
    os.makedirs(os.path.dirname(os.path.abspath(args.report_csv)), exist_ok=True)
    with open(args.report_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)

    changed = json.dumps(cache["patterns"], sort_keys=True, separators=(",", ":")) != cache_initial
    if args.write_osrm_json and (changed or not Path(args.write_osrm_json).exists()):
        os.makedirs(os.path.dirname(os.path.abspath(args.write_osrm_json)), exist_ok=True)
        Path(args.write_osrm_json).write_bytes(snapshot_bytes(cache))
        log(f"snapshot OSRM escrito: {args.write_osrm_json} ({len(cache['patterns'])} padrões)")

    log(json.dumps({
        "trips_with_shape_before": summary["trips_with_shape_before"],
        "trips_with_shape_after": summary["trips_with_shape_after"],
        "missing_before": summary["missing_trips_before"],
        "missing_after": summary["missing_trips_after"],
        "new_shapes": summary["unique_new_shapes"],
        "new_points": summary["new_shape_points_total"],
        "max_new_stop_m": summary["new_shapes_max_stop_m"],
        "official_over150": summary["official_shapes_over_150_after"],
        "all_stops_over150": summary["stops_over_threshold_total"],
        "clamped_st_rows": summary["stop_times_shape_dist_clamped_rows"],
        "output_sha256": out_sha,
        "invariants_ok": all(v for k, v in invariants.items() if isinstance(v, bool)),
    }, ensure_ascii=False))

    invariants_ok = all(v for k, v in invariants.items() if isinstance(v, bool))
    ok = invariants_ok and stats_new["over_150_stop_occurrences"] == 0 and stats_all["over_150_stop_occurrences"] == 0
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
