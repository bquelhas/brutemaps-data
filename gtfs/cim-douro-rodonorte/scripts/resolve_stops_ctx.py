#!/usr/bin/env python3
"""Resolve myinfo stop labels to coordinates using route context.

Candidates come from OSM place nodes (Douro/Trás-os-Montes extract) and
existing GTFS feed stops in the region. The route's title/known corridor gives
an anchor; the candidate nearest the anchor and inside the corridor radius is
chosen (instead of unconstrained Nominatim matches for ambiguous toponyms).
Unresolved labels require manual/Tight Nominatim resolution and are listed.
"""
import csv, glob, io, json, math, os, re, sys, unicodedata, zipfile
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(ROOT))

# route -> (anchor lat, lon, radius km)
REGIONS = {
    'C_Moncorvo2': (41.173, -7.049, 25),
    'C_Moncorvo7': (41.173, -7.049, 25),
    'C_106': (41.277, -7.475, 24),
    'C_126': (41.277, -7.475, 24),
    'C_1000': (41.230, -7.770, 38),
    'C_1028': (41.235, -7.510, 26),
    'C_1030': (41.390, -7.400, 24),
    'C_1034': (41.420, -7.460, 24),
    'C_1036': (41.360, -7.610, 30),
    'C_1055': (41.310, -7.520, 24),
    'C_1085': (41.310, -7.530, 22),
    'C_1088': (41.240, -7.450, 26),
    'C_3003': (41.780, -6.840, 32),
    'C_3004': (41.780, -6.660, 32),
    'C_3005': (41.860, -6.660, 36),
    'C_3007': (41.710, -6.730, 36),
    'C_3008': (41.690, -6.740, 34),
    'C_3010': (41.720, -6.820, 34),
    'C_3030': (41.770, -6.730, 34),
    'C_4017': (41.170, -7.120, 30),
    'C_4019': (41.260, -7.620, 34),
    'C_4022': (41.260, -7.570, 22),
    'C_4023': (41.240, -7.560, 24),
    'C_4024': (41.290, -7.660, 32),
    'C_5000': (41.190, -7.060, 26),
    'C_5003': (41.140, -6.770, 26),
    'C_5005': (41.100, -6.880, 26),
    'C_5019': (41.190, -7.000, 26),
    'C_6002': (41.220, -7.330, 24),
    'C_6003': (41.280, -7.310, 24),
    'C_6004': (41.220, -7.310, 24),
    'C_6005': (41.240, -7.300, 24),
    'C_6006': (41.230, -7.280, 28),
    'C_6009': (41.250, -7.280, 24),
    'C_6016': (41.230, -7.300, 24),
}

def hav(a, b):
    lat1, lon1 = a; lat2, lon2 = b
    R = 6371.0
    p = math.radians(lat1); q = math.radians(lat2)
    dp = math.radians(lat2 - lat1); dl = math.radians(lon2 - lon1)
    x = math.sin(dp/2)**2 + math.cos(p)*math.cos(q)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(x))

def norm(s, expand=True):
    s = s.strip()
    if expand:
        s = re.sub(r'\bS\.\s*', 'Sao ', s)
        s = re.sub(r'\bSTA\s+', 'Santa ', s)
        s = re.sub(r'\bSTO\s+', 'Santo ', s)
        s = re.sub(r'\bQTA\s+', 'Quinta ', s)
        s = re.sub(r'\bS\.\s*$', 'Sao', s)
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'\([^)]*\)', ' ', s)
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return ' '.join(s.split())

def variants(label):
    out = []
    def add(s):
        n = norm(s)
        if n and n not in out:
            out.append(n)
    add(label)
    s = label
    # strip parenthetical
    add(re.sub(r'\([^)]*\)', ' ', s))
    # strip X/EST suffix
    add(re.sub(r'\s+X\s*$', '', s, flags=re.I))
    add(re.sub(r'\bEST\.?\s*$', '', s, flags=re.I))
    s2 = re.sub(r'\([^)]*\)', ' ', label)
    s2 = re.sub(r'\s+X\s*$', '', s2, flags=re.I)
    s2 = re.sub(r'\bEST\.?\s*$', '', s2, flags=re.I)
    add(s2)
    add(s2.replace('S.', 'Sao').replace('STA ', 'Santa ').replace('STO ', 'Santo ').replace('QTA ', 'Quinta '))
    return out

def load_osm_candidates():
    cand = defaultdict(list)
    seen = set()
    files = ['/tmp/opencode/transdev_raw/osm_places.json',
             '/tmp/opencode/investiga-douro-tejo/raw/rodonorte/osm_places_ne.json']
    for f in files:
        if not os.path.exists(f):
            continue
        d = json.load(open(f))
        for e in d.get('elements', []):
            t = e.get('tags', {})
            names = []
            for k in ('name', 'name:pt', 'alt_name', 'old_name', 'loc_name'):
                v = t.get(k)
                if v:
                    names.extend([x.strip() for x in v.split(';') if x.strip()])
            if not names:
                continue
            lat = e.get('lat'); lon = e.get('lon')
            if lat is None or lon is None:
                c = e.get('center', {})
                lat = c.get('lat'); lon = c.get('lon')
            if lat is None or lon is None:
                continue
            lat = float(lat); lon = float(lon)
            key = (round(lat, 5), round(lon, 5))
            if key in seen:
                continue
            seen.add(key)
            for nm in names:
                cand[norm(nm)].append((lat, lon, 'osm_places:' + str(t.get('place') or ''), nm))
    # existing GTFS stops (all feeds) as additional candidates
    for zf in sorted(glob.glob(os.path.join(REPO, 'gtfs', '*', '*.zip'))):
        try:
            z = zipfile.ZipFile(zf)
        except Exception:
            continue
        if 'stops.txt' not in z.namelist():
            continue
        try:
            rows = csv.DictReader(io.StringIO(z.read('stops.txt').decode('utf-8-sig')))
        except Exception:
            continue
        base = os.path.basename(zf)
        for r in rows:
            name = r.get('stop_name', '')
            if not name:
                continue
            try:
                lat = float(r['stop_lat']); lon = float(r['stop_lon'])
            except Exception:
                continue
            # keep only broad Douro/NE window
            if not (40.6 <= lat <= 42.3 and -8.8 <= lon <= -5.8):
                continue
            cand[norm(name)].append((lat, lon, 'gtfs:' + base, name))
    return cand

def load_stop_routes():
    sys.path.insert(0, HERE)
    import myinfo
    pdir = os.path.join(ROOT, 'raw', 'pages')
    stoproutes = defaultdict(set)
    routes = {}
    for fn in sorted(os.listdir(pdir)):
        m = re.match(r'^(.+)_(base|ret)\.html$', fn)
        if not m:
            continue
        code = m.group(1)
        p = myinfo.parse_page(os.path.join(pdir, fn))
        if not p:
            continue
        routes.setdefault(code, set()).add(p['name'])
        for tb in p['tables']:
            for tr in tb['trips']:
                for lab, _ in tr['stops']:
                    stoproutes[lab].add(code)
    return stoproutes, routes

def main():
    cand = load_osm_candidates()
    stoproutes, routes = load_stop_routes()
    old = {}
    oldp = os.path.join(ROOT, 'raw', 'geocode_cache.json')
    if os.path.exists(oldp):
        old = json.load(open(oldp, encoding='utf-8'))
    out = {}
    unresolved = []
    for lab in sorted(stoproutes):
        codes = sorted(stoproutes[lab] & set(REGIONS))
        cands = []
        # gather candidates from all label variants
        seen = set()
        for v in variants(lab):
            for lat, lon, src, nm in cand.get(v, []):
                key = (round(lat, 4), round(lon, 4))
                if key in seen:
                    continue
                seen.add(key)
                cands.append((lat, lon, src, nm, v))
        best = None
        if codes and cands:
            scored = []
            for lat, lon, src, nm, v in cands:
                dmin = None; rmin = None
                for c in codes:
                    al, ao, r = REGIONS[c]
                    d = hav((al, ao), (lat, lon))
                    if d <= r + 5:
                        if dmin is None or d < dmin:
                            dmin = d; rmin = r
                if dmin is not None:
                    # prefer exact full normalized label, then closer to anchor, then OSM place types
                    scored.append((dmin, 0 if v == norm(lab) else 1, lat, lon, src, nm, v))
            if scored:
                scored.sort()
                dmin, _, lat, lon, src, nm, v = scored[0]
                best = {'lat': round(lat, 6), 'lon': round(lon, 6),
                        'source': 'ctx_' + src if not src.startswith('gtfs') else src,
                        'query': nm, 'variant': v, 'dist_anchor_km': round(dmin, 2),
                        'routes': codes}
        if best:
            out[lab] = best
        else:
            unresolved.append(lab)
            # keep old as provisional for audit, flagged
            if lab in old and old[lab]:
                o = dict(old[lab]); o['source'] = 'UNRESOLVED_old:' + str(o.get('source'))
                out[lab] = o
            else:
                out[lab] = None
    json.dump(out, open(os.path.join(ROOT, 'raw', 'geocode_cache_v2.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('resolved', sum(1 for v in out.values() if v and not str(v.get('source','')).startswith('UNRESOLVED')), 'unresolved', len(unresolved))
    for lab in unresolved:
        print('UNRESOLVED', lab, sorted(stoproutes[lab]), 'old', (old.get(lab) or {}).get('source'), (old.get(lab) or {}).get('lat'), (old.get(lab) or {}).get('lon'))

if __name__ == '__main__':
    main()
