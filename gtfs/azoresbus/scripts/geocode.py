#!/usr/bin/env python3
"""Geocode AzoresBus stop localities via Nominatim (OSM), bounded to São Miguel.

Only locality-level / stop-name queries; results cached in data/geocode_cache.json.
"""
import json, os, re, sys, time, urllib.parse, urllib.request
from collections import Counter

UA = 'azoresbus-gtfs-personal/0.1 (unofficial personal GTFS; one-off geocoding)'
CACHE_PATH = 'data/geocode_cache.json'
VIEWBOX = '-25.95,37.95,-25.05,37.65'
BBOX = (37.65, 37.95, -25.95, -25.05)

ALIASES = {
    'P. Delgada': 'Ponta Delgada',
    'S. Roque': 'São Roque, Ponta Delgada',
    'Sto. António': 'Santo António, Ponta Delgada',
    'Sto. António Baixo': 'Santo António, Ponta Delgada',
    'Sto. António Cima': 'Santo António, Ponta Delgada',
    'Sto. António Nordestinho': 'Santo António de Nordestinho',
    'S. Vicente Ferreira': 'São Vicente Ferreira',
    'S. Brás': 'São Brás, Ribeira Grande',
    'S. Pedro Nordestinho': 'São Pedro de Nordestinho',
    'V. Franca do Campo': 'Vila Franca do Campo',
    'Sta. Bárbara': 'Santa Bárbara, Ribeira Grande',
    'Sta. Bárbara Baixo': 'Santa Bárbara, Ribeira Grande',
    'Sta. Bárbara Cima': 'Santa Bárbara, Ribeira Grande',
    'Remédios de Lagoa': 'Remédios, Lagoa',
    'Lomba de S. Pedro': 'Lomba de São Pedro',
    'Pópulo de Cima': 'Pópulo, Ponta Delgada',
    'Lomba da Cruz': 'Lomba da Cruz, Lomba da Fazenda, Nordeste',
    'Nordeste': 'Vila de Nordeste, Nordeste',
    'Vila do Nordeste': 'Vila de Nordeste, Nordeste',
    'Agriloja': 'Agriloja, Rabo de Peixe',
    'Gramas de Baixo': 'Gramas, Ribeirinha, Ribeira Grande',
    'Gramas de Cima': 'Gramas, Ribeirinha, Ribeira Grande',
    'João Bom Baixo': 'João Bom, Pilar da Bretanha, Ponta Delgada',
    'João Bom Cima': 'João Bom, Pilar da Bretanha, Ponta Delgada',
    'EBI de Arrifes': 'Arrifes, Ponta Delgada',
    'EBI Ribeira Grande': 'Ribeira Grande, Açores',
    'Picolar': 'Pico da Pedra, Ribeira Grande',
}


def load_cache():
    if os.path.exists(CACHE_PATH):
        return json.load(open(CACHE_PATH, encoding='utf-8'))
    return {}


def save_cache(c):
    json.dump(c, open(CACHE_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def nominatim(query, cache):
    if query in cache:
        return cache[query]
    params = {
        'q': query, 'format': 'jsonv2', 'limit': '5', 'countrycodes': 'pt',
        'accept-language': 'pt', 'viewbox': VIEWBOX, 'bounded': '1',
    }
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                res = json.load(r)
            cache[query] = res
            save_cache(cache)
            time.sleep(1.1)
            return res
        except Exception as e:
            print('ERR', query, e, file=sys.stderr)
            time.sleep(3)
    cache[query] = []
    save_cache(cache)
    return []


def in_bbox(x):
    try:
        lat, lon = float(x['lat']), float(x['lon'])
    except Exception:
        return False
    return BBOX[0] <= lat <= BBOX[1] and BBOX[2] <= lon <= BBOX[3]


def query_variants(name):
    q = ALIASES.get(name, name)
    return [f'{q}, Açores', f'{q}, São Miguel', q]


def geocode_all(stop_names):
    cache = load_cache()
    locs = sorted({n.split(' (')[0] if ' (' in n else n for n in stop_names})
    out = {}
    for name in locs:
        found = None
        for q in query_variants(name):
            res = nominatim(q, cache)
            good = [r for r in res if in_bbox(r)]
            if good:
                found = good[0]
                found = dict(found, query=q)
                break
        out[name] = found
        print(f'{name!r}: ' + (f"{found['display_name']} ({found['lat']},{found['lon']})" if found else 'NONE'), flush=True)
    return out


if __name__ == '__main__':
    d = json.load(open('data/timetables.json', encoding='utf-8'))
    stops = set()
    for doc in d['docs']:
        for s in doc['sections']:
            for st in s['stops']:
                stops.add(st['name'])
    out = geocode_all(stops)
    json.dump(out, open('data/locality_geocode.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
