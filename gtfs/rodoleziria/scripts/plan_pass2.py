#!/usr/bin/env python3
"""Second-pass candidate pair planner for lines not yet discovered in search_pairs.json.
Uses relaxed name matching (no adjacency requirement) over STePP 2024 and CIMLT 2025 lists."""
import csv, json, os, re, sys, random, difflib
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import Matcher, norm, ROOT

M = Matcher()
STOPS = M.stops
ALLN = {c: norm(n) for c, n in STOPS.items()}
TOK = {c: e.split() for c, e in ALLN.items()}
BYN = M.by_name
STOPWORDS = {'DE','DA','DO','DAS','DOS','E','A','O','AS','OS','VIA','P','PARA','S','J','EX','SAO','SANTO','SANTA','ESCOLA','X'}

def broad_candidates(name, maxn=8):
    nn = norm(name)
    if not nn: return []
    if nn in BYN: return list(BYN[nn])
    toks = nn.split()
    scored = {}
    for c, et in TOK.items():
        if not et: continue
        # engine tokens contained in name tokens
        contained_eng = 0
        if len(et) <= len(toks):
            for i in range(len(toks) - len(et) + 1):
                if toks[i:i+len(et)] == et:
                    contained_eng = len(et); break
        # name tokens contained in engine tokens
        contained_name = 0
        if len(toks) <= len(et):
            for i in range(len(et) - len(toks) + 1):
                if et[i:i+len(toks)] == toks:
                    contained_name = len(toks); break
        # token overlap (ignoring stopwords)
        a = set(t for t in toks if t not in STOPWORDS)
        b = set(t for t in et if t not in STOPWORDS)
        ov = len(a & b)
        if contained_eng:
            score = 100 + contained_eng * 10 - (len(et) - contained_eng) * 0.1
        elif contained_name:
            score = 80 + contained_name * 10 - (len(toks) - contained_name) * 0.1
        elif a and b and ov >= max(1, min(len(a), len(b)) - 1) and ov >= 1:
            score = 40 + 10 * ov - 0.5 * abs(len(a) - len(b))
        else:
            continue
        scored[c] = score
    if scored:
        return [c for c, _ in sorted(scored.items(), key=lambda x: (-x[1], x[0]))[:maxn]]
    cand = difflib.get_close_matches(nn, list(BYN), n=1, cutoff=0.78)
    if cand: return list(BYN[cand[0]])[:maxn]
    return []

def pair_keys(cs):
    """list of (a,b) with a!=b, limited"""
    out = []
    for a in cs[0][:3]:
        for b in cs[1][:3]:
            if a != b: out.append((a, b))
    return out[:4]

def main():
    plan1 = json.load(open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'query_plan.json')))
    sp = json.load(open(os.path.join(ROOT, 'raw', 'bitcliq', 'search_pairs.json')))
    existing = set(plan1['pairs'])
    discovered_rows = set()
    discovered_by_op = defaultdict(set)
    for k, arr in sp.items():
        if not isinstance(arr, list): continue
        for x in arr:
            discovered_rows.add(x['Row'])
            discovered_by_op[x['OperatorCode']].add(x['Row'])

    newpairs = {}
    def add(key, ref):
        if key in existing: return
        if key not in newpairs:
            newpairs[key] = {'o': key.split('-')[0], 'd': key.split('-')[1], 'refs': []}
        newpairs[key]['refs'].append(ref)

    # STePP services for missing lines
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'raw', 'stepp', 'paragens_relevant.csv'), encoding='utf-8-sig')))
    for opid, ag in [('34', 'RDO'), ('102', 'RT'), ('1033', 'RLZ')]:
        rs = [r for r in rows if r['id_operador'] == opid]
        seqs = defaultdict(list)
        for r in rs: seqs[(r['id_servico'], r['id_sentido'])].append(r)
        for (sid, sentido), v in sorted(seqs.items()):
            v = sorted(v, key=lambda r: int(r['ordem']))
            line = v[0]['servico']
            if line in discovered_rows: continue
            cand = [broad_candidates(r['designacao'], maxn=4) for r in v]
            idx = [i for i, cs in enumerate(cand) if cs]
            added = False
            # try endpoint pair first (even if multi candidate)
            if cand[0] and cand[-1]:
                for a, b in pair_keys((cand[0], cand[-1])):
                    add(f'{a}-{b}', {'ag': ag, 'line': line, 'src': 'stepp2', 'svc': sid, 'sentido': sentido})
                    added = True
            if not added and len(idx) >= 2:
                # farthest mapped stops along route
                for i in reversed(idx):
                    for j in idx:
                        if j <= i: continue
                        for a, b in pair_keys((cand[i], cand[j]))[:2]:
                            add(f'{a}-{b}', {'ag': ag, 'line': line, 'src': 'stepp2_int', 'svc': sid, 'sentido': sentido})
                            added = True
                        if added: break
                    if added: break

    # CIMLT missing lines
    rl = json.load(open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'rodoleziria_linhas.json')))
    for e in rl:
        line = e['line']; route = e['route']
        if line in discovered_rows: continue
        left, right = route.split(' / ', 1) if ' / ' in route else (route, '')
        def base(s): return re.sub(r'\s*\(.*$', '', s).strip()
        an, bn = base(left), base(right)
        ca = broad_candidates(an, maxn=4); cb = broad_candidates(bn, maxn=4)
        added = False
        for a, b in pair_keys((ca, cb)):
            add(f'{a}-{b}', {'ag': 'RLZ', 'line': line, 'src': 'cimlt2'})
            added = True
        if not added and norm(an) == norm(bn) and ca:
            # circular / same-settlement line: pair settlement with other stops sharing token
            token0 = next((t for t in norm(an).split() if t not in STOPWORDS), norm(an).split()[0] if norm(an).split() else '')
            others = [c for c, et in TOK.items() if token0 and token0 in et and c not in ca[:1]]
            # prefer stops also matching 'ESCOLA' etc? take sorted first few
            for a in ca[:1]:
                for b in others[:4]:
                    if a != b:
                        add(f'{a}-{b}', {'ag': 'RLZ', 'line': line, 'src': 'cimlt2_circ'})
                        added = True
        if not added:
            # token search allowing any stop sharing distinctive tokens of each side
            def tok_cands(name, maxn=4):
                toks = [t for t in norm(name).split() if t not in STOPWORDS and len(t) > 2]
                if not toks: return []
                scored = []
                for c, et in TOK.items():
                    ov = sum(1 for t in toks if t in et)
                    if ov:
                        scored.append((-ov, len(et), c))
                scored.sort()
                return [c for _, _, c in scored[:maxn]]
            ca2 = tok_cands(an); cb2 = tok_cands(bn)
            for a, b in pair_keys((ca2, cb2))[:2]:
                add(f'{a}-{b}', {'ag': 'RLZ', 'line': line, 'src': 'cimlt2_tok'})

    # random sample of additional pairs across the master adjacency (union directions) for unknown lines
    dm = json.load(open(os.path.join(ROOT, 'raw', 'bitcliq', 'destinations_master.json')))
    undirected = set()
    for o, arr in dm.items():
        if not isinstance(arr, list): continue
        for x in arr:
            d = x['Code']
            if o != d and f'{o}-{d}' not in existing:
                undirected.add((o, d))
    rnd = random.Random(20261230)
    sample = rnd.sample(sorted(undirected), min(200, len(undirected)))
    for o, d in sample:
        add(f'{o}-{d}', {'ag': 'SAMPLE', 'line': '', 'src': 'sample'})

    out = {'pairs': newpairs}
    json.dump(out, open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'query_plan2.json'), 'w'), ensure_ascii=False, indent=1)
    print('new candidate pairs', len(newpairs))
    from collections import Counter
    c = Counter()
    for v in newpairs.values():
        for r in v['refs']: c[r['src']] += 1
    print('refs by src', dict(c))

if __name__ == '__main__': main()
