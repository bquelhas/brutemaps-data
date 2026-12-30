#!/usr/bin/env python3
"""Third-pass plan: complete directions and service patterns:
- reverse of every CIMLT/manual/sample pair
- all STePP service endpoint pairs (both senses) not yet queried, for target operators
- reverse of pairs that discovered any target row
"""
import csv, json, os, re, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import Matcher, norm, ROOT

M = Matcher()
STOPS = M.stops
ALLN = {c: norm(n) for c, n in STOPS.items()}
TOK = {c: e.split() for c, e in ALLN.items()}
BYN = M.by_name

def broad_candidates(name, maxn=4):
    nn = norm(name)
    if not nn: return []
    if nn in BYN: return list(BYN[nn])[:maxn]
    toks = nn.split()
    scored = {}
    for c, et in TOK.items():
        ce = 0
        if len(et) <= len(toks):
            for i in range(len(toks)-len(et)+1):
                if toks[i:i+len(et)] == et: ce = len(et); break
        cn = 0
        if len(toks) <= len(et):
            for i in range(len(et)-len(toks)+1):
                if et[i:i+len(toks)] == toks: cn = len(toks); break
        if ce: scored[c] = 10 + ce
        elif cn: scored[c] = 5 + cn
    if scored:
        return [c for c, _ in sorted(scored.items(), key=lambda x: (-x[1], x[0]))[:maxn]]
    return []

def main():
    existing = set()
    plans = {}
    for fn in ['query_plan.json', 'query_plan2.json']:
        p = os.path.join(ROOT, 'raw', 'oeste-tejo', fn)
        if os.path.exists(p):
            pl = json.load(open(p)); plans[fn] = pl
            existing |= set(pl.get('pairs', {}))
    # also pairs already fetched (redundant)
    for fn in ['search_pairs.json', 'search_pairs2.json']:
        p = os.path.join(ROOT, 'raw', 'bitcliq', fn)
        if os.path.exists(p):
            existing |= set(json.load(open(p)))
    newpairs = {}
    def add(key, ref):
        if key in existing or key in newpairs: return False
        a, b = key.split('-')
        if a == b: return False
        newpairs[key] = {'o': a, 'd': b, 'refs': [ref]}
        return True

    # 1) reverse of CIMLT/manual/sample refs
    for fn, pl in plans.items():
        for k, v in pl.get('pairs', {}).items():
            if any(r.get('src') in ('cimlt', 'cimlt2', 'cimlt2_circ', 'cimlt2_tok', 'manual', 'sample') for r in v.get('refs', [])):
                o, d = k.split('-')
                add(f'{d}-{o}', {'ag': 'REV', 'line': '', 'src': 'reverse', 'of': k})

    # 2) all STePP service endpoints for target operators
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'raw', 'stepp', 'paragens_relevant.csv'), encoding='utf-8-sig')))
    for opid, ag in [('34', 'RDO'), ('102', 'RT'), ('1033', 'RLZ')]:
        rs = [r for r in rows if r['id_operador'] == opid]
        seqs = defaultdict(list)
        for r in rs: seqs[(r['id_servico'], r['id_sentido'])].append(r)
        for (sid, sentido), v in sorted(seqs.items()):
            v = sorted(v, key=lambda r: int(r['ordem']))
            line = v[0]['servico']
            ca = broad_candidates(v[0]['designacao']); cb = broad_candidates(v[-1]['designacao'])
            if ca and cb:
                for a in ca[:2]:
                    for b in cb[:2]:
                        if a != b:
                            add(f'{a}-{b}', {'ag': ag, 'line': line, 'src': 'stepp3', 'svc': sid, 'sentido': sentido})
                            add(f'{b}-{a}', {'ag': ag, 'line': line, 'src': 'stepp3_rev', 'svc': sid, 'sentido': sentido})
            else:
                # interior mapped stops
                cand = [broad_candidates(r['designacao']) for r in v]
                idx = [i for i, cs in enumerate(cand) if cs]
                if len(idx) >= 2:
                    for a in cand[idx[0]][:2]:
                        for b in cand[idx[-1]][:2]:
                            if a != b:
                                add(f'{a}-{b}', {'ag': ag, 'line': line, 'src': 'stepp3_int', 'svc': sid, 'sentido': sentido})
                                add(f'{b}-{a}', {'ag': ag, 'line': line, 'src': 'stepp3_int_rev', 'svc': sid, 'sentido': sentido})

    # 3) reverse of every pair that returned a target row in search results so far
    targets = {'RDO','RV','RA','RR','RZ','RL','RE','RCS','RT'}
    for fn in ['search_pairs.json', 'search_pairs2.json']:
        p = os.path.join(ROOT, 'raw', 'bitcliq', fn)
        if not os.path.exists(p): continue
        sp = json.load(open(p))
        for k, arr in sp.items():
            if not isinstance(arr, list) or not arr: continue
            if any(x.get('OperatorCode') in targets for x in arr):
                o, d = k.split('-')
                add(f'{d}-{o}', {'ag': 'REV', 'line': '', 'src': 'reverse_result', 'of': k})

    json.dump({'pairs': newpairs}, open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'query_plan3.json'), 'w'), ensure_ascii=False, indent=1)
    from collections import Counter
    c = Counter()
    for v in newpairs.values():
        for r in v['refs']: c[r['src']] += 1
    print('new pairs pass3', len(newpairs), dict(c))

if __name__ == '__main__': main()
