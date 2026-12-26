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
        }
        for url, spdx in abertas.items():
            self.assertEqual(eu.classificar_licenca(url)[0], spdx, url)
        self.assertEqual(eu.classificar_licenca('')[1], 'vazia')
        self.assertEqual(eu.classificar_licenca('https://creativecommons.org/licenses/by-nc/4.0/')[1], 'restritiva')
        self.assertEqual(eu.classificar_licenca('https://creativecommons.org/licenses/by-nd/4.0/')[1], 'restritiva')
        self.assertEqual(eu.classificar_licenca('https://exemplo.pt/termos')[1], 'desconhecida')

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
            velho = {'porto': antigo_porto, 'pt-falha': antigo_falha, 'pt-encolhe': antigo_encolhe}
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
