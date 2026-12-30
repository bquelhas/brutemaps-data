#!/usr/bin/env python3
"""Testes sem rede para atualizar_mensal.py."""
import datetime
import gzip
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import atualizar_mensal as A


def _criar_zip_gtfs(path, trips=3, start='20261229', end='20271231'):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('trips.txt', 'route_id,service_id,trip_id\n' +
                   ''.join(f'R,S,T{i}\n' for i in range(trips)))
        z.writestr('calendar.txt',
                   'service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n'
                   f'S,1,1,1,1,1,0,0,{start},{end}\n')
    return path


class TestDatasEJanelas(unittest.TestCase):
    def test_parse_data_formatos(self):
        self.assertEqual(A.parse_data('20261229'), datetime.date(2026, 12, 29))
        self.assertEqual(A.parse_data('2026-12-29'), datetime.date(2026, 12, 29))
        self.assertEqual(A.parse_data('2026-12-29T10:15:00Z'), datetime.date(2026, 12, 29))
        self.assertEqual(A.parse_data(datetime.datetime(2026, 12, 29, 1, 2)), datetime.date(2026, 12, 29))
        self.assertIsNone(A.parse_data(''))
        self.assertIsNone(A.parse_data('2026-13-40'))
        self.assertIsNone(A.parse_data('abc'))
        self.assertEqual(A.iso_de_data_gtfs('20271231'), '2027-12-31')
        self.assertEqual(A.formatar_data_pt('2026-12-29'), '29 dez 2026')

    def test_estado_validade(self):
        hoje = datetime.date(2026, 12, 29)
        self.assertEqual(A.estado_validade(datetime.date(2026, 12, 28), hoje), ('expirado', -1))
        self.assertEqual(A.estado_validade(hoje, hoje), ('a-expirar', 0))
        self.assertEqual(A.estado_validade(datetime.date(2027, 2, 12), hoje), ('a-expirar', 45))
        self.assertEqual(A.estado_validade(datetime.date(2027, 2, 13), hoje), ('ok', 46))
        self.assertEqual(A.estado_validade(None, hoje), ('sem-data', None))

    def test_janela_do_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            zp = _criar_zip_gtfs(Path(tmp) / 'f.zip', trips=4, start='20261229', end='20271231')
            n, ini, fim = A.janela_do_zip(zp)
            self.assertEqual(n, 4)
            self.assertEqual(ini, datetime.date(2026, 12, 29))
            self.assertEqual(fim, datetime.date(2027, 12, 31))


class TestPodaRaw(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.old_state, self.old_log = A.STATE, A.LOG
        A.STATE = Path(self.tmp.name) / 'state'
        A.LOG = A.STATE / 'log.txt'
        self.addCleanup(lambda: (setattr(A, 'STATE', self.old_state), setattr(A, 'LOG', self.old_log)))

    def test_podar_rede_expressos(self):
        work = Path(self.tmp.name) / 're'
        work.mkdir()
        hoje = datetime.date(2026, 12, 29)
        (work / 'raw_lis_por.json').write_text(json.dumps([
            {'date': '2026-12-27', 'response': {}},
            {'date': '2026-12-28', 'response': {}},
            {'date': '2026-12-29', 'response': {}},
            {'date': '2027-01-05', 'response': {}},
        ]), encoding='utf-8')
        (work / 'rede_itineraries.json').write_text(json.dumps({
            'a:2026-12-27': {'x': 1}, 'a:2026-12-28': {'x': 2},
            'a:2026-12-29': {'x': 3}, 'a:2027-01-05': {'x': 4},
        }), encoding='utf-8')
        A.podar_rede_expressos(work, hoje)
        datas = [r['date'] for r in json.load(open(work / 'raw_lis_por.json'))]
        self.assertEqual(datas, ['2026-12-28', '2026-12-29', '2027-01-05'])
        itin = json.load(open(work / 'rede_itineraries.json'))
        self.assertEqual(sorted(itin), ['a:2026-12-28', 'a:2026-12-29', 'a:2027-01-05'])

    def test_podar_gipsyy(self):
        work = Path(self.tmp.name) / 'gip'
        raw_dir = work / 'raw_gipsyy'
        raw_dir.mkdir(parents=True)
        f = raw_dir / 'trips_lis_por_madrid.json.gz'
        with gzip.open(f, 'wt', encoding='utf-8') as gz:
            json.dump({'2026-12-27': {'x': 1}, '2026-12-28': {'x': 2}, '2027-01-02': {'x': 3}}, gz)
        A.podar_gipsyy(work, datetime.date(2026, 12, 29))
        with gzip.open(f, 'rt', encoding='utf-8') as gz:
            novo = json.load(gz)
        self.assertEqual(sorted(novo), ['2026-12-28', '2027-01-02'])


class TestColapso(unittest.TestCase):
    def test_colapso_viagens(self):
        self.assertFalse(A.viagens_colapsaram(0, 0))
        self.assertFalse(A.viagens_colapsaram(0, 10))
        self.assertTrue(A.viagens_colapsaram(100, 0))
        self.assertTrue(A.viagens_colapsaram(100, 49))
        self.assertFalse(A.viagens_colapsaram(100, 50))
        self.assertFalse(A.viagens_colapsaram(100, 120))
        self.assertTrue(A.viagens_colapsaram(100, 69, queda_max=0.3))
        self.assertFalse(A.viagens_colapsaram(100, 70, queda_max=0.3))

    def test_hash_zip_ignora_timestamps(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = Path(tmp) / 'a.zip'
            b = Path(tmp) / 'b.zip'
            with zipfile.ZipFile(a, 'w') as z:
                z.writestr(zipfile.ZipInfo('trips.txt', (2026, 1, 1, 0, 0, 0)), 'x\n')
            with zipfile.ZipFile(b, 'w') as z:
                z.writestr(zipfile.ZipInfo('trips.txt', (2026, 12, 31, 0, 0, 0)), 'x\n')
            self.assertEqual(A.conteudo_zip_hash(a), A.conteudo_zip_hash(b))
            with zipfile.ZipFile(b, 'w') as z:
                z.writestr(zipfile.ZipInfo('trips.txt', (2026, 12, 31, 0, 0, 0)), 'y\n')
            self.assertNotEqual(A.conteudo_zip_hash(a), A.conteudo_zip_hash(b))


class TestPdfCheck(unittest.TestCase):
    def test_diferencas_pdf(self):
        base = {'https://exemplo/a.pdf': {'status': 200, 'sha256': 'aaa', 'etag': '1'},
                'https://exemplo/b.pdf': {'status': 200, 'etag': '2'}}
        self.assertEqual(A.diferencas_pdf(base, base), [])
        mudado = json.loads(json.dumps(base))
        mudado['https://exemplo/a.pdf']['sha256'] = 'bbb'
        dif = A.diferencas_pdf(base, mudado)
        self.assertTrue(any('a.pdf' in d and 'sha256' in d for d in dif))
        mudado2 = dict(base)
        mudado2['https://exemplo/c.pdf'] = {'status': 200, 'sha256': 'c'}
        dif2 = A.diferencas_pdf(base, mudado2)
        self.assertTrue(any('nova fonte' in d and 'c.pdf' in d for d in dif2))
        removido = {'https://exemplo/a.pdf': base['https://exemplo/a.pdf']}
        dif3 = A.diferencas_pdf(base, removido)
        self.assertTrue(any('removida' in d and 'b.pdf' in d for d in dif3))
        erro = json.loads(json.dumps(base))
        erro['https://exemplo/a.pdf'] = {'erro': 'timeout'}
        self.assertEqual(A.diferencas_pdf(base, erro), [])

    def test_verificar_pdfs_baseline_e_alteracao(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            old_gtfs = A.GTFS
            A.GTFS = tmp / 'gtfs'
            self.addCleanup(lambda: setattr(A, 'GTFS', old_gtfs))
            _criar_zip_gtfs(A.GTFS / 'aveirobus' / 'aveirobus.zip', trips=5,
                            start='20200101', end='20200102')
            state = tmp / 'state' / 'pdf-check.json'
            chamadas = {'n': 0}

            def fetcher(url, metodo):
                chamadas['n'] += 1
                if url.endswith('/circuito-urbano'):
                    return {'status': 200, 'sha256': 'v1' if chamadas['n'] < 1000 else 'v1'}
                return {'status': 200, 'etag': 'e1'}

            r1 = A.verificar_pdfs(hoje=datetime.date(2026, 12, 29), fetcher=fetcher,
                                  state_path=state, atualizar_estado=True)
            self.assertTrue(state.is_file())
            ave1 = next(r for r in r1 if r['id'] == 'aveirobus')
            self.assertTrue(ave1['baseline'])
            self.assertEqual(ave1['mudancas'], [])
            self.assertIn('EXPIRADO', ave1['validade'])
            estado = json.load(open(state, encoding='utf-8'))
            self.assertIn('aveirobus', estado['feeds'])

            def fetcher2(url, metodo):
                if url.endswith('/circuito-urbano'):
                    return {'status': 200, 'sha256': 'v2'}
                return {'status': 200, 'etag': 'e1'}

            r2 = A.verificar_pdfs(hoje=datetime.date(2026, 12, 29), fetcher=fetcher2,
                                  state_path=state, atualizar_estado=True)
            ave2 = next(r for r in r2 if r['id'] == 'aveirobus')
            self.assertFalse(ave2['baseline'])
            self.assertTrue(any('circuito-urbano' in d for d in ave2['mudancas']))

    def test_verificar_pdfs_sem_alterar_estado(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            state = tmp / 'pdf-check.json'
            def fetcher(url, metodo):
                return {'status': 200, 'sha256': 'x'}
            A.verificar_pdfs(hoje=datetime.date(2026, 12, 29), fetcher=fetcher,
                             state_path=state, atualizar_estado=False)
            self.assertFalse(state.exists())


class TestSecoNaoAlteraFicheiros(unittest.TestCase):
    def _snapshot(self, root):
        out = {}
        for p in sorted(Path(root).rglob('*')):
            if p.is_file():
                out[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
        return out

    def test_seco_nao_altera_arvore(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            repo = tmp / 'repo'
            repo.mkdir()
            shutil.copy2(Path(__file__).resolve().parent / 'atualizar_mensal.py', repo / 'atualizar_mensal.py')
            (repo / 'rt.json').write_text('{"fontes": []}', encoding='utf-8')
            (repo / 'gtfs' / 'demo').mkdir(parents=True)
            _criar_zip_gtfs(repo / 'gtfs' / 'demo' / 'demo.zip', trips=2,
                            start='20261229', end='20271231')
            antes = self._snapshot(repo)
            env = os.environ.copy()
            env['HOME'] = str(tmp / 'home')
            env['BRUTEMAPS_STATE_DIR'] = str(tmp / 'state')
            env['BRUTEMAPS_CACHE_DIR'] = str(tmp / 'cache')
            r = subprocess.run([sys.executable, str(repo / 'atualizar_mensal.py'), '--seco'],
                               cwd=str(repo), env=env, text=True, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            depois = self._snapshot(repo)
            self.assertEqual(antes, depois)


if __name__ == '__main__':
    unittest.main()
