#!/usr/bin/env python3
"""Probe the Beja BFF day-by-day to map active calendars (E-U/FE-U/A-U/A-S/E-DF).

Queries route 6 (line 1: calendars 3,4,5,7) and route 4 (line 3: calendars 2,3,4)
for every date in the published calendar range 2025-12-15..2027-12-31.
Saves compact summaries to data/beja_calendar_daily*.json.
"""
import datetime as dt
import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BFF = "https://external-website-bff.api.ubirider.com/network/getInfo"
HEADERS = {
    "Content-Type": "application/json",
    "Origin": "https://www.urbanasbeja.pt",
    "Referer": "https://www.urbanasbeja.pt/",
    "User-Agent": "Mozilla/5.0",
}


def fetch(dtstr, route_id, pattern_id):
    for attempt in range(3):
        try:
            body = json.dumps(
                {
                    "operatorID": "BEJA",
                    "endpoint": "network/getRouteSchedules",
                    "params": {
                        "agencyID": 140,
                        "routeID": route_id,
                        "patternID": pattern_id,
                        "date": dtstr,
                    },
                }
            ).encode()
            req = urllib.request.Request(BFF, data=body, headers=HEADERS)
            r = json.load(urllib.request.urlopen(req, timeout=60))
            return {
                "isExceptionDate": r.get("isExceptionDate"),
                "cals": {k: v.get("isActive") for k, v in r.get("calendars", {}).items()},
            }
        except Exception as e:
            if attempt == 2:
                return {"error": str(e)}
            time.sleep(1)


def main():
    data_dir = os.path.join(ROOT, "data")
    os.makedirs(data_dir, exist_ok=True)
    start, end = dt.date(2025, 12, 15), dt.date(2027, 12, 31)
    dates = []
    d = start
    while d <= end:
        dates.append(d.isoformat())
        d += dt.timedelta(days=1)
    for out_name, rid, pid in [
        ("beja_calendar_daily.json", 6, 2),
        ("beja_calendar_daily_route4.json", 4, 3),
    ]:
        out = {}
        with ThreadPoolExecutor(max_workers=8) as ex:
            for ds, res in zip(dates, ex.map(lambda ds: fetch(ds, rid, pid), dates)):
                out[ds] = res
        json.dump(out, open(os.path.join(data_dir, out_name), "w"), sort_keys=True)
        print(out_name, len(out))


if __name__ == "__main__":
    main()
