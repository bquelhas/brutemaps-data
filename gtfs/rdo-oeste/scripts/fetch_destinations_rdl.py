#!/usr/bin/env python3
"""Fetch destination lists for all origin codes in engine site rdl (union of stop codes)."""
import json, os, time, urllib.request, concurrent.futures
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
OUT=os.path.join(ROOT,'raw','bitcliq','destinations_rdl_extra.json')
BASE='https://rtejo-search-engine.bitcliq.com/JsonHandler.ashx'
def get(q, timeout=60):
    for attempt in range(4):
        try:
            r=urllib.request.urlopen(urllib.request.Request(BASE+'?'+q,headers={'User-Agent':'Mozilla/5.0'}),timeout=timeout)
            d=r.read().decode('utf-8-sig').strip()
            if d.startswith('('): d=d[1:]
            if d.endswith(');'): d=d[:-2]
            return d
        except Exception:
            if attempt==3: raise
            time.sleep(2*(attempt+1))
def main():
    o_all=json.load(open(os.path.join(ROOT,'raw','bitcliq','origins_master.json')))
    o_rdl=json.loads(get('t=o&s=rdl'))
    json.dump(o_rdl, open(os.path.join(ROOT,'raw','bitcliq','origins_rdl.json'),'w'), ensure_ascii=False, indent=1)
    codes=[x['Code'] for x in o_rdl if x['Code'] not in o_all]
    cache={}
    if os.path.exists(OUT):
        try: cache=json.load(open(OUT))
        except Exception: cache={}
    todo=[c for c in codes if c not in cache]
    print('rdl-only origins',len(codes),'cached',len(cache),'todo',len(todo), flush=True)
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
