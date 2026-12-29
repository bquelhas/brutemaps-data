#!/usr/bin/env python3
"""Actualização mensal dos transportes no PC (complementa os workflows do GitHub).

O que faz, por omissão:
  1. Rede Expressos: recolhe os próximos dias (Chrome com sessão para o Cloudflare),
     poda datas antigas, actualiza START/END, reconstrói e valida o GTFS.
  2. Gipsyy: recolhe a API pública (sem browser), reconstrói e valida o GTFS.
  3. Valida os feeds alterados com o MobilityData GTFS Validator 9.0.1.
  4. Publica em `brutemaps-data` (só se 0 erros e as viagens não colapsaram),
     actualiza o README e reconstrói os boards afectados.
  5. Relatório mensal: feeds GTFS a expirar, packs a expirar e endpoints RT.

O que já é automático no GitHub Actions (não precisa deste script):
  painéis diários (`boards.yml`), GTFS GO Hub (`gtfs-gohub.yml`), packs de Portugal
  (`packs.yml`), packs da Europa (`packs-eu.yml`), células e locais.

Uso:
  python3 atualizar_mensal.py --seco          # só relatório (validade + RT), sem recolher nem publicar
  python3 atualizar_mensal.py                 # actualização completa + publicar
  python3 atualizar_mensal.py --sem-publicar  # constrói/valida localmente, sem git push
  python3 atualizar_mensal.py --so rede-expressos

Requer: python3, git, gh (autenticado), java, google-chrome e sessão gráfica para a
Rede Expressos. O validador procura-se em ~/.cache/brutemaps/gtfs-validator.jar
(ou /tmp/opencode/gtfs-validator.jar).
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
import urllib.request
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
GTFS = AQUI / 'gtfs'
CACHE = Path.home() / '.cache' / 'brutemaps'
STATE = Path.home() / '.local' / 'state' / 'brutemaps'
LOG = STATE / 'transportes-mensal.log'
VALIDATOR = CACHE / 'gtfs-validator.jar'
UA = {'User-Agent': 'brutemaps-data/atualizar-mensal'}
MESES = ('jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez')


def log(msg):
    STATE.mkdir(parents=True, exist_ok=True)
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
    d = datetime.date.fromisoformat(iso)
    return f'{d.day} {MESES[d.month - 1]} {d.year}'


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


def verificar_fontes():
    """Relatório de validade dos feeds/packs e dos endpoints RT."""
    hoje = datetime.date.today()
    linhas = [f'# Relatório mensal de transportes — {hoje.isoformat()}', '']
    # 1. Feeds GTFS locais
    feeds = []
    for zpath in sorted(GTFS.glob('*/*.zip')):
        n, ini, fim = datas_do_zip(zpath)
        if not fim:
            continue
        try:
            fim_iso = f'{fim[:4]}-{fim[4:6]}-{fim[6:8]}' if len(fim) == 8 and fim.isdigit() else fim
            fd = datetime.date.fromisoformat(fim_iso)
            fim = fd.isoformat()
        except ValueError:
            continue
        dias = (fd - hoje).days
        feeds.append((dias, zpath.relative_to(GTFS).as_posix(), n, ini, fim))
    feeds.sort()
    expirados = [f for f in feeds if f[0] < 0]
    a_expirar = [f for f in feeds if 0 <= f[0] <= 45]
    linhas += ['## Feeds GTFS locais a expirar (≤45 dias) ou expirados', '']
    if not expirados and not a_expirar:
        linhas.append('Nenhum feed local expira nos próximos 45 dias.')
    for dias, nome, n, ini, fim in expirados + a_expirar:
        estado = 'EXPIRADO' if dias < 0 else f'expira em {dias} dias'
        linhas.append(f'- **{nome}** — {estado} ({fim}, {n} viagens)')
    linhas += ['', f'Feeds locais verificados: {len(feeds)} (expostos acima: {len(expirados) + len(a_expirar)})', '']
    # 2. Packs
    linhas += ['## Packs a expirar (≤14 dias)', '']
    try:
        idx = json.load(open(AQUI / 'packs' / 'index.json', encoding='utf-8'))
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
    # 3. Catálogo RT
    linhas += ['## Endpoints GTFS-RT (`rt.json`)', '']
    try:
        rt = json.load(open(AQUI / 'rt.json', encoding='utf-8'))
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
    texto = '\n'.join(linhas)
    STATE.mkdir(parents=True, exist_ok=True)
    rel = STATE / f'relatorio-transportes-{hoje:%Y-%m}.md'
    rel.write_text(texto, encoding='utf-8')
    log(f'Relatório escrito em {rel} (feeds expirados/a expirar: {len(expirados) + len(a_expirar)})')
    return rel, len(expirados) + len(a_expirar)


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
        if erros or (prev_n and novo_n < prev_n * 0.7):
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
        if erros or (prev_n and novo_n < prev_n * 0.5):
            raise RuntimeError(f'validação/colapso: {erros} erros, {novo_n} vs {prev_n} viagens')
    except Exception as e:
        if backup and backup.exists():
            shutil.copy2(backup, zpath)
        log(f'Gipsyy: falhou ({e}); reposto o zip anterior')
        return None
    return {'id': 'gipsyy', 'inicio': inicio, 'fim': fim, 'viagens': novo_n,
            'erros': erros, 'avisos': avisos}


def actualizar_readme(feeds):
    p = AQUI / 'gtfs' / 'README.md'
    if not p.exists():
        return False
    s = p.read_text(encoding='utf-8')
    original = s
    for nome, prefixo in [('rede-expressos', 'Rede Expressos'), ('gipsyy', 'Gipsyy')]:
        f = next((x for x in feeds if x['id'] == nome), None)
        if not f:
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
    for i in range(max_tentativas):
        subprocess.run(['git', 'add', *caminhos], cwd=str(AQUI), check=True)
        if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=str(AQUI)).returncode != 0:
            git(['commit', '-m', mensagem])
        else:
            log('  nada novo para commit')
            return False
        if i:
            subprocess.run(['git', 'pull', '--rebase', '--autostash', '--quiet', 'origin', 'main'],
                           cwd=str(AQUI), check=True)
        if subprocess.run(['git', 'push', '--quiet', 'origin', 'main'], cwd=str(AQUI)).returncode == 0:
            return True
        time.sleep(10 * (i + 1))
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
    boards = []
    for f in feeds:
        if f['id'] == 'rede-expressos':
            boards.append('rede-expressos')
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--seco', action='store_true', help='só relatório de validade/RT, sem recolher nem publicar')
    ap.add_argument('--sem-publicar', action='store_true', help='constrói e valida localmente, sem git push')
    ap.add_argument('--so', default='', help='ids separados por vírgula (rede-expressos, gipsyy)')
    ap.add_argument('--dias', type=int, default=60, help='dias à frente a recolher (omissão 60)')
    args = ap.parse_args()
    STATE.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    log(f'=== início (dry={args.seco}) ===')
    if not args.seco:
        # actualizar o clone antes de mexer
        git(['pull', '--rebase', '--autostash', '--quiet', 'origin', 'main'])
    rel, avisos = verificar_fontes()
    feeds = []
    if not args.seco:
        hoje = datetime.date.today()
        escolhidos = {x.strip() for x in args.so.split(',') if x.strip()}
        if not escolhidos or 'rede-expressos' in escolhidos:
            r = actualizar_rede_expressos(args, hoje)
            if r:
                feeds.append(r)
        if not escolhidos or 'gipsyy' in escolhidos:
            r = actualizar_gipsyy(args, hoje)
            if r:
                feeds.append(r)
        if feeds and not args.sem_publicar:
            publicar(feeds)
        elif feeds:
            log('Sem publicar (--sem-publicar): ' + ', '.join(f['id'] for f in feeds))
    resumo = ('OK: ' + ', '.join(f"{f['id']} {f['viagens']} viagens" for f in feeds)) if feeds else 'Sem alterações'
    resumo += f'; feeds a expirar: {avisos}; relatório: {rel}'
    log(resumo)
    notificar(resumo)
    log('=== fim ===')


if __name__ == '__main__':
    main()
