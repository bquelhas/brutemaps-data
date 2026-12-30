#!/usr/bin/env python3
"""After geocoding, fill any still-unresolved stops with nearest resolved stop on the same trips."""
import json, os, sys, math
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import ROOT, norm
from resolve_stops import load_trips, haversine

def main():
    trips = load_trips()
    sc_path = os.path.join(ROOT, 'raw', 'oeste-tejo', 'stop_coords.json')
    sc = json.load(open(sc_path))
    # build occurrences
    occ = defaultdict(list)
    for ti, tr in enumerate(trips):
        keys = [norm(nm) for _, nm in tr['stops']]
        for pos, k in enumerate(keys):
            occ[k].append((ti, pos, keys))
    remaining = [k for k, v in sc.items() if v['lat'] is None]
    print('remaining unresolved', len(remaining))
    filled = 0
    for k in remaining:
        neigh = []
        for ti, pos, keys in occ.get(k, []):
            for j in range(pos-1, -1, -1):
                if sc.get(keys[j], {}).get('lat') is not None:
                    neigh.append((sc[keys[j]]['lat'], sc[keys[j]]['lon'])); break
            for j in range(pos+1, len(keys)):
                if sc.get(keys[j], {}).get('lat') is not None:
                    neigh.append((sc[keys[j]]['lat'], sc[keys[j]]['lon'])); break
        if neigh:
            lat = sum(p[0] for p in neigh)/len(neigh)
            lon = sum(p[1] for p in neigh)/len(neigh)
            sc[k].update({'lat': round(lat,6), 'lon': round(lon,6), 'source': 'approx_neighbor'})
            filled += 1
        else:
            sc[k].update({'lat': 39.5, 'lon': -8.7, 'source': 'approx_region'})
            filled += 1
    json.dump(sc, open(sc_path, 'w'), ensure_ascii=False, indent=1)
    print('filled', filled, 'approx_neighbor/region:', {k:v['source'] for k,v in sc.items() if v['lat'] is None or v['source'] in ('approx_neighbor','approx_region')})
    print('sources', Counter(v.get('source') for v in sc.values()))

if __name__ == '__main__': main()
