#!/usr/bin/env python3
"""Parse a cache of Atlânticoline public timetable responses into data/schedule.json.

The official public query at https://booking.atlanticoline.pt/pt/horarios/?cw_ajax=cw_timetable
returns a JSON-encoded HTML fragment with one row per departure (departure + arrival).
Raw responses (raw/, not versioned) are named P<ORIG>-P<DEST>_<YYYY-MM-DD>.txt.
Usage: python3 extract_schedule.py RAW_CACHE_DIR [OUT_JSON]
"""
import json
import os
import re
import sys
from collections import defaultdict

ROW_RE = re.compile(r"<tr[^>]*cw-timetable-departures[^>]*>(.*?)</tr>", re.S)
TIME_RE = re.compile(r'cw-timetable-scheduled-time">\s*([0-9]{2}:[0-9]{2})')
FN_RE = re.compile(r"^P([A-Z]+)-P([A-Z]+)_(\d{4}-\d{2}-\d{2})\.txt$")


def parse_response(text):
    html = json.loads(text)
    trips = []
    for row in ROW_RE.findall(html):
        times = TIME_RE.findall(row)
        if len(times) != 2:
            raise ValueError(f"unexpected row times: {times}")
        trips.append([times[0], times[1]])
    trips.sort()
    return trips


def main():
    cache = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "schedule.json")
    by_route_pattern = defaultdict(lambda: defaultdict(list))
    files = 0
    missing = []
    for fn in sorted(os.listdir(cache)):
        if fn.endswith(".tmp"):
            continue
        m = FN_RE.match(fn)
        if not m:
            continue
        orig, dest, ds = m.groups()
        key = f"P~{orig}-P~{dest}"
        with open(os.path.join(cache, fn), encoding="utf-8") as f:
            text = f.read()
        try:
            trips = parse_response(text)
        except Exception as e:
            print(f"SKIP {fn}: {e}", file=sys.stderr)
            continue
        files += 1
        if trips:
            by_route_pattern[key][tuple(tuple(t) for t in trips)].append(ds)

    routes = {}
    for key in sorted(by_route_pattern):
        pats = []
        for trips, dates in sorted(by_route_pattern[key].items()):
            pats.append({"trips": [list(t) for t in trips], "dates": sorted(dates)})
        routes[key] = pats
    data = {
        "source": "https://booking.atlanticoline.pt/pt/horarios/ (public timetable query, collected 2026-12-30)",
        "period": "2026-12-30..2027-05-31",
        "routes": routes,
    }
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"parsed {files} files, {len(routes)} routes with service -> {out}")


if __name__ == "__main__":
    main()
