#!/usr/bin/env python3
import json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)

def nfmt(x): return f'{x:,}'.replace(',', ' ')

def main():
    stats = json.load(open(os.path.join(ROOT, 'out', 'stats_all.json')))
    inter = json.load(open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'intermediates_stats.json')))
    sc = json.load(open(os.path.join(ROOT, 'raw', 'oeste-tejo', 'stop_coords.json')))
    src = Counter(v.get('source') for v in sc.values())
    rows = []
    for name, label, fname in [
        ('rdo-oeste', 'Rodoviária do Oeste — RDO + Rápida Verde, Azul e Rosa', 'rdo-oeste.zip'),
        ('rodoleziria', 'RodoLezíria — Lezíria do Tejo (RZ, Rápida Laranja, Vermelha e RCS)', 'rodoleziria.zip'),
        ('oeste-tejo', 'Combinado RDO + RodoLezíria', 'oeste-tejo.zip'),
    ]:
        if name not in stats: continue
        s = stats[name]
        rows.append(f"| `{fname}` | {label} | {s['routes']} | {s['stops']} | {s['trips']} | {nfmt(s['stop_times'])} | {s['services']} | **0** |")
    feed_table = '\n'.join(rows)
    exact = inter.get('exact', 0); synth = inter.get('synthesized', 0); total = exact + synth
    if synth == 0:
        interm = (f"Foram obtidas por `t=i` as paragens intermédias de **{total} de {total}** "
                  f"circulações (100% exatas; nenhuma interpolada).")
    else:
        interm = (f"Foram obtidas por `t=i` as paragens intermédias de **{exact} de {total}** "
                  f"circulações; as restantes **{synth}** usam as paragens de uma viagem representativa "
                  f"do mesmo grupo (operador, linha, origem-destino) com tempos escalados linearmente "
                  f"entre partida e chegada (aproximação; variantes de percurso dentro do grupo podem diferir).")
    st = src.get('STePP/Nominatim', 0) + src.get('Nominatim/context', 0) + src.get('STePP', 0)
    ap = src.get('approx_neighbor', 0) + src.get('approx_region', 0) + src.get('approx_context', 0)
    coords = (f"**{len(sc)}** paragens canónicas: **{st}** geocodificadas por STePP 2024 "
              f"(X/Y EPSG:3857→WGS84) e/ou Nominatim/OSM, e **{ap}** aproximadas pelo contexto/vizinhança "
              f"da rota (nomes abreviados/rurais sem resultado); "
              f"fontes: {', '.join(f'{k}={v}' for k, v in sorted(src.items(), key=lambda x: str(x[0])))}.")
    # validation summary
    vlines = []
    for name in ['rdo-oeste', 'rodoleziria', 'oeste-tejo']:
        rp = os.path.join(ROOT, 'validation', name, 'report.json')
        if not os.path.exists(rp): continue
        d = json.load(open(rp))
        c = Counter(); errs = 0; warns = 0; infos = 0
        for n in d.get('notices', []):
            sev = n.get('severity'); cnt = n.get('totalNotices', 1)
            if sev == 'ERROR': errs += cnt
            elif sev == 'WARNING': warns += cnt
            elif sev == 'INFO': infos += cnt
            c[(sev, n.get('code'))] += cnt
        vlines.append(f"`{name}.zip`: {errs} erros, {warns} avisos, {infos} infos.")
    val_summary = ' '.join(vlines)
    tpl = open(os.path.join(ROOT, 'README_template.md')).read()
    out = (tpl.replace('{FEED_TABLE}', feed_table)
              .replace('{INTERM}', interm)
              .replace('{COORDS}', coords)
              .replace('{VALIDATION_SUMMARY}', val_summary))
    open(os.path.join(ROOT, 'README.md'), 'w').write(out)
    print('README written', len(out))
    print('FEED_TABLE:\n' + feed_table)
    print('INTERM:', interm)
    print('COORDS:', coords)
    print('VAL:', val_summary)

if __name__ == '__main__': main()
