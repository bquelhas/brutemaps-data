#!/usr/bin/env python3
"""Build candidate origin-destination pairs for the current engine from STePP 2024
(operators RDO 34, RT 102, RodoLezíria 1033) and the CIMLT Dec 2025 RodoLezíria line list,
validated against the engine's own origin->destinations adjacency lists."""
import csv, json, os, re, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import Matcher, norm, ROOT, HERE

M = Matcher()
DM = json.load(open(os.path.join(ROOT, 'raw', 'bitcliq', 'destinations_master.json')))
DESTS = {o: {x['Code'] for x in arr} for o, arr in DM.items() if isinstance(arr, list)}
STOPS = M.stops
ALLNORMS = {c: norm(n) for c, n in STOPS.items()}
STOPTOKS = {c: set(norm(n).split()) for c, n in STOPS.items()}

def adjacency_pair(cands_a, cands_b):
    """Return directed pairs (a,b) with b in DESTS[a] (or reversed if only that exists)."""
    out = []
    seen = set()
    for a in cands_a:
        for b in cands_b:
            if a == b: continue
            if b in DESTS.get(a, ()):
                if (a, b) not in seen: out.append((a, b)); seen.add((a, b))
            elif a in DESTS.get(b, ()):
                if (b, a) not in seen: out.append((b, a)); seen.add((b, a))
    return out

def resolve_from_name(name, other_codes):
    """Find engine stops matching a stop name that are adjacent to any other_codes."""
    if not other_codes:
        return []
    toks = [t for t in norm(name).split() if len(t) > 1]
    scored = []
    for c, nt in STOPTOKS.items():
        # adjacency either direction
        if not any((x in DESTS.get(c, ())) or (c in DESTS.get(x, ())) for x in other_codes):
            continue
        # token overlap score
        common = sum(1 for t in toks if t in nt)
        if toks and common == len(toks):
            scored.append((2 + common, c))
        else:
            full = norm(name)
            # strong substring/fuzzy
            on = ' '.join(sorted(nt))
            if full and (full in ALLNORMS[c] or ALLNORMS[c] in full):
                scored.append((1, c))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [c for _, c in scored[:6]]

def add(plan, key, ref):
    if key not in plan:
        plan[key] = {'o': key.split('-')[0], 'd': key.split('-')[1], 'refs': []}
    plan[key]['refs'].append(ref)

def main():
    plan = {}
    lines_meta = {}
    # STePP services
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'raw', 'stepp', 'paragens_relevant.csv'), encoding='utf-8-sig')))
    for opid, ag in [('34', 'RDO'), ('102', 'RT'), ('1033', 'RLZ')]:
        rs = [r for r in rows if r['id_operador'] == opid]
        seqs = defaultdict(list)
        for r in rs: seqs[(r['id_servico'], r['id_sentido'])].append(r)
        for (sid, sentido), v in sorted(seqs.items()):
            v = sorted(v, key=lambda r: int(r['ordem']))
            line = v[0]['servico']
            meta = lines_meta.setdefault((ag, line), {'source': 'STePP2024', 'designacao': v[0]['designacao'].strip()})
            cand = [M.candidates(r['designacao']) for r in v]
            # try endpoints first
            pairs = adjacency_pair(cand[0], cand[-1]) if cand[0] and cand[-1] else []
            if not pairs:
                # longest adjacency-valid pair among stops with candidates
                idx = [i for i, cs in enumerate(cand) if cs]
                for i in reversed(idx):
                    for j in idx:
                        if j <= i: continue
                        pairs = adjacency_pair(cand[i], cand[j])
                        if pairs: break
                    if pairs: break
            if pairs:
                for a, b in pairs[:2]:
                    add(plan, f'{a}-{b}', {'ag': ag, 'line': line, 'src': 'stepp', 'svc': sid, 'sentido': sentido})
                meta.setdefault('pairs', 0); meta['pairs'] += 1
            else:
                meta['unmapped_services'] = meta.get('unmapped_services', 0) + 1

    # CIMLT RodoLezíria line list
    rl = json.load(open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'rodoleziria_linhas.json')))
    for e in rl:
        line = e['line']; route = e['route']
        meta = lines_meta.setdefault(('RLZ', line), {'source': 'CIMLT2025', 'designacao': route})
        left, right = route.split(' / ', 1) if ' / ' in route else (route, '')
        def base(s): return re.sub(r'\s*\(.*$', '', s).strip()
        an, bn = base(left), base(right)
        ca, cb = M.candidates(an), M.candidates(bn)
        pairs = adjacency_pair(ca, cb) if ca and cb else []
        if not pairs:
            # resolve missing side using adjacency to other side candidates
            if not ca and cb:
                ca = resolve_from_name(an, cb)
                pairs = adjacency_pair(ca, cb)
            if not cb and ca:
                cb = resolve_from_name(bn, ca)
                pairs = adjacency_pair(ca, cb)
        if not pairs and ca and cb:
            # same-settlement circular lines: pick a distinct mapped stop adjacent to settlement
            # (handled separately by hub sampling)
            pass
        if pairs:
            for a, b in pairs[:2]:
                add(plan, f'{a}-{b}', {'ag': 'RLZ', 'line': line, 'src': 'cimlt'})
            meta['pairs'] = meta.get('pairs', 0) + 1
        else:
            meta['unmapped'] = True
            meta['endpoints'] = [an, ca, bn, cb]

    # manual pairs for known Rápidas and lines not captured
    manual = [
        ('0416', '2007', 'RDO', '788', 'RV'),
        ('0415', '2007', 'RDO', '786', 'RA'),
        ('0416', '0404', 'RDO', '787', 'RR'),
        ('0815', '2007', 'RLZ', '790', 'RL'),
        ('0432', '2007', 'RLZ', '742', 'RE'),
        ('0416', '0425', 'RLZ', '392', 'RCS'),
        ('0425', '2007', 'RLZ', '790', 'RL'),
        ('0814', '2007', 'RLZ', '790', 'RL'),
    ]
    for o, d, ag, line, op in manual:
        if d in DESTS.get(o, ()) or o in DESTS.get(d, ()):
            add(plan, f'{o}-{d}', {'ag': ag, 'line': line, 'src': 'manual', 'op': op})

    out = {'pairs': plan, 'lines_meta': {f'{ag}|{line}': v for (ag, line), v in lines_meta.items()}}
    json.dump(out, open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'query_plan.json'), 'w'), ensure_ascii=False, indent=1)
    print('pairs', len(plan))
    bysrc = defaultdict(set)
    for k, v in plan.items():
        for r in v['refs']: bysrc[r['src']].add((r['ag'], r['line']))
    for s, ls in bysrc.items(): print(' ', s, 'lines covered', len(ls))
    # lines with zero pairs
    covered = defaultdict(set)
    for k, v in plan.items():
        for r in v['refs']: covered[r['ag']].add(r['line'])
    for ag, expected in [('RDO', 150), ('RT', 46), ('RLZ', 93)]:
        all_lines = {l for (a, l) in lines_meta if a == ag}
        miss = sorted(set(all_lines) - covered[ag], key=lambda x: (len(x), x))
        print(ag, 'lines meta', len(all_lines), 'covered', len(covered[ag]), 'no pair', len(miss), miss)

if __name__ == '__main__': main()
