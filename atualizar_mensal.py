#!/usr/bin/env python3
"""Actualização mensal dos transportes no PC (complementa os workflows do GitHub).

O que faz, por omissão:
  1. Rede Expressos: recolhe os próximos dias (Chrome com sessão para o Cloudflare),
     poda datas antigas, actualiza START/END, reconstrói e valida o GTFS.
  2. Gipsyy: recolhe a API pública (sem browser), reconstrói e valida o GTFS.
  3. `--api`: actualiza os feeds estruturados/API (TAA, AVEROMAR, TRIMBAL, TPAC, Trevo,
     Terceira, Faial, Beja, TUViana) em diretório temporário.
  4. `--pdf-check`: verifica fontes PDF/OCR por URL/hash/ETag/validade e avisa alterações;
     NUNCA substitui nem publica feeds PDF/OCR sem validação humana.
  5. Valida os feeds alterados com o MobilityData GTFS Validator 9.0.1.
  6. Publica em `brutemaps-data` (só se 0 erros e as viagens não colapsaram),
     actualiza o README e reconstrói os boards afectados. Uma fonte que falhe
     não impede as outras de continuar.
  7. Relatório em ~/.local/state/brutemaps/: validade por fonte do catálogo
     (`gtfs-pt.json`) com grupos <14/<30/expirou, packs a expirar, endpoints RT,
     estado dos workflows do GitHub Actions (via `gh`) e fontes PDF/OCR.
     Também grava `ultima-execucao.json` e notifica no ambiente gráfico.

O que já é automático no GitHub Actions (não precisa deste script):
  painéis diários (`boards.yml`), GTFS GO Hub + feeds existentes — incluindo Algarve
  TRENMO/Drive, SMTUC, CIMRL, CIRA, CIM TTM, Cávado/Guimarães/Barcelos/Famalicão,
  Flaviamobil, RMTejo II, SIT Coimbra, Tâmega e Sousa, Mobilis, Pombus, Loulé
  (`gtfs-gohub.yml`), UNIR (`gtfs-unir.yml`), traçados OSM de Metro Lisboa/Porto/CP
  (`gtfs-tracados-osm.yml`), Carris (`gtfs-carris.yml`), packs de Portugal
  (`packs.yml`), packs da Europa (`packs-eu.yml`), células, locais e pré-construídos.

Uso:
  ./atualizar.sh                              # equivalente a --tudo, com flock (recomendado)
  python3 atualizar_mensal.py --tudo          # Rede Expressos + Gipsyy + API + pdf-check + publicar
  python3 atualizar_mensal.py --seco          # só relatório (validade/RT/workflows), sem recolher nem publicar
  python3 atualizar_mensal.py                 # actualização Rede Expressos + Gipsyy + publicar
  python3 atualizar_mensal.py --api           # actualiza feeds API (TAA, AVEROMAR, TRIMBAL, TPAC, Trevo, Terceira, Faial, Beja, TUViana)
  python3 atualizar_mensal.py --api --so taa  # só um feed API
  python3 atualizar_mensal.py --pdf-check     # verifica fontes PDF/OCR e avisa (nunca publica feeds PDF)
  python3 atualizar_mensal.py --sem-publicar  # constrói/valida localmente, sem git push
  python3 atualizar_mensal.py --so rede-expressos

Requer: python3, git, java, google-chrome e sessão gráfica para a Rede Expressos;
`gh` autenticado é opcional (só para o estado dos workflows). O validador procura-se
em ~/.cache/brutemaps/gtfs-validator.jar (ou /tmp/opencode/gtfs-validator.jar).
"""
import argparse
import csv
import datetime
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
GTFS = AQUI / 'gtfs'
CACHE = Path(os.environ.get('BRUTEMAPS_CACHE_DIR', Path.home() / '.cache' / 'brutemaps'))
STATE = Path(os.environ.get('BRUTEMAPS_STATE_DIR', Path.home() / '.local' / 'state' / 'brutemaps'))
LOG = STATE / 'transportes-mensal.log'
PDF_STATE = STATE / 'pdf-check.json'
ULTIMA_EXECUCAO = STATE / 'ultima-execucao.json'
CATALOGO = AQUI / 'gtfs-pt.json'
VALIDATOR = CACHE / 'gtfs-validator.jar'
GH_REPO = 'bquelhas/brutemaps-data'
UA = {'User-Agent': 'brutemaps-data/atualizar-mensal'}
MESES = ('jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez')


def log(msg):
    STATE.mkdir(parents=True, exist_ok=True)
    if LOG.exists() and LOG.stat().st_size > 10 * 1024 * 1024:
        try:
            LOG.replace(LOG.with_suffix('.log.1'))
        except OSError:
            pass
    linha = f'{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {msg}'
    print(linha, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(linha + '\n')


def correr(cmd, cwd=None, env=None, timeout=None):
    log('  $ ' + ' '.join(str(x) for x in cmd))
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=env,
                       text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f'falhou ({r.returncode}): {" ".join(str(x) for x in cmd)}')


def formatar_data_pt(iso):
    if isinstance(iso, datetime.date):
        d = iso
    else:
        d = parse_data(iso)
    return f'{d.day} {MESES[d.month - 1]} {d.year}'


def parse_data(valor):
    """Aceita YYYYMMDD, YYYY-MM-DD ou datetime ISO; devolve datetime.date ou None."""
    if valor is None:
        return None
    if isinstance(valor, datetime.datetime):
        return valor.date()
    if isinstance(valor, datetime.date):
        return valor
    s = str(valor).strip()
    if not s:
        return None
    if len(s) >= 10 and s[4] == '-' and s[7] == '-':
        try:
            return datetime.date.fromisoformat(s[:10])
        except ValueError:
            return None
    if len(s) == 8 and s.isdigit():
        try:
            return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:8]))
        except ValueError:
            return None
    return None


def iso_de_data_gtfs(valor):
    d = parse_data(valor)
    return d.isoformat() if d else None


def janela_do_zip(zip_path):
    """(n_viagens, inicio, fim) com inicio/fim em datetime.date (ou None)."""
    n, ini, fim = datas_do_zip(zip_path)
    return n, parse_data(ini), parse_data(fim)


def estado_validade(fim, hoje, aviso_dias=45):
    """('expirado'|'a-expirar'|'ok'|'sem-data', dias_restantes)."""
    if not fim:
        return 'sem-data', None
    dias = (fim - hoje).days
    if dias < 0:
        return 'expirado', dias
    if dias <= aviso_dias:
        return 'a-expirar', dias
    return 'ok', dias


def viagens_colapsaram(prev_n, novo_n, queda_max=0.5):
    """True se as viagens caíram mais do que queda_max face ao zip anterior."""
    if not prev_n:
        return False
    if novo_n <= 0:
        return True
    return novo_n < prev_n * (1.0 - queda_max)


def conteudo_zip_hash(zip_path):
    """SHA-256 do conteúdo lógico do zip (ignora datas/timestamps dos membros)."""
    h = hashlib.sha256()
    with zipfile.ZipFile(zip_path) as z:
        for nome in sorted(z.namelist()):
            h.update(nome.encode('utf-8'))
            h.update(b'\0')
            h.update(hashlib.sha256(z.read(nome)).digest())
    return h.hexdigest()


def datas_do_zip(zip_path):
    """(n_viagens, inicio, fim) a partir das tabelas GTFS do zip."""
    ini = fim = None
    viagens = 0
    try:
        with zipfile.ZipFile(zip_path) as z:
            nomes = set(z.namelist())
            if 'trips.txt' in nomes:
                with z.open('trips.txt') as f:
                    viagens = max(0, sum(1 for _ in io.TextIOWrapper(f, encoding='utf-8-sig')) - 1)
            datas = []
            if 'calendar.txt' in nomes:
                with z.open('calendar.txt') as f:
                    for row in csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig')):
                        for c in ('start_date', 'end_date'):
                            if row.get(c, '').isdigit():
                                datas.append(row[c])
            if 'calendar_dates.txt' in nomes:
                with z.open('calendar_dates.txt') as f:
                    for row in csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig')):
                        if row.get('date', '').isdigit():
                            datas.append(row['date'])
            if datas:
                ini, fim = min(datas), max(datas)
    except Exception as e:
        log(f'  aviso: não li {zip_path}: {e}')
    return viagens, ini, fim


def validar(zip_path, pais='PT'):
    """Valida com MobilityData 9.0.1; devolve (erros, avisos, detalhes)."""
    jar = VALIDATOR if VALIDATOR.is_file() else Path('/tmp/opencode/gtfs-validator.jar')
    if not jar.is_file():
        raise RuntimeError(f'validador em falta: põe o gtfs-validator.jar em {VALIDATOR}')
    with tempfile.TemporaryDirectory(prefix='val_mensal_') as tmp:
        r = subprocess.run(
            ['java', '-jar', str(jar), '-i', str(zip_path), '-o', tmp, '-c', pais],
            text=True, capture_output=True,
        )
        report = Path(tmp) / 'report.json'
        if not report.is_file():
            raise RuntimeError(f'validador sem report.json: {r.stderr[-500:]}')
        d = json.load(open(report, encoding='utf-8'))
        erros = avisos = 0
        codigos = []
        for n in d.get('notices', []):
            sev = n.get('severity')
            qtd = int(n.get('totalNotices') or 0)
            if sev == 'ERROR':
                erros += qtd
                codigos.append(n.get('code'))
            elif sev == 'WARNING':
                avisos += qtd
        return erros, avisos, codigos


def preparar_ambiente_grafico(env):
    """O systemd --user pode não herdar XAUTHORITY/DBUS da sessão gráfica."""
    uid = os.getuid()
    env.setdefault('DISPLAY', ':0')
    env.setdefault('XDG_RUNTIME_DIR', f'/run/user/{uid}')
    env.setdefault('DBUS_SESSION_BUS_ADDRESS', f'unix:path=/run/user/{uid}/bus')
    if not env.get('WAYLAND_DISPLAY'):
        env.setdefault('WAYLAND_DISPLAY', 'wayland-0')
    if not env.get('XAUTHORITY') or not os.path.exists(env.get('XAUTHORITY', '')):
        cands = [Path.home() / '.Xauthority']
        run_dir = Path(f'/run/user/{uid}')
        if run_dir.exists():
            cands += sorted(run_dir.glob('.mutter-Xwaylandauth.*'),
                            key=lambda p: p.stat().st_mtime, reverse=True)
        for p in cands:
            if p.exists():
                env['XAUTHORITY'] = str(p)
                break


def copiar_mais_recente(origem, destino):
    if origem != destino and origem.exists():
        shutil.copy2(origem, destino)


def carregar_catalogo():
    """Lista de fontes de gtfs-pt.json (vazia se não existir)."""
    try:
        with open(CATALOGO, encoding='utf-8') as f:
            d = json.load(f)
        return d.get('fontes', []) if isinstance(d, dict) else (d if isinstance(d, list) else [])
    except Exception:
        return []


def zip_local_para_fonte(entrada):
    """Zip local correspondente a uma entrada do catálogo (ou None se externa/derivada)."""
    fid = str(entrada.get('id') or '')
    url = str(entrada.get('url') or '')
    candidatos = []
    m = re.search(r'/gtfs/([^/]+)/([^/]+\.zip)', url)
    if m:
        candidatos.append(GTFS / m.group(1) / m.group(2))
    if fid:
        candidatos.append(GTFS / fid / f'{fid}.zip')
        d = GTFS / fid
        if d.is_dir():
            candidatos.extend(sorted(d.glob('*.zip')))
    for p in candidatos:
        if p.is_file():
            return p
    return None


def dias_esperados_cron(cron):
    """Intervalo aproximado (dias) de uma expressão cron de 5 campos."""
    try:
        campos = str(cron).split()
        if len(campos) < 5:
            return None
        dom, mon, dow = campos[2], campos[3], campos[4]
        if dom not in ('*', '?') and not dom.startswith('*/'):
            return 31
        if dow not in ('*', '?'):
            return 7
        if mon not in ('*', '?'):
            return 30
        return 1
    except Exception:
        return None


def ler_workflows_locais():
    """Metadados de .github/workflows/*.yml (nome, caminho e cadência)."""
    infos = []
    wdir = AQUI / '.github' / 'workflows'
    if not wdir.is_dir():
        return infos
    for p in sorted(wdir.glob('*.yml')):
        try:
            txt = p.read_text(encoding='utf-8')
        except OSError:
            continue
        m = re.search(r'^name:\s*(.+)$', txt, re.M)
        if not m:
            continue
        c = re.search(r'cron:\s*["\']([^"\']+)["\']', txt)
        infos.append({
            'path': f'.github/workflows/{p.name}',
            'nome': m.group(1).strip().strip('"\''),
            'dias_esperados': dias_esperados_cron(c.group(1)) if c else None,
        })
    return infos


def estado_workflows(hoje=None, gh_runner=None):
    """Estado do último run de cada workflow local (via `gh api`, sem tokens no código)."""
    infos = ler_workflows_locais()
    if not infos:
        return []
    agora = datetime.datetime.now(datetime.timezone.utc)

    def gh_api(args):
        if gh_runner is not None:
            out = gh_runner(args)
            return json.loads(out) if isinstance(out, (str, bytes)) else out
        if not shutil.which('gh'):
            raise RuntimeError('gh não instalado')
        r = subprocess.run(['gh', 'api', *args], text=True, capture_output=True, timeout=30)
        if r.returncode != 0:
            raise RuntimeError((r.stderr or r.stdout or f'gh rc={r.returncode}').strip()[:200])
        return json.loads(r.stdout)

    wfs = gh_api([f'repos/{GH_REPO}/actions/workflows']).get('workflows', [])
    por_path = {w.get('path'): w for w in wfs}
    resultados = []
    for info in infos:
        item = dict(info)
        w = por_path.get(info['path'])
        if not w:
            item.update(estado='SEM WORKFLOW', conclusao=None, criado_em=None,
                        idade_dias=None, url=None)
            resultados.append(item)
            continue
        runs = gh_api([f"repos/{GH_REPO}/actions/workflows/{w['id']}/runs?per_page=1"]).get(
            'workflow_runs') or []
        if not runs:
            item.update(estado='SEM EXECUÇÕES', conclusao=None, criado_em=None,
                        idade_dias=None, url=None)
            resultados.append(item)
            continue
        run = runs[0]
        status = run.get('status')
        conclusao = run.get('conclusion')
        criado = run.get('created_at') or run.get('createdAt') or ''
        idade = None
        if criado:
            try:
                dt = datetime.datetime.fromisoformat(str(criado).replace('Z', '+00:00'))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=datetime.timezone.utc)
                idade = (agora - dt).days
            except ValueError:
                pass
        if status and status != 'completed':
            estado = 'EM CURSO'
        elif conclusao == 'success':
            esperados = info.get('dias_esperados')
            estado = 'ok'
            if idade is not None and esperados and idade > esperados + 1:
                estado = 'ATRASADO'
        else:
            estado = 'FALHA'
        item.update(estado=estado, conclusao=conclusao, criado_em=criado,
                    idade_dias=idade, url=run.get('html_url'))
        resultados.append(item)
    return resultados


def verificar_fontes(pdf_resultados=None, workflows=None, gh_runner=None, hoje=None):
    """Relatório de validade (por fonte/catálogo), packs, RT, workflows e PDFs."""
    hoje = hoje or datetime.date.today()
    linhas = [f'# Relatório mensal de transportes — {hoje.isoformat()}', '']
    # 1. Feeds GTFS locais
    feeds = []
    validade_por_zip = {}
    for zpath in sorted(GTFS.glob('*/*.zip')):
        n, ini, fim = datas_do_zip(zpath)
        fd = parse_data(fim)
        relzip = zpath.relative_to(GTFS).as_posix()
        if not fd:
            validade_por_zip[relzip] = {'dias': None, 'n': n, 'ini': ini, 'fim': None}
            continue
        dias = (fd - hoje).days
        item = {'dias': dias, 'zip': relzip, 'n': n, 'ini': ini, 'fim': fd.isoformat()}
        feeds.append(item)
        validade_por_zip[relzip] = item
    feeds.sort(key=lambda x: (x['dias'], x['zip']))
    expirados = [f for f in feeds if f['dias'] < 0]
    lt14 = [f for f in feeds if 0 <= f['dias'] < 14]
    lt30 = [f for f in feeds if 14 <= f['dias'] < 30]
    ate45 = [f for f in feeds if 30 <= f['dias'] <= 45]
    linhas += ['## Feeds GTFS locais — expirados e a expirar', '']
    grupos = [
        ('Expirados', expirados),
        ('Expiram em <14 dias', lt14),
        ('Expiram em 14–29 dias (<30 dias)', lt30),
        ('Expiram em 30–45 dias', ate45),
    ]
    if not (expirados or lt14 or lt30 or ate45):
        linhas.append('Nenhum feed local expira nos próximos 45 dias.')
    for titulo, itens in grupos:
        if not itens:
            continue
        linhas += ['', f'### {titulo} ({len(itens)})', '']
        for f in itens:
            estado = 'EXPIRADO' if f['dias'] < 0 else (
                f"expira em {f['dias']} dia" if f['dias'] == 1 else f"expira em {f['dias']} dias")
            linhas.append(f"- **{f['zip']}** — {estado} ({f['fim']}, {f['n']} viagens)")
    linhas += ['', f'Feeds locais verificados: {len(feeds)} '
               f'(expirados: {len(expirados)}, <14 dias: {len(lt14)}, '
               f'14–29 dias: {len(lt30)}, 30–45 dias: {len(ate45)})', '']
    # 2. Validade por fonte do catálogo
    catalogo = carregar_catalogo()
    catalogo_ok, catalogo_sem_zip = [], []
    for e in catalogo:
        fid = e.get('id') or '?'
        z = zip_local_para_fonte(e)
        if z is None:
            catalogo_sem_zip.append(fid)
            continue
        relzip = z.relative_to(GTFS).as_posix()
        v = validade_por_zip.get(relzip)
        if v is None:
            n, _, fim = janela_do_zip(z)
            fd = parse_data(fim)
            dias = (fd - hoje).days if fd else None
            v = {'dias': dias, 'fim': fd.isoformat() if fd else None, 'n': n, 'zip': relzip}
        catalogo_ok.append({'id': fid, 'zip': relzip, **v})
    catalogo_ok.sort(key=lambda x: (x['dias'] is None, x['dias'] if x['dias'] is not None else 9999, x['id']))
    linhas += ['## Validade por fonte do catálogo (`gtfs-pt.json`)', '',
               f'Fontes no catálogo: {len(catalogo)}; com zip local: {len(catalogo_ok)}; '
               f'sem zip local (URL externa/directa ou derivada): {len(catalogo_sem_zip)}.', '']
    for titulo, cond in [
        ('Expirados', lambda d: d is not None and d < 0),
        ('<14 dias', lambda d: d is not None and 0 <= d < 14),
        ('14–29 dias (<30 dias)', lambda d: d is not None and 14 <= d < 30),
        ('30–45 dias', lambda d: d is not None and 30 <= d <= 45),
    ]:
        itens = [f for f in catalogo_ok if cond(f['dias'])]
        if not itens:
            continue
        linhas += [f'### Catálogo — {titulo} ({len(itens)})', '']
        for f in itens:
            estado = 'EXPIRADO' if f['dias'] < 0 else (
                f"expira em {f['dias']} dia" if f['dias'] == 1 else f"expira em {f['dias']} dias")
            linhas.append(f"- **`{f['id']}`** — {estado} ({f['fim']}, {f['n']} viagens; `{f['zip']}`)")
        linhas.append('')
    if catalogo_sem_zip:
        linhas += ['Fontes do catálogo sem zip local (não verificável por data local): '
                   + ', '.join(f'`{x}`' for x in catalogo_sem_zip), '']
    # 3. Packs
    linhas += ['## Packs a expirar (≤14 dias)', '']
    try:
        with open(AQUI / 'packs' / 'index.json', encoding='utf-8') as f:
            idx = json.load(f)
        entradas = idx.items() if isinstance(idx, dict) else ((e.get('id'), e) for e in idx)
        vencidos = []
        for pid, e in entradas:
            ate = str(e.get('ate') or e.get('fim') or '').replace('-', '')
            if not (len(ate) == 8 and ate.isdigit()):
                continue
            d = datetime.date(int(ate[:4]), int(ate[4:6]), int(ate[6:]))
            if (d - hoje).days <= 14:
                vencidos.append((d, pid or e.get('nome') or '?'))
        if vencidos:
            for d, nome in sorted(vencidos)[:60]:
                linhas.append(f'- `{nome}` até {d.isoformat()} ({(d - hoje).days} dias)')
        else:
            linhas.append('Nenhum pack expira nos próximos 14 dias.')
    except Exception as e:
        linhas.append(f'Não li packs/index.json: {e}')
    linhas.append('')
    # 4. Catálogo RT
    linhas += ['## Endpoints GTFS-RT (`rt.json`)', '']
    try:
        with open(AQUI / 'rt.json', encoding='utf-8') as f:
            rt = json.load(f)
        for f in rt.get('fontes', []):
            estados = []
            for campo in ('url', 'url_updates', 'url_alerts'):
                u = (f.get(campo) or '').strip()
                if not u:
                    continue
                try:
                    req = urllib.request.Request(u, headers=UA)
                    with urllib.request.urlopen(req, timeout=20) as r:
                        b = r.read(1024)
                        estados.append(f'{campo}={r.status}/{len(b)}+B')
                except Exception as e:
                    estados.append(f'{campo}=FALHA({str(e)[:60]})')
            linhas.append(f'- `{f.get("id")}` ({f.get("pais")}): ' + ', '.join(estados))
    except Exception as e:
        linhas.append(f'Não li rt.json: {e}')
    linhas.append('')
    # 5. Workflows do GitHub Actions
    if workflows is None:
        workflows = os.environ.get('BRUTEMAPS_GH', '1') != '0'
    linhas += ['## Estado dos workflows do GitHub Actions', '']
    if not workflows:
        linhas.append('Verificação de workflows desactivada (BRUTEMAPS_GH=0).')
    else:
        try:
            wfs = estado_workflows(hoje, gh_runner=gh_runner)
            if not wfs:
                linhas.append('Sem workflows locais em `.github/workflows`.')
            for w in wfs:
                det = []
                if w.get('conclusao'):
                    det.append(str(w['conclusao']))
                if w.get('criado_em'):
                    det.append(f"último: {w['criado_em']} ({w.get('idade_dias')} dias)")
                if w.get('url'):
                    det.append(str(w['url']))
                extra = ' — ' + ', '.join(det) if det else ''
                linhas.append(f"- `{w['path']}` — **{w['estado']}** ({w.get('nome', '')}){extra}")
        except Exception as e:
            linhas.append(f'Estado dos workflows indisponível: {e}')
    linhas.append('')
    # 6. Fontes PDF/OCR
    if pdf_resultados is not None:
        linhas += ['## Fontes PDF/OCR (--pdf-check — apenas aviso, sem publicação automática)', '']
        for r in pdf_resultados:
            partes = [f"**{r.get('id')}** ({r.get('nome', '')})"]
            ev = r.get('validade')
            if ev:
                partes.append(ev)
            if r.get('baseline'):
                partes.append('baseline inicial criado')
            if r.get('mudancas'):
                partes.append('ALTERADO: ' + '; '.join(r['mudancas'][:6]))
            if r.get('erros'):
                partes.append('falhas de consulta: ' + '; '.join(r['erros'][:4]))
            if not r.get('mudancas') and not r.get('erros'):
                partes.append('sem alterações nas fontes')
            linhas.append('- ' + ' — '.join(partes))
        linhas.append('')
    texto = '\n'.join(linhas)
    STATE.mkdir(parents=True, exist_ok=True)
    rel = STATE / f'relatorio-transportes-{hoje:%Y-%m}.md'
    rel.write_text(texto, encoding='utf-8')
    total = len(expirados) + len(lt14) + len(lt30) + len(ate45)
    log(f'Relatório escrito em {rel} (feeds expirados/a expirar ≤45 dias: {total})')
    return rel, total


def _datas_rede_expressos(work, hoje, ate=None):
    """Datas com viagens nos raw_*.json (a partir de hoje) por direcção."""
    datas_dir = {}
    datas_todas = set()
    for raw_path in sorted(work.glob('raw_*.json')):
        try:
            data = json.load(open(raw_path, encoding='utf-8'))
        except Exception:
            continue
        dir_datas = set()
        for rec in data:
            d = rec.get('date')
            if not d or d < hoje or (ate and d > ate):
                continue
            r = rec.get('response') or {}
            if r.get('status') not in (200, None):
                continue
            tem = any((s.get('departureDate') or '')[:10] == d
                      for k in ('outgoing', 'next') for s in (r.get(k) or []))
            if tem:
                dir_datas.add(d)
                datas_todas.add(d)
        datas_dir[raw_path.stem] = dir_datas
    return datas_dir, datas_todas


def podar_rede_expressos(work, hoje):
    limite = (hoje - datetime.timedelta(days=1)).isoformat()
    for raw_path in sorted(work.glob('raw_*.json')):
        try:
            data = json.load(open(raw_path, encoding='utf-8'))
        except Exception:
            continue
        novo = [r for r in data if (r.get('date') or '') >= limite]
        if len(novo) != len(data):
            raw_path.write_text(json.dumps(novo, ensure_ascii=False, indent=1), encoding='utf-8')
    itin = work / 'rede_itineraries.json'
    if itin.exists():
        try:
            c = json.load(open(itin, encoding='utf-8'))
            novo = {k: v for k, v in c.items() if (k.rsplit(':', 1)[-1] >= limite)}
            if len(novo) != len(c):
                itin.write_text(json.dumps(novo, ensure_ascii=False, indent=1), encoding='utf-8')
        except Exception as e:
            log(f'  aviso: não podei rede_itineraries.json: {e}')


def actualizar_rede_expressos(args, hoje):
    work = GTFS / 'rede-expressos'
    zpath = work / 'rede-expressos.zip'
    if not (work / 'scrape.py').is_file():
        log('Rede Expressos: pasta/scripts em falta; ignorado')
        return None
    ate = (hoje + datetime.timedelta(days=args.dias)).isoformat()
    prev_n, _, _ = datas_do_zip(zpath) if zpath.exists() else (0, None, None)
    backup = None
    if zpath.exists():
        backup = Path(tempfile.mkdtemp(prefix='re_backup_')) / 'rede-expressos.zip'
        shutil.copy2(zpath, backup)
    log(f'Rede Expressos: recolher {hoje.isoformat()}..{ate} (--no-itineraries)')
    env = os.environ.copy()
    preparar_ambiente_grafico(env)
    correr([sys.executable, 'scrape.py', '--from', hoje.isoformat(), '--to', ate,
            '--no-itineraries', '--no-build'], cwd=work, env=env)
    # cobertura: quantos dias/direcção têm viagens
    datas_dir, datas_todas = _datas_rede_expressos(work, hoje.isoformat())
    if not datas_todas:
        log('Rede Expressos: nenhuma viagem nova/relevante; fica o feed anterior')
        return None
    dias_pedidos = [datetime.date.fromisoformat(hoje.isoformat()) + datetime.timedelta(days=k)
                    for k in range((datetime.date.fromisoformat(ate) - hoje).days + 1)]
    total_esperado = len(dias_pedidos)
    fracas = []
    for nome, ds in datas_dir.items():
        if len(ds) < max(1, int(total_esperado * 0.35)):
            fracas.append(f'{nome}:{len(ds)}/{total_esperado}')
    if fracas:
        log('Rede Expressos: direcções com pouca cobertura; não publico: ' + ', '.join(fracas[:8]))
        return None
    podar_rede_expressos(work, hoje)
    inicio = min(d for d in datas_todas if d >= hoje.isoformat())
    fim = max(datas_todas)
    log(f'Rede Expressos: janela com viagens {inicio}..{fim}')
    # actualizar constantes nos scripts
    for nome, pat, repl in [
        ('build_gtfs.py', r"^START, END = .*$", f"START, END = '{inicio}', '{fim}'"),
        ('scrape.py', r"^START, END = .*$",
         f"START, END = datetime.date({inicio[:4]}, {int(inicio[5:7])}, {int(inicio[8:10])}), "
         f"datetime.date({fim[:4]}, {int(fim[5:7])}, {int(fim[8:10])})"),
    ]:
        p = work / nome
        if p.exists():
            s = p.read_text(encoding='utf-8')
            s2 = re.sub(pat, repl, s, count=1, flags=re.M)
            if s2 != s:
                p.write_text(s2, encoding='utf-8')
    try:
        correr([sys.executable, 'build_gtfs.py'], cwd=work)
        shutil.rmtree(work / 'gtfs_txt', ignore_errors=True)
        erros, avisos, codigos = validar(zpath)
        novo_n, _, _ = datas_do_zip(zpath)
        log(f'Rede Expressos: validação {erros} erros, {avisos} avisos, {novo_n} viagens (antes {prev_n})')
        if erros or viagens_colapsaram(prev_n, novo_n, 0.3):
            raise RuntimeError(f'validação/colapso: {erros} erros, {novo_n} vs {prev_n} viagens')
    except Exception as e:
        if backup and backup.exists():
            shutil.copy2(backup, zpath)
        log(f'Rede Expressos: falhou ({e}); reposto o zip anterior')
        return None
    return {'id': 'rede-expressos', 'inicio': inicio, 'fim': fim, 'viagens': novo_n,
            'erros': erros, 'avisos': avisos}


def _datas_gipsyy(work, hoje, ate=None):
    raw_path = work / 'raw_gipsyy' / 'trips_lis_por_madrid.json.gz'
    if not raw_path.exists():
        return set(), {}
    with gzip.open(raw_path, 'rt', encoding='utf-8') as f:
        raw = json.load(f)
    datas = set()
    for d, rec in list(raw.items()):
        if d < hoje or (ate and d > ate):
            continue
        if any(isinstance((rec.get(p) or {}).get('trips'), list) and rec[p].get('trips')
               for p in rec):
            datas.add(d)
    return datas, raw


def podar_gipsyy(work, hoje):
    raw_path = work / 'raw_gipsyy' / 'trips_lis_por_madrid.json.gz'
    if not raw_path.exists():
        return
    limite = (hoje - datetime.timedelta(days=1)).isoformat()
    with gzip.open(raw_path, 'rt', encoding='utf-8') as f:
        raw = json.load(f)
    novo = {d: v for d, v in raw.items() if d >= limite}
    if len(novo) != len(raw):
        with gzip.open(raw_path, 'wt', encoding='utf-8') as f:
            json.dump(novo, f, ensure_ascii=False)


def actualizar_gipsyy(args, hoje):
    work = GTFS / 'gipsyy'
    zpath = work / 'gipsyy.zip'
    if not (work / 'scrape.py').is_file():
        log('Gipsyy: pasta/scripts em falta; ignorado')
        return None
    ate = (hoje + datetime.timedelta(days=args.dias)).isoformat()
    prev_n, _, _ = datas_do_zip(zpath) if zpath.exists() else (0, None, None)
    backup = None
    if zpath.exists():
        backup = Path(tempfile.mkdtemp(prefix='gip_backup_')) / 'gipsyy.zip'
        shutil.copy2(zpath, backup)
    log(f'Gipsyy: recolher {hoje.isoformat()}..{ate}')
    correr([sys.executable, 'scrape.py', '--from', hoje.isoformat(), '--to', ate, '--no-build'], cwd=work)
    datas, _ = _datas_gipsyy(work, hoje.isoformat())
    if not datas:
        log('Gipsyy: sem datas com viagens na janela; fica o feed anterior')
        return None
    podar_gipsyy(work, hoje)
    inicio, fim = min(datas), max(datas)
    log(f'Gipsyy: janela com viagens {inicio}..{fim}')
    for nome, pat, repl in [
        ('build_gtfs.py', r"^START, END = .*$", f"START, END = '{inicio}', '{fim}'"),
        ('scrape.py', r"^DEFAULT_START, DEFAULT_END = .*$",
         f"DEFAULT_START, DEFAULT_END = '{inicio}', '{fim}'"),
    ]:
        p = work / nome
        if p.exists():
            s = p.read_text(encoding='utf-8')
            s2 = re.sub(pat, repl, s, count=1, flags=re.M)
            if s2 != s:
                p.write_text(s2, encoding='utf-8')
    try:
        correr([sys.executable, 'build_gtfs.py'], cwd=work)
        shutil.rmtree(work / 'gtfs_txt', ignore_errors=True)
        erros, avisos, codigos = validar(zpath)
        novo_n, _, _ = datas_do_zip(zpath)
        log(f'Gipsyy: validação {erros} erros, {avisos} avisos, {novo_n} viagens (antes {prev_n})')
        if erros or viagens_colapsaram(prev_n, novo_n, 0.5):
            raise RuntimeError(f'validação/colapso: {erros} erros, {novo_n} vs {prev_n} viagens')
    except Exception as e:
        if backup and backup.exists():
            shutil.copy2(backup, zpath)
        log(f'Gipsyy: falhou ({e}); reposto o zip anterior')
        return None
    return {'id': 'gipsyy', 'inicio': inicio, 'fim': fim, 'viagens': novo_n,
            'erros': erros, 'avisos': avisos}


FEEDS_API = {
    'taa': {
        'nome': 'TAA — Alto Alentejo', 'pasta': 'taa', 'zip': 'taa.zip',
        'tipo': 'optmove', 'prov': 'TAA',
    },
    'averomar': {
        'nome': 'AVEROMAR — Alentejo Litoral', 'pasta': 'averomar', 'zip': 'averomar.zip',
        'tipo': 'optmove', 'prov': 'AVEROMAR',
    },
    'trimbal-aba': {
        'nome': 'TRIMBAL / ABA — Baixo Alentejo', 'pasta': 'trimbal-aba', 'zip': 'trimbal-aba.zip',
        'tipo': 'optmove', 'prov': 'TRIMBAL',
    },
    'tpac': {
        'nome': 'TPAC — Transportes do Alentejo Central', 'pasta': 'tpac', 'zip': 'tpac.zip',
        'tipo': 'tpac',
    },
    'trevo-evora': {
        'nome': 'Trevo — Évora', 'pasta': 'trevo-evora', 'zip': 'trevo-evora.zip',
        'tipo': 'trevo',
    },
    'terceira': {
        'nome': 'Terceira (Açores)', 'pasta': 'terceira', 'zip': 'terceira.zip',
        'tipo': 'ubirider', 'island': 'terceira',
    },
    'faial': {
        'nome': 'Faial (Açores)', 'pasta': 'faial', 'zip': 'faial.zip',
        'tipo': 'ubirider', 'island': 'faial',
    },
    'beja': {
        'nome': 'Urbanas de Beja', 'pasta': 'beja', 'zip': 'beja.zip',
        'tipo': 'beja',
    },
    'tuviana': {
        'nome': 'TUViana (Viana do Castelo)', 'pasta': 'tuviana', 'zip': 'tuviana.zip',
        'tipo': 'tuviana',
    },
}
ALIASES_API = {
    'trimbal': 'trimbal-aba',
    'trevo': 'trevo-evora',
    'tpac-tac': 'tpac',
}
FEEDS_API_ORDEM = ['taa', 'averomar', 'trimbal-aba', 'tpac', 'trevo-evora', 'terceira', 'faial', 'beja', 'tuviana']


def normalizar_id_api(nome):
    nome = nome.strip().lower()
    return ALIASES_API.get(nome, nome)


def _copiar_scripts(origem, destino):
    shutil.copytree(origem, destino, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))


def _datas_trevo(hoje):
    d = hoje
    while d.weekday() >= 5:
        d += datetime.timedelta(days=1)
    sabado = hoje + datetime.timedelta(days=(5 - hoje.weekday()) % 7)
    domingo = sabado + datetime.timedelta(days=1)
    return sorted({d.isoformat(), sabado.isoformat(), domingo.isoformat()})


def montar_merged_trevo(raw_dir):
    """Agrega network.json, route-*.json e sched-*.json no merged.json que gerar_trevo.py lê."""
    raw_dir = Path(raw_dir)
    net = json.load(open(raw_dir / 'network.json', encoding='utf-8'))
    merged_details = {}
    all_cals, exc_dates, exc_ids = {}, {}, {}
    for r in net.get('routes', []):
        rid = r['id']
        cand = raw_dir / f'route-{rid}.json'
        if not cand.exists():
            cand = raw_dir / f'route_{rid}.json'
        det = json.load(open(cand, encoding='utf-8'))
        patterns = {}
        for pid, p in det.get('patterns', {}).get('entities', {}).items():
            ent = dict(p)
            cals, sched, ex_d, ex_i = {}, {}, {}, {}
            ficheiros = []
            for pat in (f'sched-{rid}-{pid}-*.json', f'sched_{rid}_{pid}_*.json'):
                ficheiros += sorted(raw_dir.glob(pat))
            for fp in ficheiros:
                try:
                    sd = json.load(open(fp, encoding='utf-8'))
                except Exception:
                    continue
                for cid, c in (sd.get('calendars') or {}).items():
                    cals[cid] = c
                ex = sd.get('exceptions') or {}
                ex_d.update(ex.get('dates') or {})
                ex_i.update(ex.get('ids') or {})
                for cid, rows in (sd.get('schedules') or {}).items():
                    if cid not in sched or (rows and not sched[cid]):
                        sched[cid] = rows
            ent['schedules'] = sched
            ent['calendars'] = cals
            ent['exceptions'] = {'dates': ex_d, 'ids': ex_i}
            patterns[pid] = ent
            all_cals.update(cals)
            exc_dates.update(ex_d)
            exc_ids.update(ex_i)
        merged_details[str(rid)] = {'route': r, 'details': det, 'patterns': patterns}
    merged = {
        'routes': net.get('routes', []),
        'stops': net.get('stops', []),
        'details': merged_details,
        'calendars': all_cals,
        'exceptions': {'dates': exc_dates, 'ids': exc_ids},
    }
    json.dump(merged, open(raw_dir / 'merged.json', 'w', encoding='utf-8'), ensure_ascii=False)
    return merged


def _estagiar_optmove(work, cfg, hoje):
    _copiar_scripts(GTFS / cfg['pasta'] / 'scripts', work / 'scripts')
    correr([sys.executable, 'scripts/fetch_optmove.py', cfg['prov']], cwd=work)
    prov = cfg['prov']
    codigo = (
        'import os, sys\n'
        'sys.path.insert(0, os.path.join(os.getcwd(), "scripts"))\n'
        'import build_gtfs as B\n'
        'prov = sys.argv[1]\n'
        'feed = B.build_optmove(prov)\n'
        'info = B.PROVIDERS[prov]\n'
        'titulo = "Recolha pessoal não oficial — " + prov + " (horários públicos de " + info["url"] + ")"\n'
        'files = B.files_for(feed, titulo, info["url"], "2026-12-29-recolha-pessoal-nao-oficial")\n'
        'os.makedirs("out", exist_ok=True)\n'
        'zp = os.path.join("out", prov.lower() + "-gtfs-2026-12-29.zip")\n'
        'B.zip_feed(zp, files)\n'
    )
    correr([sys.executable, '-c', codigo, prov], cwd=work)
    return work / 'out' / f'{prov.lower()}-gtfs-2026-12-29.zip'


def _estagiar_tpac(work, cfg, hoje):
    _copiar_scripts(GTFS / 'tpac' / 'scripts', work / 'scripts')
    correr([sys.executable, 'scripts/fetch_optmove.py'], cwd=work)
    correr([sys.executable, 'scripts/build_gtfs.py'], cwd=work)
    return work / 'out' / 'tpac.zip'


def _estagiar_trevo(work, cfg, hoje):
    (work / 'scripts').mkdir(parents=True, exist_ok=True)
    fetch_src = GTFS / 'taa' / 'scripts' / 'fetch_trevo.py'
    shutil.copy2(fetch_src, work / 'scripts' / 'fetch_trevo.py')
    script = work / 'scripts' / 'fetch_trevo.py'
    texto = script.read_text(encoding='utf-8')
    datas = _datas_trevo(hoje)
    texto2 = re.sub(r'for date in \[[^\]]*\]:', 'for date in ' + json.dumps(datas) + ':', texto, count=1)
    if texto2 != texto:
        script.write_text(texto2, encoding='utf-8')
    correr([sys.executable, 'scripts/fetch_trevo.py'], cwd=work)
    raw_dir = work / 'raw' / 'trevo'
    montar_merged_trevo(raw_dir)
    shutil.copy2(GTFS / cfg['pasta'] / 'gerar_trevo.py', work / 'gerar_trevo.py')
    (work / 'out').mkdir(exist_ok=True)
    out_zip = work / 'out' / 'trevo-evora.zip'
    correr([sys.executable, 'gerar_trevo.py', str(raw_dir), str(out_zip)], cwd=work)
    return out_zip


def _estagiar_ubirider(work, cfg, hoje):
    _copiar_scripts(GTFS / cfg['pasta'] / 'scripts', work / 'scripts')
    fetch = work / 'scripts' / 'fetch_ubirider.py'
    texto = fetch.read_text(encoding='utf-8')
    texto2 = texto.replace("'2026-12-29'", f"'{hoje.isoformat()}'")
    if texto2 != texto:
        fetch.write_text(texto2, encoding='utf-8')
    codigo_fetch = (
        'import sys\n'
        'sys.path.insert(0, "scripts")\n'
        'import fetch_ubirider as F\n'
        'isl = sys.argv[1]\n'
        'F.ISLANDS = {isl: F.ISLANDS[isl]}\n'
        'F.main()\n'
    )
    correr([sys.executable, '-c', codigo_fetch, cfg['island']], cwd=work)
    codigo_build = (
        'import sys\n'
        'sys.path.insert(0, "scripts")\n'
        'import build_ubirider as B\n'
        'isl = sys.argv[1]\n'
        'B.build(isl, B.CONFIG[isl])\n'
    )
    correr([sys.executable, '-c', codigo_build, cfg['island']], cwd=work)
    return work / 'out' / f"{cfg['island']}.zip"


def _estagiar_beja(work, cfg, hoje):
    _copiar_scripts(GTFS / 'beja' / 'scripts', work / 'scripts')
    if (GTFS / 'beja' / 'data').is_dir():
        shutil.copytree(GTFS / 'beja' / 'data', work / 'data')
    correr([sys.executable, 'scripts/fetch_beja_sources.py'], cwd=work)
    correr([sys.executable, 'scripts/build_beja_gtfs.py'], cwd=work)
    return work / 'beja.zip'


def _estagiar_tuviana(work, cfg, hoje):
    _copiar_scripts(GTFS / 'tuviana' / 'scripts', work / 'scripts')
    correr([sys.executable, 'scripts/fetch_tuviana_sources.py'], cwd=work)
    correr([sys.executable, 'scripts/build_tuviana_gtfs.py'], cwd=work)
    return work / 'tuviana.zip'


ESTAGIADORES_API = {
    'optmove': _estagiar_optmove,
    'tpac': _estagiar_tpac,
    'trevo': _estagiar_trevo,
    'ubirider': _estagiar_ubirider,
    'beja': _estagiar_beja,
    'tuviana': _estagiar_tuviana,
}


def actualizar_api_feed(feed_id, args, hoje, validar_fn=None):
    cfg = FEEDS_API[feed_id]
    pasta = GTFS / cfg['pasta']
    zpath = pasta / cfg['zip']
    if not pasta.is_dir():
        log(f"{cfg['nome']}: pasta em falta; ignorado")
        return None
    prev_n, _, _ = datas_do_zip(zpath) if zpath.exists() else (0, None, None)
    estadoador = ESTAGIADORES_API[cfg['tipo']]
    log(f"{cfg['nome']}: recolher e construir em diretório temporário")
    with tempfile.TemporaryDirectory(prefix='api_' + feed_id.replace('-', '_') + '_') as tmp:
        work = Path(tmp)
        try:
            staged = estadoador(work, cfg, hoje)
            if not staged.is_file():
                raise RuntimeError(f'zip não gerado ({staged.name})')
            erros, avisos, _ = (validar_fn or validar)(staged)
            novo_n, _, _ = datas_do_zip(staged)
            log(f"{cfg['nome']}: validação {erros} erros, {avisos} avisos, {novo_n} viagens (antes {prev_n})")
            if erros:
                raise RuntimeError(f'validação: {erros} erros')
            if novo_n <= 0:
                raise RuntimeError('zip sem viagens')
            if viagens_colapsaram(prev_n, novo_n, 0.5):
                raise RuntimeError(f'colapso de viagens: {novo_n} vs {prev_n} (queda >50%)')
            if zpath.exists() and conteudo_zip_hash(staged) == conteudo_zip_hash(zpath):
                log(f"{cfg['nome']}: dados iguais ao zip publicado; sem alterações")
                return None
            tmp_zip = zpath.with_name(zpath.name + '.tmp')
            shutil.copy2(staged, tmp_zip)
            os.replace(tmp_zip, zpath)
            novo_n, ini, fim = datas_do_zip(zpath)
            ini_iso, fim_iso = iso_de_data_gtfs(ini), iso_de_data_gtfs(fim)
            log(f"{cfg['nome']}: zip actualizado ({ini_iso}..{fim_iso}, {novo_n} viagens)")
            return {'id': feed_id, 'inicio': ini_iso, 'fim': fim_iso, 'viagens': novo_n,
                    'erros': erros, 'avisos': avisos}
        except Exception as e:
            log(f"{cfg['nome']}: falhou ({e}); fica o zip anterior")
            return None


FEEDS_PDF = {
    'aveirobus': {
        'nome': 'AveiroBus (PDF/OCR)',
        'corpo': ['https://aveirobus.pt/circuito-urbano', 'https://aveirobus.pt/transporte-fluvial'],
        'cabecalhos': [f'https://aveirobus.pt/media/{i}/download'
                       for i in (6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 21)],
    },
    'cim-alto-minho': {
        'nome': 'CIM Alto Minho (PDF/OCR)',
        'corpo': ['https://www.cim-altominho.pt/pt/transportes-publicos/'],
        'manifesto': 'cim-alto-minho/raw/manifest.json', 'manifesto_tipo': 'cim',
    },
    'azoresbus': {
        'nome': 'AzoresBus (PDF)',
        'corpo': ['https://azb.elevensystems.pt/api/cms/Schedules/Career'],
        'manifesto': 'azoresbus/raw/career.json', 'manifesto_tipo': 'career',
    },
    'pico': {
        'nome': 'Pico (PDF/OCR)',
        'corpo': ['https://pico.elevensystems.pt/api/cms/Schedules/Career'],
        'cabecalhos': ['https://downloads.utcpico.pt/schedules/Linha_1.pdf',
                       'https://downloads.utcpico.pt/schedules/Linha_2.pdf'],
    },
    'graciosa': {
        'nome': 'Graciosa (imagens/OCR)',
        'corpo': ['https://www.etcigraciosa.com/servi%C3%A7os-services'],
    },
    'flores': {
        'nome': 'Flores (PDF)',
        'corpo': ['https://utc.pt/horario-flores/'],
        'cabecalhos': ['https://utc.pt/wp-content/uploads/2021/10/Hor%C3%A1rio-Ilha-das-Flores.pdf'],
    },
    'santa-maria': {
        'nome': 'Santa Maria (PDF/OCR)',
        'corpo': ['https://tsm.elevensystems.pt/publicapi/cms/Schedules/Career',
                  'https://transportesdesantamaria.com/Schedule'],
    },
    'smat-portalegre': {
        'nome': 'SMAT Portalegre (PDF/OCR)',
        'corpo': ['https://www.cm-portalegre.pt/municipes/servicos-municipalizados/transportes/horarios/'],
    },
    'rodoviaria-alentejo': {
        'nome': 'Rodoviária do Alentejo (PDF)',
        'corpo': ['https://www.rodalentejo.pt/html/servicos.asp'],
    },
    'rodoviaria-alentejo-restantes': {
        'nome': 'Rodoviária do Alentejo — restantes (PDF)',
        'corpo': ['https://www.rodalentejo.pt/html/servicos.asp'],
    },
    'oeste-tejo-rapidas': {
        'nome': 'Oeste/Tejo — Rápidas (PDF)',
        'corpo': ['https://rodoviariadooeste.pt/', 'https://rodoleziria.pt/'],
    },
    # --- feeds novos/actualizados em 30/12/2026 (PDF/OCR/Drive/index) ---
    'ribatejana-verde': {
        'nome': 'Ribatejana Verde — Lezíria do Tejo (PDF)',
        'corpo': ['https://ribatejana.pt/horarios-em-pdf/'],
    },
    'barraqueiro-oeste-interurbano': {
        'nome': 'Barraqueiro Oeste — interurbanas (PDF)',
        'corpo': ['https://barraqueiro-oeste.pt/horarios-em-pdf/'],
    },
    'boa-viagem-interurbano': {
        'nome': 'Boa Viagem — interurbanas/escolares (PDF/OCR)',
        'corpo': ['https://boa-viagem.pt/horarios-em-pdf/'],
    },
    'tumg': {
        'nome': 'TUMG — Marinha Grande (PDF)',
        'corpo': ['https://www.tumg.pt/transportes-urbanos/',
                  'https://www.tumg.pt/wp-json/wp/v2/pages?per_page=100&_fields=id,slug,modified'],
    },
    'cim-douro-restantes': {
        'nome': 'CIM Douro — Transdev SIM Armamar/Moimenta (PDF)',
        'cabecalhos': ['https://www.transdev.pt/media/36/download?inline',
                       'https://www.transdev.pt/media/38/download?inline'],
    },
    'pinhel-siga-o-falcao': {
        'nome': 'Pinhel — Siga o Falcão (PDF)',
        'corpo': ['https://www.cm-pinhel.pt/viver-pinhel/siga-falcao/'],
        'cabecalhos': ['https://www.cm-pinhel.pt/wp-content/uploads/2019/09/Circuitos-Semanais.pdf'],
    },
    'trancoso-sim': {
        'nome': 'Trancoso-SIM (PDF)',
        'corpo': ['https://www.cm-trancoso.pt/municipio/transportes-trancoso-sim'],
        'cabecalhos': ['https://www.cm-trancoso.pt/wp-content/uploads/2026/06/'
                       'horarios-transp-Trancoso-Sim-2026.pdf'],
    },
    'tejo-restantes': {
        'nome': 'Lezíria do Tejo — Scalabus/TUC/Azambuja–Rio Maior (PDF)',
        'corpo': ['http://www.scalabus.pt/',
                  'https://www.cm-cartaxo.pt/informacao/tuc-transporte-urbano-do-cartaxo',
                  'https://www.rodotejo.pt/urbanas/'],
        'cabecalhos': ['http://www.scalabus.pt/catalogo/cartaz_scalabus_abril23.at26.pdf',
                       'https://www.rodotejo.pt/wp-content/uploads/'
                       'Info-RLZ_novos-hor%C3%A1riosAz-RM.pdf'],
    },
    'atlanticoline': {
        'nome': 'Atlânticoline — Açores (horários públicos)',
        'corpo': ['https://www.atlanticoline.pt/horarios/',
                  'https://booking.atlanticoline.pt/pt/horarios/'],
    },
    'atlantic-ferries': {
        'nome': 'Atlantic Ferries — Setúbal/Tróia (PDF)',
        # /horarios-e-tarifas passou a redireccionar para a página inicial
        'corpo': ['https://www.atlanticferries.pt/'],
        'cabecalhos': [
            'https://www.atlanticferries.pt/wp-content/uploads/2025/12/Ferries_EpocaBaixa_2026.pdf',
            'https://www.atlanticferries.pt/wp-content/uploads/2025/12/Ferries_EpocaIntermedia_2026.pdf',
            'https://www.atlanticferries.pt/wp-content/uploads/2025/12/Ferries_EpocaAlta_2026.pdf',
            'https://www.atlanticferries.pt/wp-content/uploads/2025/12/Catamaran_EpocaBaixa_2026.pdf',
            'https://www.atlanticferries.pt/wp-content/uploads/2025/12/Catamaran_EpocaAlta_2026.pdf',
        ],
    },
    'porto-santo-line': {
        'nome': 'Porto Santo Line — Lobo Marinho (tabelas mensais)',
        'corpo': ['https://reservasc.portosantoline.pt/pt/horarios/',
                  'https://reservasc.portosantoline.pt/pt/horarios-dezembro-2026/',
                  'https://reservasc.portosantoline.pt/pt/horarios-janeiro-2027/',
                  'https://reservasc.portosantoline.pt/pt/horarios-marco-2027/',
                  'https://reservasc.portosantoline.pt/pt/horarios-abril-2027/',
                  'https://reservasc.portosantoline.pt/pt/horarios-maio-2027/',
                  'https://reservasc.portosantoline.pt/pt/horarios-junho-2027/',
                  'https://reservasc.portosantoline.pt/pt/horarios-julho-2027/',
                  'https://reservasc.portosantoline.pt/pt/horarios-agosto-2027/',
                  'https://reservasc.portosantoline.pt/pt/horarios-setembro-2027/',
                  'https://reservasc.portosantoline.pt/pt/horarios-outubro-2027/',
                  'https://reservasc.portosantoline.pt/pt/horarios-novembro-2027/',
                  'https://reservasc.portosantoline.pt/pt/horarios-dezembro-2027/'],
    },
    'cim-ave': {
        'nome': 'CIM do Ave / Ave Mobilidade (GTFS oficial 2026 + derivado 2027)',
        'corpo': ['https://avemobilidade.pt/',
                  'https://minhoaccesspoint.eu/dataset/d4d6e951-1fb5-45f7-a36f-5484cc79a95d'],
        'cabecalhos': [
            'https://minhoaccesspoint.eu/dataset/d4d6e951-1fb5-45f7-a36f-5484cc79a95d/'
            'resource/6c0214b5-cd48-40dd-b62e-47fcacce2af9/download/'
            'gtfs_ave_v9.13_20261103-2.zip'],
    },
    'muv-viseu': {
        'nome': 'MUV Viseu (PDF oficiais + API)',
        'corpo': ['https://www.cm-viseu.pt/pt/areas-servicos/mobilidade-urbana-estacionamento/'
                  'tarifarios-e-horarios'],
    },
    'covilha-mobilidade': {
        'nome': 'Covilhã Mobilidade (API Eleven + PDFs)',
        'corpo': ['https://covilhamobilidade.pt/Schedule',
                  'https://cov.elevensystems.pt/api/cms/Schedules/Career'],
    },
    'lamego': {
        'nome': 'Lamego — Vale do Ave (API Eleven + PDFs)',
        'corpo': ['https://valedoavelamego.pt/Schedule',
                  'https://lam.elevensystems.pt/api/cms/Schedules/Career'],
    },
    'guarda-stug': {
        'nome': 'Guarda — STUG/ETUG (portal + API Eleven)',
        'corpo': ['https://transportes.mun-guarda.pt/Horarios',
                  'https://etug.elevensystems.pt/api/routes?active=true&passengerInfo=true'],
    },
    'regua-tupr': {
        'nome': 'Peso da Régua — TUPR (portal + API Eleven)',
        'corpo': ['https://cm-pesoregua.pt/municipio/transportes-urbanos',
                  'https://tupr.elevensystems.pt/api/routes?active=true&passengerInfo=true'],
    },
    'mobicab': {
        'nome': 'Mobicab — Castelo Branco (PDF/API)',
        'corpo': ['https://mobicab.pt/horarios/'],
    },
    'mobi-viseu-dl': {
        'nome': 'MobiViseuDãoLafões — VDL (PDF/API)',
        'corpo': ['https://vdl.elevensystems.pt/api/cms/Schedules/Career'],
    },
    'transdev-bse': {
        'nome': 'Transdev — Beiras e Serra da Estrela (PDF)',
        'corpo': ['https://www.transdev.pt/horarios/beiras-serra-estrela'],
    },
    'transdev-douro': {
        'nome': 'Transdev — Douro (PDF)',
        'corpo': ['https://www.transdev.pt/horarios/douro'],
    },
    'transdev-beira-baixa': {
        'nome': 'Transdev Interior — Beira Baixa (PDF)',
        'corpo': ['https://www.transdev.pt/horarios/beira-baixa'],
    },
    'vendas-novas-mais-perto': {
        'nome': 'Vendas Novas — Mais Perto (PDF)',
        'cabecalhos': ['https://www.cm-vendasnovas.pt/wp-content/uploads/2025/07/'
                       'Mais-Perto-horarios-set24.pdf'],
    },
    'gouveia-estrelinha': {
        'nome': 'Gouveia — Estrelinha (PDF)',
        'corpo': ['https://www.cm-gouveia.pt/transportes-urbanos'],
        'cabecalhos': ['https://cm-gouveia.pt/wp-content/uploads/2024/06/'
                       'Estrelinha-Desdobravel.pdf'],
    },
    'seia-vaievem': {
        'nome': 'Seia — VAIeVEM (imagens oficiais)',
        'corpo': ['https://cm-seia.pt/viver/mobilidade/vaievem'],
    },
    'sao-jorge': {
        'nome': 'São Jorge — Rumo à Natureza (imagens oficiais)',
        'corpo': ['https://rumoanatureza.pt/carreiras-2/'],
    },
    # Algarve TRENMO/Google Drive: já actualizado diariamente por gtfs-gohub.yml;
    # aqui só se detectam alterações da fonte (o --pdf-check nunca substitui feeds).
    'vamus': {
        'nome': 'VAMUS Algarve — TRENMO/Drive (monitorização)',
        'cabecalhos': ['https://drive.google.com/uc?export=download&id=1CM8O4ndsfSJhka42SxFUZ9eB-wE10NqX'],
    },
    'algarve-a-onda': {
        'nome': 'A Onda — Lagos, TRENMO/Drive (monitorização)',
        'cabecalhos': ['https://drive.google.com/uc?export=download&id=1aPfsxHqopxxcjV8HlRzImzxh_a6zRxGp'],
    },
    'algarve-vai-e-vem': {
        'nome': 'Vai e Vem — Portimão, TRENMO/Drive (monitorização)',
        'cabecalhos': ['https://drive.google.com/uc?export=download&id=1Ii02y25MCOilAaQixsZNs1rcgdvNoYCs'],
    },
    'algarve-circuito-olhao': {
        'nome': 'Circuito Olhão — TRENMO/Drive (monitorização)',
        'cabecalhos': ['https://drive.google.com/uc?export=download&id=1X5uXAYJ5ItxMhrnDZSz3v9-U3kgL6QbJ'],
    },
    'algarve-giro-albufeira': {
        'nome': 'GIRO Albufeira — TRENMO/Drive (monitorização)',
        'cabecalhos': ['https://drive.google.com/uc?export=download&id=1tkKV40lQlFcLiJhq8SwZQdxNVjFclRCA'],
    },
    'algarve-proximo-faro': {
        'nome': 'Próximo Faro — TRENMO/Drive (monitorização)',
        'cabecalhos': ['https://drive.google.com/uc?export=download&id=1xNHjM7yl-SS1jCkGrvIBBlOhUkFfNBjY'],
    },
    'algarve-sobe-e-desce': {
        'nome': 'Sobe e Desce Tavira — TRENMO/Drive (monitorização)',
        'cabecalhos': ['https://drive.google.com/uc?export=download&id=1C2KBOVsbm__ymWDgU1bXGbP0Gv3D2yo5'],
    },
}


def fontes_pdf_para(feed_id, cfg):
    """Mapa url -> 'corpo' (hash do conteúdo) ou 'cabecalhos' (HEAD/ETag/tamanho)."""
    fontes = {}
    for url in cfg.get('corpo', []):
        fontes[url] = 'corpo'
    for url in cfg.get('cabecalhos', []):
        fontes[url] = 'cabecalhos'
    manifest = cfg.get('manifesto')
    if manifest:
        p = AQUI / 'gtfs' / manifest
        try:
            d = json.load(open(p, encoding='utf-8'))
            tipo = cfg.get('manifesto_tipo')
            if tipo == 'cim':
                for u in d.get('pages', []):
                    fontes.setdefault(u, 'corpo')
                for item in d.get('pdfs', []):
                    u = item.get('url') if isinstance(item, dict) else item
                    if u:
                        fontes.setdefault(u, 'cabecalhos')
            elif tipo == 'career':
                for item in d if isinstance(d, list) else []:
                    u = item.get('fileName') or item.get('url') if isinstance(item, dict) else None
                    if u:
                        fontes.setdefault(u, 'cabecalhos')
        except Exception:
            pass
    return fontes


def _assinatura_fonte(meta):
    if not isinstance(meta, dict):
        return ()
    vals = []
    for campo in ('sha256', 'etag', 'last_modified', 'content_length'):
        v = meta.get(campo)
        if v not in (None, ''):
            vals.append((campo, str(v)))
    return tuple(vals)


def diferencas_pdf(anterior, actual):
    """Lista de alterações entre dois mapas url -> metadados (snapshots do --pdf-check)."""
    ant = anterior or {}
    act = actual or {}
    mudancas = []
    for url in sorted(set(act) - set(ant)):
        if not (isinstance(act[url], dict) and act[url].get('erro')):
            mudancas.append(f'nova fonte: {url}')
    for url in sorted(set(ant) - set(act)):
        mudancas.append(f'fonte removida: {url}')
    for url in sorted(set(ant) & set(act)):
        a, b = ant[url], act[url]
        if not isinstance(a, dict) or not isinstance(b, dict):
            if a != b:
                mudancas.append(f'{url}: metadados mudaram')
            continue
        if a.get('erro') or b.get('erro'):
            continue
        if a.get('status') and b.get('status') and a.get('status') != b.get('status'):
            mudancas.append(f'{url}: estado HTTP {a.get("status")} -> {b.get("status")}')
        sa, sb = _assinatura_fonte(a), _assinatura_fonte(b)
        if sa and sb and sa != sb:
            campos = [c for c in ('sha256', 'etag', 'last_modified', 'content_length')
                      if a.get(c) != b.get(c)]
            mudancas.append(f'{url}: mudou ({", ".join(campos) or "assinatura"})')
    return mudancas


def _probe_pdf_url(url, metodo, timeout=20):
    """Consulta uma fonte PDF/HTML sem OCR: hash de corpo pequeno ou cabeçalhos HTTP."""
    headers = dict(UA)
    if metodo == 'cabecalhos':
        req = urllib.request.Request(url, headers=headers, method='HEAD')
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                h = {k.lower(): v for k, v in r.headers.items()}
                meta = {'status': getattr(r, 'status', 200)}
                if h.get('etag'):
                    meta['etag'] = h['etag']
                if h.get('last-modified'):
                    meta['last_modified'] = h['last-modified']
                if h.get('content-length'):
                    meta['content_length'] = h['content-length']
                return meta
        except urllib.error.HTTPError as e:
            if e.code not in (403, 405, 501):
                raise
        headers['Range'] = 'bytes=0-1023'
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        h = {k.lower(): v for k, v in r.headers.items()}
        meta = {'status': getattr(r, 'status', 200)}
        if h.get('etag'):
            meta['etag'] = h['etag']
        if h.get('last-modified'):
            meta['last_modified'] = h['last-modified']
        if h.get('content-length'):
            meta['content_length'] = h['content-length']
        corpo = r.read(2 * 1024 * 1024)
        meta['sha256'] = hashlib.sha256(corpo).hexdigest()
        if 'content_length' not in meta:
            meta['content_length'] = len(corpo)
        return meta


def carregar_estado_pdf(state_path=None):
    p = Path(state_path) if state_path else PDF_STATE
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return {'feeds': {}}


def guardar_estado_pdf(estado, state_path=None):
    p = Path(state_path) if state_path else PDF_STATE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(estado, ensure_ascii=False, indent=1, sort_keys=True), encoding='utf-8')


def verificar_pdfs(hoje=None, fetcher=None, state_path=None, atualizar_estado=True, somente=None):
    """Verifica fontes PDF/OCR e validade dos zips; nunca altera nem publica feeds."""
    hoje = hoje or datetime.date.today()
    fetcher = fetcher or _probe_pdf_url
    estado = carregar_estado_pdf(state_path)
    feeds_estado = estado.setdefault('feeds', {})
    resultados = []
    for feed_id, cfg in FEEDS_PDF.items():
        if somente and feed_id not in somente:
            continue
        fontes = fontes_pdf_para(feed_id, cfg)
        actual, erros = {}, []
        for url, metodo in fontes.items():
            try:
                meta = fetcher(url, metodo)
                actual[url] = meta if isinstance(meta, dict) else {'status': None}
            except Exception as e:
                msg = str(e)[:120]
                actual[url] = {'erro': msg}
                erros.append(f'{url}: {msg}')
        anterior = feeds_estado.get(feed_id) or {}
        fontes_ant = anterior.get('fontes')
        baseline = not fontes_ant
        mudancas = [] if baseline else diferencas_pdf(fontes_ant, actual)
        zpath = GTFS / feed_id / f'{feed_id}.zip'
        validade = 'sem zip local'
        fim_data = None
        if zpath.is_file():
            n, _, fim_data = janela_do_zip(zpath)
            estado_val, dias = estado_validade(fim_data, hoje, 45)
            if estado_val == 'expirado':
                validade = f'zip EXPIRADO em {fim_data.isoformat()} ({n} viagens)'
            elif estado_val == 'a-expirar':
                validade = f'zip expira em {dias} dias ({fim_data.isoformat()}, {n} viagens)'
            elif fim_data:
                validade = f'zip válido até {fim_data.isoformat()} ({n} viagens)'
        resultados.append({
            'id': feed_id, 'nome': cfg['nome'], 'mudancas': mudancas,
            'baseline': baseline, 'erros': erros, 'validade': validade,
            'fim': fim_data, 'fontes_verificadas': len(fontes),
        })
        if atualizar_estado:
            ant_fontes = anterior.get('fontes') or {}
            novas = {}
            for url, meta in actual.items():
                if isinstance(meta, dict) and not meta.get('erro'):
                    novas[url] = meta
                elif url in ant_fontes:
                    novas[url] = ant_fontes[url]
            feeds_estado[feed_id] = {
                'verificado_em': hoje.isoformat(),
                'fontes': novas,
                'erros': erros,
                'validade': fim_data.isoformat() if fim_data else None,
            }
    if atualizar_estado:
        estado['actualizado_em'] = hoje.isoformat()
        guardar_estado_pdf(estado, state_path)
    for r in resultados:
        if r['mudancas']:
            log(f"PDF {r['id']}: ALTERADO — " + '; '.join(r['mudancas'][:5]))
        elif r['erros']:
            log(f"PDF {r['id']}: falhas de consulta ({len(r['erros'])}); validade: {r['validade']}")
        else:
            log(f"PDF {r['id']}: sem alterações; validade: {r['validade']}")
    return resultados


def actualizar_readme(feeds):
    p = AQUI / 'gtfs' / 'README.md'
    if not p.exists():
        return False
    s = p.read_text(encoding='utf-8')
    original = s
    mapa = [
        ('rede-expressos', 'Rede Expressos'), ('gipsyy', 'Gipsyy'),
        ('taa', 'TAA'), ('averomar', 'AVEROMAR'), ('trimbal-aba', 'TRIMBAL'),
        ('tpac', 'TPAC'), ('trevo-evora', 'Trevo'), ('terceira', 'Terceira'), ('faial', 'Faial'),
        ('beja', 'Urbanas de Beja'), ('tuviana', 'TUViana'),
    ]
    for nome, prefixo in mapa:
        f = next((x for x in feeds if x['id'] == nome), None)
        if not f or not f.get('inicio') or not f.get('fim'):
            continue
        novo = f"{formatar_data_pt(f['inicio'])} – {formatar_data_pt(f['fim'])}"
        linhas = s.splitlines(keepends=True)
        for i, linha in enumerate(linhas):
            if linha.startswith(f'| {prefixo}'):
                partes = linha.split('|')
                if len(partes) >= 4:
                    partes[-2] = f' {novo} '
                    linhas[i] = '|'.join(partes)
                break
        s = ''.join(linhas)
    if s != original:
        p.write_text(s, encoding='utf-8')
        return True
    return False


def git(cmd, cwd=AQUI):
    log('  $ git ' + ' '.join(cmd))
    r = subprocess.run(['git'] + cmd, cwd=str(cwd), text=True)
    if r.returncode != 0:
        raise RuntimeError('git ' + ' '.join(cmd) + ' falhou')


def git_push_com_retry(mensagem, caminhos, max_tentativas=4):
    subprocess.run(['git', 'add', *caminhos], cwd=str(AQUI), check=True)
    if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=str(AQUI)).returncode == 0:
        log('  nada novo para commit')
        return False
    git(['commit', '-m', mensagem])
    for i in range(max_tentativas):
        if subprocess.run(['git', 'push', '--quiet', 'origin', 'main'], cwd=str(AQUI)).returncode == 0:
            return True
        if i == max_tentativas - 1:
            break
        time.sleep(10 * (i + 1))
        log('  push recusado; a integrar origin/main antes de tentar de novo')
        subprocess.run(['git', 'pull', '--rebase', '--autostash', '--quiet', 'origin', 'main'],
                       cwd=str(AQUI), check=True)
    raise RuntimeError('git push falhou depois de várias tentativas')


def publicar_paginas():
    subprocess.run(['gh', 'api', '-X', 'POST', 'repos/bquelhas/brutemaps-data/pages/builds'],
                   cwd=str(AQUI), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def esperar_url(rel, timeout=240):
    """Espera que o GitHub Pages sirva o zip local com o mesmo sha256."""
    p = GTFS / rel
    alvo = hashlib.sha256(p.read_bytes()).hexdigest()
    url = 'https://bquelhas.github.io/brutemaps-data/gtfs/' + rel
    fim = time.time() + timeout
    while time.time() < fim:
        try:
            req = urllib.request.Request(url + f'?v={int(time.time())}', headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                b = r.read()
            if hashlib.sha256(b).hexdigest() == alvo:
                return True
        except Exception:
            pass
        time.sleep(10)
    log(f'  aviso: Pages ainda não serviu {rel} (mantém-se; boards usam a versão anterior)')
    return False


def publicar(feeds):
    if not feeds:
        return
    log('A publicar em brutemaps-data…')
    # actualizar READMEs e zip/scripts/raw
    actualizar_readme(feeds)
    caminhos = ['gtfs/README.md']
    for f in feeds:
        caminhos.append('gtfs/' + f['id'])
    git_push_com_retry('Actualização mensal: ' + ', '.join(
        f"{f['id']} {f['inicio']}..{f['fim']}" for f in feeds), caminhos)
    publicar_paginas()
    # boards das redes que tenham board
    boards_com_feed = {'rede-expressos', 'taa', 'averomar', 'trimbal-aba', 'tpac', 'trevo-evora',
                       'terceira', 'faial', 'beja', 'tuviana'}
    boards = []
    for f in feeds:
        if f['id'] in boards_com_feed and f['id'] not in boards:
            boards.append(f['id'])
    if boards:
        for b in boards:
            esperar_url(f'{b}/{b}.zip')
        correr([sys.executable, 'build_boards.py', *boards], cwd=AQUI)
        if subprocess.run(['git', 'diff', '--quiet', '--', 'boards'], cwd=str(AQUI)).returncode != 0:
            git_push_com_retry('Boards: ' + ', '.join(boards), ['boards'])
            publicar_paginas()


def notificar(resumo):
    try:
        subprocess.run(['notify-send', 'Transportes (mensal)', resumo], timeout=10)
    except Exception:
        pass


def correr_actualizacoes(args, hoje, escolhidos=None):
    """Corre cada feed em separado; uma falha fica registada e não trava os restantes."""
    if escolhidos is None:
        escolhidos = {normalizar_id_api(x) for x in args.so.split(',') if x.strip()}
    feeds, falhas = [], []

    def tentar(nome, fn):
        try:
            r = fn()
            if r:
                feeds.append(r)
            return r
        except Exception as e:
            msg = f'{type(e).__name__}: {e}'
            log(f'{nome}: falhou ({msg}); os outros feeds continuam')
            falhas.append({'id': nome, 'erro': msg[:300]})
            return None

    if not args.api or args.tudo:
        if not escolhidos or 'rede-expressos' in escolhidos:
            tentar('rede-expressos', lambda: actualizar_rede_expressos(args, hoje))
        if not escolhidos or 'gipsyy' in escolhidos:
            tentar('gipsyy', lambda: actualizar_gipsyy(args, hoje))
    if args.api:
        for feed_id in [i for i in FEEDS_API_ORDEM if not escolhidos or i in escolhidos]:
            tentar(feed_id, lambda fid=feed_id: actualizar_api_feed(fid, args, hoje))
    return feeds, falhas


def guardar_ultima_execucao(inicio, args, feeds, falhas, pdf_resultados, rel, avisos):
    estado = {
        'inicio': inicio.isoformat(timespec='seconds'),
        'fim': datetime.datetime.now().isoformat(timespec='seconds'),
        'seco': bool(args.seco),
        'sem_publicar': bool(args.sem_publicar),
        'argumentos': {'api': bool(args.api), 'pdf_check': bool(args.pdf_check),
                       'tudo': bool(args.tudo), 'so': args.so, 'dias': args.dias},
        'feeds_actualizados': feeds,
        'falhas': falhas,
        'relatorio': str(rel),
        'avisos_expiracao': avisos,
    }
    if pdf_resultados is not None:
        estado['pdf'] = {
            'alterados': [r['id'] for r in pdf_resultados if r.get('mudancas')],
            'mudancas': {r['id']: r['mudancas'] for r in pdf_resultados if r.get('mudancas')},
            'com_erros': [r['id'] for r in pdf_resultados if r.get('erros')],
            'sem_alteracoes': [r['id'] for r in pdf_resultados
                               if not r.get('mudancas') and not r.get('erros')],
        }
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        ULTIMA_EXECUCAO.write_text(json.dumps(estado, ensure_ascii=False, indent=1),
                                   encoding='utf-8')
    except Exception as e:
        log(f'aviso: não escrevi {ULTIMA_EXECUCAO}: {e}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seco', action='store_true',
                    help='só relatório de validade/catálogo/RT/workflows, sem recolher nem publicar')
    ap.add_argument('--sem-publicar', action='store_true', help='constrói e valida localmente, sem git push')
    ap.add_argument('--api', action='store_true',
                    help='actualizar feeds API (TAA, AVEROMAR, TRIMBAL, TPAC, Trevo, Terceira, Faial, Beja, TUViana); usar --so para filtrar')
    ap.add_argument('--pdf-check', action='store_true',
                    help='verificar fontes PDF/OCR/Drive (apenas aviso; nunca substitui/publica feeds PDF)')
    ap.add_argument('--tudo', action='store_true',
                    help='correr o padrão (Rede Expressos + Gipsyy), --api e --pdf-check')
    ap.add_argument('--sem-workflows', action='store_true',
                    help='não consultar o estado dos workflows no GitHub (gh)')
    ap.add_argument('--so', default='',
                    help='ids separados por vírgula (rede-expressos, gipsyy, taa, averomar, trimbal-aba, tpac, trevo-evora, terceira, faial, beja, tuviana; também ids de --pdf-check)')
    ap.add_argument('--dias', type=int, default=60, help='dias à frente a recolher (omissão 60)')
    args = ap.parse_args()
    STATE.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    inicio = datetime.datetime.now()
    log(f'=== início (dry={args.seco}) ===')
    if args.tudo:
        args.api = True
        args.pdf_check = True
    so_pdf = args.pdf_check and not args.api and not args.seco
    if not args.seco and not args.sem_publicar and not so_pdf:
        # actualizar o clone antes de mexer
        git(['pull', '--rebase', '--autostash', '--quiet', 'origin', 'main'])
    pdf_resultados = None
    hoje = datetime.date.today()
    escolhidos = {normalizar_id_api(x) for x in args.so.split(',') if x.strip()}
    if args.pdf_check:
        pdf_resultados = verificar_pdfs(hoje=hoje, atualizar_estado=not args.seco,
                                        somente=escolhidos or None)
    usar_workflows = not args.sem_workflows and os.environ.get('BRUTEMAPS_GH', '1') != '0'
    rel, avisos = verificar_fontes(pdf_resultados=pdf_resultados, workflows=usar_workflows,
                                   hoje=hoje)
    feeds, falhas = [], []
    if not args.seco and not so_pdf:
        feeds, falhas = correr_actualizacoes(args, hoje, escolhidos)
        if feeds and not args.sem_publicar:
            try:
                publicar(feeds)
            except Exception as e:
                log(f'Publicação falhou ({e}); os feeds locais ficam construídos/validados')
                falhas.append({'id': 'publicacao', 'erro': str(e)[:300]})
        elif feeds:
            log('Sem publicar (--sem-publicar): ' + ', '.join(f['id'] for f in feeds))
    guardar_ultima_execucao(inicio, args, feeds, falhas, pdf_resultados, rel, avisos)
    resumo = ('OK: ' + ', '.join(f"{f['id']} {f['viagens']} viagens" for f in feeds)) if feeds else 'Sem alterações'
    if falhas:
        resumo += '; falhas: ' + ', '.join(f"{f['id']}" for f in falhas[:8])
    if pdf_resultados is not None:
        n_alt = sum(1 for r in pdf_resultados if r.get('mudancas'))
        n_err = sum(1 for r in pdf_resultados if r.get('erros'))
        resumo += f'; PDF alterados: {n_alt}, falhas: {n_err}'
    resumo += f'; feeds a expirar: {avisos}; relatório: {rel}'
    log(resumo)
    notificar(resumo)
    log('=== fim ===')


if __name__ == '__main__':
    main()
