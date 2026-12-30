#!/usr/bin/env python3
"""Fetch destination lists for origin codes present in s=rdo but missing from s=rt."""
import json, os, time, urllib.request, concurrent.futures
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
OUT=os.path.join(ROOT,'raw','bitcliq','destinations_rdo_extra.json')
BASE='https://rtejo-search-engine.bitcliq.com/JsonHandler.ashx'
def get(q, timeout=60):
    for attempt in range(4):
        try:
            r=urllib.request.urlopen(urllib.request.Request(BASE+'?'+q,headers={'User-Agent':'Mozilla/5.0'}),timeout=timeout)
            d=r.read().decode('utf-8-sig').strip()
            if d.startswith('('): d=d[1:]
            if d.endswith(');'): d=d[:-2]
            return d
        except Exception as e:
            if attempt==3: raise
            time.sleep(2*(attempt+1))
def main():
    o_rt=json.load(open(os.path.join(ROOT,'raw','bitcliq','origins_rt.json')))
    o_rdo=json.loads(get('t=o&s=rdo'))
    json.dump(o_rdo, open(os.path.join(ROOT,'raw','bitcliq','origins_rdo.json'),'w'), ensure_ascii=False, indent=1)
    codes=[x['Code'] for x in o_rdo if x['Code'] not in {y['Code'] for y in o_rt}]
    cache={}
    if os.path.exists(OUT):
        try: cache=json.load(open(OUT))
        except Exception: cache={}
    todo=[c for c in codes if c not in cache]
    print('rdo-only origins',len(codes),'cached',len(cache),'todo',len(todo), flush=True)
    def one(c):
        try: return c, json.loads(get(f't=d&s=rt&o={c}'))
        except Exception as e: return c, {'error':str(e)}
    done=0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for c,arr in ex.map(one,todo):
            cache[c]=arr; done+=1
            if done%50==0:
                json.dump(cache, open(OUT,'w'), ensure_ascii=False)
                print('done',done,'/',len(todo), flush=True)
    json.dump(cache, open(OUT,'w'), ensure_ascii=False)
    print('finished',len(cache), flush=True)
if __name__=='__main__': main()
