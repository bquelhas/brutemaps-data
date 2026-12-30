#!/usr/bin/env python3
"""Retry empty Nominatim cache entries slowly (3 s) with 629 backoff."""
import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, 'raw')
CACHE = os.path.join(RAW, 'nominatim_cache.json')
UA = 'brutemaps-data-gtfs/1.0 (personal research; contact bquelhas on GitHub)'


def query(q, bounded=True):
    params = {'q': q + ', Portugal', 'format': 'json', 'limit': 10, 'countrycodes': 'pt'}
    if bounded:
        params.update({'viewbox': '-8.4,40.25,-6.7,39.35', 'bounded': 1})
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    for attempt in range(4):
        try:
            data = json.load(urllib.request.urlopen(req, timeout=40))
            res = []
            for r in data:
                try:
                    res.append({'lat': float(r['lat']), 'lon': float(r['lon']),
                                'display': r.get('display_name', ''),
                                'class': r.get('class'), 'type': r.get('type'),
                                'importance': r.get('importance', 0)})
                except Exception:
                    pass
            return res
        except Exception as e:
            print('retry', q, e, file=sys.stderr)
            time.sleep(8 + 4 * attempt)
    return None  # failure, do not overwrite as empty


def main():
    cache = json.load(open(CACHE, encoding='utf-8'))
    keys = [k for k, v in cache.items() if not v]
    print('empty keys', len(keys))
    for i, k in enumerate(keys):
        q = k.title() if k.isupper() else k
        res = query(q, bounded=True)
        if (not res):
            res2 = query(q, bounded=False)
            if res2:
                res = res2
        if res is not None:
            cache[k] = res
        time.sleep(3.0)
        if (i + 1) % 5 == 0:
            json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(i + 1, '/', len(keys), file=sys.stderr)
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    still = [k for k, v in cache.items() if not v]
    print('still empty', len(still))
    for k in still:
        print('EMPTY', k)


if __name__ == '__main__':
    main()
