#!/usr/bin/env python3
"""Fetch intermediate stop strings (t=i) for chosen circulation tasks with cache."""
import json, os, sys, time, concurrent.futures, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oeste_engine import get_raw, ROOT

def main(tasks_path=None, out_path=None, workers=12):
    tasks_path = tasks_path or os.path.join(ROOT, 'raw', 'oeste-tejo', 'circ_tasks.json')
    out_path = out_path or os.path.join(ROOT, 'raw', 'bitcliq', 'intermediates.json')
    tasks = json.load(open(tasks_path))['tasks']
    cache = {}
    if os.path.exists(out_path):
        try: cache = json.load(open(out_path))
        except Exception: cache = {}
    todo = [k for k in tasks if k not in cache]
    print('tasks', len(tasks), 'cached', len(cache), 'todo', len(todo), flush=True)
    lock = threading.Lock(); done = 0; errors = 0
    def work(k):
        t = tasks[k]
        try:
            s = get_raw(None, {'t':'i','s':'rt','o':t['o'],'d':t['d'],'c':t['c']}, timeout=30, retries=3)
            try:
                v = json.loads(s)
                if not isinstance(v, str): v = ''
            except Exception:
                v = s
            return k, v, None
        except Exception as e:
            return k, None, str(e)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(work, k): k for k in todo}
        for fut in concurrent.futures.as_completed(futs):
            k, v, err = fut.result()
            if err is not None:
                errors += 1
                print('ERR', k, err, flush=True)
            else:
                cache[k] = v
            done += 1
            if done % 25 == 0:
                with lock:
                    json.dump(cache, open(out_path, 'w'), ensure_ascii=False)
                print('done', done, '/', len(todo), 'errors', errors, flush=True)
    json.dump(cache, open(out_path, 'w'), ensure_ascii=False)
    print('finished', len(cache), 'errors', errors, flush=True)

if __name__ == '__main__':
    tp = sys.argv[1] if len(sys.argv) > 1 else None
    op = sys.argv[2] if len(sys.argv) > 2 else None
    wk = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    main(tp, op, wk)
