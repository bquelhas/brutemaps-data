#!/usr/bin/env python3
"""Audit stop coordinates against route-neighbour context; geocode suspects via Nominatim.
Updates raw/oeste-tejo/stop_coords.json in place."""
import json, os, sys, time, statistics, urllib.parse, urllib.request, re
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import norm, ROOT
from resolve_stops import load_trips, haversine

UA = 'brutemaps-personal-gtfs/1.0 (personal non-official GTFS conversion; github bquelhas)'
CACHE = os.path.join(ROOT, 'raw', 'oeste-tejo', 'geocode_context_cache.json')
BBOX = (38.4, -9.6, 40.0, -7.6)

def inbbox(p):
    return BBOX[0] <= p[0] <= BBOX[2] and BBOX[1] <= p[1] <= BBOX[3]

def expand_query(name):
    q = name
    q = re.sub(r'\s*\([^)]*\)', '', q).strip()
    reps = [
        (r'\bNZ\b', 'Nazaré'), (r'\bCR\b', 'Caldas da Rainha'), (r'\bSTR\b', 'Santarém'),
        (r'\bALM\b', 'Almeirim'), (r'\bRM\b', 'Rio Maior'), (r'\bCH\b', 'Chamusca'),
        (r'\bALCB\b', 'Alcobaça'), (r'\bLOUR\b', 'Lourinhã'),
    ]
    for pat, rep in reps:
        q = re.sub(pat, rep, q)
    q = q.replace('  ', ' ').strip()
    return q

def nominatim(q):
    params = {'q': q, 'format': 'json', 'limit': 1, 'countrycodes': 'pt',
              'viewbox': '-9.7,40.3,-7.5,37.2', 'bounded': 1}
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        arr = json.loads(r.read().decode())
    if not arr: return None
    x = arr[0]
    p = (float(x['lat']), float(x['lon']))
    if not inbbox(p): return None
    return {'lat': p[0], 'lon': p[1], 'display_name': x.get('display_name','')}

def main():
    trips = load_trips()
    sc_path = os.path.join(ROOT, 'raw', 'oeste-tejo', 'stop_coords.json')
    sc = json.load(open(sc_path))
    cache = {}
    if os.path.exists(CACHE):
        try: cache = json.load(open(CACHE))
        except Exception: cache = {}
    # build occurrences and neighbour coordinates
    occ = defaultdict(list)
    for tr in trips:
        keys = [norm(nm) for _, nm in tr['stops']]
        for pos, k in enumerate(keys):
            if k not in sc: continue
            neigh = []
            for j in range(pos-1, -1, -1):
                if keys[j] != k and sc.get(keys[j], {}).get('lat') is not None:
                    neigh.append((sc[keys[j]]['lat'], sc[keys[j]]['lon'])); break
            for j in range(pos+1, len(keys)):
                if keys[j] != k and sc.get(keys[j], {}).get('lat') is not None:
                    neigh.append((sc[keys[j]]['lat'], sc[keys[j]]['lon'])); break
            occ[k].append(neigh)
    suspects = []
    for k, v in sc.items():
        if v['lat'] is None: continue
        neigh_all = [p for lst in occ.get(k, []) for p in lst]
        if not neigh_all: continue
        c = (v['lat'], v['lon'])
        dist_med = statistics.median(haversine(c[0], c[1], p[0], p[1]) for p in neigh_all)
        # context median coordinate
        clat = statistics.median(p[0] for p in neigh_all)
        clon = statistics.median(p[1] for p in neigh_all)
        ctx = (clat, clon)
        if dist_med > 12 or v['source'] == 'approx_neighbor':
            suspects.append((k, v, dist_med, ctx))
    print('suspects', len(suspects), flush=True)
    need_query = [s for s in suspects if s[0] not in cache]
    print('to geocode', len(need_query), flush=True)
    for i, (k, v, dist_med, ctx) in enumerate(need_query):
        q = expand_query(v['name'])
        res = None
        for query in [q, q + ', Portugal']:
            if not query: continue
            try:
                res = nominatim(query)
            except Exception as e:
                res = None
            time.sleep(1.1)
            if res: break
        cache[v['name']] = res
        if (i+1) % 20 == 0:
            json.dump(cache, open(CACHE, 'w'), ensure_ascii=False, indent=1)
            print('queried', i+1, '/', len(need_query), flush=True)
    json.dump(cache, open(CACHE, 'w'), ensure_ascii=False, indent=1)
    # apply: accept Nominatim if closer to context than current (or current approx)
    changed = 0; kept = 0; nores = 0
    for k, v, dist_med, ctx in suspects:
        res = cache.get(v['name'])
        c = (v['lat'], v['lon'])
        dcur = haversine(c[0], c[1], ctx[0], ctx[1])
        if res:
            p = (res['lat'], res['lon'])
            dn = haversine(p[0], p[1], ctx[0], ctx[1])
            if dn < dcur - 0.1 or v['source'] == 'approx_neighbor':
                sc[k].update({'lat': round(p[0], 6), 'lon': round(p[1], 6), 'source': 'Nominatim/context'})
                changed += 1
            else:
                kept += 1
        else:
            nores += 1
    json.dump(sc, open(sc_path, 'w'), ensure_ascii=False, indent=1)
    print('applied changed', changed, 'kept', kept, 'nores', nores, flush=True)

if __name__ == '__main__': main()
