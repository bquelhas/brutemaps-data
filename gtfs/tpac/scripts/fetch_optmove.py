#!/usr/bin/env python3
"""Fetch public line/path/schedule/trip JSON from the public Opt.MoveMe3 front-end
used by TPAC — Transportes do Alentejo Central (https://tpac.pt/).
Personal, unofficial collection of publicly available passenger data.

The public front-end uses the provider name "TAC" (provider listing at
https://tpac.pt/provider/). No authentication beyond the public per-request
ApiKey header computed in the site's own JS.
"""
import json, time, datetime, urllib.request, urllib.error, os

BASE = "https://tpac.pt/"
PROVIDER = "TAC"
OUT = os.path.join(os.path.dirname(__file__), "..", "raw", "optmove", PROVIDER)
os.makedirs(OUT, exist_ok=True)

_D = {"0": "F", "1": "C", "2": "5", "3": "Z", "4": "H", "5": "S", "6": "W", "7": "0", "8": "8", "9": "K"}
_MO = {0: "I", 1: "2", 2: "M", 3: "O", 4: "A", 5: "C", 6: "B", 7: "F", 8: "9", 9: "K", 10: "V", 11: "Y"}
_WD = {0: "T", 1: "B", 2: "D", 3: "N", 4: "0", 5: "W", 6: "R"}


def apikey():
    t = int(time.time() * 1000)
    dt = datetime.datetime.now()
    return "".join(_D[c] for c in str(t)) + "-" + _MO[dt.month - 1] + _WD[(dt.weekday() + 1) % 7]


def get(url, tries=4):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"ApiKey": apikey(), "Accept": "application/json",
                                                       "User-Agent": "Mozilla/5.0 (personal GTFS collection)"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            last = e
            time.sleep(1.5 * (k + 1))
    raise last


if __name__ == "__main__":
    lines = get(BASE + f"provider/lines/{PROVIDER}")
    json.dump(lines, open(os.path.join(OUT, "lines.json"), "w"), ensure_ascii=False, indent=1)
    print("lines", len(lines), flush=True)
    ids = [l["id"] for l in lines]
    paths = []
    for i in range(0, len(ids), 20):
        paths += get(BASE + "provider/paths/" + ",".join(ids[i:i + 20]))
        time.sleep(0.2)
    json.dump(paths, open(os.path.join(OUT, "paths.json"), "w"), ensure_ascii=False)
    print("paths", len(paths), flush=True)
    for l in lines:
        lid = l["id"]
        sch = get(BASE + f"schedule/{lid}")
        json.dump(sch, open(os.path.join(OUT, f"schedule_{lid}.json"), "w"), ensure_ascii=False, indent=1)
        for d_index, day in enumerate(sch):
            ids_str = ",".join(str(x) for x in day["schedules"])
            for direction in l["directions"]:
                fn = os.path.join(OUT, f"trip_{lid}_{direction}_{d_index}.json")
                if os.path.exists(fn) and os.path.getsize(fn) > 2:
                    continue
                tr = get(BASE + f"trip/{lid}/{direction}/{ids_str}")
                json.dump(tr, open(fn, "w"), ensure_ascii=False)
                time.sleep(0.15)
        print("line", lid, l["code"], "days", len(sch), flush=True)
