#!/usr/bin/env python3
import json, os, subprocess, time, concurrent.futures, hashlib
ROOT='/tmp/brutemaps/douro/cov_api'
os.makedirs(ROOT,exist_ok=True)
BASE='https://cov.elevensystems.pt/api'
def get_json(path, cache_key=None):
    fn=os.path.join(ROOT, (cache_key or path)+'.json')
    if os.path.exists(fn):
        return json.load(open(fn))
    url=BASE+path
    for attempt in range(4):
        r=subprocess.run(['curl','-sS','--max-time','30',url],capture_output=True,text=True)
        if r.returncode==0 and r.stdout.strip():
            try:
                d=json.loads(r.stdout)
                os.makedirs(os.path.dirname(fn),exist_ok=True)
                json.dump(d,open(fn,'w'),ensure_ascii=False)
                return d
            except Exception:
                pass
        time.sleep(0.8)
    raise RuntimeError('failed '+url)

routes=[('4','UNI'),('10','10'),('11','11'),('12','12'),('20','20'),('21','21'),('22','22'),('24','24'),('25','25'),('26','26'),('27','27'),('200','SERRA'),('1001','N1'),('1002','N2'),('1003','N3'),('2121','21A')]
dates=['2027-03-01','2027-03-04','2027-01-04','2027-01-07','2026-12-21','2026-12-24','2027-03-06','2027-03-07']
for rid,short in routes:
    get_json(f'/routes/{rid}/journeys', f'routes_{rid}_journeys_noday')
    for d in dates:
        get_json(f'/routes/{rid}/journeys?day={d}', f'routes_{rid}_journeys_{d}')
    print('fetched route',rid,short,flush=True)
# determine all journey ids per route to fetch details
allj={}
for rid,short in routes:
    ids=set()
    for d in dates:
        for x in get_json(f'/routes/{rid}/journeys?day={d}', f'routes_{rid}_journeys_{d}'):
            ids.add(str(x['id']))
    allj[rid]=sorted(ids)
print({rid:len(ids) for rid,ids in allj.items()},flush=True)
def fetch_detail(args):
    rid,jid=args
    get_json(f'/routes/{rid}/journeys/{jid}', f'journey_{rid}_{jid}')
    return rid,jid
jobs=[(rid,jid) for rid,ids in allj.items() for jid in ids]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    done=0
    for rid,jid in ex.map(fetch_detail,jobs):
        done+=1
        if done%100==0: print('details',done,'/',len(jobs),flush=True)
print('ALL DONE',len(jobs),flush=True)
