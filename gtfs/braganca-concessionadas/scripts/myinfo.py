#!/usr/bin/env python3
"""Parse 4cloud/myinfo Horario.aspx timetable pages (Rodonorte group)."""
import re
from collections import defaultdict
from bs4 import BeautifulSoup

TIME_RE = re.compile(r'^\d{1,2}:\d{2}$')


def parse_page(path):
    s = BeautifulSoup(open(path, encoding='utf-8', errors='ignore').read(), 'html.parser')
    ht = s.find('table', id='horarioHeader')
    if not ht:
        return None
    h = ht.get_text(' ', strip=True)
    m = re.search(r'Em vigor desde\s*:\s*([0-9/]+)', h)
    effective = m.group(1) if m else None
    lm = re.search(r'Linha\s+(\S+)\s+(.*?)\s*(?:IDA|VOLTA)', h)
    code = lm.group(1) if lm else None
    name = lm.group(2).strip() if lm else ''
    # legend maps from subtitle tables
    legend = defaultdict(dict)
    legend_kind = {}
    for st in s.find_all('table', id=re.compile('tableSubtitle')):
        tid = st.get('id', '')
        kind = 'weekend' if 'Weekend' in tid else 'weekday'
        section = None
        for tr in st.find_all('tr'):
            cells = [c.get_text(' ', strip=True) for c in tr.find_all(['td', 'th'])]
            if not cells:
                continue
            if cells[0] in ('Tipo de dia', 'Época'):
                section = cells[0]
                continue
            if section and len(cells) >= 2:
                legend[kind].setdefault(section, {})[cells[0]] = cells[1]
    tables = []
    for table_kind, tid in [('weekday', 'ctl00_MainContent_tableWeekDays'),
                            ('weekend', 'ctl00_MainContent_tableWeekendAndHolidays')]:
        t = s.find('table', id=tid)
        if not t:
            continue
        epochs = None
        daycodes = None
        stops = []
        for tr in t.find_all('tr'):
            cls = tr.get('class') or []
            style = tr.get('style') or ''
            if 'headerRow' in cls:
                cells = [c.get_text(' ', strip=True) for c in tr.find_all(['td', 'th'])]
                if not cells:
                    continue
                if cells[0].lower().startswith('época') or cells[0].lower().startswith('epoca'):
                    epochs = cells[1:]
                elif 'tipo' in cells[0].lower():
                    daycodes = cells[1:]
                continue
            if 'imparAlt' in cls or 'display:none' in style.replace(' ', '').lower():
                continue
            cells = [c.get_text(' ', strip=True) for c in tr.find_all(['td', 'th'])]
            if len(cells) < 2:
                continue
            # stop rows only after headers
            if epochs is None or daycodes is None:
                continue
            stops.append((cells[0], cells[1:]))
        if epochs is None or daycodes is None or not stops:
            continue
        ncols = len(daycodes)
        # build trips per column
        trips = []
        for j in range(ncols):
            st = []
            prev = None
            for name_raw, vals in stops:
                if j >= len(vals):
                    continue
                v = vals[j].strip()
                if not TIME_RE.match(v):
                    continue
                hh, mm = map(int, v.split(':'))
                mins = hh * 60 + mm
                if prev is not None and mins < prev:
                    mins += 24 * 60
                st.append((name_raw, mins))
                prev = mins
            if len(st) < 2:
                continue
            trips.append({
                'stops': st,
                'epoch': epochs[j].strip(),
                'daycode': daycodes[j].strip(),
                'effective': effective,
                'code': code,
                'name': name,
                'table_kind': table_kind,
            })
        tables.append({
            'kind': table_kind,
            'epochs': epochs,
            'daycodes': daycodes,
            'trips': trips,
        })
    return {
        'code': code,
        'name': name,
        'effective': effective,
        'tables': tables,
        'legend': dict(legend),
        'path': path,
    }
