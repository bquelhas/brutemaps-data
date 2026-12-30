#!/usr/bin/env python3
"""Fetch t=s results (all dates, dt empty) for candidate O/D pairs, with cache."""
import json, os, sys, time, concurrent.futures, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import get_raw, ROOT

def fetch_one(pair):
    d = get_raw(None, {'t':'s','s':'rt','o':pair['o'],'d':pair['d'],'dt':''}, timeout=60)
    return json.loads(d) if d else []

def main(plan_path=None, out_path=None, workers=10):
    plan_path = plan_path or os.path.join(ROOT, 'raw', 'oeste-tejo', 'query_plan.json')
    out_path = out_path or os.path.join(ROOT, 'raw', 'bitcliq', 'search_pairs.json')
    plan = json.load(open(plan_path))
    pairs = plan['pairs'] if isinstance(plan, dict) and 'pairs' in plan else plan
    cache = {}
    if os.path.exists(out_path):
        try: cache = json.load(open(out_path))
        except Exception: cache = {}
    todo = [k for k in pairs if k not in cache]
    print('pairs total', len(pairs), 'cached', len(cache), 'todo', len(todo), flush=True)
    lock = threading.Lock()
    done = 0; errors = 0
    def work(k):
        p = pairs[k]
        try:
            return k, fetch_one(p), None
        except Exception as e:
            return k, None, str(e)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(work, k): k for k in todo}
        for fut in concurrent.futures.as_completed(futs):
            k, res, err = fut.result()
            if err is not None:
                errors += 1
                print('ERR', k, err, flush=True)
            else:
                cache[k] = res
            done += 1
            if done % 25 == 0:
                with lock:
                    json.dump(cache, open(out_path, 'w'), ensure_ascii=False)
                print('done', done, '/', len(todo), 'errors', errors, flush=True)
    json.dump(cache, open(out_path, 'w'), ensure_ascii=False)
    print('finished', len(cache), 'errors', errors, flush=True)

if __name__ == '__main__':
    pp = sys.argv[1] if len(sys.argv) > 1 else None
    op = sys.argv[2] if len(sys.argv) > 2 else None
    wk = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    main(pp, op, wk)
