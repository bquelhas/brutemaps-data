#!/usr/bin/env python3
"""Gera GTFS derivados com shapes.txt a partir de relações de rota OpenStreetMap.

Feed de origem (zip oficial, não modificado na origem):
  - metro-lisboa: Metropolitano de Lisboa (CC BY 4.0)
  - metro-porto:  Metro do Porto (CC BY 4.0)
  - cp:           CP — Comboios de Portugal (CC BY 4.0)

Regras:
  * só substitui shapes em falta (`missing`) ou só com retas entre estações (`chordlike`);
    um shape bom da fonte nunca é substituído (ex.: Metro Porto D);
  * valida todas as paragens GTFS contra o traçado proposto, limiar 150 m; qualquer
    paragem acima do limiar rejeita a proposta e mantém o original;
  * mantém IDs, viagens, paragens, stop_times e calendários intactos;
  * acrescenta `attributions.txt` (ODbL 1.0 © OpenStreetMap contributors + CC BY 4.0
    do operador) e clarifica `feed_info.txt`;
  * zip determinístico.

Uso (na torre, com o venv que tem shapely):
  python gerar_tracados_osm.py --feed metro-lisboa \
      --src-zip feeds/metro-lisboa.zip --osm-json osm/osm_routes.json.gz \
      --out-zip out/metro-lisboa.zip --report-json out/relatorio-metro-lisboa.json \
      --report-csv out/relatorio-metro-lisboa.csv [--build-id ...]
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import os
import re
import statistics
import sys
import unicodedata
import zipfile
from collections import Counter, defaultdict

from shapely.geometry import LineString, Point
from shapely.ops import substring

LAT0, LON0 = 39.5, -8.0
KX = 111320.0 * math.cos(math.radians(LAT0))
KY = 110540.0
THRESHOLD_M = 150.0
ZIP_DATE = (2026, 1, 1, 0, 0, 0)
ATTR_URL_OSM = "https://www.openstreetmap.org/copyright"
PUB_URL = "https://github.com/bquelhas/brutemaps-data"
CONTACT_URL = "https://github.com/bquelhas/brutemaps-data/issues"

FEEDS = {
    "metro-lisboa": dict(
        label="Metro Lisboa",
        operator="Metropolitano de Lisboa, E.P.E.",
        licence="CC-BY-4.0",
        relation_mode="subway",
        source_attribution="Metropolitano de Lisboa, E.P.E. — horários e paragens (CC BY 4.0)",
        source_url="https://www.metrolisboa.pt",
    ),
    "metro-porto": dict(
        label="Metro Porto",
        operator="Metro do Porto, S.A.",
        licence="CC-BY-4.0",
        relation_mode="light_rail",
        source_attribution="Metro do Porto, S.A. — horários e paragens (CC BY 4.0)",
        source_url="https://www.metrodoporto.pt",
    ),
    "cp": dict(
        label="CP",
        operator="CP — Comboios de Portugal, E.P.E.",
        licence="CC-BY-4.0",
        relation_mode="train",
        source_attribution="CP — Comboios de Portugal, E.P.E. — horários e paragens (CC BY 4.0)",
        source_url="https://www.cp.pt",
    ),
}

# Pares de relações para costura (fallback da rota CP Aveiro -> Leça do Balio).
# Cada par: (relação da Linha de Aveiro, relação da Linha de Leixões).
STITCH_RULES = [
    dict(
        name="Aveiro–Leça do Balio (Linha de Aveiro + Linha de Leixões)",
        from_names={"aveiro"},
        to_names={"leca do balio", "leça do balio"},
        join_names={"porto campanha", "porto - campanhã"},
        rel_pairs=[
            (2829189, 22791545),
            (7263156, 22791546),
            (2829189, 18724506),
            (7263156, 18680910),
        ],
        min_stops=15,
    ),
]


# ---------------------------------------------------------------------------
# geometria / distâncias (equiretangular local; erro < 0,5 % em Portugal)
# ---------------------------------------------------------------------------
def xy(lat, lon):
    return ((lon - LON0) * KX, (lat - LAT0) * KY)


def ll(x, y):
    return (y / KY + LAT0, x / KX + LON0)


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
    return min(seg_dist_m(p, poly[i], poly[i + 1]) for i in range(len(poly) - 1))


def poly_len_km(poly):
    return sum(dist_m(poly[i], poly[i + 1]) for i in range(len(poly) - 1)) / 1000.0


def clean_poly(poly):
    out = []
    for p in poly:
        q = (round(float(p[0]), 6), round(float(p[1]), 6))
        if not out or q != out[-1]:
            out.append(q)
    return out


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------------------
# leitura GTFS / OSM
# ---------------------------------------------------------------------------
def read_gtfs_zip(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        lower = {n.lower(): n for n in names}
        raw = {n: z.read(n) for n in names}

        def rows(name):
            key = lower.get(name.lower())
            if not key:
                return [], None
            text = raw[key].decode("utf-8-sig")
            return list(csv.DictReader(io.StringIO(text, newline=""))), [r for r in csv.reader(io.StringIO(text, newline=""))][:1]

    def table(name):
        return rows(name)[0]

    stops = {}
    for s in table("stops.txt"):
        stops[s["stop_id"]] = {
            "name": s.get("stop_name", ""),
            "lat": float(s["stop_lat"]),
            "lon": float(s["stop_lon"]),
        }
    routes = {r["route_id"]: r for r in table("routes.txt")}
    trips = table("trips.txt")
    st = table("stop_times.txt")
    stby = defaultdict(list)
    stby_d = defaultdict(list)
    shape_dist_max = {}
    for r in st:
        seq = int(float(r["stop_sequence"]))
        stby[r["trip_id"]].append((seq, r["stop_id"]))
        dv = (r.get("shape_dist_traveled") or "").strip()
        v = None
        if dv:
            try:
                v = float(dv)
                if v > shape_dist_max.get(r["trip_id"], 0.0):
                    shape_dist_max[r["trip_id"]] = v
            except ValueError:
                v = None
        stby_d[r["trip_id"]].append((seq, r["stop_id"], v))
    for k in stby:
        stby[k].sort()
    for k in stby_d:
        stby_d[k].sort()
    shapes = {}
    shape_rows = defaultdict(list)
    shape_header = None
    for r in table("shapes.txt"):
        if shape_header is None:
            shape_header = list(r.keys())
        sid = r["shape_id"]
        shape_rows[sid].append(r)
    for k in shape_rows:
        rows_k = sorted(shape_rows[k], key=lambda r: int(float(r["shape_pt_sequence"])))
        shapes[k] = [(float(r["shape_pt_lat"]), float(r["shape_pt_lon"])) for r in rows_k]
    calendar = table("calendar.txt")
    calendar_dates = table("calendar_dates.txt")
    return {
        "path": path,
        "raw": raw,
        "names": names,
        "lower": lower,
        "stops": stops,
        "routes": routes,
        "trips": trips,
        "stby": dict(stby),
        "stby_d": dict(stby_d),
        "shapes": shapes,
        "shape_rows": dict(shape_rows),
        "shape_header": shape_header,
        "calendar": calendar,
        "calendar_dates": calendar_dates,
        "shape_dist_max": shape_dist_max,
        "agency": table("agency.txt"),
        "feed_info": table("feed_info.txt"),
        "feed_info_header": rows("feed_info.txt")[1][0] if rows("feed_info.txt")[1] else None,
        "trips_header": rows("trips.txt")[1][0] if rows("trips.txt")[1] else None,
    }


def read_zip_head(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


def load_osm(path, verbose=False):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as f:
        rels = json.load(f)
    out = []
    for r in rels:
        parts = [[(p[1], p[0]) for p in part] for part in r["parts"]]  # [lon,lat] -> (lat,lon)
        parts = [clean_poly(p) for p in parts if len(p) >= 2]
        if not parts:
            continue
        main = max(parts, key=len)
        line = LineString([xy(la, lo) for la, lo in main]) if len(main) >= 2 else None
        if line is None or line.is_empty or line.length <= 0:
            continue
        r["_parts"] = parts
        r["_path"] = main
        r["_line"] = line
        r["_len"] = line.length
        xs = [p[0] for p in main]
        ys = [p[1] for p in main]
        r["_bbox"] = (min(xs), min(ys), max(xs), max(ys))
        r["_nparts"] = len(parts)
        out.append(r)
    if verbose:
        print(f"OSM: {len(out)} relações carregadas de {path}", flush=True)
    return out


# ---------------------------------------------------------------------------
# deteção de shapes maus / matching OSM
# ---------------------------------------------------------------------------
def flag_shape(g, shape_id, stop_seq):
    """Devolve (status, detalhe): good | chordlike | missing | insufficient_stops."""
    geom = g["shapes"].get(shape_id)
    if not geom:
        return "missing", {}
    stop_pts = [(g["stops"][s]["lat"], g["stops"][s]["lon"]) for s in stop_seq if s in g["stops"]]
    if len(stop_pts) < 2:
        return "insufficient_stops", {}
    chord = poly_len_km(stop_pts)
    line = LineString([xy(la, lo) for la, lo in geom])
    s0 = line.project(Point(xy(*stop_pts[0])))
    s1 = line.project(Point(xy(*stop_pts[-1])))
    if s1 < s0:
        s0, s1 = s1, s0
    if s1 - s0 < 1:
        clipped = geom
    else:
        sub = substring(line, s0, s1)
        clipped = [ll(x, y) for x, y in sub.coords] if sub.geom_type == "LineString" else geom
    clen = poly_len_km(clipped)
    dev = max(poly_dist_m(p, stop_pts) for p in clipped) if stop_pts else 0.0
    dev_stops = max(poly_dist_m(p, clipped) for p in stop_pts)
    ratio = clen / chord if chord else 0.0
    near_frac = 0.0
    if len(geom) <= len(stop_pts) + 12:
        allstops = [(v["lat"], v["lon"]) for v in g["stops"].values()]
        near = sum(1 for p in geom if min(dist_m(p, q) for q in allstops) <= 50.0)
        near_frac = near / len(geom)
    straight = (
        (len(clipped) <= 2)
        or (ratio <= 1.05 and dev <= 20.0 and dev_stops <= 50.0)
        or (near_frac >= 0.9)
    )
    detail = {
        "n_pts": len(geom),
        "n_clipped_pts": len(clipped),
        "len_km": round(poly_len_km(geom), 2),
        "clipped_len_km": round(clen, 2),
        "chord_km": round(chord, 2),
        "ratio": round(ratio, 3),
        "dev_from_chords_m": round(dev, 1),
        "dev_stops_m": round(dev_stops, 1),
        "near_stop_frac": round(near_frac, 2),
    }
    return ("chordlike" if straight else "good"), detail


def relation_filter(feed, rel):
    r = rel["route"]
    op = rel.get("operator") or ""
    net = rel.get("network") or ""
    nm = rel.get("name") or ""
    if feed == "cp":
        return r == "train" and (
            "Comboios de Portugal" in op
            or "CP " in (nm + " ")
            or "CP Urbanos" in net
            or "CP Regional" in net
            or "CP Longo Curso" in net
        )
    if feed == "metro-lisboa":
        return r == "subway" and ("Metropolitano de Lisboa" in op or "Metropolitano de Lisboa" in net)
    if feed == "metro-porto":
        return r == "light_rail" and (
            "Metropolitano do Porto" in net or "ViaPorto" in op or "Metro do Porto" in op
        )
    return False


def ref_match(rel, route):
    if not route:
        return False
    short = (route.get("route_short_name") or "").strip().lower()
    long = (route.get("route_long_name") or "").strip().lower()
    rref = (rel.get("ref") or "").strip().lower()
    nm = (rel.get("name") or "").lower()
    if rref and long and rref == long:
        return True
    if short and rref and (rref == short or rref.startswith(short + " ") or rref.startswith(short + "-")):
        return True
    if short and re.search(r"(^|[^a-z0-9])" + re.escape(short) + r"([^a-z0-9]|$)", nm):
        return True
    if long and long in nm:
        return True
    return False


def norm_name(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def match_endpoint(a, b):
    if not a or not b:
        return False
    return a == b or a in b or b in a


def match_pattern(feed, stop_seq, g, rels_candidates, route=None, threshold=THRESHOLD_M):
    pts_ll = [(g["stops"][s]["lat"], g["stops"][s]["lon"]) for s in stop_seq if s in g["stops"]]
    if len(pts_ll) < 2:
        return None
    lats = [p[0] for p in pts_ll]
    lons = [p[1] for p in pts_ll]
    bbox = (min(lats), min(lons), max(lats), max(lons))
    gfirst = norm_name(g["stops"].get(stop_seq[0], {}).get("name"))
    glast = norm_name(g["stops"].get(stop_seq[-1], {}).get("name"))
    pts = [Point(xy(la, lo)) for la, lo in pts_ll]
    cands = []
    for rel in rels_candidates:
        if not relation_filter(feed, rel):
            continue
        line = rel["_line"]
        if line is None:
            continue
        rb = rel["_bbox"]
        if rb[0] > bbox[2] + 0.25 or rb[2] < bbox[0] - 0.25 or rb[1] > bbox[3] + 0.25 or rb[3] < bbox[1] - 0.25:
            continue
        ds = [line.distance(p) for p in pts]
        maxd = max(ds)
        if maxd > threshold:
            continue
        ss = [line.project(p) for p in pts]
        length = rel["_len"]

        def inv_score(seq):
            inv = sum(1 for a, b in zip(seq, seq[1:]) if b < a - 100.0)
            back = max([a - b for a, b in zip(seq, seq[1:]) if b < a] + [0])
            return inv, back

        i_f, b_f = inv_score(ss)
        rev = [length - x for x in ss]
        i_r, b_r = inv_score(rev)
        if i_f <= i_r:
            orient, seq, inv, back = "f", ss, i_f, b_f
        else:
            orient, seq, inv, back = "r", rev, i_r, b_r
        s_start, s_end = seq[0], seq[-1]
        if s_end <= s_start + 1.0:
            continue
        names = {(s.get("name") or "").strip().lower() for s in rel.get("stops", [])}
        hits = sum(1 for sid in stop_seq if g["stops"].get(sid, {}).get("name", "").strip().lower() in names)
        rm = ref_match(rel, route)
        rfrom = norm_name(rel.get("from"))
        rto = norm_name(rel.get("to"))
        if orient == "f":
            em = int(match_endpoint(rfrom, gfirst)) + int(match_endpoint(rto, glast))
        else:
            em = int(match_endpoint(rfrom, glast)) + int(match_endpoint(rto, gfirst))
        cands.append(
            {
                "rel": rel,
                "orient": orient,
                "seq": seq,
                "inv": inv,
                "back": round(back, 1),
                "maxd": round(maxd, 1),
                "mean_d": round(sum(ds) / len(ds), 1),
                "name_hits": hits,
                "ref_match": rm,
                "endpoint_matches": em,
                "s0": s_start,
                "s1": s_end,
            }
        )
    if not cands:
        return None
    cands.sort(key=lambda c: (c["inv"], -int(c["ref_match"]), -c["endpoint_matches"], -c["name_hits"], c["maxd"]))
    return cands


def slice_match(cand, rel):
    line = rel["_line"]
    s0, s1 = cand["s0"], cand["s1"]
    if cand["orient"] == "f":
        sub = substring(line, s0, s1)
    else:
        sub = substring(line, rel["_len"] - s1, rel["_len"] - s0)
        if sub.geom_type == "LineString":
            sub = LineString(list(sub.coords)[::-1])
    if sub.geom_type == "MultiLineString":
        coords = []
        for geom in sub.geoms:
            coords.extend(geom.coords)
    elif sub.geom_type == "LineString":
        coords = list(sub.coords)
    elif hasattr(sub, "coords"):
        coords = [sub.coords[0], sub.coords[-1]]
    else:
        coords = []
    return clean_poly([ll(x, y) for x, y in coords])


def validate(g, stop_seq, poly, threshold=THRESHOLD_M):
    pts_ll = [(g["stops"][s]["lat"], g["stops"][s]["lon"]) for s in stop_seq if s in g["stops"]]
    if not pts_ll:
        return {"max_m": 0.0, "mean_m": 0.0, "p95_m": 0.0, "over150": 0, "stops_checked": 0}
    ds = [poly_dist_m(p, poly) for p in pts_ll]
    return {
        "max_m": round(max(ds), 1),
        "mean_m": round(sum(ds) / len(ds), 1),
        "p95_m": round(sorted(ds)[max(0, math.ceil(0.95 * len(ds)) - 1)], 1),
        "over150": sum(1 for d in ds if d > threshold),
        "over_threshold": sum(1 for d in ds if d > threshold),
        "stops_checked": len(ds),
    }


def worst_stop(g, stop_seq, poly):
    items = []
    for s in stop_seq:
        if s not in g["stops"]:
            continue
        st = g["stops"][s]
        items.append((poly_dist_m((st["lat"], st["lon"]), poly), st["name"], s))
    if not items:
        return None
    mx = max(items, key=lambda x: x[0])
    return {"max_stop_m": round(mx[0], 1), "max_stop_name": mx[1], "max_stop_id": mx[2]}


def representative_stops(g, shape_id=None, route_id=None):
    if shape_id:
        trips = [t for t in g["trips"] if t.get("shape_id") == shape_id]
    else:
        trips = [t for t in g["trips"] if t.get("route_id") == route_id]
    if not trips:
        return None, []
    best = max(trips, key=lambda t: len(g["stby"].get(t["trip_id"], [])))
    return best, [s for _, s in g["stby"].get(best["trip_id"], [])]


def distinct_sequences_for_shape(g, shape_id):
    seqs = {}
    for t in g["trips"]:
        if t.get("shape_id") != shape_id:
            continue
        seq = tuple(s for _, s in g["stby"].get(t["trip_id"], []))
        if seq not in seqs:
            seqs[seq] = []
        seqs[seq].append(t["trip_id"])
    return seqs


# ---------------------------------------------------------------------------
# costura de relações (CP Aveiro -> Leça do Balio)
# ---------------------------------------------------------------------------
def _oriented_slice(line, a_point, b_point):
    """Sublinha de `line` orientada de a_point para b_point."""
    sa = line.project(a_point)
    sb = line.project(b_point)
    lo, hi = (sa, sb) if sa <= sb else (sb, sa)
    if hi - lo < 1.0:
        return []
    sub = substring(line, lo, hi)
    if sub.geom_type == "MultiLineString":
        coords = []
        for geom in sub.geoms:
            coords.extend(geom.coords)
    elif sub.geom_type == "LineString":
        coords = list(sub.coords)
    else:
        coords = []
    pts = [ll(x, y) for x, y in coords]
    if len(pts) >= 2 and sa > sb:
        pts.reverse()
    return clean_poly(pts)


def try_stitch(feed, stop_seq, g, rels_by_id, threshold=THRESHOLD_M):
    first = norm_name(g["stops"].get(stop_seq[0], {}).get("name"))
    last = norm_name(g["stops"].get(stop_seq[-1], {}).get("name"))
    for rule in STITCH_RULES:
        if first not in rule["from_names"] or last not in rule["to_names"] or len(stop_seq) < rule["min_stops"]:
            continue
        join_stop = None
        for s in stop_seq:
            if norm_name(g["stops"].get(s, {}).get("name")) in rule["join_names"]:
                join_stop = s
                break
        if not join_stop:
            continue
        p_first = Point(xy(g["stops"][stop_seq[0]]["lat"], g["stops"][stop_seq[0]]["lon"]))
        p_last = Point(xy(g["stops"][stop_seq[-1]]["lat"], g["stops"][stop_seq[-1]]["lon"]))
        p_join = Point(xy(g["stops"][join_stop]["lat"], g["stops"][join_stop]["lon"]))
        best = None
        for ra, rb in rule["rel_pairs"]:
            rA, rB = rels_by_id.get(ra), rels_by_id.get(rb)
            if not rA or not rB:
                continue
            try:
                partA = _oriented_slice(rA["_line"], p_first, p_join)
                partB = _oriented_slice(rB["_line"], p_join, p_last)
            except Exception:
                continue
            if len(partA) < 2 or len(partB) < 2:
                continue
            # valida que os extremos estão perto das paragens extremas e o ponto de junção
            if poly_dist_m((g["stops"][stop_seq[0]]["lat"], g["stops"][stop_seq[0]]["lon"]), partA) > threshold:
                continue
            if poly_dist_m((g["stops"][stop_seq[-1]]["lat"], g["stops"][stop_seq[-1]]["lon"]), partB) > threshold:
                continue
            poly = partA + (partB[1:] if partA[-1] == partB[0] else partB)
            val = validate(g, stop_seq, poly, threshold)
            if val["over150"]:
                continue
            cand = {
                "poly": poly,
                "relations": [ra, rb],
                "rule": rule["name"],
                "gap_m": round(dist_m(partA[-1], partB[0]), 1),
                "val": val,
            }
            if best is None or val["max_m"] < best["val"]["max_m"]:
                best = cand
        if best:
            return best
    return None


# ---------------------------------------------------------------------------
# escrita GTFS
# ---------------------------------------------------------------------------
def shape_dist_values(g, poly, trip_ids, fallback_max=None):
    """shape_dist_traveled por ponto do shape, calibrado pelas paragens.

    O stop_times.txt original não é alterado; se as suas distâncias (normalmente
    distâncias reais de via, em metros) forem usadas pelo validador para localizar a
    paragem no shape, o shape tem de ter a mesma escala nesses pontos. Interpolamos
    linearmente entre a projeção de cada paragem (s física no shape) e a distância
    que o stop_times lhe dá. Sem âncoras válidas, escala uniforme até `fallback_max`.
    """
    cum = [0.0]
    for i in range(1, len(poly)):
        cum.append(cum[-1] + dist_m(poly[i - 1], poly[i]))
    total = cum[-1]
    if total <= 0:
        return None
    line = LineString([xy(la, lo) for la, lo in poly])
    anchors = []
    for tid in trip_ids:
        for _, sid, d in g.get("stby_d", {}).get(tid, []):
            if d is None or sid not in g["stops"]:
                continue
            st = g["stops"][sid]
            s = line.project(Point(xy(st["lat"], st["lon"])))
            anchors.append((s, float(d)))
    if len(anchors) < 2:
        if fallback_max and fallback_max > 0:
            scale = fallback_max / total
            return [x * scale for x in cum][:-1] + [fallback_max]
        return None
    anchors.sort(key=lambda x: (x[0], x[1]))
    merged = []
    for s, d in anchors:
        if merged and abs(s - merged[-1][0]) < 1.0:
            if abs(d - merged[-1][1]) > 5.0:
                # distâncias de utilizador contraditórias no mesmo ponto: escala uniforme
                if fallback_max and fallback_max > 0:
                    scale = fallback_max / total
                    return [x * scale for x in cum][:-1] + [fallback_max]
                return None
            continue
        merged.append([s, d])
    for a, b in zip(merged, merged[1:]):
        if b[1] < a[1] - 0.01:
            if fallback_max and fallback_max > 0:
                scale = fallback_max / total
                return [x * scale for x in cum][:-1] + [fallback_max]
            return None
    if merged[-1][1] <= merged[0][1]:
        if fallback_max and fallback_max > 0:
            scale = fallback_max / total
            return [x * scale for x in cum][:-1] + [fallback_max]
        return None
    # inclinação do primeiro/último troço para extrapolar pequenos excedentes do shape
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
    # garante distância estritamente crescente entre pontos consecutivos
    for i in range(1, len(out)):
        if out[i] <= out[i - 1]:
            out[i] = out[i - 1] + 0.001
    return out


def feed_dates(g):
    dates = []
    for r in g["calendar"]:
        dates.append(r.get("start_date", ""))
        dates.append(r.get("end_date", ""))
    for r in g["calendar_dates"]:
        dates.append(r.get("date", ""))
    dates = [d for d in dates if re.fullmatch(r"\d{8}", d or "")]
    if not dates:
        return "20261230", "20271231"
    return min(dates), max(dates)


def attribution_rows(g, feed, feed_cfg, agency_id):
    src = feed_cfg["source_attribution"]
    return [
        {
            "attribution_id": f"{feed}-source",
            "agency_id": agency_id,
            "organization_name": src,
            "is_producer": "1",
            "is_operator": "1",
            "is_authority": "0",
            "attribution_url": feed_cfg["source_url"],
            "attribution_email": "",
            "attribution_phone": "",
        },
        {
            "attribution_id": "osm-shapes",
            "agency_id": "",
            "organization_name": "© OpenStreetMap contributors — traçados (ODbL 1.0)",
            "is_producer": "1",
            "is_operator": "0",
            "is_authority": "0",
            "attribution_url": ATTR_URL_OSM,
            "attribution_email": "",
            "attribution_phone": "",
        },
    ]


def attributions_bytes(g, feed, feed_cfg, agency_id):
    fields = [
        "attribution_id",
        "agency_id",
        "organization_name",
        "is_producer",
        "is_operator",
        "is_authority",
        "attribution_url",
        "attribution_email",
        "attribution_phone",
    ]
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    for row in attribution_rows(g, feed, feed_cfg, agency_id):
        w.writerow(row)
    return out.getvalue().encode("utf-8")


def feed_info_bytes(g, feed, feed_cfg, build_id, agency_id):
    def text_of(header, row, cols):
        out = io.StringIO(newline="")
        w = csv.DictWriter(out, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerow(row)
        return out.getvalue().encode("utf-8")

    if g["feed_info"] and g["feed_info_header"]:
        header = g["feed_info_header"]
        row = dict(g["feed_info"][0])
        orig_pub = row.get("feed_publisher_name", feed_cfg["operator"])
        row["feed_publisher_name"] = (
            f"{orig_pub} — horários CC BY 4.0; traçados © OpenStreetMap contributors (ODbL 1.0); "
            "derivado brutemaps-data"
        )
        orig_ver = (row.get("feed_version") or "").strip()
        row["feed_version"] = f"{orig_ver}+{build_id}" if orig_ver else build_id
        return text_of(header, row, header)
    start, end = feed_dates(g)
    header = ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version", "feed_contact_url"]
    row = {
        "feed_publisher_name": (
            f"brute maps — derivado do GTFS oficial de {feed_cfg['operator']} "
            "(não oficial; horários CC BY 4.0; traçados © OpenStreetMap contributors, ODbL 1.0)"
        ),
        "feed_publisher_url": PUB_URL,
        "feed_lang": "pt",
        "feed_start_date": start,
        "feed_end_date": end,
        "feed_version": build_id,
        "feed_contact_url": CONTACT_URL,
    }
    return text_of(header, row, header)


def write_shapes_bytes(shape_rows_list, header):
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=header, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    for row in shape_rows_list:
        w.writerow(row)
    return out.getvalue().encode("utf-8")


def write_trips_bytes(header, trips, shape_map):
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=header, lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    for t in trips:
        row = dict(t)
        if "shape_id" in header:
            row["shape_id"] = shape_map.get(t["trip_id"], "")
        w.writerow(row)
    return out.getvalue().encode("utf-8")


def make_zip(out_path, entries):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp = out_path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, entries[name])
    os.replace(tmp, out_path)


# ---------------------------------------------------------------------------
# geração por feed
# ---------------------------------------------------------------------------
def count_tables(g):
    names = {n.lower(): n for n in g["names"]}
    out = {}
    for key, fname in [
        ("agency", "agency.txt"),
        ("routes", "routes.txt"),
        ("trips", "trips.txt"),
        ("stops", "stops.txt"),
        ("stop_times", "stop_times.txt"),
        ("calendar", "calendar.txt"),
        ("calendar_dates", "calendar_dates.txt"),
        ("transfers", "transfers.txt"),
        ("shapes_rows", "shapes.txt"),
    ]:
        n = names.get(fname)
        if not n:
            out[key] = 0
            continue
        data = g["raw"][n].decode("utf-8-sig")
        rows = list(csv.reader(io.StringIO(data, newline="")))
        out[key] = max(0, len(rows) - 1)
    out["shapes"] = len(g["shapes"])
    return out


def generate_metro(feed, g, rels, feed_cfg, threshold, build_id, pbf_meta):
    rows = []
    new_shape_rows = []
    header = g["shape_header"] or ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"]
    keep_header = list(header)
    # garante colunas essenciais
    for c in ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"]:
        if c not in keep_header:
            keep_header.append(c)
    orig_seq_base = {}
    for sid, srows in g["shape_rows"].items():
        seqs = [int(float(r["shape_pt_sequence"])) for r in srows]
        orig_seq_base[sid] = min(seqs) if seqs else 1
    has_dist = "shape_dist_traveled" in header
    dist_nonempty = any((r.get("shape_dist_traveled") or "").strip() for r in g["shape_rows"].get(next(iter(g["shape_rows"]), ""), []) if has_dist) if g["shape_rows"] else False
    # também considera qualquer linha
    if has_dist:
        dist_nonempty = any((r.get("shape_dist_traveled") or "").strip() for srows in g["shape_rows"].values() for r in srows)

    for sid in sorted(g["shapes"].keys()):
        rep, seq = representative_stops(g, shape_id=sid)
        if rep is None:
            # shape sem viagens: preserva como está
            new_shape_rows.extend(g["shape_rows"][sid])
            rows.append({"feed": feed, "shape_id": sid, "route_id": "", "status": "kept_unused",
                         "old_points": len(g["shapes"][sid]), "new_points": len(g["shapes"][sid])})
            continue
        route = g["routes"].get(rep["route_id"], {})
        status, detail = flag_shape(g, sid, seq)
        seqs_by_shape = distinct_sequences_for_shape(g, sid)
        row = {
            "feed": feed,
            "shape_id": sid,
            "route_id": rep["route_id"],
            "route_short_name": route.get("route_short_name", ""),
            "route_long_name": route.get("route_long_name", ""),
            "direction_id": rep.get("direction_id", ""),
            "headsign": rep.get("trip_headsign", ""),
            "from": g["stops"][seq[0]]["name"] if seq and seq[0] in g["stops"] else "",
            "to": g["stops"][seq[-1]]["name"] if seq and seq[-1] in g["stops"] else "",
            "stops": len(seq),
            "stop_sequences_checked": len(seqs_by_shape),
            "trips_count": sum(1 for t in g["trips"] if t.get("shape_id") == sid),
            "original_status": status,
            "original_detail": detail,
            "old_points": len(g["shapes"][sid]),
            "old_km": round(poly_len_km(g["shapes"][sid]), 2),
        }
        proposed = None
        reason = None
        if status in ("chordlike", "missing"):
            cands = match_pattern(feed, seq, g, rels, route=route, threshold=threshold)
            if not cands:
                reason = "sem relação OSM candidata ≤ limiar"
            else:
                for c in cands:
                    if c["inv"] != 0:
                        reason = f"ordem de paragens com inversões (rel {c['rel']['id']})"
                        continue
                    poly = slice_match(c, c["rel"])
                    if len(poly) < 2:
                        reason = f"corte vazio (rel {c['rel']['id']})"
                        continue
                    # valida o padrão representativo e todas as sequências de paragens do shape
                    ok = True
                    worst_val = None
                    worst_who = None
                    for sseq in seqs_by_shape:
                        val_s = validate(g, list(sseq), poly, threshold)
                        if worst_val is None or val_s["max_m"] > worst_val["max_m"]:
                            worst_val = val_s
                            worst_who = list(sseq)
                        if val_s["over150"]:
                            ok = False
                    if not ok:
                        reason = (
                            f"validação >{threshold:.0f} m no shape (rel {c['rel']['id']}; "
                            f"máx {worst_val['max_m']} m)"
                        )
                        continue
                    proposed = (c, poly, worst_val, worst_who)
                    break
        if proposed:
            c, poly, val, worst_seq = proposed
            rel = c["rel"]
            row.update(
                {
                    "status": "replaced",
                    "method": "relation",
                    "osm_relation_ids": [rel["id"]],
                    "osm_relation_name": rel.get("name"),
                    "osm_relation_ref": rel.get("ref"),
                    "osm_relation_url": f"https://www.openstreetmap.org/relation/{rel['id']}",
                    "orient": c["orient"],
                    "ref_match": c["ref_match"],
                    "endpoint_matches": c["endpoint_matches"],
                    "name_hits": c["name_hits"],
                    "new_points": len(poly),
                    "new_km": round(poly_len_km(poly), 2),
                    "chord_km": round(poly_len_km([(g["stops"][s]["lat"], g["stops"][s]["lon"]) for s in worst_seq]), 2),
                    "max_stop_m": val["max_m"],
                    "mean_stop_m": val["mean_m"],
                    "p95_stop_m": val["p95_m"],
                    "over150": val["over150"],
                    "stops_checked": val["stops_checked"],
                    **worst_stop(g, worst_seq, poly),
                }
            )
            base_seq = orig_seq_base.get(sid, 1)
            # distâncias: o stop_times.txt da fonte não é alterado; interpolar a
            # distância de cada vértice pelas paragens (projeção física ↔ distância GTFS),
            # para o validador localizar as paragens no sítio certo do shape.
            orig_total = 0.0
            if has_dist:
                for r0 in g["shape_rows"].get(sid, []):
                    v = (r0.get("shape_dist_traveled") or "").strip()
                    if v:
                        try:
                            orig_total = max(orig_total, float(v))
                        except ValueError:
                            pass
            dist_vals = None
            if has_dist and (dist_nonempty or feed == "metro-lisboa"):
                trip_ids = [tid for tid, s in ((t["trip_id"], t.get("shape_id")) for t in g["trips"]) if s == sid]
                dist_vals = shape_dist_values(g, poly, trip_ids, fallback_max=orig_total or None)
                if dist_vals is None and orig_total > 0 and len(poly) > 1:
                    # fallback: escala uniforme até ao máximo original
                    cum0 = [0.0]
                    for i2 in range(1, len(poly)):
                        cum0.append(cum0[-1] + dist_m(poly[i2 - 1], poly[i2]))
                    if cum0[-1] > 0:
                        dist_vals = [x * orig_total / cum0[-1] for x in cum0]
                        dist_vals[-1] = orig_total
            for i, (la, lo) in enumerate(poly):
                r = {
                    "shape_id": sid,
                    "shape_pt_lat": f"{la:.6f}",
                    "shape_pt_lon": f"{lo:.6f}",
                    "shape_pt_sequence": str(base_seq + i),
                }
                if has_dist:
                    if dist_vals is not None:
                        r["shape_dist_traveled"] = f"{dist_vals[i]:.5f}"
                    else:
                        r["shape_dist_traveled"] = ""
                new_shape_rows.append(r)
        else:
            row["status"] = "kept_original"
            row["method"] = "source"
            if reason:
                row["reason"] = reason
                if status in ("chordlike", "missing"):
                    row["proposal_failed"] = True
            # valida o shape original (para o relatório)
            val = validate(g, seq, g["shapes"][sid], threshold)
            row.update(
                {
                    "new_points": len(g["shapes"][sid]),
                    "new_km": row["old_km"],
                    "chord_km": detail.get("chord_km"),
                    "max_stop_m": val["max_m"],
                    "mean_stop_m": val["mean_m"],
                    "p95_stop_m": val["p95_m"],
                    "over150": val["over150"],
                    "stops_checked": val["stops_checked"],
                    **worst_stop(g, seq, g["shapes"][sid]),
                }
            )
            new_shape_rows.extend(g["shape_rows"][sid])
        rows.append(row)

    entries = dict(g["raw"])
    # nomes originais
    names = g["names"]
    lower = g["lower"]
    entries[lower["shapes.txt"]] = write_shapes_bytes(new_shape_rows, keep_header)
    agency_id = g["agency"][0].get("agency_id", "") if g["agency"] else ""
    entries[lower.get("feed_info.txt", "feed_info.txt")] = feed_info_bytes(g, feed, feed_cfg, build_id, agency_id)
    new_attrib_name = "attributions.txt"
    entries[new_attrib_name] = attributions_bytes(g, feed, feed_cfg, agency_id)
    # garante nomes originais para ficheiros inalterados
    result_entries = {}
    for orig_name in g["names"]:
        result_entries[orig_name] = entries[orig_name]
    result_entries[new_attrib_name] = entries[new_attrib_name]
    changed = {"shapes.txt", "feed_info.txt", lower.get("feed_info.txt", "feed_info.txt"), new_attrib_name}
    unchanged = [n for n in g["names"] if n.lower() not in {c.lower() for c in changed}]
    return result_entries, rows, unchanged


def generate_cp(feed, g, rels, feed_cfg, threshold, build_id, pbf_meta):
    rels_by_id = {r["id"]: r for r in rels}
    # um padrão por (route_id, sequência de paragens)
    patterns = {}
    trip_pattern = {}
    for t in g["trips"]:
        seq = tuple(s for _, s in g["stby"].get(t["trip_id"], []))
        if len(seq) < 2:
            continue
        key = (t["route_id"], seq)
        if key not in patterns:
            patterns[key] = []
        patterns[key].append(t["trip_id"])
        trip_pattern[t["trip_id"]] = key
    rows = []
    geom_to_shape = {}
    shape_polys = {}
    trip_shape = {}
    for i, ((route_id, seq), trip_ids) in enumerate(sorted(patterns.items(), key=lambda kv: (kv[0][0], len(kv[0][1]), kv[0][1]))):
        route = g["routes"].get(route_id, {})
        row = {
            "feed": feed,
            "shape_id": "",
            "route_id": route_id,
            "route_short_name": route.get("route_short_name", ""),
            "route_long_name": route.get("route_long_name", ""),
            "from": g["stops"][seq[0]]["name"] if seq[0] in g["stops"] else "",
            "to": g["stops"][seq[-1]]["name"] if seq[-1] in g["stops"] else "",
            "stops": len(seq),
            "trips_count": len(trip_ids),
            "stop_sequences_checked": 1,
            "old_points": 0,
            "old_km": 0.0,
            "original_status": "missing",
        }
        proposal = None
        method = None
        reason = None
        cands = match_pattern(feed, list(seq), g, rels, route=route, threshold=threshold)
        if cands:
            for c in cands:
                if c["inv"] != 0:
                    reason = f"inversões de ordem (rel {c['rel']['id']})"
                    continue
                poly = slice_match(c, c["rel"])
                if len(poly) < 2:
                    reason = f"corte vazio (rel {c['rel']['id']})"
                    continue
                val = validate(g, list(seq), poly, threshold)
                if val["over150"]:
                    reason = f"validação >{threshold:.0f} m (rel {c['rel']['id']}; máx {val['max_m']} m)"
                    continue
                proposal = (poly, val, [c["rel"]["id"]], c["rel"].get("name"), c)
                method = "relation"
                break
        if proposal is None:
            st = try_stitch(feed, list(seq), g, rels_by_id, threshold)
            if st:
                proposal = (st["poly"], st["val"], st["relations"], st["rule"], None)
                method = "stitch"
                reason = None
        if proposal:
            poly, val, rel_ids, rel_name, c = proposal
            geom_key = sha256_bytes(
                json.dumps([[round(la, 6), round(lo, 6)] for la, lo in poly], separators=(",", ":")).encode()
            )
            sid = "osm-" + geom_key[:12]
            if sid not in shape_polys:
                shape_polys[sid] = poly
            for tid in trip_ids:
                trip_shape[tid] = sid
            row.update(
                {
                    "shape_id": sid,
                    "status": "stitched" if method == "stitch" else "replaced",
                    "method": method,
                    "osm_relation_ids": rel_ids,
                    "osm_relation_name": rel_name if rel_name else " + ".join(rels_by_id[r].get("name", "") for r in rel_ids if r in rels_by_id),
                    "osm_relation_url": " ".join(f"https://www.openstreetmap.org/relation/{r}" for r in rel_ids),
                    "orient": c["orient"] if c else "",
                    "ref_match": c["ref_match"] if c else "",
                    "endpoint_matches": c["endpoint_matches"] if c else "",
                    "new_points": len(poly),
                    "new_km": round(poly_len_km(poly), 2),
                    "chord_km": round(poly_len_km([(g["stops"][s]["lat"], g["stops"][s]["lon"]) for s in seq]), 2),
                    "max_stop_m": val["max_m"],
                    "mean_stop_m": val["mean_m"],
                    "p95_stop_m": val["p95_m"],
                    "over150": val["over150"],
                    "stops_checked": val["stops_checked"],
                    **worst_stop(g, list(seq), poly),
                }
            )
            if method == "stitch":
                row["stitch_rule"] = rel_name
        else:
            row.update(
                {
                    "status": "unmatched" if not cands else "rejected_validation",
                    "method": "none",
                    "new_points": 0,
                    "new_km": 0.0,
                    "over150": None,
                    "stops_checked": len(seq),
                }
            )
            if not cands and not reason:
                reason = "sem relação OSM candidata"
            if reason:
                row["reason"] = reason
        rows.append(row)

    # shapes.txt por shape único. Sem shape_dist_traveled: o stop_times.txt oficial
    # tem distâncias por rota que não são coerentes entre padrões que partilham a
    # mesma geometria (o validador emite só INFO trip_with_shape_dist_traveled...,
    # 0 erros/avisos; mantém-se o stop_times.txt intacto).
    shape_header = ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"]
    shape_rows = []
    for sid in sorted(shape_polys):
        poly = shape_polys[sid]
        for i, (la, lo) in enumerate(poly):
            shape_rows.append(
                {
                    "shape_id": sid,
                    "shape_pt_lat": f"{la:.6f}",
                    "shape_pt_lon": f"{lo:.6f}",
                    "shape_pt_sequence": str(i + 1),
                }
            )
    entries = dict(g["raw"])
    lower = g["lower"]
    entries[lower.get("shapes.txt", "shapes.txt")] = write_shapes_bytes(shape_rows, shape_header)
    entries[lower["trips.txt"]] = write_trips_bytes(g["trips_header"] or ["route_id", "service_id", "trip_id"], g["trips"], trip_shape)
    agency_id = g["agency"][0].get("agency_id", "") if g["agency"] else ""
    entries[lower.get("feed_info.txt", "feed_info.txt")] = feed_info_bytes(g, feed, feed_cfg, build_id, agency_id)
    entries["attributions.txt"] = attributions_bytes(g, feed, feed_cfg, agency_id)
    changed = {"shapes.txt", "trips.txt", "feed_info.txt", "attributions.txt", lower.get("feed_info.txt", "feed_info.txt")}
    unchanged = [n for n in g["names"] if n.lower() not in {c.lower() for c in changed}]
    return entries, rows, unchanged, len(shape_polys), trip_shape


def check_invariants(feed, src_zip, out_zip, g, unchanged_names, report_rows, trip_shape=None):
    src = read_zip_head(src_zip)
    out = read_zip_head(out_zip)
    checks = {}
    checks["unchanged_files_byte_identical"] = all(
        n in out and src[n] == out[n] for n in unchanged_names
    )
    checks["unchanged_files"] = sorted(unchanged_names)
    checks["added_files"] = sorted(set(out) - set(src))
    checks["source_files"] = sorted(src)
    # contagens
    before = source_counts(src)
    after = source_counts(out)
    checks["counts_before"] = before
    checks["counts_after"] = after
    stable_keys = ["agency", "routes", "trips", "stops", "stop_times", "calendar", "calendar_dates", "transfers"]
    checks["counts_unchanged"] = {k: before.get(k) == after.get(k) for k in stable_keys}
    if feed == "cp":
        # trips: todas as colunas excepto shape_id iguais
        src_trips = parse_csv(src["trips.txt"])
        out_trips = parse_csv(out["trips.txt"])
        keys = ["trip_id", "route_id", "service_id", "trip_headsign", "direction_id"]
        def norm_trip(t):
            d = {k: t.get(k, "") for k in ["route_id", "service_id", "trip_id", "trip_headsign", "trip_short_name", "direction_id", "block_id", "wheelchair_accessible"]}
            return tuple(d.items())
        checks["trips_equal_except_shape_id"] = len(src_trips) == len(out_trips) and all(
            norm_trip(a) == norm_trip(b) for a, b in zip(src_trips, out_trips)
        )
        checks["trip_ids_equal"] = {t["trip_id"] for t in src_trips} == {t["trip_id"] for t in out_trips}
        checks["stops_equal"] = src.get("stops.txt") == out.get("stops.txt")
        checks["stop_times_equal"] = src.get("stop_times.txt") == out.get("stop_times.txt")
        checks["calendars_equal"] = src.get("calendar.txt") == out.get("calendar.txt") and src.get("calendar_dates.txt") == out.get("calendar_dates.txt")
        checks["routes_equal"] = src.get("routes.txt") == out.get("routes.txt")
    # shapes referenciados existem
    out_shapes = set()
    for row in parse_csv(out.get("shapes.txt", b"")):
        out_shapes.add(row["shape_id"])
    out_trips = parse_csv(out.get("trips.txt", b""))
    used = {t.get("shape_id", "") for t in out_trips if t.get("shape_id", "")}
    checks["all_referenced_shapes_exist"] = used <= out_shapes
    checks["all_trips_have_shape"] = all(t.get("shape_id", "") for t in out_trips)
    checks["trips_without_shape"] = sum(1 for t in out_trips if not t.get("shape_id", ""))
    if feed in ("metro-lisboa", "metro-porto"):
        checks["trips_file_unchanged"] = src.get("trips.txt") == out.get("trips.txt")
        checks["stop_times_unchanged"] = src.get("stop_times.txt") == out.get("stop_times.txt")
        checks["stops_unchanged"] = src.get("stops.txt") == out.get("stops.txt")
        checks["calendars_unchanged"] = src.get("calendar.txt") == out.get("calendar.txt") and src.get("calendar_dates.txt") == out.get("calendar_dates.txt")
        checks["routes_unchanged"] = src.get("routes.txt") == out.get("routes.txt")
    return checks


def parse_csv(data):
    if not data:
        return []
    text = data.decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(text, newline="")))


def source_counts(src):
    out = {}
    for key, fname in [
        ("agency", "agency.txt"), ("routes", "routes.txt"), ("trips", "trips.txt"),
        ("stops", "stops.txt"), ("stop_times", "stop_times.txt"), ("calendar", "calendar.txt"),
        ("calendar_dates", "calendar_dates.txt"), ("transfers", "transfers.txt"), ("shapes_rows", "shapes.txt"),
    ]:
        data = src.get(fname)
        if data is None:
            out[key] = 0
        else:
            rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig"), newline="")))
            out[key] = max(0, len(rows) - 1)
    return out


def shape_rows_summary(rows):
    shape_ids = {r["shape_id"] for r in rows if r.get("shape_id")}
    return {"patterns": len(rows), "unique_shapes": len(shape_ids)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feed", required=True, choices=sorted(FEEDS))
    ap.add_argument("--src-zip", required=True)
    ap.add_argument("--osm-json", required=True)
    ap.add_argument("--out-zip", required=True)
    ap.add_argument("--report-json", required=True)
    ap.add_argument("--report-csv", required=True)
    ap.add_argument("--threshold", type=float, default=THRESHOLD_M)
    ap.add_argument("--build-id", default=None)
    ap.add_argument("--pbf", default=None)
    ap.add_argument("--pbf-sha256", default=None)
    ap.add_argument("--pbf-bytes", type=int, default=None)
    ap.add_argument("--pbf-date", default=None)
    ap.add_argument("--source-url", default=None)
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    feed = args.feed
    cfg = FEEDS[feed]
    out_zip = os.path.abspath(args.out_zip)
    src_bytes = open(args.src_zip, "rb").read()
    src_sha = sha256_bytes(src_bytes)
    pbf_sha = args.pbf_sha256 or ""
    if args.build_id:
        build_id = args.build_id
    elif pbf_sha:
        build_id = f"osm-tracados-{pbf_sha[:8]}"
    else:
        build_id = "osm-tracados"
    g = read_gtfs_zip(args.src_zip)
    rels = load_osm(args.osm_json, verbose=args.verbose)
    pbf_meta = {
        "pbf_file": args.pbf,
        "pbf_sha256": pbf_sha,
        "pbf_bytes": args.pbf_bytes,
        "pbf_date": args.pbf_date,
        "osm_json": args.osm_json,
    }
    if args.verbose:
        print(f"[{feed}] {len(g['trips'])} viagens, {len(g['shapes'])} shapes, {len(rels)} relações OSM", flush=True)

    if feed in ("metro-lisboa", "metro-porto"):
        entries, rows, unchanged = generate_metro(feed, g, rels, cfg, args.threshold, build_id, pbf_meta)
        trip_shape = None
        extra = {}
    else:
        entries, rows, unchanged, n_shapes, trip_shape = generate_cp(feed, g, rels, cfg, args.threshold, build_id, pbf_meta)
        extra = {"unique_shapes": n_shapes}
    make_zip(out_zip, entries)
    out_sha = sha256_bytes(open(out_zip, "rb").read())
    invariants = check_invariants(feed, args.src_zip, out_zip, g, unchanged, rows, trip_shape)

    # CSV por shape/padrão
    os.makedirs(os.path.dirname(os.path.abspath(args.report_csv)), exist_ok=True)
    csv_fields = [
        "feed", "shape_id", "route_id", "route_short_name", "route_long_name", "direction_id", "headsign",
        "from", "to", "stops", "trips_count", "stop_sequences_checked", "status", "method",
        "osm_relation_ids", "osm_relation_name", "osm_relation_url", "orient", "ref_match", "endpoint_matches",
        "name_hits", "old_points", "old_km", "new_points", "new_km", "chord_km",
        "max_stop_m", "max_stop_name", "max_stop_id", "mean_stop_m", "p95_stop_m", "over150",
        "stops_checked", "reason", "stitch_rule", "original_status",
    ]
    with open(args.report_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            rr = dict(r)
            if isinstance(rr.get("osm_relation_ids"), list):
                rr["osm_relation_ids"] = " ".join(str(x) for x in rr["osm_relation_ids"])
            w.writerow(rr)

    # resumo
    statuses = Counter(r["status"] for r in rows)
    vals = [r for r in rows if r.get("max_stop_m") is not None]
    over_total = sum(int(r.get("over150") or 0) for r in rows)
    max_row = max(vals, key=lambda r: r["max_stop_m"]) if vals else None
    summary = {
        "patterns_or_shapes": len(rows),
        "unique_shapes": extra.get("unique_shapes", len({r["shape_id"] for r in rows})),
        "by_status": dict(statuses),
        "replaced": statuses.get("replaced", 0),
        "stitched": statuses.get("stitched", 0),
        "kept_original": statuses.get("kept_original", 0) + statuses.get("kept_unused", 0),
        "unmatched": statuses.get("unmatched", 0),
        "rejected_validation": statuses.get("rejected_validation", 0),
        "failed_proposals": sum(
            1 for r in rows if r.get("proposal_failed") or r["status"] in ("unmatched", "rejected_validation")
        ),
        "stops_over_threshold_total": over_total,
        "max_stop_m": max_row["max_stop_m"] if max_row else None,
        "max_stop_shape": max_row["shape_id"] if max_row else None,
        "max_stop_name": max_row.get("max_stop_name") if max_row else None,
        "new_points_total": sum(int(r.get("new_points") or 0) for r in rows),
        "old_points_total": sum(int(r.get("old_points") or 0) for r in rows),
    }
    report = {
        "feed": feed,
        "label": cfg["label"],
        "generated_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "threshold_m": args.threshold,
        "build_id": build_id,
        "source": {
            "url": args.source_url or cfg.get("source_url"),
            "file": os.path.basename(args.src_zip),
            "bytes": len(src_bytes),
            "sha256": src_sha,
            "licence": cfg["licence"],
        },
        "osm": {
            **pbf_meta,
            "licence": "ODbL-1.0 — © OpenStreetMap contributors",
            "attribution": "© OpenStreetMap contributors (ODbL 1.0)",
            "relations_used": sorted(
                {rid for r in rows for rid in (r.get("osm_relation_ids") or [])}
            ),
        },
        "output": {
            "file": os.path.basename(out_zip),
            "bytes": os.path.getsize(out_zip),
            "sha256": out_sha,
        },
        "attribution": {
            "osm": "© OpenStreetMap contributors — ODbL 1.0 (https://www.openstreetmap.org/copyright)",
            "source": f"{cfg['operator']} — CC BY 4.0",
            "files": ["attributions.txt", "feed_info.txt"],
        },
        "invariants": invariants,
        "summary": summary,
        "rows": rows,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.report_json)), exist_ok=True)
    with open(args.report_json, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(json.dumps({"feed": feed, "summary": summary, "output_sha256": out_sha,
                      "invariants_ok": all(v for k, v in invariants.items() if isinstance(v, bool))}, ensure_ascii=False))
    # código de saída: 0 se o feed saiu válido e todas as paragens validadas <= limiar.
    # Propostas falhadas (relação em falta / costura que não valida) contam-se no relatório
    # e nunca substituem o original; não impedem o feed oficial actualizado de seguir.
    invariants_ok = all(v for v in invariants.values() if isinstance(v, bool))
    ok = over_total == 0 and invariants_ok
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
