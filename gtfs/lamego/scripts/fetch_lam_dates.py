import json,os,subprocess,concurrent.futures
routes=json.load(open('lam_api/routes_meta.json'))
dates=["2027-03-02","2027-03-03","2027-03-05","2027-01-05","2027-01-06","2027-01-08","2026-12-22","2026-12-23","2026-12-28","2026-12-29","2026-12-30","2026-12-31","2026-12-14","2026-12-15","2026-12-16","2026-12-17","2026-12-18"]
jobs=[]
for r in routes:
    rid=str(r['id'])
    for d in dates:
        fn=f'lam_api/routes_{rid}_journeys_{d}.json'
        if not os.path.exists(fn): jobs.append((rid,d))
def f(args):
    rid,d=args
    fn=f'lam_api/routes_{rid}_journeys_{d}.json'
    out=subprocess.check_output(['curl','-sS','--max-time','30',f'https://lam.elevensystems.pt/api/routes/{rid}/journeys?day={d}'])
    open(fn,'wb').write(out)
    return 1
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    n=sum(ex.map(f,jobs))
print('fetched',n)
