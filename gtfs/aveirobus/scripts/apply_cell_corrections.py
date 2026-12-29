#!/usr/bin/env python3
"""Apply the manually verified cell corrections to raster_raw.json -> raster_fixed.json."""
import json, re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
CORR = [
    # (page, block, row, col, new_value)
    ('7', 0, 5, 19, '17:11'),
    ('7', 1, 16, 6, '14:07'),
    ('7', 1, 16, 14, '23:18'),
    ('8', 0, 0, 9, '18:10'),
    ('9', 0, 1, 1, '07:17'),
    ('9', 0, 1, 24, '13:37'),
    ('9', 0, 2, 24, '13:41'),
    ('9', 1, 13, 3, '11:43'),
    ('9', 1, 14, 11, '17:31'),
    ('9', 1, 16, 22, '13:31'),
    ('13', 0, 8, 9, '17:10'),
    ('13', 0, 9, 9, '17:11'),
    ('13', 0, 10, 9, '17:13'),
    ('13', 0, 11, 9, '17:14'),
    ('13', 0, 12, 9, '17:15'),
    ('13', 0, 13, 9, '17:16'),
    ('13', 0, 15, 9, '17:20'),
    ('14', 0, 2, 18, '14:10'),
    ('14', 0, 10, 1, '07:51'),
    ('14', 1, 11, 3, '10:51'),
    ('14', 1, 14, 1, '09:14'),
    ('14', 1, 15, 16, '14:10'),
]

def rebuild_trips(block):
    rows = block['rows']
    trips = []
    for j in range(len(block['col_centers'])):
        seq = [(r['stop'], r['cells'][j], r['confs'][j]) for r in rows if r['cells'][j] is not None]
        if len(seq) >= 2:
            trips.append({'col': j, 'daytype': block['col_group'][j],
                          'stops': [s for s, _, _ in seq],
                          'times': [t for _, t, _ in seq],
                          'confs': [c for _, _, c in seq]})
    block['trips'] = trips

def main():
    raw = json.loads((BASE / 'out' / 'raster_raw.json').read_text())
    for pg, bi, ri, j, val in CORR:
        row = raw[pg]['blocks'][bi]['rows'][ri]
        old = row['cells'][j]
        row['cells'][j] = val
        row['confs'][j] = 99.0
        print(f'p{pg} b{bi} r{ri} c{j}: {old} -> {val} ({row["stop"]})')
    for pg, r in raw.items():
        for b in r['blocks']:
            rebuild_trips(b)
    (BASE / 'out' / 'raster_fixed.json').write_text(json.dumps(raw, ensure_ascii=False, indent=1))
    # sanity report
    bad = []
    for pg, r in raw.items():
        for bi, b in enumerate(r['blocks']):
            for ti, t in enumerate(b['trips']):
                times = t['times']
                for k in range(len(times)-1):
                    a = int(times[k][:2])*60 + int(times[k][3:])
                    c = int(times[k+1][:2])*60 + int(times[k+1][3:])
                    if c < a and not (c + 1440 - a <= 180):
                        bad.append((pg, bi, ti, k, times[k], times[k+1], t['stops'][k], t['stops'][k+1]))
    print('nonmonotonic remaining:', len(bad))
    for x in bad: print(x)

if __name__ == '__main__':
    main()
