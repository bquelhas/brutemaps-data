#!/usr/bin/env python3
"""Testes rápidos e sem rede do pipeline de packs (Portugal + Europa)."""
import csv, gzip, io, json, os, struct, tempfile, unittest, zipfile

import build_packs as bp
import build_packs_eu as eu


def criar_gtfs(caminho, tz='Europe/Lisbon', t1='08:00:00', t2='08:10:00', frequencias=False):
    with zipfile.ZipFile(caminho, 'w') as z:
        def add(nome, texto):
            z.writestr(nome, texto.strip() + '\n')
        add('agency.txt', f'agency_id,agency_name,agency_url,agency_timezone\nA,Teste,https://example.com,{tz}')
        add('stops.txt', 'stop_id,stop_name,stop_lat,stop_lon\n'
            'S1,Paragem 1,40.000,-8.000\nS2,Paragem 2,40.010,-8.010')
        add('routes.txt', 'route_id,agency_id,route_short_name,route_long_name,route_type,route_color\n'
            'R1,A,1,Linha 1,3,FF0000')
        add('calendar.txt', 'service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n'
            'SVC,1,1,1,1,1,1,1,20260101,20260131')
        add('trips.txt', 'route_id,service_id,trip_id,trip_headsign\nR1,SVC,T1,Destino')
        add('stop_times.txt', f'trip_id,arrival_time,departure_time,stop_id,stop_sequence\n'
            f'T1,{t1},{t1},S1,1\nT1,{t2},{t2},S2,2')
        if frequencias:
            add('frequencies.txt', 'trip_id,start_time,end_time,headway_secs\nT1,06:00:00,08:00:00,3600')


def ler_tempos_pack(b):
    """Lê o cabeçalho RPTR2 e devolve as chegadas de todas as viagens."""
    f = io.BytesIO(b)
    assert f.read(8) == b'RPTR2\0\0\0'
    ver, npos, nrt, nsvc, nperc, total, ntext, _ = struct.unpack('<8i', f.read(32))
    for _ in range(ntext):
        n = struct.unpack('<H', f.read(2))[0]
        f.read(n)
    for _ in range(nsvc):
        _, _, _, _, nexc = struct.unpack('<iiBBH', f.read(12))
        f.read(5 * nexc)
    for _ in range(npos):
        f.read(16)
    for _ in range(nrt):
        f.read(12)
    tempos = []
    for _ in range(nperc):
        ln, _, nt = struct.unpack('<HHi', f.read(8))
        f.read(4 * ln)
        for _ in range(nt):
            f.read(12)
            vals = struct.unpack(f'<{2 * ln}i', f.read(8 * ln))
            tempos.extend(vals[0::2])
    return ver, npos, total, tempos


def linha_catalogo(**kw):
    row = {k: '' for k in [
        'id', 'data_type', 'entity_type', 'location.country_code', 'location.subdivision_name',
        'location.municipality', 'provider', 'is_official', 'name', 'note', 'urls.direct_download',
        'urls.authentication_type', 'urls.authentication_info', 'urls.api_key_parameter_name',
        'urls.latest', 'urls.license', 'location.bounding_box.minimum_latitude',
        'location.bounding_box.maximum_latitude', 'location.bounding_box.minimum_longitude',
        'location.bounding_box.maximum_longitude', 'status',
    ]}
    row.update({
        'data_type': 'gtfs', 'status': 'active', 'urls.authentication_type': '0',
        'urls.direct_download': 'https://example.com/feed.zip',
        'location.bounding_box.minimum_latitude': '45.0',
        'location.bounding_box.maximum_latitude': '45.5',
        'location.bounding_box.minimum_longitude': '2.0',
        'location.bounding_box.maximum_longitude': '2.5',
        'urls.license': 'https://www.data.gouv.fr/pages/legal/licences/etalab-2.0',
    })
    for k, v in kw.items():
        chave = next((c for c in row if c.replace('.', '_') == k), k)
        row[chave] = v
    return row


class TestBuildPacksEu(unittest.TestCase):
    def test_licencas(self):
        abertas = {
            'https://www.data.gouv.fr/pages/legal/licences/etalab-2.0': 'Etalab-2.0',
            'https://opendatacommons.org/licenses/odbl/1.0/': 'ODbL-1.0',
            'https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/': 'OGL-3.0',
            'https://creativecommons.org/licenses/by/4.0/': 'CC-BY-4.0',
            'https://creativecommons.org/licenses/by/3.0/': 'CC-BY-3.0',
            'https://creativecommons.org/licenses/by-sa/4.0/deed.sl': 'CC-BY-SA-4.0',
            'https://creativecommons.org/publicdomain/zero/1.0/': 'CC0-1.0',
            'https://opendatacommons.org/licenses/pddl/': 'PDDL-1.0',
            'https://nap.transportes.gob.es/licencia-datos': 'LDA-MITRAMS',
            'https://data.belgianmobility.io/en/terms.html': 'CC-BY-4.0',
            'https://www.nvbw.de/open-data/lizenz': 'DL-DE-BY-2.0',
            'https://www.nvbw.de/open-data/fahrplandaten/fahrplandaten-mit-liniennetz': 'DL-DE-BY-2.0',
            'https://www.trafiklab.se/api/gtfs-datasets/gtfs-regional/#licence': 'CC0-1.0',
            'https://www.trafiklab.se/api/gtfs-datasets/gtfs-sverige-2/': 'CC0-1.0',
            'https://opentransportdata.swiss/en/terms-of-use/#Definitions': 'OD-CH',
            'https://www.dati.gov.it/content/italian-open-data-license-v20': 'IODL-2.0',
            'https://creativecommons.org/licenses/by/4.0/deed.it': 'CC-BY-4.0',
            'https://wiki.lafabriquedesmobilites.fr/wiki/Licence_Mobilit%C3%A9s': 'Licence-Mobilites',
            'https://www.transportforireland.ie/transitData/PT_Data.html': 'CC-BY-4.0',
            'https://opensource.org/licenses/MIT': 'MIT',
            'https://www.opendefinition.org/licenses/odc-by': 'ODC-BY-1.0',
        }
        for url, spdx in abertas.items():
            self.assertEqual(eu.classificar_licenca(url)[0], spdx, url)
        self.assertEqual(eu.classificar_licenca('')[1], 'vazia')
        self.assertEqual(eu.classificar_licenca('https://creativecommons.org/licenses/by-nc/4.0/')[1], 'restritiva')
        self.assertEqual(eu.classificar_licenca('https://creativecommons.org/licenses/by-nd/4.0/')[1], 'restritiva')
        self.assertEqual(eu.classificar_licenca('https://creativecommons.org/licenses/by-nc-sa/4.0/')[1], 'restritiva')
        self.assertEqual(eu.classificar_licenca('https://exemplo.pt/termos')[1], 'desconhecida')
        self.assertEqual(eu.classificar_licenca('https://proxy.busone.app/cotral/readme')[1], 'desconhecida')

    def test_mirror_latest_quando_exige_autenticacao(self):
        latest = 'https://files.mobilitydatabase.org/mdb-1/latest.zip'
        rows = [
            linha_catalogo(id='a1', urls_authentication_type='2',
                           urls_api_key_parameter_name='ApiKey',
                           urls_direct_download='https://nap.transportes.gob.es/api/Fichero/download/1',
                           urls_latest=latest,
                           urls_license='https://nap.transportes.gob.es/licencia-datos'),
            linha_catalogo(id='a2', urls_authentication_type='1',
                           urls_direct_download='https://api.example.com/sweden.zip',
                           urls_latest='https://files.mobilitydatabase.org/mdb-2/latest.zip'),
            linha_catalogo(id='a3', urls_authentication_type='2',
                           urls_direct_download='https://api.example.com/sem-espelho.zip'),
            linha_catalogo(id='a4', urls_api_key_parameter_name='ApiKey',
                           urls_direct_download='https://api.example.com/chave.zip',
                           urls_latest='https://files.mobilitydatabase.org/mdb-4/latest.zip'),
            linha_catalogo(id='a5',
                           urls_direct_download='https://example.com/directo.zip',
                           urls_latest='https://files.mobilitydatabase.org/mdb-5/latest.zip'),
            linha_catalogo(id='busone', urls_license='https://creativecommons.org/publicdomain/zero/1.0/',
                           urls_direct_download='https://proxy.busone.app/exemplo/gtfs.zip'),
        ]
        feeds, rel = eu.selecionar_feeds(rows)
        porid = {f['id']: f for f in feeds}
        self.assertEqual(set(porid), {'a1', 'a2', 'a4', 'a5'})
        self.assertEqual(porid['a1']['url'], latest)
        self.assertEqual(porid['a1']['urls'], [latest])
        self.assertEqual(porid['a1']['licenca'], 'LDA-MITRAMS')
        self.assertEqual(porid['a2']['urls'], ['https://files.mobilitydatabase.org/mdb-2/latest.zip'])
        self.assertEqual(porid['a4']['urls'], ['https://files.mobilitydatabase.org/mdb-4/latest.zip'])
        self.assertEqual(porid['a5']['urls'],
                         ['https://example.com/directo.zip', 'https://files.mobilitydatabase.org/mdb-5/latest.zip'])
        self.assertEqual(rel['excluidos']['autenticacao'], 1)
        self.assertEqual(rel['excluidos']['pago'], 1)

    def test_pais_pelo_bbox_e_overrides(self):
        rows = [
            linha_catalogo(id='tdg-82683', location_country_code='BE',
                           location_subdivision_name='Flanders',
                           urls_license='https://opendatacommons.org/licenses/odbl/1.0/',
                           location_bounding_box_minimum_latitude='50.94',
                           location_bounding_box_maximum_latitude='51.08',
                           location_bounding_box_minimum_longitude='2.10',
                           location_bounding_box_maximum_longitude='2.60'),
            linha_catalogo(id='tdg-84121', location_country_code='BE',
                           location_subdivision_name='Wallonia',
                           location_bounding_box_minimum_latitude='50.24',
                           location_bounding_box_maximum_latitude='50.51',
                           location_bounding_box_minimum_longitude='3.25',
                           location_bounding_box_maximum_longitude='3.68'),
            linha_catalogo(id='tdg-76779', location_country_code='CH',
                           location_subdivision_name='Geneva',
                           location_bounding_box_minimum_latitude='46.11',
                           location_bounding_box_maximum_latitude='46.25',
                           location_bounding_box_minimum_longitude='6.07',
                           location_bounding_box_maximum_longitude='6.33'),
            linha_catalogo(id='tdg-80437', location_country_code='CH',
                           location_subdivision_name='Basel-City',
                           location_bounding_box_minimum_latitude='47.49',
                           location_bounding_box_maximum_latitude='47.69',
                           location_bounding_box_minimum_longitude='7.24',
                           location_bounding_box_maximum_longitude='7.63'),
            linha_catalogo(id='mdb-1077', location_country_code='AT',
                           location_subdivision_name='Lower Austria',
                           urls_license='https://creativecommons.org/publicdomain/zero/1.0/',
                           location_bounding_box_minimum_latitude='52.0',
                           location_bounding_box_maximum_latitude='52.5',
                           location_bounding_box_minimum_longitude='4.5',
                           location_bounding_box_maximum_longitude='5.1'),
            linha_catalogo(id='outro-em-at', location_country_code='AT',
                           location_subdivision_name='Vienna',
                           location_bounding_box_minimum_latitude='52.0',
                           location_bounding_box_maximum_latitude='52.5',
                           location_bounding_box_minimum_longitude='4.5',
                           location_bounding_box_maximum_longitude='5.1'),
        ]
        feeds, rel = eu.selecionar_feeds(rows)
        porid = {f['id']: f for f in feeds}
        for fid in ('tdg-82683', 'tdg-84121', 'tdg-76779', 'tdg-80437'):
            self.assertEqual(porid[fid]['pais'], 'fr', fid)
        self.assertEqual(porid['tdg-82683']['subdivisao'], 'Hauts-de-France')
        self.assertEqual(porid['tdg-76779']['subdivisao'], 'Auvergne-Rhône-Alpes')
        self.assertEqual(porid['mdb-1077']['pais'], 'nl')
        self.assertNotIn('outro-em-at', porid)
        self.assertEqual(rel['excluidos']['pais_errado'], 1)
        self.assertEqual([x['id'] for x in rel['paises_errados']], ['outro-em-at'])
        grupos = {g['id']: g for g in eu.agrupar(feeds)}
        self.assertFalse(any(g.startswith(('be-', 'ch-', 'at-')) for g in grupos))
        self.assertEqual(set(grupos), {'fr-hauts-de-france', 'fr-auvergne-rhone-alpes', 'fr-grand-est', 'nl'})
        self.assertEqual(len(grupos['fr-hauts-de-france']['feeds']), 2)

    def test_agregados_nacionais_controlados(self):
        rows = [
            linha_catalogo(id='mdb-2661', location_country_code='SE',
                           urls_license='https://www.trafiklab.se/api/gtfs-datasets/gtfs-sverige-2/',
                           urls_authentication_type='1', urls_api_key_parameter_name='key',
                           urls_direct_download='https://api.resrobot.se/gtfs/sweden.zip',
                           urls_latest='https://files.mobilitydatabase.org/mdb-2661/latest.zip',
                           location_bounding_box_minimum_latitude='46.0',
                           location_bounding_box_maximum_latitude='68.5',
                           location_bounding_box_minimum_longitude='2.3',
                           location_bounding_box_maximum_longitude='24.2'),
            linha_catalogo(id='mdb-2393', location_country_code='DE',
                           location_subdivision_name='Baden-Württemberg',
                           urls_license='https://www.nvbw.de/open-data/lizenz',
                           location_bounding_box_minimum_latitude='39.0',
                           location_bounding_box_maximum_latitude='54.3',
                           location_bounding_box_minimum_longitude='-8.8',
                           location_bounding_box_maximum_longitude='30.5'),
            linha_catalogo(id='mdb-3619', location_country_code='CH',
                           urls_license='https://opentransportdata.swiss/en/terms-of-use/#Definitions',
                           location_bounding_box_minimum_latitude='42.7',
                           location_bounding_box_maximum_latitude='50.8',
                           location_bounding_box_minimum_longitude='-4.5',
                           location_bounding_box_maximum_longitude='10.7'),
            linha_catalogo(id='mdb-2364', location_country_code='IE',
                           urls_license='',
                           urls_direct_download='https://www.transportforireland.ie/transitData/Data/GTFS_All.zip',
                           urls_latest='https://files.mobilitydatabase.org/mdb-2364/latest.zip',
                           location_bounding_box_minimum_latitude='51.4',
                           location_bounding_box_maximum_latitude='55.4',
                           location_bounding_box_minimum_longitude='-10.5',
                           location_bounding_box_maximum_longitude='-5.9'),
            linha_catalogo(id='mdb-3215', location_country_code='DE',
                           urls_license='https://www.opendefinition.org/licenses/cc-by',
                           urls_direct_download='https://example.com/registo.zip',
                           urls_latest='https://files.mobilitydatabase.org/mdb-3215/latest.zip',
                           location_bounding_box_minimum_latitude='39.0',
                           location_bounding_box_maximum_latitude='60.0',
                           location_bounding_box_minimum_longitude='-8.8',
                           location_bounding_box_maximum_longitude='159.0'),
            linha_catalogo(id='grande-qualquer', location_country_code='FR',
                           location_bounding_box_minimum_latitude='40.0',
                           location_bounding_box_maximum_latitude='50.0',
                           location_bounding_box_maximum_longitude='15.0'),
        ]
        sem, rel_sem = eu.selecionar_feeds(rows, nacionais=False, fontes_curadas=[])
        self.assertEqual({f['id'] for f in sem}, set())
        self.assertEqual(rel_sem['excluidos']['bbox_grande'], 3)
        self.assertEqual(rel_sem['excluidos']['pais_errado'], 2)
        self.assertEqual(rel_sem['excluidos']['licenca_vazia'], 1)
        com, rel_com = eu.selecionar_feeds(rows, nacionais=True, fontes_curadas=[])
        porid = {f['id']: f for f in com}
        self.assertEqual(set(porid), {'mdb-2661', 'mdb-2393', 'mdb-3619', 'mdb-2364', 'mdb-3215'})
        self.assertEqual(porid['mdb-2661']['pack'], 'se')
        self.assertEqual(porid['mdb-2661']['urls'], ['https://files.mobilitydatabase.org/mdb-2661/latest.zip'])
        self.assertEqual(porid['mdb-2661']['licenca'], 'CC0-1.0')
        self.assertEqual(porid['mdb-2393']['pack'], 'de-nvbw')
        self.assertEqual(porid['mdb-2393']['licenca'], 'DL-DE-BY-2.0')
        self.assertEqual(porid['mdb-3619']['pack'], 'ch')
        self.assertEqual(porid['mdb-3619']['licenca'], 'OD-CH')
        self.assertEqual(porid['mdb-3619']['zona'], (45.8, 5.9, 47.9, 10.5))
        self.assertEqual(porid['mdb-2364']['pack'], 'ie')
        self.assertEqual(porid['mdb-2364']['licenca'], 'CC-BY-4.0')
        self.assertEqual(porid['mdb-3215']['pack'], 'de-delfi')
        self.assertEqual(porid['mdb-3215']['urls'][0], 'https://files.mobilitydatabase.org/mdb-3215/latest.zip')
        self.assertEqual(porid['mdb-3215']['licenca'], 'CC-BY-4.0')
        grupos = {g['id']: g for g in eu.agrupar(com)}
        self.assertEqual(set(grupos), {'se', 'de-nvbw', 'ch', 'ie', 'de-delfi'})
        self.assertEqual(rel_com['excluidos']['bbox_grande'], 1)

    def test_fontes_nacionais_curadas(self):
        curadas = eu.ler_fontes_curadas()
        porid = {f['id']: f for f in curadas}
        self.assertIn('ts-nl-openov', porid)
        self.assertEqual(porid['ts-nl-openov']['licenca'], 'CC0-1.0')
        self.assertEqual(porid['ts-nl-openov']['pack'], 'nl')
        self.assertEqual(porid['ts-ch-opentransportdata-2027']['licenca'], 'OD-CH')
        self.assertEqual(porid['ts-ch-opentransportdata-2027']['pack'], 'ch')
        gb_bods = [f for f in curadas if f['pack'].startswith('gb-bods-')]
        self.assertEqual(len(gb_bods), 12)
        self.assertEqual(len({f['pack'] for f in gb_bods}), 12)
        self.assertNotIn('gb', {f['pack'] for f in curadas})
        self.assertNotIn('ts-gb-national-rail', porid)
        self.assertTrue(all(f['licenca'] == 'OGL-3.0' for f in curadas
                            if f['id'].startswith('ts-gb-bods-')))
        self.assertEqual(porid['es-vitrasa-vigo']['licenca'], 'ODC-BY-1.0')
        self.assertEqual(sum(1 for f in curadas if f['pack'] == 'it-tuscany'), 9)
        self.assertTrue(all(f['licenca'] == 'ODC-BY-1.0' for f in curadas
                            if f['id'] == 'es-vitrasa-vigo'))
        pl = [f for f in curadas if f['pais'] == 'pl']
        self.assertEqual(len(pl), 134)
        self.assertNotIn('ts-pl-manikar-stronie-slaskie', porid)
        self.assertNotIn('ts-pl-oborniki-slaskie', porid)
        self.assertEqual(sum(1 for f in pl if f['licenca'] == 'CC0-1.0'), 67)
        self.assertEqual(sum(1 for f in pl if f['licenca'] == 'MIT'), 58)
        self.assertEqual(sum(1 for f in pl if f['licenca'] == 'CC-BY-4.0'), 9)
        self.assertTrue(all(f['pack'] == '' and f['subdivisao'] for f in pl))
        self.assertEqual(porid['ts-pl-rzeszow']['subdivisao'], 'Rzeszów')
        with open(eu.FONTES_CURADAS, encoding='utf-8') as f:
            texto = f.read().lower()
        for proibido in ('busone', 'api_key', 'apikey', 'by-nc', 'by-nd'):
            self.assertNotIn(proibido, texto)
        for f in curadas:
            self.assertTrue(f['licenca'] and 'NC' not in f['licenca'] and 'ND' not in f['licenca'], f['id'])
            self.assertTrue(f['url'].startswith('https://'), f['id'])
        feeds, rel = eu.selecionar_feeds([], nacionais=True)
        self.assertEqual({f['id'] for f in feeds}, set(porid))
        grupos = {g['id']: g for g in eu.agrupar(feeds)}
        for esperado in ('nl', 'ch', 'it-tuscany', 'es-galicia',
                         'gb-bods-london', 'gb-bods-scotland',
                         'gb-bods-northern-ireland', 'pl-rzeszow', 'pl-warszawa'):
            self.assertIn(esperado, grupos)
        self.assertNotIn('pl', grupos)
        grupos_pl = [g for g in grupos.values() if g['id'].startswith('pl-')]
        self.assertEqual(len(grupos_pl), 134)
        self.assertTrue(all(len(g['feeds']) == 1 for g in grupos_pl))
        grupos_gb = [g for g in grupos.values() if g['id'].startswith('gb-bods-')]
        self.assertEqual(len(grupos_gb), 12)
        self.assertTrue(all(len(g['feeds']) == 1 for g in grupos_gb))
        self.assertEqual(len(grupos['ch']['feeds']), 2)

    def test_fontes_curadas_zona_nula_usa_pais(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            caminho = os.path.join(d, 'fontes.json')
            with open(caminho, 'w') as f:
                json.dump([{
                    'id': 'ex-pl', 'nome': 'Exemplo PL', 'pais': 'pl', 'pack': 'pl',
                    'licenca': 'MIT', 'url': 'https://example.com/pl.zip',
                    'zona': None, 'bbox': None,
                }], f)
            curadas = eu.ler_fontes_curadas(caminho)
        self.assertEqual(len(curadas), 1)
        self.assertEqual(curadas[0]['zona'], eu.PAIS_BBOX['pl'])

    def test_fontes_curadas_zona_derivada_das_paragens(self):
        with tempfile.TemporaryDirectory() as d:
            cache = os.path.join(d, 'cache')
            zips = os.path.join(d, 'zips')
            os.makedirs(cache)
            os.makedirs(zips)
            with zipfile.ZipFile(os.path.join(zips, 'ex-pl.zip'), 'w') as z:
                z.writestr('stops.txt',
                           'stop_id,stop_name,stop_lat,stop_lon\n'
                           'S1,A,50.0000,20.0000\n'
                           'S2,B,50.1000,20.2000\n'
                           'S3,Sem lat,,20.1\n'
                           'S4,Zero,0,0\n'
                           'S5,Mau,abc,20.1\n')
            caminho = os.path.join(d, 'fontes.json')
            with open(caminho, 'w') as f:
                json.dump([
                    {'id': 'ex-pl', 'nome': 'Exemplo PL', 'pais': 'pl',
                     'subdivisao': 'Exemplo', 'pack': '',
                     'licenca': 'MIT', 'url': 'https://example.com/pl.zip',
                     'zona': None, 'bbox': None},
                    {'id': 'ex-outra', 'nome': 'Outra', 'pais': 'pl',
                     'subdivisao': 'Outra', 'pack': '',
                     'licenca': 'CC0-1.0', 'url': 'https://example.com/outra.zip',
                     'zona': None, 'bbox': None},
                ], f)
            curadas = eu.ler_fontes_curadas(
                caminho, cache=cache, zips=zips, so={'pl-exemplo'})
            self.assertEqual([f['id'] for f in curadas], ['ex-pl'])
            s, o, n, e = curadas[0]['zona']
            self.assertLessEqual(s, 50.0)
            self.assertGreaterEqual(n, 50.1)
            self.assertLessEqual(o, 20.0)
            self.assertGreaterEqual(e, 20.2)
            self.assertGreater(s, 49.9)
            self.assertLess(n, 50.2)
            self.assertTrue(os.path.exists(os.path.join(cache, 'bbox-ex-pl.json')))
            # a segunda leitura usa o cache da zona mesmo sem o zip
            os.remove(os.path.join(zips, 'ex-pl.zip'))
            curadas2 = eu.ler_fontes_curadas(caminho, cache=cache, zips=zips,
                                             so={'pl-exemplo'})
            self.assertEqual(curadas2[0]['zona'], curadas[0]['zona'])

    def test_fontes_curadas_zona_falha_usa_pais(self):
        with tempfile.TemporaryDirectory() as d:
            cache = os.path.join(d, 'cache')
            zips = os.path.join(d, 'zips')
            os.makedirs(cache)
            os.makedirs(zips)
            caminho = os.path.join(d, 'fontes.json')
            with open(caminho, 'w') as f:
                json.dump([{
                    'id': 'ex-falha', 'nome': 'Falha', 'pais': 'pl',
                    'subdivisao': 'Falha', 'pack': '',
                    'licenca': 'MIT', 'url': 'https://example.com/falha.zip',
                    'zona': None, 'bbox': None,
                }], f)
            curadas = eu.ler_fontes_curadas(caminho, cache=cache, zips=zips)
        self.assertEqual(len(curadas), 1)
        self.assertEqual(curadas[0]['zona'], eu.PAIS_BBOX['pl'])

    def test_agrupamento_pl_sem_misturar_fontes(self):
        with tempfile.TemporaryDirectory() as d:
            caminho = os.path.join(d, 'fontes.json')
            with open(caminho, 'w') as f:
                json.dump([
                    {'id': 'pl-rz', 'nome': 'Rzeszów', 'pais': 'pl',
                     'subdivisao': 'Rzeszów', 'pack': '', 'licenca': 'MIT',
                     'url': 'https://example.com/rz.zip', 'zona': [50.0, 21.9, 50.2, 22.2]},
                    {'id': 'pl-wa', 'nome': 'Warszawa', 'pais': 'pl',
                     'subdivisao': 'Warszawa', 'pack': '', 'licenca': 'CC0-1.0',
                     'url': 'https://example.com/wa.zip', 'zona': [52.1, 20.8, 52.3, 21.2]},
                    {'id': 'de-b', 'nome': 'Berlin', 'pais': 'de',
                     'subdivisao': 'Berlin', 'pack': 'de-berlin', 'licenca': 'CC0-1.0',
                     'url': 'https://example.com/b.zip', 'zona': [52.4, 13.3, 52.6, 13.6]},
                ], f)
            curadas = eu.ler_fontes_curadas(caminho)
            grupos = {g['id']: g for g in eu.agrupar(curadas)}
        self.assertEqual(set(grupos), {'pl-rzeszow', 'pl-warszawa', 'de-berlin'})
        self.assertEqual([f['id'] for f in grupos['pl-rzeszow']['feeds']], ['pl-rz'])
        self.assertEqual([f['id'] for f in grupos['pl-warszawa']['feeds']], ['pl-wa'])
        self.assertEqual(grupos['pl-rzeszow']['zona'], [50.0, 21.9, 50.2, 22.2])
        self.assertEqual(grupos['pl-warszawa']['zona'], [52.1, 20.8, 52.3, 21.2])
        self.assertNotEqual(grupos['pl-rzeszow']['zona'], list(eu.PAIS_BBOX['pl']))

    def test_exclusao_nc_sa_e_404_curadas(self):
        with tempfile.TemporaryDirectory() as d:
            caminho = os.path.join(d, 'fontes.json')
            with open(caminho, 'w') as f:
                json.dump([
                    {'id': 'ts-pl-manikar-stronie-slaskie', 'nome': 'Manikar',
                     'pais': 'pl', 'pack': '', 'licenca': 'CC-BY-NC-SA-4.0',
                     'url': 'https://example.com/nc.zip', 'zona': [50.0, 20.0, 50.5, 20.5]},
                    {'id': 'ts-pl-oborniki-slaskie', 'nome': 'Oborniki',
                     'pais': 'pl', 'pack': '', 'licenca': 'MIT',
                     'url': 'https://example.com/404.zip', 'zona': [50.0, 20.0, 50.5, 20.5]},
                    {'id': 'ts-pl-normal', 'nome': 'Normal',
                     'pais': 'pl', 'pack': '', 'licenca': 'CC0-1.0',
                     'url': 'https://example.com/ok.zip', 'zona': [50.0, 20.0, 50.5, 20.5]},
                ], f)
            curadas = eu.ler_fontes_curadas(caminho)
        self.assertEqual([f['id'] for f in curadas], ['ts-pl-normal'])

    def test_seleccao_agrupamento_e_limites(self):
        rows = [
            linha_catalogo(id='f1', location_country_code='FR', location_subdivision_name='Auvergne-Rhône-Alpes'),
            linha_catalogo(id='f2', location_country_code='FR', location_subdivision_name='Auvergne-Rhône-Alpes',
                           urls_license='https://opendatacommons.org/licenses/odbl/1.0/',
                           location_bounding_box_minimum_latitude='44.0',
                           location_bounding_box_maximum_latitude='45.0',
                           location_bounding_box_minimum_longitude='0.0',
                           location_bounding_box_maximum_longitude='1.0'),
            linha_catalogo(id='f3', location_country_code='FR', location_subdivision_name='Brittany'),
            linha_catalogo(id='f4', location_country_code='FR', location_subdivision_name='Bretagne'),
            linha_catalogo(id='f5', location_country_code='FR', status='inactive'),
            linha_catalogo(id='f6', location_country_code='FR', urls_authentication_type='1'),
            linha_catalogo(id='f7', location_country_code='FR', urls_direct_download='http://example.com/a.zip'),
            linha_catalogo(id='f8', location_country_code='FR',
                           location_bounding_box_minimum_latitude='10.0',
                           location_bounding_box_maximum_latitude='11.0',
                           location_bounding_box_minimum_longitude='10.0',
                           location_bounding_box_maximum_longitude='11.0'),
            linha_catalogo(id='f9', location_country_code='FR',
                           location_bounding_box_maximum_latitude='134.0'),
            linha_catalogo(id='f10', location_country_code='FR',
                           urls_license='https://creativecommons.org/licenses/by-nc/4.0/'),
            linha_catalogo(id='f11', location_country_code='FR', urls_license=''),
            linha_catalogo(id='f12', location_country_code='FR', urls_license='https://exemplo.pt/termos'),
            linha_catalogo(id='f13', location_country_code='FR',
                           location_bounding_box_minimum_latitude='40.0',
                           location_bounding_box_maximum_latitude='50.0',
                           location_bounding_box_maximum_longitude='15.0'),
            linha_catalogo(id='f14', location_country_code='FR', urls_authentication_info='https://exemplo.pt/login'),
        ]
        feeds, rel = eu.selecionar_feeds(rows)
        self.assertEqual({f['id'] for f in feeds}, {'f1', 'f2', 'f3', 'f4'})
        self.assertEqual(rel['excluidos']['status'], 1)
        self.assertEqual(rel['excluidos']['autenticacao'], 2)
        self.assertEqual(rel['excluidos']['url_nao_https'], 1)
        self.assertEqual(rel['excluidos']['fora_europa'], 1)
        self.assertEqual(rel['excluidos']['bbox_invalido'], 1)
        self.assertEqual(rel['excluidos']['licenca_restritiva'], 1)
        self.assertEqual(rel['excluidos']['licenca_vazia'], 1)
        self.assertEqual(rel['excluidos']['licenca_desconhecida'], 1)
        self.assertEqual(len(rel['grandes']), 1)
        grupos = {g['id']: g for g in eu.agrupar(feeds)}
        self.assertEqual(set(grupos), {'fr-auvergne-rhone-alpes', 'fr-bretagne'})
        self.assertEqual(len(grupos['fr-bretagne']['feeds']), 2)
        self.assertEqual(grupos['fr-auvergne-rhone-alpes']['zona'], [44.0, 0.0, 45.5, 2.5])

    def test_divisao_grupo_grande(self):
        feeds = []
        for i in range(31):
            lon = float(i)
            feeds.append({
                'id': f'f{i:02d}', 'nome': f'F{i}', 'licenca': 'CC0-1.0',
                'url': 'https://example.com/f.zip', 'urls': ['https://example.com/f.zip'],
                'zona': (40.0, lon, 40.1, lon + 0.2), 'pais': 'pt', 'subdivisao': 'Teste', 'municipio': '',
            })
        grupos = eu.agrupar(feeds)
        self.assertEqual([g['id'] for g in grupos], ['pt-teste-1', 'pt-teste-2'])
        self.assertTrue(all(len(g['feeds']) <= eu.MAX_FEEDS_GRUPO for g in grupos))
        self.assertEqual(sum(len(g['feeds']) for g in grupos), 31)

    def test_partir_grupos_cobre_todas_as_partes(self):
        grupos = [{'id': f'g{i}'} for i in range(10)]
        partes = [eu.partir_grupos(grupos, k, 4) for k in (1, 2, 3, 4)]
        ids = [g['id'] for p in partes for g in p]
        self.assertEqual(sorted(ids), sorted(g['id'] for g in grupos))
        self.assertEqual(len(ids), len(set(ids)))
        for k in (1, 2, 3, 4):
            self.assertEqual(eu.partir_grupos(grupos, k, 4), grupos[k - 1::4])
        with self.assertRaises(ValueError):
            eu.partir_grupos(grupos, 0, 4)
        with self.assertRaises(ValueError):
            eu.partir_grupos(grupos, 5, 4)
        with self.assertRaises(ValueError):
            eu.partir_grupos(grupos, 1, 0)

    def test_fundir_partes_preserva_pt_remove_antigos_e_copia(self):
        with tempfile.TemporaryDirectory() as d:
            saida = os.path.join(d, 'packs')
            origem = os.path.join(d, 'partes')
            os.makedirs(saida)
            os.makedirs(origem)
            antigo_porto = {'ficheiro': 'porto.rpk.gz',
                            'fontes': [{'id': 'stcp', 'nome': 'STCP', 'licenca': 'CC0-1.0'}]}
            antigo_ch = {'ficheiro': 'ch-basel-city.rpk.gz',
                         'fontes': [{'id': 'mdb-1', 'nome': 'X', 'licenca': 'CC-BY-4.0'}]}
            antigo_nl = {'ficheiro': 'nl.rpk.gz',
                         'fontes': [{'id': 'ts-old', 'nome': 'Old', 'licenca': 'CC0-1.0'}]}
            velho = {'porto': antigo_porto, 'ch-basel-city': antigo_ch, 'nl': antigo_nl}
            for k in velho:
                with open(os.path.join(saida, k + '.rpk.gz'), 'wb') as f:
                    f.write(b'OLD' + k.encode())
                with open(os.path.join(saida, k + '.paragens.json'), 'wb') as f:
                    f.write(b'{}')
            novo_nl = {'ficheiro': 'nl.rpk.gz',
                       'fontes': [{'id': 'ts-nl-openov', 'nome': 'OpenOV', 'licenca': 'CC0-1.0'}]}
            novo_gb = {'ficheiro': 'gb-bods-london.rpk.gz',
                       'fontes': [{'id': 'ts-gb-bods-london', 'nome': 'BODS London', 'licenca': 'OGL-3.0'}]}
            with open(os.path.join(origem, 'nl.rpk.gz'), 'wb') as f:
                f.write(b'NEWNL')
            with open(os.path.join(origem, 'nl.paragens.json'), 'wb') as f:
                f.write(b'[1]')
            with open(os.path.join(origem, 'gb-bods-london.rpk.gz'), 'wb') as f:
                f.write(b'NEWGB')
            with open(os.path.join(origem, 'gb-bods-london.paragens.json'), 'wb') as f:
                f.write(b'[2]')
            m1 = {'_nome': 'parte-1.json', 'grupos': ['nl'],
                  'atualizados': {'nl': novo_nl},
                  'ficheiros': ['nl.rpk.gz', 'nl.paragens.json'], 'falhas': []}
            m2 = {'_nome': 'parte-2.json', 'grupos': ['gb-bods-london'],
                  'atualizados': {'gb-bods-london': novo_gb},
                  'ficheiros': ['gb-bods-london.rpk.gz', 'gb-bods-london.paragens.json'],
                  'falhas': ['fr-occitanie-2']}
            # faltam manifestos: não pode tocar no índice nem nos ficheiros
            with self.assertRaises(SystemExit):
                eu.fundir_partes(velho, [m1], saida, origem, partes_esperadas=2)
            with open(os.path.join(saida, 'nl.rpk.gz'), 'rb') as f:
                self.assertEqual(f.read(), b'OLDnl')
            novo, falhas, removidos = eu.fundir_partes(
                velho, [m1, m2], saida, origem, partes_esperadas=2)
            self.assertEqual(falhas, ['fr-occitanie-2'])
            self.assertEqual(removidos, ['ch-basel-city'])
            self.assertEqual(novo['porto'], antigo_porto)
            self.assertNotIn('ch-basel-city', novo)
            self.assertEqual(novo['nl'], novo_nl)
            self.assertEqual(novo['gb-bods-london'], novo_gb)
            for suf in ('.rpk.gz', '.paragens.json'):
                self.assertFalse(os.path.exists(os.path.join(saida, 'ch-basel-city' + suf)))
                self.assertTrue(os.path.exists(os.path.join(saida, 'porto' + suf)))
            with open(os.path.join(saida, 'nl.rpk.gz'), 'rb') as f:
                self.assertEqual(f.read(), b'NEWNL')
            with open(os.path.join(saida, 'gb-bods-london.rpk.gz'), 'rb') as f:
                self.assertEqual(f.read(), b'NEWGB')
            with open(os.path.join(saida, 'gb-bods-london.paragens.json'), 'rb') as f:
                self.assertEqual(f.read(), b'[2]')
            # ficheiro em falta aborta antes de escrever
            m3 = {'_nome': 'parte-2.json', 'grupos': ['gb-bods-london'],
                  'atualizados': {'gb-bods-london': novo_gb},
                  'ficheiros': ['nao-existe.rpk.gz'], 'falhas': []}
            with self.assertRaises(SystemExit):
                eu.fundir_partes(novo, [m1, m3], saida, origem, partes_esperadas=2)

    def test_cli_parte_manifesto_e_fundir(self):
        with tempfile.TemporaryDirectory() as d:
            zips = os.path.join(d, 'zips')
            saida = os.path.join(d, 'packs')
            origem = os.path.join(d, 'partes')
            os.makedirs(zips)
            os.makedirs(saida)
            os.makedirs(origem)
            criar_gtfs(os.path.join(zips, 'mdb-1.zip'))
            criar_gtfs(os.path.join(zips, 'mdb-2.zip'), tz='Europe/Madrid')
            campos = sorted(linha_catalogo().keys())
            cat = os.path.join(d, 'catalog.csv')
            with open(cat, 'w', newline='') as f:
                w = csv.DictWriter(f, fieldnames=campos)
                w.writeheader()
                for fid, cc, sub in (('mdb-1', 'PT', 'Teste'),
                                     ('mdb-2', 'ES', 'Teste')):
                    w.writerow(linha_catalogo(
                        id=fid, location_country_code=cc, location_subdivision_name=sub,
                        location_bounding_box_minimum_latitude='40.0',
                        location_bounding_box_maximum_latitude='40.1',
                        location_bounding_box_minimum_longitude='-8.1',
                        location_bounding_box_maximum_longitude='-8.0'))
            args = ['--catalogo', cat, '--zips', zips, '--saida', saida, '--de', '20260110', '--dias', '3']
            manifestos = []
            for k in (1, 2):
                m = os.path.join(origem, f'parte-{k}.json')
                eu.main(args + ['--parte', f'{k}/2', '--manifesto', m])
                with open(m) as f:
                    man = json.load(f)
                self.assertEqual(len(man['grupos']), 1)
                self.assertEqual(list(man['atualizados']), man['grupos'])
                self.assertEqual(man['falhas'], [])
                # simula o artefacto: manifestos e ficheiros na mesma pasta
                for ficheiro in man['ficheiros']:
                    with open(os.path.join(saida, ficheiro), 'rb') as fi, \
                            open(os.path.join(origem, ficheiro), 'wb') as fo:
                        fo.write(fi.read())
            # índice base antigo com entrada de outro país que não é gerada
            with open(os.path.join(saida, 'index.json')) as f:
                idx = json.load(f)
            idx['fr-antigo'] = {'ficheiro': 'fr-antigo.rpk.gz',
                                'fontes': [{'id': 'tdg-1', 'nome': 'X', 'licenca': 'Etalab-2.0'}]}
            with open(os.path.join(saida, 'index.json'), 'w') as f:
                json.dump(idx, f)
            with open(os.path.join(saida, 'fr-antigo.rpk.gz'), 'wb') as f:
                f.write(b'OLD')
            eu.main(['--fundir', origem, '--partes', '2', '--saida', saida])
            with open(os.path.join(saida, 'index.json')) as f:
                final = json.load(f)
            self.assertEqual(set(final), {'pt-teste', 'es-teste'})
            self.assertFalse(os.path.exists(os.path.join(saida, 'fr-antigo.rpk.gz')))
            self.assertTrue(os.path.exists(os.path.join(saida, 'pt-teste.rpk.gz')))
            self.assertTrue(os.path.exists(os.path.join(saida, 'es-teste.rpk.gz')))

    def test_config_packs_pt_cp_metro_smtuc_tub(self):
        continente = {'porto', 'lisboa', 'coimbra', 'aveiro', 'tamega-sousa',
                      'alto-tamega', 'medio-tejo', 'tras-os-montes', 'algarve',
                      'alentejo', 'beira-interior', 'douro', 'oeste', 'braganca',
                      'braga'}
        for cidade, c in bp.CIDADES.items():
            ids = [f[0] for f in c['fontes']]
            self.assertEqual(len(ids), len(set(ids)), cidade)
            tem_cp = 'cp' in ids
            self.assertEqual(tem_cp, cidade in continente or cidade == 'cp', cidade)
        cp = bp.CIDADES['cp']
        self.assertEqual(cp['zona'], (36.8, -9.7, 42.3, -6.0))
        self.assertEqual(cp['fontes'], [bp.FONTE_CP])
        self.assertEqual(bp.FONTE_CP, (
            'cp', 'CP — Comboios de Portugal, E.P.E. — traçados © OpenStreetMap contributors (ODbL 1.0)',
            'CC-BY-4.0 + ODbL-1.0', 'gtfs/cp/cp.zip'))
        lisboa = {f[0]: f for f in bp.CIDADES['lisboa']['fontes']}
        self.assertEqual(lisboa['metro-lisboa'][3], 'gtfs/metro-lisboa/metro-lisboa.zip')
        self.assertIn('OpenStreetMap', lisboa['metro-lisboa'][1])
        self.assertIn('ODbL', lisboa['metro-lisboa'][2])
        coimbra = {f[0]: f for f in bp.CIDADES['coimbra']['fontes']}
        self.assertEqual(coimbra['smtuc'][3], 'gtfs/smtuc/smtuc.zip')
        braga = bp.CIDADES['braga']
        self.assertEqual(braga['zona'], (41.45, -8.55, 41.65, -8.3))
        tub = {f[0]: f for f in braga['fontes']}['tub-braga']
        self.assertEqual(tub[3], 'https://www.tub.pt/developer/gtfs/feed/tub.zip')
        self.assertIn('tub-braga', {f[0] for f in braga['fontes']})
        self.assertNotIn('cp', {f[0] for f in bp.CIDADES['madeira']['fontes']})
        self.assertNotIn('cp', {f[0] for f in bp.CIDADES['acores']['fontes']})

    def test_chaves_live_keys_generico(self):
        def fnv32(texto):
            h = 0x811c9dc5
            for b in texto.encode('utf-8'):
                h = ((h ^ b) * 0x01000193) & 0xffffffff
            return h or 1
        tid = 'trip_12345_ABC'
        self.assertEqual(bp.chaves('mdb-3676', tid),
                         (fnv32('mdb-3676:' + tid), 0))
        self.assertEqual(bp.chaves('mdb-3676', ''), (0, 0))
        self.assertEqual(bp.chaves('stcp', '107_0_2|340|D1|T2|N14'),
                         (fnv32('stcp:' + '107_0_2|D1|T2|N14'), fnv32('stcp#107_0_2')))
        self.assertEqual(bp.chaves('carris', '5465_20260606_199_3_3'),
                         (fnv32('carris:5465_20260606_199_3_3'),
                          fnv32('carris#199_3')))
        self.assertEqual(bp.chaves('cp', '5104_20261213'),
                         (fnv32('cp:5104'), 0))

    def test_fazer_fuso_frequencias(self):
        with tempfile.TemporaryDirectory() as d:
            za = os.path.join(d, 'a.zip')
            zb = os.path.join(d, 'b.zip')
            criar_gtfs(za, tz='Europe/Lisbon', frequencias=True)
            criar_gtfs(zb, tz='Europe/Madrid', t1='10:00:00', t2='10:10:00')
            b, mapa, porfonte, paragens, viagens, vazios, fuso = bp.fazer(
                [('a', za), ('b', zb)], (39.9, -8.1, 40.1, -7.9), 20260110, 20260112)
            self.assertEqual(fuso, 'Europe/Lisbon')
            self.assertEqual(porfonte, {'a': 2, 'b': 1})
            self.assertEqual(viagens, 3)
            self.assertEqual(len(mapa), 4)
            ver, npos, total, tempos = ler_tempos_pack(b)
            self.assertEqual((ver, npos, total), (2, 4, 3))
            self.assertIn(21600, tempos)        # frequência 06:00 do feed a
            self.assertIn(25200, tempos)        # frequência 07:00 do feed a
            self.assertIn(32400, tempos)        # 10:00 Madrid -> 09:00 Lisboa
            self.assertIn(33000, tempos)        # 10:10 Madrid -> 09:10 Lisboa
            self.assertNotIn(36000, tempos)
            self.assertEqual(bp.acerto_fuso('Asia/Kolkata', 'Europe/Lisbon', 20260101, 20260401),
                             (-19800, 20260328))

    def test_cli_offline_preserva_index(self):
        with tempfile.TemporaryDirectory() as d:
            zips = os.path.join(d, 'zips')
            saida = os.path.join(d, 'packs')
            os.makedirs(zips)
            os.makedirs(saida)
            criar_gtfs(os.path.join(zips, 'f1.zip'))
            criar_gtfs(os.path.join(zips, 'f3.zip'))
            campos = sorted(linha_catalogo().keys())
            cat = os.path.join(d, 'catalog.csv')
            with open(cat, 'w', newline='') as f:
                w = csv.DictWriter(f, fieldnames=campos)
                w.writeheader()
                bbox = dict(location_bounding_box_minimum_latitude='39.9',
                            location_bounding_box_maximum_latitude='40.1',
                            location_bounding_box_minimum_longitude='-8.1',
                            location_bounding_box_maximum_longitude='-7.9')
                w.writerow(linha_catalogo(id='f1', location_country_code='PT',
                                          location_subdivision_name='Teste', **bbox))
                w.writerow(linha_catalogo(id='f2', location_country_code='PT',
                                          location_subdivision_name='Falha', **bbox))
                w.writerow(linha_catalogo(id='f3', location_country_code='PT',
                                          location_subdivision_name='Encolhe', **bbox))
            antigo_porto = {'ficheiro': 'porto.rpk.gz', 'zona': [40.95, -8.8, 41.42, -8.3], 'de': 20260101,
                            'ate': 20260120, 'fuso': 'Europe/Lisbon', 'bytes': 3, 'sha256': 'abc',
                            'paragens': 1, 'viagens': 1, 'viagens_por_fonte': {'stcp': 1},
                            'fontes': [{'id': 'stcp', 'nome': 'STCP', 'licenca': 'CC0-1.0'}]}
            antigo_falha = dict(antigo_porto, ficheiro='pt-falha.rpk.gz')
            antigo_encolhe = dict(antigo_porto, ficheiro='pt-encolhe.rpk.gz',
                                  viagens_por_fonte={'f3': 100})
            # fonte antiga que saiu do grupo (ex.: feed corrigido para outro país)
            # não deve contar como encolhimento
            antigo_teste = dict(antigo_porto, ficheiro='pt-teste.rpk.gz',
                                viagens_por_fonte={'tdg-999': 100})
            velho = {'porto': antigo_porto, 'pt-falha': antigo_falha,
                     'pt-encolhe': antigo_encolhe, 'pt-teste': antigo_teste}
            with open(os.path.join(saida, 'index.json'), 'w') as f:
                json.dump(velho, f)
            for nome in ('porto.rpk.gz', 'pt-falha.rpk.gz', 'pt-encolhe.rpk.gz'):
                with open(os.path.join(saida, nome), 'wb') as f:
                    f.write(b'OLD' + nome.encode())
            args = ['--catalogo', cat, '--zips', zips, '--saida', saida, '--de', '20260110', '--dias', '3']
            with self.assertRaises(SystemExit):
                eu.main(args)
            with open(os.path.join(saida, 'index.json')) as f:
                idx = json.load(f)
            self.assertEqual(idx['porto'], antigo_porto)
            self.assertEqual(idx['pt-falha'], antigo_falha)
            self.assertEqual(idx['pt-encolhe'], antigo_encolhe)
            with open(os.path.join(saida, 'pt-falha.rpk.gz'), 'rb') as f:
                self.assertEqual(f.read(), b'OLDpt-falha.rpk.gz')
            with open(os.path.join(saida, 'pt-encolhe.rpk.gz'), 'rb') as f:
                self.assertEqual(f.read(), b'OLDpt-encolhe.rpk.gz')
            novo = idx['pt-teste']
            self.assertEqual(novo['ficheiro'], 'pt-teste.rpk.gz')
            self.assertEqual(novo['fuso'], 'Europe/Lisbon')
            self.assertEqual(novo['zona'], [39.9, -8.1, 40.1, -7.9])
            self.assertEqual(novo['paragens'], 2)
            self.assertGreater(novo['viagens'], 0)
            self.assertEqual(novo['viagens_por_fonte'], {'f1': novo['viagens']})
            with open(os.path.join(saida, 'pt-teste.rpk.gz'), 'rb') as f:
                gz = f.read()
            self.assertEqual(novo['bytes'], len(gz))
            self.assertEqual(novo['sha256'], __import__('hashlib').sha256(gz).hexdigest())
            self.assertEqual(gz, gzip.compress(gzip.decompress(gz), 9, mtime=0))
            self.assertTrue(os.path.exists(os.path.join(saida, 'pt-teste.paragens.json')))
            # repetir só este grupo dá exactamente o mesmo pacote (gzip determinístico)
            eu.main(args + ['--so', 'pt-teste'])
            with open(os.path.join(saida, 'index.json')) as f:
                idx2 = json.load(f)
            self.assertEqual(idx2['pt-teste']['sha256'], novo['sha256'])


if __name__ == '__main__':
    unittest.main()
