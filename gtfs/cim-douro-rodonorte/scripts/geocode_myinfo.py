#!/usr/bin/env python3
"""Geocode myinfo/Rodonorte stop labels using existing GTFS/OSM gazetteers
and Nominatim (OSM) with cache."""
import csv, glob, io, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(ROOT))  # repo root (gtfs/<feed>/scripts -> repo)
sys.path.insert(0, HERE)
import myinfo

CACHE = os.path.join(ROOT, 'raw', 'geocode_cache.json')
UA = 'brutemaps-data personal non-official GTFS research (https://github.com/bquelhas/brutemaps-data)'
VIEWBOX = '-8.6,42.3,-5.9,40.0'  # lon_min, lat_max, lon_max, lat_min (Norte/Douro/Trás-os-Montes)

def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'\([^)]*\)', '', s)
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return ' '.join(s.split())

def clean_variants(label):
    v = []
    # expand common abbreviations
    s = label.strip()
    repl = {
        r'^S\.\s*': 'São ', r'^STA\s+': 'Santa ', r'^STO\s+': 'Santo ', r'^QTA\s+': 'Quinta ',
        r'\bS\.\s*': 'São ', r'\bSTA\s+': 'Santa ', r'\bSTO\s+': 'Santo ', r'\bQTA\s+': 'Quinta ',
        r'\bEST\.\s*': '', r'\bEST$': '',
    }
    for pat, rep in repl.items():
        s = re.sub(pat, rep, s)
    s = re.sub(r'\s*\([^)]*\)\s*', ' ', s)
    s = re.sub(r'\s+X\s*$', '', s)
    s = ' '.join(s.split()).strip(' -,')
    v.append(s)
    v.append(re.sub(r'\bX\b', '', s).strip())
    base0 = re.sub(r'\s*\([^)]*\)\s*', ' ', label).strip()
    base0 = re.sub(r'\s+X\s*$', '', base0).strip()
    v.append(base0)
    out = []
    for x in v:
        x = ' '.join(x.split())
        if x and x not in out: out.append(x)
    return out

def build_gazetteer():
    cand = {}
    def add(key, lat, lon, src):
        if not key: return
        cand.setdefault(key, []).append((lat, lon, src))
    # existing GTFS feeds in repo
    for zf in sorted(glob.glob(os.path.join(REPO, 'gtfs', '*', '*.zip'))):
        try: z = zipfile.ZipFile(zf)
        except Exception: continue
        if 'stops.txt' not in z.namelist(): continue
        for r in csv.DictReader(io.StringIO(z.read('stops.txt').decode('utf-8-sig'))):
            k = norm(r.get('stop_name', ''))
            if not k: continue
            try: add(k, float(r['stop_lat']), float(r['stop_lon']), os.path.basename(zf))
            except Exception: pass
    # transdev raw caches + osm_places if present (research artifacts)
    for f in ['/tmp/opencode/transdev_raw/geocode_nominatim_cache.json',
              '/tmp/opencode/transdev_raw/geocode_photon_cache.json']:
        if os.path.exists(f):
            for k, v in json.load(open(f)).items():
                if isinstance(v, dict) and v.get('lat') is not None and v.get('lon') is not None:
                    try: add(norm(k), float(v['lat']), float(v['lon']), os.path.basename(f))
                    except Exception: pass
    f = '/tmp/opencode/transdev_raw/osm_places.json'
    if os.path.exists(f):
        for e in json.load(open(f)).get('elements', []):
            t = e.get('tags', {})
            name = t.get('name'); lat = e.get('lat'); lon = e.get('lon')
            if not name or lat is None or lon is None: continue
            if t.get('place') in ('hamlet', 'village', 'town', 'city', 'isolated_dwelling', 'locality', 'suburb', 'neighbourhood'):
                add(norm(name), float(lat), float(lon), 'osm_places')
    # resolve unique / close candidates
    gaz = {}
    for k, arr in cand.items():
        # cluster within ~5 km; if one dominant cluster use centroid; else ambiguous
        lat0, lon0, _ = arr[0]
        cluster = [x for x in arr if abs(x[0] - lat0) < 0.05 and abs(x[1] - lon0) < 0.06]
        other = [x for x in arr if x not in cluster[:len(cluster)]]
        # recompute other properly by distance
        other = [x for x in arr if not (abs(x[0] - lat0) < 0.05 and abs(x[1] - lon0) < 0.06)]
        if not other:
            gaz[k] = (sum(x[0] for x in cluster) / len(cluster), sum(x[1] for x in cluster) / len(cluster), cluster[0][2])
        else:
            gaz[k] = None  # ambiguous
    return gaz

def nominatim(q):
    params = {'format': 'json', 'limit': 1, 'countrycodes': 'pt',
              'viewbox': VIEWBOX, 'bounded': 1, 'q': q + ', Portugal'}
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'pt-PT,pt;q=0.9'})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    if not data:
        return None
    x = data[0]
    return {'lat': float(x['lat']), 'lon': float(x['lon']),
            'display_name': x.get('display_name'), 'source': 'Nominatim/OSM', 'query': q}

def collect_stops(pages_dir):
    stops = set()
    for fn in glob.glob(os.path.join(pages_dir, '*.html')):
        txt = open(fn, encoding='utf-8', errors='ignore').read()
        if 'tableWeekDays' not in txt: continue
        p = myinfo.parse_page(fn)
        if not p: continue
        for tb in p['tables']:
            for t in tb['trips']:
                for s, _ in t['stops']:
                    stops.add(s)
    return sorted(stops)

def main():
    pages_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'raw', 'pages')
    cache = {}
    if os.path.exists(CACHE):
        cache = json.load(open(CACHE, encoding='utf-8'))
    gaz = build_gazetteer()
    stops = collect_stops(pages_dir)
    print('stops', len(stops), flush=True)
    for i, lab in enumerate(stops):
        if lab in cache and cache[lab]:
            continue
        hit = None
        # exact gazetteer
        k = norm(lab)
        g = gaz.get(k)
        if g:
            hit = {'lat': g[0], 'lon': g[1], 'source': 'gazetteer:' + str(g[2]), 'query': k}
        else:
            # cleaned variants
            for var in clean_variants(lab):
                gv = gaz.get(norm(var))
                if gv:
                    hit = {'lat': gv[0], 'lon': gv[1], 'source': 'gazetteer_approx:' + str(gv[2]), 'query': var}
                    break
        if not hit:
            # Nominatim query using first cleaned variant
            for var in clean_variants(lab)[:2]:
                try:
                    res = nominatim(var)
                except Exception as e:
                    print('ERR', lab, e, flush=True)
                    res = None
                if res:
                    hit = res
                    break
                time.sleep(1.1)
        cache[lab] = hit
        print(f'{i+1}/{len(stops)} {lab} -> {hit and (round(hit["lat"],4), round(hit["lon"],4), hit.get("source"))}', flush=True)
        json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        if hit is None or hit.get('source', '').startswith('gazetteer'):
            pass
        time.sleep(1.1 if hit and hit.get('source') == 'Nominatim/OSM' else 0.05)
    missing = [x for x in stops if not cache.get(x)]
    print('DONE missing', len(missing), missing)

if __name__ == '__main__':
    main()
