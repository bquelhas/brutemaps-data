#!/usr/bin/env python3
"""Pacotes RPTR2 por região da Europa a partir do catálogo da Mobility Database.

  python3 build_packs_eu.py [--catalogo URL_OU_CSV] [--so IDS] [--limite N]
                            [--zips PASTA] [--saida PASTA] [--dias N] [--de AAAAMMDD]
                            [--nacionais]

O catálogo é filtrado a GTFS estático, activo, com URL https e licença
claramente aberta. Feeds que exigem autenticação no URL directo entram pelo
espelho sem chave `urls.latest` do MDB; sem autenticação, o directo é tentado
primeiro e o `latest` fica como alternativa. O país é validado pelo centro do
bbox (com overrides explícitos para rótulos errados conhecidos no MDB).

Os feeds são agrupados por país + subdivisão (ou só país), com um id seguro
(ex.: `fr-auvergne-rhone-alpes`, `gb-england`). Feeds com bbox maior que 5° numa
direção (agregados nacionais, FlixBus, etc.) ficam de fora dos packs locais,
excepto os agregados nacionais da allowlist `NACIONAIS_MDB` e as fontes
curadas em `fontes_nacionais.json`, ambas só quando se passa `--nacionais`.
Grupos com mais de 30 feeds são divididos em subpacks `-1`, `-2`, ... por
longitude do centro do bbox.

Fontes curadas com `zona`/`bbox` nula (ex.: Polónia) derivam a zona das paragens
de `stops.txt` do próprio GTFS, com cache em `cache/packs-europa/bbox-<id>.json`;
se o download/leitura falhar, usam a bbox aproximada do país e avisam no stderr.

O índice `packs/index.json` é actualizado preservando as entradas existentes
(incluindo as zonas portuguesas de build_packs.py). Um grupo que falhe ou cuja
fonte encolha fica com o pacote anterior; os outros continuam. Numa build
completa, entradas antigas da Europa cujas fontes já não estão em nenhum grupo
são removidas do índice.

Para dividir a build em máquinas paralelas: `--parte K/N --manifesto parte-K.json`
constrói só a fatia K (índices k-1, k-1+N, …) e grava os ficheiros/entradas
produzidos; `--fundir PASTA --partes N` junta os manifestos e os pacotes das N
partes no índice, fazendo a limpeza completa das entradas antigas.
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
_OBTIDOS_AGORA = set()   # zips já descarregados nesta execução (evita 2.º GET)
FONTES_CURADAS = os.path.join(AQUI, 'fontes_nacionais.json')
MARGEM_PAIS_GRAUS = 0.6
MARGEM_ZONA_GRAUS = 1e-5   # inclui as paragens no limite apesar do f32 do pack
TIMEOUT_FEED = 30          # segundos sem resposta num URL de feed antes de tentar o seguinte
IDS_EXCLUIDOS = {
    'mdb-1172',                          # VMT Turíngia (CC-BY-ND)
    'mdb-2687', 'mdb-2695', 'mdb-2696', 'mdb-2705',  # GTT Turim (não comercial)
    'mdb-2360',                          # MDV (zip só com README, sem GTFS)
    'mdb-3462', 'mdb-3463',              # Casablanca sem licença/inactivos
    'mdb-3718', 'mdb-3719',              # Trenitalia/Italo comunitários sem licença
    'ts-pl-manikar-stronie-slaskie',     # CC-BY-NC-SA
    'ts-pl-oborniki-slaskie',            # 404 em 2026-12-29
}
HOSTS_EXCLUIDOS = ('proxy.busone.app',)  # BusOne pago

# BBox aproximada de cada país/território europeu (para validar o centro do
# bbox do feed e impedir packs com feeds do país errado; ver overrides abaixo).
PAIS_BBOX = {
    'ad': (42.4, 1.4, 42.7, 1.8),
    'al': (39.6, 19.2, 42.7, 21.1),
    'at': (46.3, 9.4, 49.1, 17.2),
    'ba': (42.5, 15.7, 45.3, 19.7),
    'be': (49.5, 2.5, 51.6, 6.4),
    'bg': (41.2, 22.3, 44.2, 28.7),
    'by': (51.2, 23.1, 56.2, 32.8),
    'ch': (45.8, 5.9, 47.9, 10.5),
    'cy': (34.5, 32.2, 35.8, 34.7),
    'cz': (48.5, 12.0, 51.1, 18.9),
    'de': (47.2, 5.8, 55.1, 15.1),
    'dk': (54.5, 8.0, 57.8, 15.2),
    'ee': (57.5, 21.7, 59.7, 28.2),
    'es': (35.9, -9.4, 43.9, 4.4),
    'fi': (59.7, 19.5, 70.1, 31.6),
    'fr': (41.2, -5.2, 51.1, 9.6),
    'gb': (49.8, -8.7, 60.9, 2.0),
    'gr': (34.8, 19.3, 41.8, 29.7),
    'hr': (42.3, 13.4, 46.6, 19.5),
    'hu': (45.7, 16.0, 48.6, 22.9),
    'ie': (51.3, -10.6, 55.5, -5.9),
    'is': (63.2, -24.6, 66.6, -13.4),
    'it': (35.4, 6.6, 47.1, 18.6),
    'li': (47.0, 9.4, 47.3, 9.7),
    'lt': (53.8, 20.9, 56.5, 26.9),
    'lu': (49.4, 5.7, 50.2, 6.6),
    'lv': (55.6, 20.9, 58.1, 28.3),
    'ma': (27.6, -13.3, 36.0, -0.9),
    'mc': (43.7, 7.3, 43.8, 7.6),
    'md': (45.4, 26.6, 48.5, 30.2),
    'me': (41.8, 18.4, 43.6, 20.4),
    'mk': (40.8, 20.4, 42.4, 23.1),
    'mt': (35.7, 14.1, 36.1, 14.6),
    'nl': (50.7, 3.2, 53.7, 7.3),
    'no': (57.9, 4.5, 71.5, 31.4),
    'pl': (48.9, 14.0, 55.1, 24.2),
    'pt': (36.8, -9.6, 42.2, -6.1),
    'ro': (43.6, 20.2, 48.3, 29.8),
    'rs': (42.2, 18.8, 46.2, 23.1),
    'se': (55.3, 10.9, 69.1, 24.3),
    'si': (45.4, 13.3, 46.9, 16.7),
    'sk': (47.7, 16.8, 49.7, 22.7),
    'sm': (43.8, 12.3, 43.99, 12.6),
    'ua': (43.3, 22.0, 53.0, 41.0),
    'xk': (41.8, 20.0, 43.3, 21.8),
}
PAIS_BBOX['uk'] = PAIS_BBOX['gb']

# Rótulos errados conhecidos no MDB: id -> (país correcto, subdivisão correcta).
OVERRIDES_LOCALIZACAO = {
    'tdg-82683': ('fr', 'Hauts-de-France'),        # DK'BUS (Dunkerque)
    'tdg-84121': ('fr', 'Hauts-de-France'),        # Transvilles (Valenciennes)
    'tdg-76779': ('fr', 'Auvergne-Rhône-Alpes'),   # TAC Mobilité (Annemasse)
    'tdg-80437': ('fr', 'Grand Est'),              # Distribus (Saint-Louis)
    'tdg-81026': ('fr', 'Occitanie'),              # liO Occitanie
    'mdb-1077': ('nl', ''),                        # OVapi / OpenOV (Países Baixos)
}

# Agregados nacionais/estaduais úteis da MDB (bbox > MAX_SPAN_GRAUS), só com --nacionais.
# id -> pack, licença a usar se o MDB vier vazio, zona de recorte e ordem dos URLs.
NACIONAIS_MDB = {
    'mdb-2364': {'pack': 'ie', 'pais': 'ie', 'licenca': 'CC-BY-4.0'},          # TFI (Transport for Ireland)
    'mdb-2661': {'pack': 'se', 'pais': 'se', 'zona': [55.3, 10.9, 69.1, 24.3]},  # Trafiklab GTFS Sverige 2
    'mdb-3619': {'pack': 'ch', 'pais': 'ch', 'zona': [45.8, 5.9, 47.9, 10.5]},   # opentransportdata.swiss
    'mdb-2393': {'pack': 'de-nvbw', 'pais': 'de', 'zona': [47.2, 7.3, 49.9, 10.7]},  # NVBW Baden-Württemberg
    'mdb-3215': {'pack': 'de-delfi', 'pais': 'de', 'zona': [47.2, 5.8, 55.1, 15.1],
                 'licenca': 'CC-BY-4.0', 'preferir_latest': True},  # DELFI nacional
}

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
    if re.search(r'(?:^|[/._-])(?:by-nc|by-nd|nc|nd)(?:[/._-]|$)|by-nc|by-nd|noncommercial|noderivatives', u):
        return None, 'restritiva'
    if 'etalab' in u or 'licence-ouverte' in u or 'licence_ouverte' in u or 'licence ouverte' in u:
        return 'Etalab-2.0', None
    if 'opendatacommons.org/licenses/odbl' in u or re.search(r'(?:^|[/._-])odbl(?:[/._-]|$)', u) or 'openstreetmap.org/copyright' in u:
        return 'ODbL-1.0', None
    if 'opendatacommons.org/licenses/pddl' in u or re.search(r'(?:^|[/._-])pddl(?:[/._-]|$)', u):
        return 'PDDL-1.0', None
    if 'open-government-licence/version/3' in u:
        return 'OGL-3.0', None
    if ('opensource.org/licenses/mit' in u or 'spdx.org/licenses/mit' in u
            or u == 'mit' or re.search(r'(?:^|[/._])mit(?:[/._]|$)', u)):
        return 'MIT', None
    if ('opendefinition.org/licenses/odc-by' in u
            or 'opendatacommons.org/licenses/by/' in u
            or re.search(r'(?:^|[/._-])odc[-_]by(?:[/._-]|$)', u)):
        return 'ODC-BY-1.0', None
    if 'dl-de/by' in u or 'dl-de-by' in u:
        return 'DL-DE-BY-2.0', None
    if 'nvbw.de/open-data/' in u:
        return 'DL-DE-BY-2.0', None
    if 'ogl-rou' in u or ('data.gov.ro' in u and 'ogl' in u):
        return 'OGL-ROU-1.0', None
    if 'nap.transportes.gob.es/licencia-datos' in u:
        return 'LDA-MITRAMS', None
    if 'data.belgianmobility.io/en/terms.html' in u or 'belgianmobility.io' in u and 'terms' in u:
        return 'CC-BY-4.0', None
    if 'trafiklab.se' in u:
        return 'CC0-1.0', None
    if 'opentransportdata.swiss' in u and ('terms-of-use' in u or 'terms_of_use' in u or 'terms' in u):
        return 'OD-CH', None
    if 'italian-open-data-license' in u or re.search(r'(?:^|[/._-])iodl(?:[/._-]|$)', u):
        return 'IODL-2.0', None
    if 'lafabriquedesmobilites' in u or re.search(r'licence[-_ ]mobilit', u):
        return 'Licence-Mobilites', None
    if 'transportforireland.ie/transitdata' in u:
        return 'CC-BY-4.0', None
    if 'vbb.de/vbbgtfs' in u:
        return 'CC-BY-4.0', None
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


def chover_urls(row, so_latest=False, preferir_latest=False):
    """URLs https do catálogo; direct_download primeiro, salvo se pedido o espelho."""
    if so_latest:
        campos = ('urls.latest',)
    elif preferir_latest:
        campos = ('urls.latest', 'urls.direct_download')
    else:
        campos = ('urls.direct_download', 'urls.latest')
    out = []
    for campo in campos:
        u = (row.get(campo) or '').strip()
        if not u:
            continue
        p = urllib.parse.urlsplit(u)
        if p.scheme == 'https' and p.netloc and u not in out:
            out.append(u)
    return out


def precisa_auth(row):
    auth = (row.get('urls.authentication_type') or '').strip()
    return (auth not in ('', '0')
            or bool((row.get('urls.api_key_parameter_name') or '').strip())
            or bool((row.get('urls.authentication_info') or '').strip()))


def centro_dentro(b, bbox, margem=MARGEM_PAIS_GRAUS):
    la = (b[0] + b[2]) / 2
    lo = (b[1] + b[3]) / 2
    return (bbox[0] - margem <= la <= bbox[2] + margem
            and bbox[1] - margem <= lo <= bbox[3] + margem)


def licenca_spdx_aberta(spdx):
    s = (spdx or '').strip().upper()
    if not s or 'NC' in s or 'ND' in s:
        return False
    return s.startswith(('CC0', 'CC-BY', 'OGL', 'ODBL', 'PDDL', 'ETALAB',
                         'DL-DE-BY', 'OD-CH', 'LDA-', 'IODL', 'LICENCE-MOBILITES',
                         'MIT', 'ODC-BY'))


def _zona_valida(zona):
    try:
        if len(zona) != 4:
            return False
        s, o, n, e = (float(v) for v in zona)
    except (TypeError, ValueError):
        return False
    return (all(math.isfinite(v) for v in (s, o, n, e))
            and -90 <= s <= n <= 90 and -180 <= o <= e <= 180)


def bbox_das_paragens(caminho):
    """(sul, oeste, norte, este) das paragens com lat/lon válidos de stops.txt, ou None."""
    try:
        with zipfile.ZipFile(caminho) as z:
            membros = [i.filename for i in z.infolist()
                       if not i.is_dir() and os.path.basename(i.filename).lower() == 'stops.txt']
            if not membros:
                return None
            membros.sort(key=lambda n: (n.count('/'), n))
            with z.open(membros[0]) as f:
                leitor = csv.reader(io.TextIOWrapper(f, encoding='utf-8-sig', newline=''))
                cab = None
                for linha in leitor:
                    if linha:
                        cab = [c.strip().lower() for c in linha]
                        break
                if not cab or 'stop_lat' not in cab or 'stop_lon' not in cab:
                    return None
                ilat, ilon = cab.index('stop_lat'), cab.index('stop_lon')
                sul = oeste = norte = este = None
                for linha in leitor:
                    if len(linha) <= max(ilat, ilon):
                        continue
                    try:
                        la = float(linha[ilat])
                        lo = float(linha[ilon])
                    except (TypeError, ValueError):
                        continue
                    if not (math.isfinite(la) and math.isfinite(lo)):
                        continue
                    if not (-90 <= la <= 90 and -180 <= lo <= 180):
                        continue
                    if la == 0.0 and lo == 0.0:
                        continue
                    if sul is None:
                        sul = norte = la
                        oeste = este = lo
                    else:
                        sul, norte = min(sul, la), max(norte, la)
                        oeste, este = min(oeste, lo), max(este, lo)
                if sul is None:
                    return None
                return (max(-90.0, sul - MARGEM_ZONA_GRAUS),
                        max(-180.0, oeste - MARGEM_ZONA_GRAUS),
                        min(90.0, norte + MARGEM_ZONA_GRAUS),
                        min(180.0, este + MARGEM_ZONA_GRAUS))
    except Exception:
        return None


def _ler_bbox_cache(caminho):
    try:
        with open(caminho, encoding='utf-8') as f:
            d = json.load(f)
        zona = d.get('zona') if isinstance(d, dict) else None
    except Exception:
        return None
    if isinstance(zona, (list, tuple)) and len(zona) == 4 and _zona_valida(zona):
        return tuple(float(v) for v in zona)
    return None


def zona_da_fonte(feed, cache=CACHE, zips=None):
    """Zona derivada de stops.txt (com cache bbox-<id>.json); None se falhar."""
    os.makedirs(cache, exist_ok=True)
    destino = os.path.join(cache, 'bbox-' + _nome_seguro(feed['id']) + '.json')
    zona = _ler_bbox_cache(destino)
    if zona is not None:
        return zona
    try:
        caminho = obter_feed(feed, cache, zips)
        zona = bbox_das_paragens(caminho)
    except (Exception, SystemExit) as e:
        print(f'  zona {feed["id"]}: {type(e).__name__} {e}; uso a bbox do país', file=sys.stderr)
        return None
    if zona is None or not _zona_valida(zona):
        print(f'  zona {feed["id"]}: stops.txt sem coordenadas válidas; uso a bbox do país',
              file=sys.stderr)
        return None
    pais = (feed.get('pais') or '').lower()
    if pais in PAIS_BBOX and not centro_dentro(zona, PAIS_BBOX[pais]):
        print(f'  zona {feed["id"]}: centro fora de {pais.upper()}; uso a bbox do país',
              file=sys.stderr)
        return None
    try:
        with open(destino + '.tmp', 'w', encoding='utf-8') as f:
            json.dump({'id': feed['id'], 'url': feed.get('url', ''), 'zona': list(zona)},
                      f, ensure_ascii=False)
        os.replace(destino + '.tmp', destino)
    except OSError as e:
        print(f'  zona {feed["id"]}: não gravei o cache: {e}', file=sys.stderr)
    return zona


def ler_fontes_curadas(caminho=None, cache=None, zips=None, so=None, urls_excluir=None):
    """Lê a tabela curada; com cache, deriva zonas nulas das paragens do GTFS."""
    caminho = caminho or FONTES_CURADAS
    try:
        with open(caminho, encoding='utf-8') as f:
            dados = json.load(f)
    except FileNotFoundError:
        return []
    out = []
    vistos = set()
    urls_excluir = urls_excluir or set()
    for x in dados:
        fid = (x.get('id') or '').strip()
        url = (x.get('url') or '').strip()
        spdx = (x.get('licenca') or '').strip()
        pais = (x.get('pais') or '').strip().lower()
        p = urllib.parse.urlsplit(url)
        if (not fid or fid in vistos or fid in IDS_EXCLUIDOS or not pais
                or p.scheme != 'https' or not p.netloc or not licenca_spdx_aberta(spdx)
                or url in urls_excluir):
            continue
        nome = (x.get('nome') or fid).strip()
        sub = (x.get('subdivisao') or '').strip()
        pack = (x.get('pack') or '').strip()
        if so is not None:
            base = pack or (pais + ('-' + slug(sub) if sub else ''))
            if fid not in so and base not in so:
                continue
        zona_raw = x.get('zona') if x.get('zona') is not None else x.get('bbox')
        if zona_raw is None:
            zona = None
            if pais in PAIS_BBOX:
                if cache is not None:
                    provisorio = {'id': fid, 'url': url, 'urls': [url], 'pais': pais}
                    zona = zona_da_fonte(provisorio, cache, zips)
                if zona is None:
                    zona = PAIS_BBOX[pais]
            zona_raw = zona
        try:
            zona = tuple(float(v) for v in zona_raw)
        except (TypeError, ValueError):
            continue
        if not _zona_valida(zona):
            continue
        vistos.add(fid)
        out.append({
            'id': fid,
            'nome': nome,
            'licenca': spdx,
            'url': url,
            'urls': [url],
            'zona': zona,
            'pais': pais,
            'subdivisao': sub,
            'municipio': '',
            'pack': pack,
            'nacional': True,
            'fonte': (x.get('fonte') or 'transitous-curada').strip(),
        })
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


def selecionar_feeds(rows, nacionais=False, fontes_curadas=None, cache=None, zips=None, so=None):
    """Filtra o catálogo e devolve (feeds, relatorio)."""
    feeds = []
    rel = {
        'total': len(rows), 'excluidos': collections.Counter(),
        'licencas_aceites': collections.Counter(), 'licencas_excluidas': collections.Counter(),
        'grandes': [], 'paises_errados': [],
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
        fid = (row.get('id') or '').strip()
        blob_urls = ' '.join((row.get(k) or '') for k in
                             ('urls.direct_download', 'urls.latest', 'urls.license')).lower()
        if fid in IDS_EXCLUIDOS:
            excluir('excluido_explicitamente')
            continue
        if any(h in blob_urls for h in HOSTS_EXCLUIDOS):
            excluir('pago')
            continue
        b = bbox_do_registo(row)
        if b is None:
            excluir('bbox_invalido')
            continue
        if not intersecta_europa(b):
            excluir('fora_europa')
            continue
        cfg = NACIONAIS_MDB.get(fid) if nacionais else None
        pais = (row.get('location.country_code') or '').strip().lower() or 'eu'
        sub = normalizar_subdivisao(pais, row.get('location.subdivision_name'))
        validar_pais = True
        if cfg and cfg.get('pais'):
            pais, sub, validar_pais = cfg['pais'], '', False
        elif fid in OVERRIDES_LOCALIZACAO:
            pais, sub, validar_pais = (*OVERRIDES_LOCALIZACAO[fid], False)
        if validar_pais and pais in PAIS_BBOX and not centro_dentro(b, PAIS_BBOX[pais]):
            rel['paises_errados'].append({
                'id': fid, 'pais': pais, 'nome': (row.get('name') or '').strip(),
                'zona': list(b),
            })
            excluir('pais_errado')
            continue
        if precisa_auth(row):
            # O URL directo pede chave/registo: só o espelho público latest.zip.
            urls = chover_urls(row, so_latest=True)
            if not urls:
                excluir('autenticacao')
                continue
        else:
            urls = chover_urls(row, preferir_latest=bool(cfg and cfg.get('preferir_latest')))
            if not urls:
                excluir('url_nao_https')
                continue
        spdx, motivo = classificar_licenca(row.get('urls.license'))
        if cfg and cfg.get('licenca'):
            spdx, motivo = cfg['licenca'], None
        if spdx is None:
            rel['licencas_excluidas'][motivo] += 1
            excluir('licenca_' + motivo)
            continue
        if not nacionais or not cfg:
            if span(b) > MAX_SPAN_GRAUS:
                rel['grandes'].append({
                    'id': fid,
                    'nome': (row.get('name') or row.get('provider') or '').strip(),
                    'pais': pais,
                    'subdivisao': sub,
                    'zona': list(b), 'span': round(span(b), 2),
                })
                excluir('bbox_grande')
                continue
        if cfg and cfg.get('zona'):
            b = tuple(float(v) for v in cfg['zona'])
        rel['licencas_aceites'][spdx] += 1
        feed = {
            'id': fid,
            'nome': (row.get('name') or row.get('provider') or fid).strip(),
            'licenca': spdx,
            'url': urls[0],
            'urls': urls,
            'zona': b,
            'pais': pais,
            'subdivisao': sub,
            'municipio': (row.get('location.municipality') or '').strip(),
            'fonte': 'mdb',
        }
        if cfg:
            feed['pack'] = cfg['pack']
            feed['nacional'] = True
        feeds.append(feed)
    if nacionais:
        urls_vistos = {u for f in feeds for u in f.get('urls', [])}
        if fontes_curadas is None:
            fontes_curadas = ler_fontes_curadas(
                cache=cache, zips=zips, so=so, urls_excluir=urls_vistos)
        ids_vistos = {f['id'] for f in feeds}
        for f in fontes_curadas:
            if f['id'] in ids_vistos:
                continue
            if any(u in urls_vistos for u in f.get('urls', [])):
                continue
            urls_vistos.update(f.get('urls', []))
            ids_vistos.add(f['id'])
            rel['licencas_aceites'][f['licenca']] += 1
            feeds.append(f)
    rel['selecionados'] = len(feeds)
    return feeds, rel

def agrupar(feeds, max_feeds=MAX_FEEDS_GRUPO):
    """Agrupa por país + subdivisão e divide grupos grandes em subpacks."""
    por_id = {}
    for f in sorted(feeds, key=lambda x: x['id']):
        if f.get('pack'):
            base = f['pack']
        else:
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
    if destino in _OBTIDOS_AGORA and os.path.isfile(destino):
        return destino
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
                with urllib.request.urlopen(req, timeout=TIMEOUT_FEED) as r:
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
                    _OBTIDOS_AGORA.add(destino)
                    return destino
            except urllib.error.HTTPError as e:
                if e.code == 304 and os.path.exists(destino):
                    _OBTIDOS_AGORA.add(destino)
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
            _OBTIDOS_AGORA.add(destino)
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
    ids_grupo = {f['id'] for f in grupo['feeds']}
    maus = [f for f, n in porfonte.items() if n > 0 and n < antes.get(f, 0) * 0.4]
    # Uma fonte que saiu do grupo (ex.: feed corrigido para outro país) não é
    # encolhimento; só falha se uma fonte que continua no grupo desapareceu.
    maus += [f for f in antes if f in ids_grupo and antes.get(f, 0) > 0 and porfonte.get(f, 0) == 0]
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
    if rel.get('paises_errados'):
        print(f"País errado no catálogo (excluídos/corrigidos): {len(rel['paises_errados'])} feeds")
        for g in rel['paises_errados'][:10]:
            print(f"  {g['id']} diz {g['pais']} {g['nome'][:60]}")


def _entrada_eu(ent):
    """Entrada do índice gerada a partir de feeds da Europa (MDB/Transitous)."""
    fontes = (ent or {}).get('fontes') or []
    return bool(fontes) and all(
        str(f.get('id', '')).startswith(('mdb-', 'tdg-', 'ts-')) for f in fontes)


def partir_grupos(grupos, k, n):
    """Fatia k (1..n) de uma lista de grupos: índices k-1, k-1+n, ..."""
    if n < 1 or not 1 <= k <= n:
        raise ValueError(f'parte inválida: {k}/{n}')
    return [g for i, g in enumerate(grupos) if i % n == k - 1]


def ler_manifestos(pasta):
    """Lê os manifestos parte-*.json de uma pasta, ordenados."""
    if not os.path.isdir(pasta):
        raise SystemExit(f'pasta de partes inexistente: {pasta}')
    nomes = sorted(n for n in os.listdir(pasta)
                   if n.startswith('parte-') and n.endswith('.json'))
    manifestos = []
    for nome in nomes:
        with open(os.path.join(pasta, nome), encoding='utf-8') as f:
            m = json.load(f)
        m['_nome'] = nome
        manifestos.append(m)
    return manifestos


def fundir_partes(velho, manifestos, saida, origem, partes_esperadas=None):
    """Funde manifestos de partes no índice/packs; devolve (novo, falhas, removidos)."""
    if partes_esperadas is not None and len(manifestos) != partes_esperadas:
        raise SystemExit(f'faltam manifestos: {len(manifestos)} de {partes_esperadas}')
    if not manifestos:
        raise SystemExit('sem manifestos para fundir')
    ids_gerados, atualizados, ficheiros, falhas = set(), {}, [], []
    for m in manifestos:
        nome = m.get('_nome', '?')
        if m.get('falhas'):
            falhas.extend(m['falhas'])
        for gid in m.get('grupos', []):
            ids_gerados.add(gid)
        for gid, ent in (m.get('atualizados') or {}).items():
            if gid in atualizados:
                raise SystemExit(f'grupo repetido em duas partes: {gid}')
            atualizados[gid] = ent
        for ficheiro in m.get('ficheiros', []):
            ficheiros.append((nome, ficheiro))
    for nome, ficheiro in ficheiros:
        if not os.path.isfile(os.path.join(origem, ficheiro)):
            raise SystemExit(f'falta ficheiro de {nome}: {ficheiro}')
    novo = dict(velho or {})
    removidos = []
    for k in list(novo):
        if k not in ids_gerados and _entrada_eu(novo[k]):
            del novo[k]
            removidos.append(k)
    novo.update(atualizados)
    os.makedirs(saida, exist_ok=True)
    for nome, ficheiro in ficheiros:
        tmp = os.path.join(saida, ficheiro) + '.tmp'
        shutil.copyfile(os.path.join(origem, ficheiro), tmp)
        os.replace(tmp, os.path.join(saida, ficheiro))
    for k in removidos:
        for suf in ('.rpk.gz', '.paragens.json'):
            caminho = os.path.join(saida, k + suf)
            if os.path.exists(caminho):
                os.remove(caminho)
    return novo, falhas, removidos


def cmd_fundir(a):
    manifestos = ler_manifestos(a.fundir)
    indice = os.path.join(a.saida, 'index.json')
    if os.path.exists(indice):
        with open(indice, encoding='utf-8') as f:
            velho = json.load(f)
    else:
        velho = {}
    novo, falhas, removidos = fundir_partes(
        velho, manifestos, a.saida, a.fundir, a.partes)
    tmp = indice + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(novo, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, indice)
    print(f"Fundidos {len(manifestos)} manifestos: {len(novo)} entradas no índice, "
          f"{len(removidos)} antigas removidas" +
          (', ' + ', '.join(removidos) if removidos else ''))
    if falhas:
        raise SystemExit('ficaram com o pacote anterior: ' + ', '.join(falhas))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--catalogo', default=URL_CATALOGO, help='CSV do catálogo Mobility Database (caminho ou URL)')
    ap.add_argument('--so', help='só estes grupos/packs, separados por vírgulas')
    ap.add_argument('--limite', type=int, help='no máximo N grupos (para ensaios)')
    ap.add_argument('--zips', help='pasta com <id>.zip já descarregados (offline)')
    ap.add_argument('--saida', default=os.path.join(AQUI, 'packs'))
    ap.add_argument('--dias', type=int, default=DIAS)
    ap.add_argument('--de', type=int)
    ap.add_argument('--parte', help='só a fatia K/N dos grupos (ex.: 1/4), para construir em paralelo')
    ap.add_argument('--manifesto', help='grava aqui o manifesto JSON da parte (para --fundir)')
    ap.add_argument('--fundir', metavar='PASTA',
                    help='funde manifestos parte-*.json (e os ficheiros que referem) de PASTA')
    ap.add_argument('--partes', type=int,
                    help='com --fundir: número de partes que têm de existir')
    ap.add_argument('--nacionais', action='store_true',
                    help='inclui agregados nacionais da allowlist e fontes curadas (NL/GB/CH/IE/SE/DE/PL/... )')
    a = ap.parse_args(argv)
    if a.fundir:
        return cmd_fundir(a)
    parte = None
    if a.parte:
        m = re.fullmatch(r'(\d+)/(\d+)', a.parte.strip())
        if not m:
            ap.error('--parte tem de ser K/N (ex.: 1/4)')
        parte = int(m.group(1)), int(m.group(2))
        if not 1 <= parte[0] <= parte[1]:
            ap.error('--parte tem de ser K/N com 1 <= K <= N')
    d0 = datetime.datetime.strptime(str(a.de), '%Y%m%d').date() if a.de else datetime.date.today() - datetime.timedelta(1)
    de, ate = (int((d0 + datetime.timedelta(n)).strftime('%Y%m%d')) for n in (0, a.dias))
    cache = CACHE
    os.makedirs(cache, exist_ok=True)
    os.makedirs(a.saida, exist_ok=True)
    rows = ler_catalogo(a.catalogo, cache)
    queridos = ({x.strip() for x in a.so.split(',') if x.strip()} if a.so else None)
    feeds, rel = selecionar_feeds(rows, nacionais=a.nacionais, cache=cache, zips=a.zips, so=queridos)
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
        escolhidos = [g for g in grupos if g['id'] in queridos or g['base'] in queridos
                      or any(f['id'] in queridos for f in g['feeds'])]
        if not escolhidos:
            print('nenhum grupo corresponde a --so ' + a.so, file=sys.stderr)
    else:
        escolhidos = grupos
    if a.limite is not None:
        escolhidos = escolhidos[:max(0, a.limite)]
    if parte:
        escolhidos = partir_grupos(escolhidos, *parte)
    if not a.so and a.limite is None and not parte:
        # Build completa: limpar entradas antigas da Europa que já não têm grupo
        # (ex.: packs BE/CH que só tinham feeds franceses mal rotulados no MDB).
        ids_gerados = {g['id'] for g in grupos}
        for k in list(novo):
            if k not in ids_gerados and _entrada_eu(novo[k]):
                del novo[k]
                for suf in ('.rpk.gz', '.paragens.json'):
                    caminho = os.path.join(a.saida, k + suf)
                    if os.path.exists(caminho):
                        os.remove(caminho)
    falhas, atualizados, ficheiros = [], {}, []
    for grupo in escolhidos:
        try:
            ent = construir_grupo(
                grupo, de, ate, cache, a.saida, velho.get(grupo['id'], {}), a.zips)
            novo[grupo['id']] = ent
            atualizados[grupo['id']] = ent
            ficheiros += [grupo['id'] + '.rpk.gz', grupo['id'] + '.paragens.json']
        except (SystemExit, Exception) as e:
            print(f"FALHOU {grupo['id']}: {type(e).__name__} {e}", file=sys.stderr)
            falhas.append(grupo['id'])
    tmp_indice = os.path.join(a.saida, 'index.json.tmp')
    with open(tmp_indice, 'w') as f:
        json.dump(novo, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp_indice, indice)
    if a.manifesto:
        manifesto = {
            'parte': a.parte or '',
            'grupos': [g['id'] for g in escolhidos],
            'atualizados': atualizados,
            'ficheiros': ficheiros,
            'falhas': falhas,
        }
        pasta_m = os.path.dirname(os.path.abspath(a.manifesto))
        os.makedirs(pasta_m, exist_ok=True)
        tmp_m = a.manifesto + '.tmp'
        with open(tmp_m, 'w', encoding='utf-8') as f:
            json.dump(manifesto, f, ensure_ascii=False, separators=(',', ':'))
        os.replace(tmp_m, a.manifesto)
    if falhas:
        raise SystemExit('ficaram com o pacote anterior: ' + ', '.join(falhas))


if __name__ == '__main__':
    main()
