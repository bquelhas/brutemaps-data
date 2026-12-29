#!/usr/bin/env python3
"""Parse the vector (text-layer) AveiroBus timetable PDFs (lines 11, Azul, Verde, 13)."""
import re, json, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
TXT = BASE / 'out' / 'txt'

def norm_time(t):
    t = t.strip().replace('.', ':')
    m = re.match(r'^(\d{1,2}):(\d{2})$', t)
    if not m:
        raise ValueError(f'bad time {t!r}')
    return f'{int(m.group(1)):02d}:{m.group(2)}'

def parse_rows(path):
    """Yield ('header', text) or ('row', stop, [tokens]) or ('note', text)."""
    for raw in path.read_text().splitlines():
        s = raw.strip()
        if not s:
            continue
        if '▼' in s:
            left, right = s.split('▼', 1)
            stop = re.sub(r'\s+', ' ', left).strip()
            toks = right.split()
            # handle tokens as times or '-' ; anything else stays attached? in vector PDFs clean
            times = []
            for tok in toks:
                n = norm_time(tok) if re.match(r'^\d{1,2}[.:]\d{2}$', tok) else tok
                times.append(n)
            yield ('row', stop, times)
        elif re.match(r'^(DIAS ÚTEIS|DOMINGOS|FIM-DE-SEMANA|SÁBADOS)', s):
            yield ('header', s)
        elif s.startswith('Z1') or s.startswith('ZF') or '▼' in s:
            pass
        else:
            yield ('note', s)

def parse_simple_blocks(n, daytypes):
    """For L17/18: sequence of blocks each with header then rows."""
    rows = list(parse_rows(TXT / f'media_{n}.txt'))
    blocks = []
    cur = None
    for r in rows:
        if r[0] == 'header':
            cur = {'header': r[1], 'rows': []}
            blocks.append(cur)
        elif r[0] == 'row' and cur is not None:
            cur['rows'].append((r[1], r[2]))
    return blocks

def block_to_table(blk, line, direction, days):
    stops = [s for s, _ in blk['rows']]
    ncols = None
    for s, toks in blk['rows']:
        if ncols is None:
            ncols = len(toks)
        assert len(toks) == ncols, (line, s, len(toks), ncols, toks)
    cols = []
    for j in range(ncols):
        cols.append([blk['rows'][i][1][j] for i in range(len(blk['rows']))])
    # if column has any non-time token, note
    return {'line': line, 'header': blk['header'], 'direction': direction,
            'daytype': days, 'stops': stops, 'columns': cols}

out = {}
# Line 11: 4 blocks (A weekday, A sunday-holiday, B weekday, B sunday-holiday)
b = parse_simple_blocks(15, None)
assert len(b) == 4, len(b)
out['11'] = [
    block_to_table(b[0], '11', 'A', 'weekday_except_august'),
    block_to_table(b[1], '11', 'A', 'sunday_holiday_school_period'),
    block_to_table(b[2], '11', 'B', 'weekday_except_august'),
    block_to_table(b[3], '11', 'B', 'sunday_holiday_school_period'),
]
# Azul: 2 blocks both direction A, weekday and weekend
b = parse_simple_blocks(17, None)
assert len(b) == 2, len(b)
out['AZ'] = [
    block_to_table(b[0], 'AZ', 'A', 'weekday'),
    block_to_table(b[1], 'AZ', 'A', 'weekend_holiday'),
]
# Verde: 2 blocks both direction B, weekday and weekend
b = parse_simple_blocks(18, None)
assert len(b) == 2, len(b)
out['VD'] = [
    block_to_table(b[0], 'VD', 'B', 'weekday'),
    block_to_table(b[1], 'VD', 'B', 'weekend_holiday'),
]

# Line 13 ferry: manual structural parse
ferry = {'line': '13', 'blocks': []}
lines = [l.strip() for l in (TXT / 'media_19.txt').read_text().splitlines() if l.strip()]
daytype = None
cur_pair = []
for l in lines:
    if l.startswith('DIAS ÚTEIS'):
        daytype = 'weekday'; cur_pair = []
    elif l.startswith('SÁBADOS'):
        daytype = 'weekend_holiday'; cur_pair = []
    elif re.match(r'^(S\. JACINTO|FORTE DA BARRA \(FERRY\))', l):
        name = 'S. JACINTO' if l.startswith('S. JACINTO') else 'FORTE DA BARRA (FERRY)'
        times = [norm_time(x) for x in re.findall(r'\d{1,2}\.\d{2}', l)]
        cur_pair.append((name, times))
        if len(cur_pair) == 2:
            (s1, t1), (s2, t2) = cur_pair
            assert len(t1) == len(t2), (s1, len(t1), len(t2))
            ferry['blocks'].append({
                'line': '13', 'header': daytype, 'daytype': daytype,
                'direction': f'{s1} -> {s2}', 'stops': [s1, s2],
                'columns': [[t1[i], t2[i]] for i in range(len(t1))]
            })
            cur_pair = []
out['13'] = ferry['blocks']

(BASE / 'out' / 'vector_schedules.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
# summary
for k, v in out.items():
    if k == '13':
        blocks = v
    else:
        blocks = v
    print(k, len(blocks), [(x['daytype'], x['direction'] if k=='13' else x.get('direction'), len(x['stops']), len(x['columns'])) for x in blocks])
