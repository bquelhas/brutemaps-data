#!/usr/bin/env python3
"""Complete intermediates.json by synthesising missing circulations within a group
(op,row,o,d) from an exact fetched representative (linear time scaling between endpoints).
Writes raw/bitcliq/intermediates_synth.json and stats of exact/synthesized."""
import json, os, re, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import ROOT

def parse_time(t):
    if not t: return None
    m = re.match(r'^(\d{1,2}):(\d{2})', t.strip())
    return int(m.group(1))*60 + int(m.group(2)) if m else None

def parse_inter(s):
    out = []
    if not s: return out
    for part in s.split('|'):
        part = part.strip()
        if not part: continue
        m = re.match(r'^(\d{1,2}):(\d{2})\s+(.+)$', part)
        if m: out.append((int(m.group(1))*60+int(m.group(2)), m.group(3).strip()))
    return out

def main():
    tasks = json.load(open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'circ_tasks.json')))['tasks']
    cache_path = os.path.join(ROOT, 'raw', 'bitcliq', 'intermediates.json')
    cache = json.load(open(cache_path))
    valid_exact = {k: cache[k] for k in tasks if k in cache}
    print('valid exact cached', len(valid_exact), '/', len(tasks))
    def grp(k):
        v = tasks[k]; return (v['op'], v['row'], v['o'], v['d'])
    by_group = defaultdict(list)
    for k in valid_exact:
        v = tasks[k]; by_group[grp(k)].append(k)
    groups = defaultdict(list)
    for k in tasks: groups[grp(k)].append(k)
    out = {}
    synth_keys = []
    missing_groups = []
    for g, ks in groups.items():
        if g not in by_group:
            missing_groups.append(g)
            continue
        # choose representative exact with most intermediate stops (or median)
        reps = by_group[g]
        def score(k):
            v = tasks[k]
            dep = parse_time(v['dep']) or 0; arr = parse_time(v['arr']) or 0
            stops = parse_inter(valid_exact[k])
            return (len(stops), arr - dep, k)
        rep_k = max(reps, key=score)
        rep_t = tasks[rep_k]; rep_dep = parse_time(rep_t['dep']); rep_arr = parse_time(rep_t['arr'])
        rep_stops = parse_inter(valid_exact[rep_k])
        rep_dur = (rep_arr - rep_dep) if rep_dep is not None and rep_arr is not None else 0
        for k in ks:
            if k in valid_exact:
                out[k] = valid_exact[k]; continue
            v = tasks[k]
            if not rep_stops:
                out[k] = ''; synth_keys.append(k); continue
            dep = parse_time(v['dep']); arr = parse_time(v['arr'])
            dur = (arr - dep) if dep is not None and arr is not None else 0
            factor = (dur / rep_dur) if rep_dur > 0 else 1.0
            parts = []
            for m, name in rep_stops:
                off = m - rep_dep if rep_dep is not None else 0
                nm = int(round((dep if dep is not None else 0) + off * factor))
                nm %= 24*60
                parts.append(f'{nm//60:02d}:{nm%60:02d} {name}')
            out[k] = ' | '.join(parts)
            synth_keys.append(k)
    json.dump(out, open(os.path.join(ROOT, 'raw', 'bitcliq', 'intermediates_synth.json'), 'w'), ensure_ascii=False)
    json.dump({'exact': len(valid_exact), 'synthesized': len(synth_keys), 'missing_groups': [list(g) for g in missing_groups],
               'groups_total': len(groups), 'groups_covered': len(by_group)},
              open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'intermediates_stats.json'), 'w'), ensure_ascii=False, indent=1)
    print('out', len(out), 'exact', len(valid_exact), 'synth', len(synth_keys), 'groups covered', len(by_group), '/', len(groups))

if __name__ == '__main__': main()
