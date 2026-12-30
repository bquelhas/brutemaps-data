#!/usr/bin/env python3
"""Helpers for the Bitcliq timetable engine of the Rodoviária do Tejo/Oeste/Lezíria group."""
import csv, json, os, re, time, unicodedata, urllib.request, difflib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
BASE = 'https://rtejo-search-engine.bitcliq.com/JsonHandler.ashx'

def norm(s):
    s = unicodedata.normalize('NFKD', str(s))
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = s.upper().replace('–', '-').replace('—', '-')
    s = re.sub(r'[^A-Z0-9]+', ' ', s)
    return ' '.join(s.split())

def load_stops():
    return json.load(open(os.path.join(ROOT, 'raw', 'bitcliq', 'stops_master.json')))

class Matcher:
    def __init__(self):
        self.stops = load_stops()
        self.eng = {c: norm(n) for c, n in self.stops.items()}
        self.by_name = {}
        for c, e in self.eng.items():
            self.by_name.setdefault(e, []).append(c)
        self.toks = {c: e.split() for c, e in self.eng.items()}

    def candidates(self, name, fuzzy=True, maxn=6):
        nn = norm(name)
        if not nn: return []
        if nn in self.by_name:
            return list(self.by_name[nn])
        toks = nn.split(); best = []
        for c, et in self.toks.items():
            if not et or len(et) > len(toks): continue
            for i in range(len(toks) - len(et) + 1):
                if toks[i:i+len(et)] == et:
                    best.append((len(et), c)); break
        if best:
            mx = max(x[0] for x in best)
            cs = sorted(set(c for l, c in best if l == mx))
            if cs: return cs[:maxn]
        if fuzzy:
            cand = difflib.get_close_matches(nn, list(self.by_name), n=1, cutoff=0.86)
            if cand:
                return list(self.by_name[cand[0]])[:maxn]
        return []

    def one(self, name):
        cs = self.candidates(name)
        return cs[0] if len(cs) == 1 else None

def get_raw(path, params, timeout=90, retries=3):
    q = '&'.join(f'{k}={v}' for k, v in params.items())
    url = BASE + '?' + q
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            r = urllib.request.urlopen(req, timeout=timeout)
            d = r.read().decode('utf-8-sig').strip()
            if d.startswith('('): d = d[1:]
            if d.endswith(');'): d = d[:-2]
            return d
        except Exception:
            if attempt == retries - 1: raise
            time.sleep(2 * (attempt + 1))

def search_pair(o, d, timeout=90):
    d0 = get_raw(None, {'t':'s','s':'rt','o':o,'d':d,'dt':''}, timeout=timeout)
    return json.loads(d0) if d0 else []

def intermediates(o, d, c, timeout=90):
    d0 = get_raw(None, {'t':'i','s':'rt','o':o,'d':d,'c':c}, timeout=timeout)
    try:
        v = json.loads(d0)
        return v if isinstance(v, str) else ''
    except Exception:
        return d0 if isinstance(d0, str) else ''
