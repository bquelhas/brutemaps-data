#!/usr/bin/env python3
"""Fetch public network/route/schedule data from the TREVO (Évora urban) public website BFF.
Personal, unofficial collection of publicly presented passenger schedule data."""
import json, os, time, urllib.request

OUT = os.path.join(os.path.dirname(__file__), "..", "raw", "trevo")
os.makedirs(OUT, exist_ok=True)
BFF = "https://external-website-bff.api.ubirider.com/network/getInfo"
OPERATOR = "EBUS"
AGENCY = 133


def bff(endpoint, params, tries=4):
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(BFF, data=json.dumps({"operatorID": OPERATOR, "endpoint": endpoint, "params": params}).encode(),
                                         headers={"Content-Type": "application/json", "Origin": "https://www.trevo.com.pt",
                                                  "Referer": "https://www.trevo.com.pt/"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read())
        except Exception as e:
            last = e
            time.sleep(1.2 * (k + 1))
    raise last


net_fn = os.path.join(OUT, "network.json")
if not os.path.exists(net_fn):
    json.dump(bff("network/getNetwork", {"agencyID": AGENCY}), open(net_fn, "w"), ensure_ascii=False)
net = json.load(open(net_fn))
for r in net["routes"]:
    rid = r["id"]
    det_fn = os.path.join(OUT, f"route_{rid}.json")
    if not os.path.exists(det_fn):
        det = bff("network/getRouteDetails", {"agencyID": AGENCY, "routeID": rid})
        json.dump(det, open(det_fn, "w"), ensure_ascii=False)
        time.sleep(0.2)
    det = json.load(open(det_fn))
    pats = det["patterns"]["entities"]
    for key, p in pats.items():
        pid = p["patternID"]
        for date in ["2026-12-29", "2027-01-01", "2027-01-03"]:
            fn = os.path.join(OUT, f"sched_{rid}_{pid}_{date}.json")
            if os.path.exists(fn):
                continue
            s = bff("network/getRouteSchedules", {"agencyID": AGENCY, "routeID": rid, "patternID": pid, "date": date})
            json.dump(s, open(fn, "w"), ensure_ascii=False)
            time.sleep(0.15)
    print("route", rid, r["shortName"], "patterns", len(pats), flush=True)
