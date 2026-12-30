#!/usr/bin/env python3
"""Build coordinate candidates from STePP 2024 (WebMercator X/Y -> WGS84 lat/lon) keyed by normalized stop designation."""
import csv, json, math, os, re, sys, unicodedata
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import norm, ROOT

def xy_to_latlon(X, Y):
    R = 6378137.0
    lon = X / R * 180.0 / math.pi
    lat = (2.0 * math.atan(math.exp(Y / R)) - math.pi / 2.0) * 180.0 / math.pi
    return round(lat, 6), round(lon, 6)

def main():
    path = os.path.join(ROOT, 'raw', 'stepp', 'paragens_relevant.csv')
    table = defaultdict(list)
    seen = set()
    for r in csv.DictReader(open(path, encoding='utf-8-sig')):
        try:
            X = float(r['X']); Y = float(r['Y'])
        except Exception:
            continue
        if not (-2000000 < X < 0 and 4000000 < Y < 5500000):
            continue
        lat, lon = xy_to_latlon(X, Y)
        # sanity: Portugal mainland bbox
        if not (36.8 <= lat <= 42.3 and -9.7 <= lon <= -6.0):
            continue
        n = norm(r['designacao'])
        if not n: continue
        key = (n, lat, lon)
        if key in seen: continue
        seen.add(key)
        table[n].append({'lat': lat, 'lon': lon, 'op': r['id_operador'], 'servico': r['servico']})
    out = {n: v for n, v in table.items()}
    json.dump(out, open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'stepp_stopcoords.json'), 'w'), ensure_ascii=False)
    print('normalized STePP stops with coords:', len(out), 'points:', sum(len(v) for v in out.values()))
    # how many are single-point
    print('single-point names:', sum(1 for v in out.values() if len(v) == 1))

if __name__ == '__main__': main()
