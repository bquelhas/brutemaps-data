#!/usr/bin/env python3
import json, os, subprocess, time, concurrent.futures
BASE='https://lam.elevensystems.pt/api'
ROOT='/tmp/brutemaps/douro/lam_api'
os.makedirs(ROOT,exist_ok=True)
def get_json(path, cache_key=None):
    fn=os.path.join(ROOT,(cache_key or path)+'.json')
    if os.path.exists(fn): return json.load(open(fn))
    url=BASE+path
    for attempt in range(4):
        r=subprocess.run(['curl','-sS','--max-time','30',url],capture_output=True,text=True)
        if r.returncode==0 and r.stdout.strip():
            try:
                d=json.loads(r.stdout)
                os.makedirs(os.path.dirname(fn),exist_ok=True)
                json.dump(d,open(fn,'w'),ensure_ascii=False)
                return d
            except Exception: pass
        time.sleep(0.8)
    raise RuntimeError('failed '+url)
routes=get_json('/routes?active=true&passengerInfo=true','routes_meta')
get_json('/stops','stops_meta')
print('routes',len(routes),flush=True)
dates=['2027-03-01','2027-03-04','2027-01-04','2027-01-07','2026-12-21','2026-12-24','2027-03-06','2027-03-07']
ids_all={}
for r in routes:
    rid=str(r['id'])
    for d in dates:
        get_json(f'/routes/{rid}/journeys?day={d}', f'routes_{rid}_journeys_{d}')
    ids=set()
    for d in dates:
        for x in get_json(f'/routes/{rid}/journeys?day={d}', f'routes_{rid}_journeys_{d}'):
            ids.add(str(x['id']))
    ids_all[rid]=sorted(ids)
    print('route',rid,r.get('nameShort'),'ids',len(ids),flush=True)
def fetch_detail(args):
    rid,jid=args
    get_json(f'/routes/{rid}/journeys/{jid}', f'journey_{rid}_{jid}')
    return 1
jobs=[(rid,jid) for rid,ids in ids_all.items() for jid in ids]
print('details',len(jobs),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    done=0
    for _ in ex.map(fetch_detail,jobs):
        done+=1
        if done%100==0: print('done',done,flush=True)
print('ALL DONE',flush=True)
