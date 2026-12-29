#!/usr/bin/env python3
"""Fetch official structured network/schedules from Ubirider BFF for MobiAzores (Terceira) and Farias (Faial).
Saves raw JSON under raw/<island>/api/ for reproducible offline GTFS building.
"""
import json, os, time, urllib.request

BFF = 'https://external-website-bff.api.ubirider.com/network/getInfo'
ISLANDS = {
    'terceira': {'operatorID': 'MOBIAZORES', 'agencyID': 250},
    'faial': {'operatorID': 'FARIAS', 'agencyID': 252},
}

def post(operator, endpoint, params):
    body = json.dumps({'operatorID': operator, 'endpoint': endpoint, 'params': params}).encode()
    req = urllib.request.Request(BFF, data=body, headers={'Content-Type': 'application/json'})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            if attempt == 3:
                raise
            print('retry', endpoint, params, e)
            time.sleep(2)

def main():
    for island, cfg in ISLANDS.items():
        outdir = f'raw/{island}/api'
        os.makedirs(outdir, exist_ok=True)
        op, aid = cfg['operatorID'], cfg['agencyID']
        net = post(op, 'network/getNetwork', {'agencyID': aid})
        json.dump(net, open(f'{outdir}/network.json', 'w', encoding='utf-8'), ensure_ascii=False)
        details = {}
        schedules = {}
        for r in net['routes']:
            rid = r['id']
            det = post(op, 'network/getRouteDetails', {'agencyID': aid, 'routeID': rid})
            details[str(rid)] = det
            for pid in det['patterns']['ids']:
                sch = post(op, 'network/getRouteSchedules', {
                    'agencyID': aid, 'routeID': rid, 'patternID': pid, 'date': '2026-12-29'
                })
                schedules[f'{rid}:{pid}'] = sch
                print(island, 'route', rid, r['shortName'], 'pattern', pid,
                      det['patterns']['entities'][str(pid)]['name'],
                      'cals', list(sch.get('calendars', {}).keys())
                      if isinstance(sch, dict) else type(sch).__name__)
        json.dump(details, open(f'{outdir}/route_details.json', 'w', encoding='utf-8'), ensure_ascii=False)
        json.dump(schedules, open(f'{outdir}/schedules.json', 'w', encoding='utf-8'), ensure_ascii=False)
        print('saved', island, len(net['routes']), 'routes', len(schedules), 'pattern schedules')

if __name__ == '__main__':
    main()
