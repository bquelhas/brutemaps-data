import json,os,glob,subprocess,concurrent.futures
routes=json.load(open('lam_api/routes_meta.json'))
ids=set()
for rid in [str(r['id']) for r in routes]:
    for f in glob.glob(f'lam_api/routes_{rid}_journeys_*.json'):
        for x in json.load(open(f)): ids.add((rid,str(x['id'])))
missing=[(rid,jid) for rid,jid in sorted(ids) if not os.path.exists(f'lam_api/journey_{rid}_{jid}.json')]
print('total ids',len(ids),'missing details',len(missing))
def f(args):
    rid,jid=args
    out=subprocess.check_output(['curl','-sS','--max-time','30',f'https://lam.elevensystems.pt/api/routes/{rid}/journeys/{jid}'])
    open(f'lam_api/journey_{rid}_{jid}.json','wb').write(out)
    return 1
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    print('fetched',sum(ex.map(f,missing)))
