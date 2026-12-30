#!/usr/bin/env python3
"""Resolve coordinates for all stop names used in trips (endpoints + intermediates),
using STePP 2024 coordinates matched by normalized names/tokens, then optional geocode cache."""
import json, math, os, re, sys, difflib
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import norm, ROOT, Matcher

STOPWORDS = {'DE','DA','DO','DAS','DOS','E','A','O','AS','OS','VIA','P','PARA','S','J','EX','SAO','SANTO','SANTA','X'}

def parse_intermediates(s):
    """Return list of (time_str, name) from engine t=i response string."""
    out = []
    if not s: return out
    for part in s.split('|'):
        part = part.strip()
        if not part: continue
        m = re.match(r'^(\d{1,2}:\d{2})\s+(.+)$', part)
        if m:
            out.append((m.group(1), m.group(2).strip()))
    return out

def load_trips(directory=None):
    """Return list of dicts with op, row, c, o, d, dep, arr, freq, period, stops list of (time, name)."""
    directory = directory or ROOT
    tasks = json.load(open(os.path.join(directory, 'raw', 'oeste-tejo', 'circ_tasks.json')))['tasks']
    synth = os.path.join(directory, 'raw', 'bitcliq', 'intermediates_synth.json')
    inter_path = synth if os.path.exists(synth) else os.path.join(directory, 'raw', 'bitcliq', 'intermediates.json')
    inter = json.load(open(inter_path))
    stops = json.load(open(os.path.join(directory, 'raw', 'stops_master.json'))) if os.path.exists(os.path.join(directory,'raw','stops_master.json')) else json.load(open(os.path.join(directory, 'raw', 'bitcliq', 'stops_master.json')))
    trips = []
    for tk, t in tasks.items():
        if tk not in inter: continue
        s = inter[tk]
        seq = [(t['dep'], stops.get(t['o'], t['o'])),]
        for tm, nm in parse_intermediates(s):
            seq.append((tm, nm))
        seq.append((t['arr'], stops.get(t['d'], t['d'])))
        trips.append({**t, 'key': tk, 'stops': seq})
    return trips

class CoordResolver:
    def __init__(self, directory=None):
        self.dir = directory or ROOT
        raw = json.load(open(os.path.join(self.dir, 'raw', 'oeste-tejo', 'stepp_stopcoords.json')))
        # normalized name -> list of points (dedup)
        self.table = {}
        for k, pts in raw.items():
            seen = set(); lst = []
            for p in pts:
                key = (round(p['lat'], 5), round(p['lon'], 5))
                if key in seen: continue
                seen.add(key); lst.append((p['lat'], p['lon']))
            if lst: self.table[k] = lst
        self.table_names = list(self.table.keys())
        self.index = defaultdict(set)
        for name in self.table_names:
            for tok in name.split(): self.index[tok].add(name)
        self.name_toks = {n: set(n.split()) for n in self.table_names}
        self.cache_path = os.path.join(self.dir, 'raw', 'oeste-tejo', 'geocode_cache2.json')
        self.geocache = {}
        if os.path.exists(self.cache_path):
            try: self.geocache = json.load(open(self.cache_path))
            except Exception: self.geocache = {}

    def candidates_for(self, name):
        key = norm(name)
        pts = []
        BBOX = (38.4, -9.6, 40.0, -7.6)  # Oeste / Tejo / Lezíria region
        def inbbox(p):
            return BBOX[0] <= p[0] <= BBOX[2] and BBOX[1] <= p[1] <= BBOX[3]
        def add_points(lst):
            for p in lst:
                if inbbox(p) and p not in pts: pts.append(p)
        if key in self.table:
            add_points(self.table[key])
        # token search
        toks = [t for t in key.split() if t not in STOPWORDS]
        strong = key.split()
        cand_names = set()
        for t in strong:
            if t in self.index and len(self.index[t]) <= 400:
                cand_names |= self.index[t]
        if not cand_names and toks:
            for t in toks:
                if t in self.index and len(self.index[t]) <= 400:
                    cand_names |= self.index[t]
        scored = []
        kt = set(strong)
        for n in cand_names:
            nt = self.name_toks[n]
            if not nt: continue
            # containment
            if len(strong) >= len(nt) and any(strong[i:i+len(nt)] == n.split() for i in range(len(strong)-len(nt)+1)):
                score = 100 + len(nt)*5 - (len(strong)-len(nt))
            elif len(nt) >= len(strong) and any(n.split()[i:i+len(strong)] == strong for i in range(len(nt)-len(strong)+1)):
                score = 80 + len(strong)*5 - (len(nt)-len(strong))
            else:
                a = kt - STOPWORDS
                b = nt - STOPWORDS
                if not a or not b: continue
                if not (a <= b or b <= a): continue
                inter = len(a & b)
                score = 20 + 10*inter - 2*abs(len(a)-len(b))
            scored.append((score, len(self.table[n]), n))
        if not scored and key:
            cand = difflib.get_close_matches(key, self.table_names, n=3, cutoff=0.82)
            for c in cand: scored.append((10, 0, c))
        scored.sort(key=lambda x: (-x[0], x[1], x[2]))
        for score, _, n in scored[:6]:
            add_points(self.table[n])
        # geocode cache fallback
        if not pts:
            for ck in (name, name.strip(), key):
                if ck in self.geocache:
                    g = self.geocache[ck]
                    if g and g.get('lat') and g.get('lon'):
                        p = (float(g['lat']), float(g['lon']))
                        if inbbox(p):
                            add_points([p]); break
        return pts

    def resolve(self, trips):
        # collect stop keys/names and candidate lists
        stop_names = {}
        occurrences = defaultdict(list)  # key -> list of (trip_idx, pos)
        all_keys = set()
        for ti, tr in enumerate(trips):
            for pos, (tm, nm) in enumerate(tr['stops']):
                k = norm(nm)
                if not k: continue
                all_keys.add(k)
                stop_names.setdefault(k, nm.strip())
                occurrences[k].append((ti, pos))
        cands = {}
        unresolved = []
        for k in sorted(all_keys):
            c = self.candidates_for(stop_names[k])
            if c: cands[k] = c
            else:
                unresolved.append(k)
        # fixed if single point or candidates clustered within 1.5 km
        def maxdist(lst):
            if len(lst) < 2: return 0.0
            lat0 = sum(p[0] for p in lst)/len(lst); lon0 = sum(p[1] for p in lst)/len(lst)
            return max(haversine(lat0, lon0, p[0], p[1]) for p in lst)
        final = {}
        ambiguous = {}
        for k, c in cands.items():
            if len(c) == 1 or maxdist(c) < 1.5:
                final[k] = c[0]
            else:
                ambiguous[k] = c
        # contextual pass for ambiguous
        votes = defaultdict(Counter)
        for ti, tr in enumerate(trips):
            keys = [norm(nm) for _, nm in tr['stops']]
            # first pass assign using fixed neighbors
            for pos, k in enumerate(keys):
                if k in final:
                    votes[k][final[k]] += 1
                elif k in ambiguous:
                    # nearest fixed/assigned neighbor
                    neigh = []
                    for j in range(pos-1, -1, -1):
                        if keys[j] in final: neigh.append(final[keys[j]]); break
                    for j in range(pos+1, len(keys)):
                        if keys[j] in final: neigh.append(final[keys[j]]); break
                    if neigh:
                        best = min(ambiguous[k], key=lambda p: min(haversine(p[0],p[1],q[0],q[1]) for q in neigh))
                        votes[k][best] += 1
        for k, c in ambiguous.items():
            if votes[k]:
                final[k] = votes[k].most_common(1)[0][0]
            else:
                final[k] = c[0]
        # unresolved -> record; caller can geocode and rerun
        out = {}
        for k in all_keys:
            nm = stop_names[k]
            if k in final:
                lat, lon = final[k]
                out[k] = {'name': nm, 'lat': round(lat,6), 'lon': round(lon,6), 'source': 'STePP/Nominatim', 'candidates': len(cands.get(k,[]))}
            else:
                out[k] = {'name': nm, 'lat': None, 'lon': None, 'source': 'unresolved', 'candidates': 0}
        return out, unresolved

def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2-lat1); dl = math.radians(lon2-lon1)
    a = math.sin(dphi/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(min(1, math.sqrt(a)))

if __name__ == '__main__':
    trips = load_trips()
    print('trips', len(trips), 'stops total', sum(len(t['stops']) for t in trips))
    r = CoordResolver()
    out, unresolved = r.resolve(trips)
    json.dump(out, open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'stop_coords.json'), 'w'), ensure_ascii=False, indent=1)
    print('stop keys', len(out), 'resolved', sum(1 for v in out.values() if v['lat'] is not None), 'unresolved', len(unresolved))
    print('unresolved sample', unresolved[:50])
