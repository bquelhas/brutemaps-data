#!/usr/bin/env python3
"""Geocode unresolved stop names via Nominatim (OSM), 1 req/s, cached."""
import json, os, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import ROOT

CACHE = os.path.join(ROOT, 'raw', 'oeste-tejo', 'geocode_cache2.json')
UA = 'brutemaps-personal-gtfs/1.0 (personal non-official GTFS conversion; contact via github bquelhas)'

def nominatim(q):
    params = {
        'q': q, 'format': 'json', 'limit': 1, 'countrycodes': 'pt',
        'viewbox': '-9.7,40.3,-7.5,37.2', 'bounded': 1,
    }
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        arr = json.loads(r.read().decode())
    if not arr: return None
    x = arr[0]
    return {'lat': float(x['lat']), 'lon': float(x['lon']), 'display_name': x.get('display_name',''), 'source': 'Nominatim/OSM'}

def main():
    sc = json.load(open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'stop_coords.json')))
    cache = {}
    if os.path.exists(CACHE):
        try: cache = json.load(open(CACHE))
        except Exception: cache = {}
    todo = sorted({v['name'] for v in sc.values() if v['lat'] is None})
    print('unresolved names', len(todo), 'cached', len(cache), flush=True)
    for i, name in enumerate(todo):
        if name in cache: continue
        # clean qualifiers in parentheses not useful for geocoding? try full first
        res = None
        for q in [name, name.replace('(X)','').strip(), name + ', Portugal']:
            if not q: continue
            try:
                res = nominatim(q)
            except Exception as e:
                print('ERR', name, e, flush=True); res = None
                time.sleep(2)
            time.sleep(1.1)
            if res: break
        cache[name] = res
        if (i+1) % 20 == 0:
            json.dump(cache, open(CACHE, 'w'), ensure_ascii=False, indent=1)
            print('done', i+1, '/', len(todo), flush=True)
    json.dump(cache, open(CACHE, 'w'), ensure_ascii=False, indent=1)
    ok = sum(1 for k, v in cache.items() if v)
    print('finished', len(cache), 'ok', ok, flush=True)

if __name__ == '__main__': main()
