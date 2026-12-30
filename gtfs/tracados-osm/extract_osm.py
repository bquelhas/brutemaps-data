#!/usr/bin/env python3
"""Extrai as relações de rota (type=route) relevantes do PBF de Portugal.

Exemplo (torre):
  python3 extract_osm.py --pbf /tmp/brutemaps/tracados-impl/pbf/portugal-latest.osm.pbf \
      --out /tmp/brutemaps/tracados-impl/osm/osm_routes.json.gz
"""
import argparse
import gzip
import json
import math
import os
import time

import osmium

DEFAULT_PBF = "/mnt/dst/valh/portugal-latest.osm.pbf"
DEFAULT_OUT = "/tmp/brutemaps/tracados-impl/osm/osm_routes.json.gz"
KEEP_DEFAULT = "train,subway,light_rail,tram,ferry"
BUS_IDS_DEFAULT = "20295428,20295429"
GEOM_ROLES = {"", "forward", "backward", "track", "north", "south", "east", "west"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pbf", default=DEFAULT_PBF)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--routes", default=KEEP_DEFAULT, help="tipos route= a manter (vírgulas)")
    ap.add_argument("--bus-ids", default=BUS_IDS_DEFAULT, help="IDs de relações bus a manter")
    args = ap.parse_args()
    PBF = args.pbf
    OUT = args.out
    KEEP = {x.strip() for x in args.routes.split(",") if x.strip()}
    BUS_IDS = {int(x) for x in args.bus_ids.split(",") if x.strip()}
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)

    t0 = time.time()

    def log(*a):
        print(f"[{time.time() - t0:6.1f}s]", *a, flush=True)

    rels = []
    way_ids = set()
    node_ids = set()
    for o in osmium.FileProcessor(PBF).with_filter(osmium.filter.EntityFilter(osmium.osm.RELATION)):
        t = o.tags
        if t.get("type") != "route":
            continue
        r = t.get("route")
        if r not in KEEP and not (r == "bus" and o.id in BUS_IDS):
            continue
        members = [(("w" if m.type == "w" else "n" if m.type == "n" else "r"), m.ref, m.role or "")
                   for m in o.members if m.type in ("w", "n")]
        for typ, ref, role in members:
            if typ == "w" and role in GEOM_ROLES:
                way_ids.add(ref)
            elif typ == "n":
                node_ids.add(ref)
        rels.append({"id": o.id, "tags": {k: v for k, v in t}, "members": members})
    log("rels", len(rels), "ways", len(way_ids), "nodes", len(node_ids))

    ways = {}
    way_nodes = set()
    for o in osmium.FileProcessor(PBF).with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)):
        if o.id in way_ids:
            refs = [n.ref for n in o.nodes]
            ways[o.id] = refs
            way_nodes.update(refs)
            if len(ways) == len(way_ids):
                break
    log("ways got", len(ways), "nodes", len(way_nodes))

    node_ids |= way_nodes
    coords = {}
    node_tags = {}
    remaining = set(node_ids)
    for o in osmium.FileProcessor(PBF).with_filter(osmium.filter.EntityFilter(osmium.osm.NODE)):
        if o.id in remaining:
            remaining.discard(o.id)
            coords[o.id] = (o.location.lon, o.location.lat)
            t = o.tags
            if any(k in t for k in ("name", "railway", "public_transport", "highway")):
                node_tags[o.id] = {k: t[k] for k in (
                    "name", "ref", "railway", "public_transport", "amenity", "place",
                    "local_ref", "highway", "route", "ferry") if k in t}
            if not remaining:
                break
    log("coords", len(coords), "missing", len(remaining))

    def dist(a, b):
        dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
        dy = (a[1] - b[1]) * 110540
        return math.hypot(dx, dy)

    def clean(pts):
        out = []
        for p in pts:
            if not out or p != out[-1]:
                out.append(p)
        return out

    def cumlen(pts):
        c = [0.0]
        for a, b in zip(pts, pts[1:]):
            c.append(c[-1] + dist(a, b))
        return c

    def assemble(rel):
        parts = []
        cur = []
        missing = 0
        total = 0
        found = 0
        for typ, ref, role in rel["members"]:
            if typ != "w" or role not in GEOM_ROLES:
                continue
            total += 1
            refs = ways.get(ref)
            if not refs:
                missing += 1
                continue
            seg = clean([coords[n] for n in refs if n in coords])
            if len(seg) < 2:
                missing += 1
                continue
            found += 1
            if role == "backward":
                seg.reverse()
            if not cur:
                cur = seg
            elif dist(cur[-1], seg[0]) <= 2.0:
                cur.extend(seg[1:])
            elif dist(cur[-1], seg[-1]) <= 2.0:
                seg.reverse()
                cur.extend(seg[1:])
            elif dist(cur[0], seg[-1]) <= 2.0:
                cur = seg + cur[1:]
            elif dist(cur[0], seg[0]) <= 2.0:
                cur = list(reversed(seg)) + cur[1:]
            else:
                parts.append(cur)
                cur = seg
        if cur:
            parts.append(cur)
        return [p for p in parts if len(p) >= 2], missing, total, found

    out = []
    for rel in rels:
        t = rel["tags"]
        parts, missing, total, found = assemble(rel)
        if not parts:
            continue
        cum = [cumlen(p) for p in parts]
        raw_stops = []
        for typ, ref, role in rel["members"]:
            if typ == "n" and ref in coords and role.startswith("stop"):
                p = coords[ref]
                best = (float("inf"), 0.0)
                base = 0.0
                for pts, c in zip(parts, cum):
                    for i, q in enumerate(pts):
                        d = dist(p, q)
                        if d < best[0]:
                            best = (d, base + c[i])
                    base += c[-1]
                raw_stops.append((best[1], best[0], ref, p))
        raw_stops.sort(key=lambda s: s[0])
        stops = []
        for along, off, ref, p in raw_stops:
            nt = node_tags.get(ref, {})
            stops.append({
                "name": nt.get("name"), "ref": nt.get("ref") or nt.get("local_ref"),
                "lat": round(p[1], 6), "lon": round(p[0], 6), "off_m": round(off, 1),
            })
        out.append({
            "id": rel["id"], "route": t.get("route"), "name": t.get("name"),
            "ref": t.get("ref"), "from": t.get("from"), "to": t.get("to"),
            "operator": t.get("operator"), "network": t.get("network"),
            "service": t.get("service"), "colour": t.get("colour"),
            "coverage": round(found / total, 3) if total else 0, "missing_ways": missing,
            "points": sum(len(p) for p in parts),
            "length_km": round(sum(c[-1] for c in cum) / 1000, 2),
            "stops": stops,
            "parts": [[[round(p[0], 6), round(p[1], 6)] for p in part] for part in parts],
        })
    log("out", len(out))
    with gzip.open(OUT, "wt", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    log("wrote", OUT, os.path.getsize(OUT))


if __name__ == "__main__":
    main()
