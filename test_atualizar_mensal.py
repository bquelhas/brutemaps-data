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
from types import SimpleNamespace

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
            env['BRUTEMAPS_GH'] = '0'
            r = subprocess.run([sys.executable, str(repo / 'atualizar_mensal.py'), '--seco'],
                               cwd=str(repo), env=env, text=True, capture_output=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            depois = self._snapshot(repo)
            self.assertEqual(antes, depois)
            self.assertTrue((tmp / 'state' / 'ultima-execucao.json').is_file())


class TestActualizacoesEFalhas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.olds = {k: getattr(A, k) for k in ('STATE', 'LOG', 'FEEDS_API_ORDEM')}
        self.addCleanup(lambda: [setattr(A, k, v) for k, v in self.olds.items()])
        A.STATE = Path(self.tmp.name) / 'state'
        A.LOG = A.STATE / 'log.txt'

    def test_tpac_no_catalogo_api(self):
        self.assertIn('tpac', A.FEEDS_API)
        self.assertEqual(A.normalizar_id_api('TPAC'), 'tpac')
        self.assertEqual(A.normalizar_id_api('tpac-tac'), 'tpac')
        self.assertIn('tpac', A.FEEDS_API_ORDEM)
        self.assertEqual(A.FEEDS_API['tpac']['tipo'], 'tpac')
        self.assertIn('tpac', A.ESTAGIADORES_API)
        self.assertTrue((Path(__file__).resolve().parent / 'gtfs' / 'tpac' / 'scripts' /
                         'fetch_optmove.py').is_file())

    def test_falha_numa_fonte_nao_para_as_outras(self):
        A.FEEDS_API_ORDEM = ['taa', 'averomar']
        args = SimpleNamespace(api=True, tudo=True, so='', dias=60, sem_publicar=False)
        chamadas = []
        orig_re, orig_gip, orig_api = (A.actualizar_rede_expressos, A.actualizar_gipsyy,
                                       A.actualizar_api_feed)

        def re_falha(a, h):
            chamadas.append('rede-expressos')
            raise RuntimeError('scrape em baixo')

        def gip_ok(a, h):
            chamadas.append('gipsyy')
            return {'id': 'gipsyy', 'inicio': '2026-12-30', 'fim': '2027-03-01', 'viagens': 10}

        def api_ok(fid, a, h):
            chamadas.append(fid)
            if fid == 'averomar':
                raise RuntimeError('API 503')
            return {'id': fid, 'inicio': '2026-12-30', 'fim': '2027-12-31', 'viagens': 5}

        A.actualizar_rede_expressos = re_falha
        A.actualizar_gipsyy = gip_ok
        A.actualizar_api_feed = api_ok
        try:
            feeds, falhas = A.correr_actualizacoes(args, datetime.date(2026, 12, 30),
                                                  escolhidos={'rede-expressos', 'gipsyy',
                                                              'taa', 'averomar'})
        finally:
            A.actualizar_rede_expressos = orig_re
            A.actualizar_gipsyy = orig_gip
            A.actualizar_api_feed = orig_api
        self.assertEqual([f['id'] for f in feeds], ['gipsyy', 'taa'])
        self.assertEqual([f['id'] for f in falhas], ['rede-expressos', 'averomar'])
        self.assertEqual(chamadas, ['rede-expressos', 'gipsyy', 'taa', 'averomar'])

    def test_guardar_ultima_execucao(self):
        old = A.ULTIMA_EXECUCAO
        self.addCleanup(lambda: setattr(A, 'ULTIMA_EXECUCAO', old))
        A.ULTIMA_EXECUCAO = A.STATE / 'ultima.json'
        args = SimpleNamespace(seco=False, sem_publicar=True, api=True, pdf_check=True,
                               tudo=True, so='', dias=60)
        A.guardar_ultima_execucao(
            datetime.datetime(2026, 12, 30, 3, 0), args,
            [{'id': 'taa', 'viagens': 10}], [{'id': 'gipsyy', 'erro': 'x'}],
            [{'id': 'tumg', 'mudancas': ['mudou'], 'erros': []},
             {'id': 'pico', 'mudancas': [], 'erros': ['timeout']}],
            Path('/tmp/rel.md'), 3)
        d = json.loads(A.ULTIMA_EXECUCAO.read_text(encoding='utf-8'))
        self.assertEqual(d['feeds_actualizados'][0]['id'], 'taa')
        self.assertEqual(d['falhas'][0]['id'], 'gipsyy')
        self.assertEqual(d['pdf']['alterados'], ['tumg'])
        self.assertEqual(d['pdf']['com_erros'], ['pico'])
        self.assertEqual(d['avisos_expiracao'], 3)


class TestRelatorioEFontes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        tmp = Path(self.tmp.name)
        self.olds = {k: getattr(A, k) for k in ('GTFS', 'AQUI', 'STATE', 'LOG', 'CATALOGO')}
        self.addCleanup(lambda: [setattr(A, k, v) for k, v in self.olds.items()])
        A.GTFS = tmp / 'gtfs'
        A.AQUI = tmp
        A.STATE = tmp / 'state'
        A.LOG = A.STATE / 'log.txt'
        A.CATALOGO = tmp / 'gtfs-pt.json'
        (tmp / 'packs').mkdir(parents=True)
        (tmp / 'packs' / 'index.json').write_text('{}', encoding='utf-8')
        (tmp / 'rt.json').write_text('{"fontes": []}', encoding='utf-8')

    def test_dias_esperados_cron(self):
        self.assertEqual(A.dias_esperados_cron('0 2 * * *'), 1)
        self.assertEqual(A.dias_esperados_cron('0 3 * * 1'), 7)
        self.assertEqual(A.dias_esperados_cron('0 4 1 * *'), 31)

    def test_relatorio_expiracao_por_catalogo_e_grupos(self):
        # hoje fixo 2026-12-30: expirado, <14, 14-29, 30-45 e ok
        _criar_zip_gtfs(A.GTFS / 'exp' / 'exp.zip', trips=2, start='20260101', end='20261229')
        _criar_zip_gtfs(A.GTFS / 'curto' / 'curto.zip', trips=3, start='20260101', end='20270105')
        _criar_zip_gtfs(A.GTFS / 'medio' / 'medio.zip', trips=4, start='20260101', end='20270119')
        _criar_zip_gtfs(A.GTFS / 'aviso' / 'aviso.zip', trips=5, start='20260101', end='20270205')
        _criar_zip_gtfs(A.GTFS / 'ok' / 'ok.zip', trips=6, start='20260101', end='20271231')
        catalogo = {'fontes': [
            {'id': 'exp', 'url': 'https://x/gtfs/exp/exp.zip'},
            {'id': 'curto', 'url': 'https://x/gtfs/curto/curto.zip'},
            {'id': 'medio', 'url': 'https://x/gtfs/medio/medio.zip'},
            {'id': 'aviso', 'url': 'https://x/gtfs/aviso/aviso.zip'},
            {'id': 'ok', 'url': 'https://x/gtfs/ok/ok.zip'},
            {'id': 'externo', 'url': 'https://exemplo.pt/feed.zip'},
        ]}
        A.CATALOGO.write_text(json.dumps(catalogo), encoding='utf-8')
        rel, avisos = A.verificar_fontes(hoje=datetime.date(2026, 12, 30), workflows=False)
        texto = rel.read_text(encoding='utf-8')
        self.assertEqual(avisos, 4)  # expirado + <14 + 14-29 + 30-45
        self.assertIn('## Feeds GTFS locais', texto)
        self.assertIn('Expiram em <14 dias', texto)
        self.assertIn('Expiram em 14–29 dias', texto)
        self.assertIn('## Validade por fonte do catálogo', texto)
        self.assertIn('**`exp`**', texto)
        self.assertIn('EXPIRADO', texto)
        self.assertIn('`externo`', texto)
        self.assertIn('**`curto`**', texto)
        self.assertIn('**`medio`**', texto)
        self.assertNotIn('**`ok`**', texto)
        self.assertIn('Verificação de workflows desactivada', texto)

    def test_workflows_falha_atraso_e_ok(self):
        tmp = Path(self.tmp.name)
        wdir = tmp / '.github' / 'workflows'
        wdir.mkdir(parents=True)
        (wdir / 'a.yml').write_text('name: Diário\non:\n  schedule: [{ cron: "0 2 * * *" }]\n',
                                    encoding='utf-8')
        (wdir / 'b.yml').write_text('name: Semanal\non:\n  schedule: [{ cron: "0 3 * * 1" }]\n',
                                    encoding='utf-8')
        (wdir / 'c.yml').write_text('name: Mau\non:\n  schedule: [{ cron: "0 3 * * 1" }]\n',
                                    encoding='utf-8')
        agora = datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00', 'Z')

        def fake_gh(args):
            url = args[0]
            if url.endswith('/actions/workflows'):
                return {'workflows': [
                    {'id': 1, 'path': '.github/workflows/a.yml'},
                    {'id': 2, 'path': '.github/workflows/b.yml'},
                    {'id': 3, 'path': '.github/workflows/c.yml'},
                ]}
            if '/1/runs' in url:
                return {'workflow_runs': [{'status': 'completed', 'conclusion': 'success',
                                           'created_at': agora, 'html_url': 'u1'}]}
            if '/2/runs' in url:
                return {'workflow_runs': [{'status': 'completed', 'conclusion': 'success',
                                           'created_at': '2020-01-01T00:00:00Z', 'html_url': 'u2'}]}
            if '/3/runs' in url:
                return {'workflow_runs': [{'status': 'completed', 'conclusion': 'failure',
                                           'created_at': agora, 'html_url': 'u3'}]}
            raise AssertionError(url)

        wfs = A.estado_workflows(gh_runner=fake_gh)
        por = {w['path']: w['estado'] for w in wfs}
        self.assertEqual(por['.github/workflows/a.yml'], 'ok')
        self.assertEqual(por['.github/workflows/b.yml'], 'ATRASADO')
        self.assertEqual(por['.github/workflows/c.yml'], 'FALHA')
        rel, _ = A.verificar_fontes(hoje=datetime.date(2026, 12, 30), workflows=True,
                                    gh_runner=fake_gh)
        texto = rel.read_text(encoding='utf-8')
        self.assertIn('**FALHA**', texto)
        self.assertIn('**ATRASADO**', texto)

    def test_workflows_indisponivel_nao_parte(self):
        wdir = Path(self.tmp.name) / '.github' / 'workflows'
        wdir.mkdir(parents=True)
        (wdir / 'a.yml').write_text('name: Diário\non:\n  schedule: [{ cron: "0 2 * * *" }]\n',
                                    encoding='utf-8')

        def fake_gh(_args):
            raise RuntimeError('gh não autenticado')

        rel, _ = A.verificar_fontes(hoje=datetime.date(2026, 12, 30), workflows=True,
                                    gh_runner=fake_gh)
        texto = rel.read_text(encoding='utf-8')
        self.assertIn('Estado dos workflows indisponível', texto)


class TestPdfNovos(unittest.TestCase):
    def test_novas_fontes_pdf_registadas(self):
        for fid in ('tumg', 'cim-douro-restantes', 'ribatejana-verde', 'tejo-restantes',
                    'pinhel-siga-o-falcao', 'trancoso-sim', 'atlanticoline',
                    'atlantic-ferries', 'porto-santo-line', 'cim-ave', 'vamus',
                    'algarve-a-onda', 'algarve-proximo-faro', 'tejo-restantes'):
            self.assertIn(fid, A.FEEDS_PDF, fid)
            fontes = A.fontes_pdf_para(fid, A.FEEDS_PDF[fid])
            self.assertTrue(fontes, fid)
            for url in fontes:
                self.assertTrue(url.startswith('http'), url)

    def test_verificar_pdfs_somente_tumg(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / 'pdf-check.json'

            def fetcher(url, metodo):
                return {'status': 200, 'sha256': 'abc'} if metodo == 'corpo' else {'status': 200, 'etag': 'e'}

            res = A.verificar_pdfs(hoje=datetime.date(2026, 12, 30), fetcher=fetcher,
                                   state_path=state, atualizar_estado=False,
                                   somente={'tumg'})
            self.assertEqual(len(res), 1)
            self.assertEqual(res[0]['id'], 'tumg')
            self.assertEqual(res[0]['fontes_verificadas'], 2)
            self.assertEqual(res[0]['mudancas'], [])
            self.assertTrue(res[0]['baseline'])


if __name__ == '__main__':
    unittest.main()
