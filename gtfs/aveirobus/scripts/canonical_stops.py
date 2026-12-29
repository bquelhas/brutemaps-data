#!/usr/bin/env python3
"""Canonicalise stop names from OCR tables and vector timetables."""
import json, re, unicodedata
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

FIX = {
    # L2
    '«q Jinta de Freguesia de Cacia': 'Junta de Freguesia de Cacia',
    '«q Monte Cacia': 'Monte Cacia',
    '109 Depósito de Cacia A': '109 / Depósito de Cacia A',
    '108 / Depósito de Cacia B': '109 / Depósito de Cacia B',
    # L3
    'RN Largo Manuel Mateus Ventura A': 'Largo Manuel Mateus Ventura A',
    'Day. Dr. Lourenço Peixinho - Capitania B': 'Av. Dr. Lourenço Peixinho - Capitania B',
    'R Av. Dr. Lourenço Peixinho - Capitania A': 'Av. Dr. Lourenço Peixinho - Capitania A',
    'Ri R. da Liberdade / R. da Paz B': 'R. da Liberdade / R. da Paz B',
    # L4
    'EB de Eixo': 'EB1 de Eixo',
    'RN Eixo - Praça J. Magalhães Lima B': 'Eixo - Praça J. Magalhães Lima B',
    'av. Dr. Lourenço Peixinho - Capitania A': 'Av. Dr. Lourenço Peixinho - Capitania A',
    # L5
    'Colégio D. José': 'Colégio D. José I',
    'R. do Viso A': 'R. do Viso 1 A',
    'R. do Viso 1B': 'R. do Viso 1 B',
    'Av, Dr. Lourenço Peixinho - Capitania A': 'Av. Dr. Lourenço Peixinho - Capitania A',
    # L6
    '«q Sranja - Bica': 'Granja - Bica',
    'cruzeiro da Feira': 'Cruzeiro da Feira',
    # L7
    'Ay. Dr. Lourenço Peixinho - CTT A': 'Av. Dr. Lourenço Peixinho - CTT A',
    # L8
    'Hamodeiro Centro': 'Mamodeiro Centro',
    '* Caçadores 10 - Sé': 'Caçadores 10 - Sé',
    'R Caçadores 10 - Misericórdia': 'Caçadores 10 - Misericórdia',
    'Av. 25 de Abril - Escola Mário Sacramento B |;': 'Av. 25 de Abril - Escola Mário Sacramento B',
    # L10
    'Verba À': 'Verba A',
    'Av. Dr. Lourenço Peixinho - CTT À': 'Av. Dr. Lourenço Peixinho - CTT A',
    # Ferry
    'S. JACINTO': 'São Jacinto',
    'FORTE DA BARRA (FERRY)': 'Forte da Barra (Ferry)',
}

GLOBAL_FIX = {
    'José Estevão': 'José Estêvão',
}

def canon(name):
    name = name.strip()
    name = re.sub(r'\s+', ' ', name)
    name = FIX.get(name, name)
    for a, b in GLOBAL_FIX.items():
        name = name.replace(a, b)
    return name

def main():
    raw = json.loads((BASE / 'out' / 'raster_fixed.json').read_text())
    pages = {'6': '1', '7': '2', '8': '3', '9': '4', '10': '5', '11': '6',
             '12': '7', '13': '8', '14': '10'}
    out = {'lines': {}, 'stops': {}}
    for pg, line in pages.items():
        blocks = []
        for b in raw[pg]['blocks']:
            rows = []
            for row in b['rows']:
                stop = canon(row['stop'])
                rows.append((stop, row['cells']))
            blocks.append({'rows': rows, 'col_group': b['col_group']})
        out['lines'][line] = {'source': f'media_{pg}.pdf', 'blocks': blocks}
    vec = json.loads((BASE / 'out' / 'vector_schedules.json').read_text())
    for code, line in (('11', '11'), ('AZ', 'AZ'), ('VD', 'VD'), ('13', '13')):
        blocks = []
        for b in vec[code]:
            stops = [canon(s) for s in b['stops']]
            cols = []
            for j in range(len(b['columns'])):
                # each column is list per stop
                cols.append([(stops[i], b['columns'][j][i]) for i in range(len(stops))])
            # normalize: for ferry vector columns columns is list of trips [t1,t2]; handle
            blocks.append({'daytype': b['daytype'], 'stops': stops,
                           'direction': b.get('direction'),
                           'columns': b['columns']})
        out['lines'][line] = {'source': f'media_{ {"11":15,"AZ":17,"VD":18,"13":19}[code] }.pdf', 'blocks': blocks}
    # manual L12
    l12 = json.loads((BASE / 'out' / 'manual_l12.json').read_text())
    out['lines']['12'] = {'source': 'media_16.pdf', 'manual': l12}
    # collect unique names
    names = []
    for line, d in out['lines'].items():
        if 'manual' in d:
            for t in d['manual']['trips']:
                for s in t['stops']:
                    s = canon(s)
                    if s not in names: names.append(s)
        else:
            for b in d['blocks']:
                if 'rows' in b:
                    for s, _ in b['rows']:
                        if s not in names: names.append(s)
                else:
                    for s in b['stops']:
                        if s not in names: names.append(s)
    out['stops'] = names
    (BASE / 'out' / 'canon_names.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print('lines', len(out['lines']), 'unique canonical stops', len(names))
    for line in ['1','2','3','4','5','6','7','8','10','11','12','AZ','VD','13']:
        d = out['lines'][line]
        sn = []
        if 'manual' in d:
            for t in d['manual']['trips']:
                for s in t['stops']:
                    s = canon(s)
                    if s not in sn: sn.append(s)
        else:
            for b in d['blocks']:
                for s in ([x[0] for x in b['rows']] if 'rows' in b else b['stops']):
                    if s not in sn: sn.append(s)
        print(f'L{line}: {len(sn)} stops')

if __name__ == '__main__':
    main()
