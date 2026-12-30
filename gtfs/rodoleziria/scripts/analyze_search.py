#!/usr/bin/env python3
"""Summarise discovered engine rows/circulations from search_pairs.json."""
import json, os, sys
from collections import defaultdict, Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import ROOT

def main():
    plan = json.load(open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'query_plan.json')))
    sp = json.load(open(os.path.join(ROOT, 'raw', 'bitcliq', 'search_pairs.json')))
    rows = defaultdict(lambda: {'ops': Counter(), 'logo': Counter(), 'circ': set(), 'pairs': set(), 'freq': Counter(), 'period': Counter()})
    for k, arr in sp.items():
        if not isinstance(arr, list): continue
        for x in arr:
            row = x.get('Row'); op = x.get('OperatorCode')
            key = (op, row)
            r = rows[key]
            r['ops'][op] += 1
            r['logo'][x.get('OperatorLogo')] += 1
            r['circ'].add(x.get('CirculationCode'))
            r['pairs'].add(k)
            r['freq'][x.get('Frequency')] += 1
            r['period'][x.get('Period')] += 1
    byop = defaultdict(list)
    for (op, row), r in rows.items():
        byop[op].append((row, len(r['circ']), len(r['pairs']), r))
    print('pairs queried', len(plan['pairs']), 'with results', sum(1 for v in sp.values() if v))
    print('total distinct (op,row) with results:', len(rows), 'circulations:', sum(len(r['circ']) for r in rows.values()))
    for op in sorted(byop):
        ls = sorted(byop[op], key=lambda x: x[0])
        tot = sum(x[1] for x in ls)
        logos = Counter()
        for _, _, _, r in ls: logos.update(r['logo'])
        print(f'OP {op}: rows={len(ls)} circs={tot} logos={dict(logos)}')
        print('   rows:', ' '.join(x[0] for x in ls))
    # print rows with logos mapping
    allfreq=Counter(); allperiod=Counter()
    for r in rows.values():
        allfreq.update(r['freq']); allperiod.update(r['period'])
    print('Frequencies:', dict(allfreq))
    print('Periods:', dict(allperiod))
    json.dump({'rows': {f'{op}|{row}': {'circs': sorted(r['circ']), 'pairs': sorted(r['pairs'])} for (op,row),r in rows.items()}},
               open(os.path.join(ROOT,'raw','oeste-tejo','discovered_summary.json'),'w'), ensure_ascii=False)

if __name__ == '__main__': main()
