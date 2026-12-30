#!/usr/bin/env python3
"""Geocode Transdev Beira Baixa stops missing from STePP/Mobicab/OSM stop lists.

Uses Nominatim (1 request/s, cached in raw/nominatim_cache.json). Collects up to
10 candidates inside the CIM Beira Baixa bounding box per unique base name.
"""
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'raw')
CACHE = os.path.join(RAW, 'nominatim_cache.json')
UA = 'brutemaps-data-gtfs/1.0 (personal research; contact bquelhas on GitHub)'


def norm(s, strip_x=False):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().upper()
    s = re.sub(r'\s+', ' ', s).strip().replace('’', "'")
    if strip_x:
        s = re.sub(r'\s*\(X\)\s*$', '', s).strip()
    return s


def main():
    parsed = json.load(open(os.path.join(RAW, 'transdev', 'parsed_schedules.json'), encoding='utf-8'))
    names = sorted({r['name'].strip() for doc in parsed['docs'] for s in doc['sections'] for r in s['rows']})
    sources = set()
    for f in ['stepp_op37.json', 'stepp_transdev_interior.json']:
        p = os.path.join(RAW, f)
        if os.path.exists(p):
            for s in json.load(open(p, encoding='utf-8'))['stops'].values():
                sources.add(norm(s['name']))
    for s in json.load(open(os.path.join(RAW, 'mobicab_stops.json'), encoding='utf-8')):
        sources.add(norm(s['name']))
    osm = json.load(open(os.path.join(RAW, 'osm_bus_stops_bb.json'), encoding='utf-8'))['elements']
    for e in osm:
        t = e.get('tags', {})
        if 'name' in t:
            sources.add(norm(t['name']))
    unmatched = [n for n in names if norm(n) not in sources and norm(n, True) not in sources]
    bases = sorted({re.sub(r'\s*\(X\)\s*$', '', n).strip() for n in unmatched})
    # clean suffixes used only to disambiguate arrival/departure
    clean_bases = []
    for b in bases:
        cb = re.sub(r'\s*\((Chegada|Partida)\)\s*$', '', b).strip()
        clean_bases.append((b, cb))
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    for i, (b, cb) in enumerate(clean_bases):
        key = cb
        if key in cache:
            continue
        q = cb.title() if cb.isupper() else cb
        url = ('https://nominatim.openstreetmap.org/search?' +
               urllib.parse.urlencode({
                   'q': q + ', Portugal', 'format': 'json', 'limit': 10,
                   'countrycodes': 'pt',
                   'viewbox': '-8.4,40.25,-6.7,39.35', 'bounded': 1,
               }))
        req = urllib.request.Request(url, headers={'User-Agent': UA})
        try:
            data = json.load(urllib.request.urlopen(req, timeout=30))
        except Exception as e:
            print('ERR', cb, e, file=sys.stderr)
            data = []
        # keep settlement/bus-stop/road features; prefer non-boundary when available
        res = []
        for r in data:
            try:
                lat, lon = float(r['lat']), float(r['lon'])
            except Exception:
                continue
            cls = r.get('class'); typ = r.get('type')
            res.append({'lat': lat, 'lon': lon, 'display': r.get('display_name', ''),
                        'class': cls, 'type': typ, 'importance': r.get('importance', 0)})
        cache[key] = res
        if (i + 1) % 10 == 0:
            print(f'{i+1}/{len(clean_bases)}', file=sys.stderr)
            json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        time.sleep(1.1)
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    missing = [cb for _, cb in clean_bases if not cache.get(cb)]
    print(f'unmatched names {len(unmatched)}, unique bases {len(bases)}, geocoded {len(clean_bases)-len(missing)}, missing {len(missing)}')
    for m in missing:
        print('MISSING', m)


if __name__ == '__main__':
    main()
