#!/usr/bin/env python3
"""Fetch origin -> destinations lists for engine site 'rt' (shared group timetable DB)
with modest concurrency and caching. Saves raw/bitcliq/destinations_rt.json."""
import json, os, time, urllib.request, concurrent.futures, threading
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
OUT=os.path.join(ROOT,'raw','bitcliq','destinations_rt.json')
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
    origins=json.loads(get('t=o&s=rt'))
    json.dump(origins, open(os.path.join(ROOT,'raw','bitcliq','origins_rt.json'),'w'), ensure_ascii=False, indent=1)
    codes=[x['Code'] for x in origins]
    cache={}
    if os.path.exists(OUT):
        try: cache=json.load(open(OUT))
        except Exception: cache={}
    todo=[c for c in codes if c not in cache]
    print('origins',len(codes),'cached',len(cache),'todo',len(todo), flush=True)
    lock=threading.Lock()
    def one(c):
        try:
            arr=json.loads(get(f't=d&s=rt&o={c}'))
            return c, arr
        except Exception as e:
            return c, {'error':str(e)}
    done=0
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for c,arr in ex.map(one, todo):
            cache[c]=arr
            done+=1
            if done%50==0:
                with lock:
                    json.dump(cache, open(OUT,'w'), ensure_ascii=False)
                print('done',done,'/',len(todo), flush=True)
    json.dump(cache, open(OUT,'w'), ensure_ascii=False)
    print('finished',len(cache), flush=True)
if __name__=='__main__': main()
