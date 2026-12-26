#!/usr/bin/env python3
"""Pacotes RPTR2 por região da Europa a partir do catálogo da Mobility Database.

  python3 build_packs_eu.py [--catalogo URL_OU_CSV] [--so IDS] [--limite N]
                            [--zips PASTA] [--saida PASTA] [--dias N] [--de AAAAMMDD]

O catálogo é filtrado a GTFS estático, activo, sem autenticação, com URL https e
licença claramente aberta. Os feeds são agrupados por país + subdivisão (ou só
país), com um id seguro (ex.: `fr-auvergne-rhone-alpes`, `gb-england`). Feeds
com bbox maior que 5° numa direção (agregados nacionais, FlixBus, etc.) ficam
de fora dos packs locais; grupos com mais de 30 feeds são divididos em
subpacks `-1`, `-2`, ... por longitude do centro do bbox.

O índice `packs/index.json` é actualizado preservando as entradas existentes
(incluindo as zonas portuguesas de build_packs.py). Um grupo que falhe ou cuja
fonte encolha fica com o pacote anterior; os outros continuam.
"""
import argparse, collections, csv, datetime, gzip, hashlib, io, json, math, os, re, shutil
import sys, time, unicodedata, urllib.error, urllib.parse, urllib.request, zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)
from build_packs import DIAS, fazer  # noqa: E402

URL_CATALOGO = 'https://files.mobilitydatabase.org/feeds_v2.csv'
MAX_SPAN_GRAUS = 5.0       # feeds locais/regionais; exclui agregados nacionais/internacionais
MAX_FEEDS_GRUPO = 30       # acima disto divide o grupo em subpacks
VAZIOS_PADRAO_EU = 8       # fins de semana/feriados dentro da janela de 4 semanas
EU_LAT_S, EU_LAT_N, EU_LON_O, EU_LON_E = 34.0, 72.0, -12.0, 45.0
CACHE = os.path.join(AQUI, 'cache', 'packs-europa')

# Nomes duplicados no catálogo (inglês/francês) para não partir regiões ao meio.
ALIAS_SUBDIVISAO = {
    ('FR', 'brittany'): 'Bretagne',
    ('FR', 'bretagne'): 'Bretagne',
    ('FR', 'normandy'): 'Normandie',
    ('FR', 'normandie'): 'Normandie',
    ('FR', 'new aquitaine'): 'Nouvelle-Aquitaine',
    ('FR', 'nouvelle-aquitaine'): 'Nouvelle-Aquitaine',
    ('FR', 'occitania'): 'Occitanie',
    ('FR', 'occitanie'): 'Occitanie',
    ('FR', 'corsica'): 'Corse',
    ('FR', 'corse'): 'Corse',
    ('FR', 'centre-loire valley'): 'Centre-Val de Loire',
    ('FR', 'centre-val de loire'): 'Centre-Val de Loire',
}


def slug(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')


def normalizar_subdivisao(pais, subdivisao):
    s = (subdivisao or '').strip()
    if not s:
        return ''
    return ALIAS_SUBDIVISAO.get((pais.upper(), s.lower()), s)


def classificar_licenca(url):
    """(spdx, None) se claramente aberta; (None, motivo) se vazia/restritiva/desconhecida."""
    u = (url or '').strip().lower()
    if not u:
        return None, 'vazia'
    if re.search(r'(?:^|[/._-])(?:by-nc|by-nd|nc|nd)(?:[/._-]|$)|by-nc|by-nd', u):
        return None, 'restritiva'
    if 'etalab' in u or 'licence-ouverte' in u or 'licence_ouverte' in u or 'licence ouverte' in u:
        return 'Etalab-2.0', None
    if 'opendatacommons.org/licenses/odbl' in u or re.search(r'(?:^|[/._-])odbl(?:[/._-]|$)', u) or 'openstreetmap.org/copyright' in u:
        return 'ODbL-1.0', None
    if 'opendatacommons.org/licenses/pddl' in u or re.search(r'(?:^|[/._-])pddl(?:[/._-]|$)', u):
        return 'PDDL-1.0', None
    if re.search(r'open-government-licence/version/3(?:/|$)', u) or 'open-government-licence/version/3' in u:
        return 'OGL-3.0', None
    if 'dl-de/by' in u:
        return 'DL-DE-BY-2.0', None
    if 'ogl-rou' in u or ('data.gov.ro' in u and 'ogl' in u):
        return 'OGL-ROU-1.0', None
    if 'creativecommons.org' in u or 'opendefinition.org' in u:
        if '/publicdomain/zero' in u or 'cc-zero' in u:
            return 'CC0-1.0', None
        if '/publicdomain/mark' in u:
            return 'PDM-1.0', None
        m = re.search(r'/licenses/(by-sa|by)/(\d+(?:\.\d+)?)', u)
        if m:
            tipo, ver = m.groups()
            return ('CC-BY-SA-' if tipo == 'by-sa' else 'CC-BY-') + ver, None
        if 'opendefinition.org/licenses/cc-by' in u:
            return 'CC-BY', None
        if '/licenses/' in u:
            return None, 'restritiva'
    return None, 'desconhecida'


def bbox_do_registo(row):
    """(sul, oeste, norte, este) válido ou None se o catálogo vier malformado."""
    try:
        la0 = float(row['location.bounding_box.minimum_latitude'])
        la1 = float(row['location.bounding_box.maximum_latitude'])
        lo0 = float(row['location.bounding_box.minimum_longitude'])
        lo1 = float(row['location.bounding_box.maximum_longitude'])
    except (KeyError, TypeError, ValueError):
        return None
    if not all(math.isfinite(x) for x in (la0, la1, lo0, lo1)):
        return None
    if not (-90 <= la0 <= la1 <= 90 and -180 <= lo0 <= lo1 <= 180):
        return None
    return (la0, lo0, la1, lo1)


def intersecta_europa(b):
    return b is not None and b[2] >= EU_LAT_S and b[0] <= EU_LAT_N and b[3] >= EU_LON_O and b[1] <= EU_LON_E


def span(b):
    return max(b[2] - b[0], b[3] - b[1])


def chover_urls(row):
    """URLs https do catálogo, direct_download primeiro e latest como alternativa."""
    out = []
    for campo in ('urls.direct_download', 'urls.latest'):
        u = (row.get(campo) or '').strip()
        if not u:
            continue
        p = urllib.parse.urlsplit(u)
        if p.scheme == 'https' and p.netloc and u not in out:
            out.append(u)
    return out


def ler_catalogo(origem, cache=CACHE):
    """Lê um CSV local ou descarrega o catálogo (com cache condicional)."""
    if os.path.isfile(origem):
        with open(origem, encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))
    if not origem.startswith(('http://', 'https://')):
        raise FileNotFoundError(origem)
    os.makedirs(cache, exist_ok=True)
    destino = os.path.join(cache, 'catalogo.csv')
    meta_path = destino + '.json'
    meta = {}
    if os.path.exists(meta_path):
        try:
            meta = json.load(open(meta_path))
        except Exception:
            meta = {}
    headers = {'User-Agent': 'brutemaps-data'}
    if os.path.exists(destino) and meta.get('url') == origem:
        if meta.get('etag'):
            headers['If-None-Match'] = meta['etag']
        if meta.get('last_modified'):
            headers['If-Modified-Since'] = meta['last_modified']
    try:
        with urllib.request.urlopen(urllib.request.Request(origem, headers=headers), timeout=90) as r:
            tmp = destino + '.tmp'
            with open(tmp, 'wb') as f:
                shutil.copyfileobj(r, f)
            os.replace(tmp, destino)
            with open(meta_path + '.tmp', 'w') as f:
                json.dump({'url': origem, 'etag': r.headers.get('ETag'), 'last_modified': r.headers.get('Last-Modified')}, f)
            os.replace(meta_path + '.tmp', meta_path)
    except urllib.error.HTTPError as e:
        if not (e.code == 304 and os.path.exists(destino)):
            if os.path.exists(destino):
                print(f'  catálogo: {e}; uso o cache anterior', file=sys.stderr)
            else:
                raise
    except Exception as e:
        if os.path.exists(destino):
            print(f'  catálogo: {e}; uso o cache anterior', file=sys.stderr)
        else:
            raise
    with open(destino, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def selecionar_feeds(rows):
    """Filtra o catálogo e devolve (feeds, relatorio)."""
    feeds = []
    rel = {
        'total': len(rows), 'excluidos': collections.Counter(),
        'licencas_aceites': collections.Counter(), 'licencas_excluidas': collections.Counter(),
        'grandes': [],
    }

    def excluir(motivo):
        rel['excluidos'][motivo] += 1

    for row in rows:
        if (row.get('data_type') or '').strip().lower() != 'gtfs':
            excluir('nao_gtfs')
            continue
        if (row.get('status') or '').strip().lower() not in ('', 'active'):
            excluir('status')
            continue
        auth = (row.get('urls.authentication_type') or '').strip()
        if (auth not in ('', '0') or (row.get('urls.api_key_parameter_name') or '').strip()
                or (row.get('urls.authentication_info') or '').strip()):
            excluir('autenticacao')
            continue
        b = bbox_do_registo(row)
        if b is None:
            excluir('bbox_invalido')
            continue
        if not intersecta_europa(b):
            excluir('fora_europa')
            continue
        urls = chover_urls(row)
        if not urls:
            excluir('url_nao_https')
            continue
        spdx, motivo = classificar_licenca(row.get('urls.license'))
        if spdx is None:
            rel['licencas_excluidas'][motivo] += 1
            excluir('licenca_' + motivo)
            continue
        if span(b) > MAX_SPAN_GRAUS:
            rel['grandes'].append({
                'id': (row.get('id') or '').strip(),
                'nome': (row.get('name') or row.get('provider') or '').strip(),
                'pais': (row.get('location.country_code') or '').strip(),
                'subdivisao': (row.get('location.subdivision_name') or '').strip(),
                'zona': list(b), 'span': round(span(b), 2),
            })
            excluir('bbox_grande')
            continue
        rel['licencas_aceites'][spdx] += 1
        fid = (row.get('id') or '').strip()
        pais = (row.get('location.country_code') or '').strip().lower() or 'eu'
        sub = normalizar_subdivisao(pais, row.get('location.subdivision_name'))
        feeds.append({
            'id': fid,
            'nome': (row.get('name') or row.get('provider') or fid).strip(),
            'licenca': spdx,
            'url': urls[0],
            'urls': urls,
            'zona': b,
            'pais': pais,
            'subdivisao': sub,
            'municipio': (row.get('location.municipality') or '').strip(),
        })
    rel['selecionados'] = len(feeds)
    return feeds, rel


def agrupar(feeds, max_feeds=MAX_FEEDS_GRUPO):
    """Agrupa por país + subdivisão e divide grupos grandes em subpacks."""
    por_id = {}
    for f in sorted(feeds, key=lambda x: x['id']):
        base = f['pais'] + ('-' + slug(f['subdivisao']) if f['subdivisao'] else '')
        por_id.setdefault(base, []).append(f)
    grupos = []
    for base in sorted(por_id):
        lista = por_id[base]
        partes = [lista]
        if len(lista) > max_feeds:
            # Ordena por longitude do centro e corta em partes equilibradas <= max_feeds.
            ordenada = sorted(lista, key=lambda f: (
                (f['zona'][1] + f['zona'][3]) / 2,
                (f['zona'][0] + f['zona'][2]) / 2,
                f['id'],
            ))
            n = math.ceil(len(ordenada) / max_feeds)
            tamanho, resto = divmod(len(ordenada), n)
            partes, pos = [], 0
            for i in range(n):
                k = tamanho + (1 if i < resto else 0)
                partes.append(ordenada[pos:pos + k])
                pos += k
        for i, parte in enumerate(partes):
            gid = base if len(partes) == 1 else f'{base}-{i + 1}'
            zona = [
                min(f['zona'][0] for f in parte),
                min(f['zona'][1] for f in parte),
                max(f['zona'][2] for f in parte),
                max(f['zona'][3] for f in parte),
            ]
            grupos.append({'id': gid, 'base': base, 'feeds': parte, 'zona': zona})
    return grupos


def _nome_seguro(fid):
    return re.sub(r'[^A-Za-z0-9._-]+', '_', fid.strip()) or 'feed'


def obter_feed(feed, cache=CACHE, zips=None):
    """Devolve o zip do feed, usando --zips (offline) ou cache condicional."""
    fid = _nome_seguro(feed['id'])
    if zips:
        p = os.path.join(zips, fid + '.zip')
        if not os.path.isfile(p):
            raise FileNotFoundError(p)
        zipfile.ZipFile(p).close()
        return p
    os.makedirs(cache, exist_ok=True)
    destino = os.path.join(cache, fid + '.zip')
    meta_path = os.path.join(cache, fid + '.json')
    meta = {}
    if os.path.exists(meta_path):
        try:
            meta = json.load(open(meta_path))
        except Exception:
            meta = {}
    for url in feed['urls']:
        headers = {'User-Agent': 'brutemaps-data'}
        if os.path.exists(destino) and meta.get('url') == url:
            if meta.get('etag'):
                headers['If-None-Match'] = meta['etag']
            if meta.get('last_modified'):
                headers['If-Modified-Since'] = meta['last_modified']
        for tentativa in range(2):
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=90) as r:
                    tmp = destino + '.tmp'
                    with open(tmp, 'wb') as f:
                        shutil.copyfileobj(r, f)
                    try:
                        zipfile.ZipFile(tmp).close()
                    except Exception:
                        try:
                            os.unlink(tmp)
                        except OSError:
                            pass
                        raise
                    os.replace(tmp, destino)
                    with open(meta_path + '.tmp', 'w') as f:
                        json.dump({
                            'url': url,
                            'etag': r.headers.get('ETag'),
                            'last_modified': r.headers.get('Last-Modified'),
                            'bytes': os.path.getsize(destino),
                        }, f)
                    os.replace(meta_path + '.tmp', meta_path)
                    return destino
            except urllib.error.HTTPError as e:
                if e.code == 304 and os.path.exists(destino):
                    return destino
                print(f'  {feed["id"]}: {url}: {e}', file=sys.stderr)
            except Exception as e:
                print(f'  {feed["id"]}: {url}: {type(e).__name__} {e}', file=sys.stderr)
                tenta = tentativa == 0
                if tenta:
                    time.sleep(1)
    if os.path.exists(destino):
        try:
            zipfile.ZipFile(destino).close()
            print(f'  {feed["id"]}: sem rede, uso o zip em cache', file=sys.stderr)
            return destino
        except Exception:
            pass
    raise SystemExit(f'sem resposta: {feed["id"]}')


def _dia(n):
    return datetime.datetime.strptime(str(n), '%Y%m%d').date()


def _zona_feeds(feeds):
    return [
        min(f['zona'][0] for f in feeds),
        min(f['zona'][1] for f in feeds),
        max(f['zona'][2] for f in feeds),
        max(f['zona'][3] for f in feeds),
    ]


def construir_grupo(grupo, de, ate, cache, saida, velho, zips=None, vazios_max=VAZIOS_PADRAO_EU):
    gid = grupo['id']
    zips_grupo = []
    for f in grupo['feeds']:
        zips_grupo.append((f['id'], obter_feed(f, cache, zips)))
    zona = grupo['zona']
    b, mapa, porfonte, paragens, viagens, vazios, fuso = fazer(zips_grupo, zona, de, ate)
    antes = velho.get('viagens_por_fonte', {})
    # Um feed válido sem viagens nesta janela (só reservas, sem horas, estações sem
    # paragens filhas, calendário fora da janela) não trava o grupo. Se antes dava
    # viagens, encolheu: mantém-se o pacote anterior.
    ignorados = [f for f, n in porfonte.items() if n == 0 and antes.get(f, 0) <= 0]
    maus = [f for f, n in porfonte.items() if n > 0 and n < antes.get(f, 0) * 0.4]
    maus += [f for f in antes if antes.get(f, 0) > 0 and porfonte.get(f, 0) == 0]
    usados = [f for f in grupo['feeds'] if f['id'] not in set(ignorados)]
    if not maus and ignorados:
        if not usados:
            raise SystemExit('sem viagens nos feeds: ' + ', '.join(ignorados))
        print(gid, 'sem viagens, ignorados:', ', '.join(ignorados), flush=True)
        zona = _zona_feeds(usados)
        zips_ok = [(f['id'], p) for f, (_, p) in zip(grupo['feeds'], zips_grupo) if f['id'] not in set(ignorados)]
        b, mapa, porfonte, paragens, viagens, vazios, fuso = fazer(zips_ok, zona, de, ate)
    elif ignorados:
        usados = [f for f in grupo['feeds'] if f['id'] not in set(ignorados)] or grupo['feeds']
    ate_final = ate
    while vazios and vazios[-1] == ate_final:
        vazios.pop()
        ate_final = int((_dia(ate_final) - datetime.timedelta(1)).strftime('%Y%m%d'))
    gz = gzip.compress(b, 9, mtime=0)
    print(gid, porfonte, paragens, 'paragens', viagens, 'viagens', len(b), 'bytes,', len(gz),
          'comprimidos; fuso:', fuso, 'dias vazios:', vazios, flush=True)
    curto = (_dia(ate_final) - _dia(de)).days < 3
    total_dias = (_dia(ate_final) - _dia(de)).days + 1
    if maus or curto or len(vazios) > max(vazios_max, total_dias // 2):
        raise SystemExit(f'fontes a menos {maus}, até {ate_final}, dias vazios {vazios}')
    os.makedirs(saida, exist_ok=True)
    gz_tmp = os.path.join(saida, gid + '.rpk.gz.tmp')
    mapa_tmp = os.path.join(saida, gid + '.paragens.json.tmp')
    with open(gz_tmp, 'wb') as f:
        f.write(gz)
    with open(mapa_tmp, 'w') as f:
        json.dump(mapa, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(gz_tmp, os.path.join(saida, gid + '.rpk.gz'))
    os.replace(mapa_tmp, os.path.join(saida, gid + '.paragens.json'))
    return {
        'ficheiro': gid + '.rpk.gz', 'zona': zona, 'de': de, 'ate': ate_final, 'fuso': fuso,
        'bytes': len(gz), 'sha256': hashlib.sha256(gz).hexdigest(), 'paragens': paragens, 'viagens': viagens,
        'viagens_por_fonte': porfonte,
        'fontes': [{'id': f['id'], 'nome': f['nome'], 'licenca': f['licenca']} for f in usados],
    }


def imprimir_relatorio(rel, grupos):
    print(f"Catálogo: {rel['total']} linhas; selecionados {rel['selecionados']} feeds "
          f"em {len(grupos)} grupos")
    print('Excluídos:', ', '.join(f'{k}={v}' for k, v in sorted(rel['excluidos'].items())))
    print('Licenças aceites:', ', '.join(f'{k}={v}' for k, v in sorted(rel['licencas_aceites'].items())))
    print('Licenças excluídas:', ', '.join(f'{k}={v}' for k, v in sorted(rel['licencas_excluidas'].items())))
    print(f"BBox grande (> {MAX_SPAN_GRAUS:g}°) excluída: {len(rel['grandes'])} feeds")
    for g in sorted(rel['grandes'], key=lambda x: -x['span'])[:10]:
        print(f"  {g['span']:g}° {g['id']} {g['pais']}/{g['subdivisao']} {g['nome'][:60]}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--catalogo', default=URL_CATALOGO, help='CSV do catálogo Mobility Database (caminho ou URL)')
    ap.add_argument('--so', help='só estes grupos/packs, separados por vírgulas')
    ap.add_argument('--limite', type=int, help='no máximo N grupos (para ensaios)')
    ap.add_argument('--zips', help='pasta com <id>.zip já descarregados (offline)')
    ap.add_argument('--saida', default=os.path.join(AQUI, 'packs'))
    ap.add_argument('--dias', type=int, default=DIAS)
    ap.add_argument('--de', type=int)
    a = ap.parse_args(argv)
    d0 = datetime.datetime.strptime(str(a.de), '%Y%m%d').date() if a.de else datetime.date.today() - datetime.timedelta(1)
    de, ate = (int((d0 + datetime.timedelta(n)).strftime('%Y%m%d')) for n in (0, a.dias))
    cache = CACHE
    os.makedirs(cache, exist_ok=True)
    os.makedirs(a.saida, exist_ok=True)
    rows = ler_catalogo(a.catalogo, cache)
    feeds, rel = selecionar_feeds(rows)
    grupos = agrupar(feeds)
    imprimir_relatorio(rel, grupos)
    indice = os.path.join(a.saida, 'index.json')
    if os.path.exists(indice):
        with open(indice) as f:
            velho = json.load(f)
    else:
        velho = {}
    novo = dict(velho)
    if a.so:
        queridos = {x.strip() for x in a.so.split(',') if x.strip()}
        escolhidos = [g for g in grupos if g['id'] in queridos or g['base'] in queridos
                      or any(f['id'] in queridos for f in g['feeds'])]
        if not escolhidos:
            print('nenhum grupo corresponde a --so ' + a.so, file=sys.stderr)
    else:
        escolhidos = grupos
    if a.limite is not None:
        escolhidos = escolhidos[:max(0, a.limite)]
    falhas = []
    for grupo in escolhidos:
        try:
            novo[grupo['id']] = construir_grupo(
                grupo, de, ate, cache, a.saida, velho.get(grupo['id'], {}), a.zips)
        except (SystemExit, Exception) as e:
            print(f"FALHOU {grupo['id']}: {type(e).__name__} {e}", file=sys.stderr)
            falhas.append(grupo['id'])
    tmp_indice = os.path.join(a.saida, 'index.json.tmp')
    with open(tmp_indice, 'w') as f:
        json.dump(novo, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp_indice, indice)
    if falhas:
        raise SystemExit('ficaram com o pacote anterior: ' + ', '.join(falhas))


if __name__ == '__main__':
    main()
