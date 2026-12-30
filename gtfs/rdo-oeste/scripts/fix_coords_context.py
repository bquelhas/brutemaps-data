#!/usr/bin/env python3
"""Iteratively fix stop coordinates inconsistent with route-neighbour context.
Uses existing Nominatim/context cache if it puts the stop near its route neighbours;
otherwise falls back to median neighbour position (approximate) for gross outliers."""
import json, os, sys, statistics, shutil
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import norm, ROOT
from resolve_stops import load_trips, haversine

MAJOR = ('LISBOA', 'CAMPO GRANDE', 'GARE DO ORIENTE', 'SETUBAL')

def main():
    sc_path = os.path.join(ROOT, 'raw', 'oeste-tejo', 'stop_coords.json')
    shutil.copy(sc_path, os.path.join(ROOT, 'raw', 'oeste-tejo', 'stop_coords_pre_context_fix.json'))
    trips = load_trips()
    sc = json.load(open(sc_path))
    cache = {}
    for fn in ['geocode_context_cache.json']:
        p = os.path.join(ROOT, 'raw', 'oeste-tejo', fn)
        if os.path.exists(p):
            cache.update(json.load(open(p)))
    for it in range(8):
        # build neighbour coords per key
        neigh_map = defaultdict(list)
        for tr in trips:
            keys = [norm(nm) for _, nm in tr['stops']]
            for pos, k in enumerate(keys):
                if k not in sc or sc[k].get('lat') is None: continue
                for j in range(pos-1, -1, -1):
                    if keys[j] != k and sc.get(keys[j], {}).get('lat') is not None:
                        neigh_map[k].append((sc[keys[j]]['lat'], sc[keys[j]]['lon'])); break
                for j in range(pos+1, len(keys)):
                    if keys[j] != k and sc.get(keys[j], {}).get('lat') is not None:
                        neigh_map[k].append((sc[keys[j]]['lat'], sc[keys[j]]['lon'])); break
        changed = 0
        for k, v in sc.items():
            if v.get('lat') is None: continue
            nl = neigh_map.get(k)
            if not nl: continue
            clat = statistics.median(p[0] for p in nl)
            clon = statistics.median(p[1] for p in nl)
            c = (v['lat'], v['lon'])
            d = haversine(c[0], c[1], clat, clon)
            if any(m in norm(v['name']) for m in MAJOR): continue
            res = cache.get(v['name'])
            if res and res.get('lat') is not None:
                rp = (res['lat'], res['lon'])
                if haversine(rp[0], rp[1], c[0], c[1]) < 5:
                    continue  # anchored: Nominatim agrees with current
            if d <= 35: continue
            chosen = None
            if res and res.get('lat') is not None:
                rp = (res['lat'], res['lon'])
                dr = haversine(rp[0], rp[1], clat, clon)
                dc = haversine(rp[0], rp[1], c[0], c[1])
                if dr < min(d, 25) and dc > 3:
                    chosen = (rp[0], rp[1], 'Nominatim/context')
            if not chosen:
                chosen = (clat, clon, 'approx_context')
            v['lat'] = round(chosen[0], 6); v['lon'] = round(chosen[1], 6); v['source'] = chosen[2]
            changed += 1
        print('iter', it, 'changed', changed, flush=True)
        if changed == 0: break
    json.dump(sc, open(sc_path, 'w'), ensure_ascii=False, indent=1)
    print('sources', {s: sum(1 for v in sc.values() if v['source'] == s) for s in {v['source'] for v in sc.values()}})

if __name__ == '__main__': main()
