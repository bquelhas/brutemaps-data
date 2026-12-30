#!/usr/bin/env python3
"""Build target circulation tasks (op,row,c) choosing the widest O/D pair for each,
using engine search results from all passes and STePP route lengths + stop coordinates."""
import csv, json, os, sys, math
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import ROOT, norm
from resolve_stops import CoordResolver, haversine

TARGET_OPS = ['RDO', 'RV', 'RA', 'RR', 'RZ', 'RL', 'RE', 'RCS', 'RT']
AGENCY = {'RDO':'RDO','RV':'RDO','RA':'RDO','RR':'RDO','RZ':'RLZ','RL':'RLZ','RE':'RLZ','RCS':'RLZ','RT':'RT'}

def main():
    plans = []
    for fn in ['query_plan.json', 'query_plan2.json', 'query_plan3.json']:
        p = os.path.join(ROOT, 'raw', 'oeste-tejo', fn)
        if os.path.exists(p): plans.append(json.load(open(p)))
    pair_refs = {}
    for pl in plans:
        for k, v in pl.get('pairs', {}).items():
            pair_refs[k] = v.get('refs', [])
    # STePP service stop counts
    svc_len = {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'raw', 'stepp', 'paragens_relevant.csv'), encoding='utf-8-sig')):
        key = (r['id_operador'], r['id_servico'], r['id_sentido'])
        svc_len[key] = svc_len.get(key, 0) + 1
    op_to_id = {'RDO':'34','RT':'102','RLZ':'1033'}
    pair_len = {}
    for k, refs in pair_refs.items():
        mx = 0; has_cimlt = False
        for r in refs:
            if r.get('src','').startswith('cimlt') or r.get('src') == 'manual':
                has_cimlt = True
            svc = r.get('svc'); ag = r.get('ag')
            if svc and ag in op_to_id:
                # find by matching servico? r['svc'] is id_servico
                for sentido in ('1','2'):
                    n = svc_len.get((op_to_id[ag], str(svc), sentido), 0)
                    if n > mx: mx = n
        pair_len[k] = (mx, 1 if has_cimlt else 0)

    search = {}
    for fn in ['search_pairs.json', 'search_pairs2.json', 'search_pairs3.json']:
        p = os.path.join(ROOT, 'raw', 'bitcliq', fn)
        if os.path.exists(p):
            d = json.load(open(p))
            for k, arr in d.items(): search[k] = arr
    stops = json.load(open(os.path.join(ROOT, 'raw', 'bitcliq', 'stops_master.json')))
    res = CoordResolver()
    code_coord = {}
    for c, n in stops.items():
        cs = res.candidates_for(n)
        if cs:
            # take first point; most main stop names have one cluster
            code_coord[c] = cs[0]
    def dist(a, b):
        pa = code_coord.get(a); pb = code_coord.get(b)
        if not pa or not pb: return 0.0
        return haversine(pa[0], pa[1], pb[0], pb[1])

    occ = defaultdict(dict)
    for k, arr in search.items():
        if not isinstance(arr, list): continue
        for x in arr:
            op = x.get('OperatorCode'); row = x.get('Row'); c = x.get('CirculationCode')
            if op not in TARGET_OPS or not c: continue
            key = (op, row, c)
            if k in occ[key]: continue
            o, d = k.split('-')
            occ[key][k] = {'o': o, 'd': d, 'pair': k, 'dep': x.get('DepartureTimeStr'),
                           'arr': x.get('EstimatedArrivalTimeStr'), 'freq': x.get('Frequency'),
                           'period': x.get('Period'), 'row': row, 'op': op}
    tasks = {}
    for key, bypair in occ.items():
        op, row, c = key
        best = None
        for k, rec in bypair.items():
            mx, cimlt = pair_len.get(k, (0, 0))
            score = (round(dist(rec['o'], rec['d']), 1), mx, cimlt, k)
            if best is None or score > best[0]:
                best = (score, rec)
        rec = best[1]
        task_key = f"{rec['o']}-{rec['d']}-{c}"
        tasks[task_key] = {
            'o': rec['o'], 'd': rec['d'], 'c': c, 'op': op, 'row': row,
            'agency': AGENCY[op], 'dep': rec['dep'], 'arr': rec['arr'],
            'freq': rec['freq'], 'period': rec['period'],
            'pairs_seen': sorted(bypair.keys()),
        }
    json.dump({'tasks': tasks, 'agency_map': AGENCY, 'target_ops': TARGET_OPS},
              open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'circ_tasks.json'), 'w'), ensure_ascii=False, indent=1)
    from collections import Counter
    print('circulations', len(occ), 'unique tasks', len(tasks))
    print('by op', dict(Counter(k[0] for k in occ)))
    print('by agency', dict(Counter(AGENCY[k[0]] for k in occ)))
    rows_by_ag = defaultdict(set)
    for op,row,c in occ: rows_by_ag[AGENCY[op]].add(row)
    for ag in sorted(rows_by_ag): print(' ', ag, len(rows_by_ag[ag]), 'routes')

if __name__ == '__main__': main()
