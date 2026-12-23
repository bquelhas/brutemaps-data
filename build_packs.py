#!/usr/bin/env python3
"""Horários de uma cidade num só ficheiro (`packs/<cidade>.rpk.gz`), para calcular viagens de
transportes no próprio aparelho, sem servidor. Só GTFS com licença aberta. Só Python padrão.

  python3 build_packs.py [--de AAAAMMDD] [--dias N] [--zips PASTA] [--saida PASTA]

Uma viagem que pare na zona fica inteira, com as paragens de fora. As mudanças a pé são em linha reta
x1,3 a 1,1 m/s, até 400 m. Se uma fonte falhar ou encolher muito, não escreve nada: fica o de antes.
"""
import argparse, csv, datetime, gzip, hashlib, io, json, math, os, struct, sys, time, urllib.request, zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
CIDADES = {
    'porto': {
        'zona': (40.95, -8.80, 41.42, -8.30),  # sul, oeste, norte, este
        'fontes': [
            ('stcp', 'STCP', 'CC0-1.0', 'https://dadosabertos.cm-porto.pt/dataset/71490e40-9e19-11f1-84ed-6abdb6d5cf34/resource/cbf5d1b1-4b8d-408c-9429-39ce96d57bb2/download/gtfs_feed.zip'),
            ('metro-porto', 'Metro do Porto', 'CC-BY-4.0', 'https://www.metrodoporto.pt/metrodoporto/uploads/document/file/794/google_transit.zip'),
            ('metrobus-porto', 'Metro do Porto; traçado © OpenStreetMap contributors', 'ODbL-1.0', 'gtfs/metrobus-porto/metrobus-porto.zip'),
            ('unir', 'Transportes Metropolitanos do Porto (UNIR)', 'CC-BY-4.0', 'gtfs/unir/unir.zip'),
        ],
    },
}
FUSO = 'Europe/Lisbon'
DIAS = 27
MAX_PE, DESVIO, PASSO = 400.0, 1.3, 1.1


def f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]


def linhas(z, nome):
    """Cada linha como função coluna -> texto sem espaços nas pontas."""
    if nome not in z.namelist():
        return
    with z.open(nome) as f:
        r = csv.reader(io.TextIOWrapper(f, 'utf-8-sig', newline=''))
        col = {c.strip(): i for i, c in enumerate(next(r))}
        for l in r:
            if l:
                yield lambda c, l=l: l[col[c]].strip(' ') if c in col and col[c] < len(l) else ''


def num(s):
    return int(''.join(c for c in s if c in '0123456789') or 0)


def hora(s):
    if len(s) < 5:
        return -1
    h, m, *x = s.split(':')
    return int(h) * 3600 + int(m) * 60 + (int(x[0]) if x else 0)


def graus(s):
    """Cem-milésimos de grau (~1 m)."""
    if 'e' in s.lower():
        return math.floor(float(s) * 1e5 + 0.5)
    a, _, b = s.lstrip('-').partition('.')
    v = int((a or '0') + (b + '00000')[:5])
    return -v if s.startswith('-') else v


def fnv(s):
    h = 0x811c9dc5
    for b in s.encode():
        h = (h ^ b) * 0x01000193 & 0xffffffff
    return h or 1


def chaves(fonte, viagem):
    """(exata, variante): com o que se reconhece a viagem de um veículo ao vivo. 0 = sem chave."""
    if fonte == 'stcp':
        p = viagem.rstrip('|').split('|')
        if len(p) >= 4:
            return fnv('stcp:' + '|'.join([p[0]] + p[2:])), fnv('stcp#' + p[0])
    elif fonte == 'unir':
        p = viagem.rstrip(':').split(':')
        if len(p) == 6:
            return 0, fnv('unir#' + ':'.join([p[0]] + p[2:5]))
    return 0, 0


def cor(s):
    s = s.strip().lstrip('#')
    try:
        v = int(s, 16) if len(s) == 6 else -1
    except ValueError:
        return -1
    return -1 if v == 0xffffff else v


def simples(pts):
    """Sem os pontos que não mudam o desenho mais de 6 m (Douglas-Peucker). [pts]: (sequência, lat, lon)."""
    pts = sorted(pts, key=lambda p: p[0])
    y, x = [p[1] for p in pts], [p[2] for p in pts]
    m = 1.1132
    mx = m * math.cos(math.radians(y[0] / 1e5))
    fica, pilha = {0, len(y) - 1}, [(0, len(y) - 1)]
    while pilha:
        a, b = pilha.pop()
        dx, dy = (x[b] - x[a]) * mx, (y[b] - y[a]) * m
        l2, pior, qual = dx * dx + dy * dy, 36.0, -1
        for i in range(a + 1, b):
            ex, ey = (x[i] - x[a]) * mx, (y[i] - y[a]) * m
            t = 0 if l2 == 0 else max(0, min(1, (ex * dx + ey * dy) / l2))
            ex -= t * dx
            ey -= t * dy
            d = ex * ex + ey * ey
            if d > pior:
                pior, qual = d, i
        if qual >= 0:
            fica.add(qual)
            pilha += [(a, qual), (qual, b)]
    return [(y[i], x[i]) for i in sorted(fica)]


def a_pe(pos):
    """Para cada paragem, as outras a menos de 400 m e os segundos até lá."""
    m = 111320.0
    g = f32(m * math.cos(math.radians(max(abs(p[0]) for p in pos))))
    chao = lambda v: math.floor(f32(v / MAX_PE))
    grelha = {}
    for i, (la, lo) in enumerate(pos):
        grelha.setdefault((chao(f32(la * m)), chao(f32(lo * g))), []).append(i)
    for i, (la, lo) in enumerate(pos):
        y, mlo = f32(la * m), f32(m * math.cos(math.radians(la)))
        cy, cx = chao(y), chao(f32(lo * g))
        out = []
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                for j in grelha.get((cy + dy, cx + dx), ()):
                    if j == i:
                        continue
                    d = math.hypot(f32(f32(pos[j][0] * m) - y), f32(f32(pos[j][1] - lo) * mlo))
                    if d <= MAX_PE:
                        out.append((j, math.ceil(d * f32(DESVIO) / f32(PASSO))))
        yield out


def fazer(zips, zona, de, ate):
    """O pacote (bytes) e quantas viagens deu cada fonte. [zips]: (id, caminho)."""
    textos, ordem_t = {}, []

    def s(x):
        if not x:
            return -1
        if x not in textos:
            textos[x] = len(ordem_t)
            ordem_t.append(x)
        return textos[x]

    paragens, pos, nome, ident = {}, [], [], []
    servicos, svc, exc = {}, [], []
    viagens, passagens = {}, []        # passagens[viagem] = [(sequência, paragem, chega, parte)]
    linhas_de, rt = {}, []
    dados = []                          # por viagem: serviço, linha, destino, traçado, chaves
    tracados, porfonte = [], {}
    dentro = lambda la, lo: zona[0] <= la <= zona[2] and zona[1] <= lo <= zona[3]
    for fonte, caminho in zips:
        with zipfile.ZipFile(caminho) as z:
            for l in linhas(z, 'agency.txt'):
                if l('agency_timezone') != FUSO:
                    raise SystemExit(f'{fonte}: fuso {l("agency_timezone")}')
            sitio = {}
            for l in linhas(z, 'stops.txt'):
                if l('location_type') in ('', '0') and l('stop_lat') and l('stop_lon'):
                    sitio[l('stop_id')] = dentro(float(l('stop_lat')), float(l('stop_lon')))
            for l in linhas(z, 'calendar.txt'):
                a, b = num(l('start_date')), num(l('end_date'))
                if b < de or a > ate:
                    continue
                m = sum(1 << i for i, d in enumerate(('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')) if num(l(d)) == 1)
                servicos[fonte, l('service_id')] = len(svc)
                svc.append((a, min(b, ate), m))
                exc.append([])
            for l in linhas(z, 'calendar_dates.txt'):
                d = num(l('date'))
                if not de <= d <= ate:
                    continue
                k = fonte, l('service_id')
                if k not in servicos:
                    servicos[k] = len(svc)
                    svc.append((0, 0, 0))
                    exc.append([])
                exc[servicos[k]].append((d, num(l('exception_type'))))
            # só as viagens que andam nestes dias e param na zona
            andam = {l('trip_id') for l in linhas(z, 'trips.txt') if (fonte, l('service_id')) in servicos}
            tocam = {l('trip_id') for l in linhas(z, 'stop_times.txt') if sitio.get(l('stop_id'))} & andam
            antes = len(viagens)
            for l in linhas(z, 'stop_times.txt'):
                t, p = l('trip_id'), l('stop_id')
                if t not in tocam or p not in sitio:
                    continue
                a, b = hora(l('arrival_time')), hora(l('departure_time'))
                a = b if a < 0 else a
                b = a if b < 0 else b
                if a < 0:
                    continue
                k = paragens.setdefault((fonte, p), len(paragens))
                v = viagens.setdefault((fonte, t), len(viagens))
                if v == len(passagens):
                    passagens.append([])
                passagens[v].append((num(l('stop_sequence')), k, a, a + max(0, b - a)))
            n = len(paragens) - len(pos)
            pos += [None] * n
            nome += [-1] * n
            ident += [-1] * n
            for l in linhas(z, 'stops.txt'):
                k = paragens.get((fonte, l('stop_id')))
                if k is not None:
                    pos[k] = f32(float(l('stop_lat'))), f32(float(l('stop_lon')))
                    nome[k], ident[k] = s(l('stop_name')), s(fonte + ':' + l('stop_id'))
            dados += [None] * (len(viagens) - len(dados))
            meus = {}
            for l in linhas(z, 'trips.txt'):
                v, sv = viagens.get((fonte, l('trip_id'))), servicos.get((fonte, l('service_id')))
                if v is None or sv is None:
                    continue
                r = linhas_de.setdefault((fonte, l('route_id')), len(linhas_de))
                if r == len(rt):
                    rt.append((-1, -1, 3, -1))
                f = l('shape_id')
                if f and f not in meus:
                    meus[f] = len(tracados)
                    tracados.append(None)
                dados[v] = sv, r, s(l('trip_headsign')), meus.get(f, -1), chaves(fonte, l('trip_id'))
            # «de 10 em 10 minutos»: a viagem é só o molde, repete-se do início ao fim de cada período
            periodos = {}
            for l in linhas(z, 'frequencies.txt'):
                v = viagens.get((fonte, l('trip_id')))
                if v is not None and num(l('headway_secs')) > 0:
                    periodos.setdefault(v, []).extend(range(hora(l('start_time')), hora(l('end_time')), num(l('headway_secs'))))
            for v, partidas in periodos.items():
                molde = passagens[v]
                zero = min(molde)[3]
                for n, h in enumerate(sorted(set(partidas))):
                    novas = [(q, k, a + h - zero, b + h - zero) for q, k, a, b in molde]
                    if n == 0:
                        passagens[v] = novas
                    else:
                        viagens[fonte, v, h] = len(viagens)
                        passagens.append(novas)
                        dados.append(dados[v])
            porfonte[fonte] = len(viagens) - antes
            for l in linhas(z, 'routes.txt'):
                r = linhas_de.get((fonte, l('route_id')))
                if r is not None:
                    rt[r] = s(l('route_short_name')), s(l('route_long_name')), num(l('route_type')), cor(l('route_color'))
            pts = {}
            for l in linhas(z, 'shapes.txt'):
                if l('shape_id') in meus:
                    pts.setdefault(l('shape_id'), []).append((num(l('shape_pt_sequence')), graus(l('shape_pt_lat')), graus(l('shape_pt_lon'))))
            for f, p in pts.items():
                if len(p) > 1:
                    tracados[meus[f]] = simples(p)

    # viagens com as mesmas paragens, pela mesma ordem = um percurso
    percursos = {}
    for v, p in enumerate(passagens):
        p.sort(key=lambda x: x[0])
        if dados[v] and len(p) >= 2:
            percursos.setdefault(tuple(x[1] for x in p), []).append(v)
    total = sum(map(len, percursos.values()))
    o = io.BytesIO()
    i32 = lambda *v: o.write(struct.pack(f'<{len(v)}i', *v))
    o.write(b'RPTR2\0\0\0')
    i32(2, len(pos), len(rt), len(svc), len(percursos), total, len(ordem_t), 0)
    for x in ordem_t:
        b = x.encode()
        o.write(struct.pack('<H', len(b)) + b)
    for (a, b, m), x in zip(svc, exc):
        o.write(struct.pack('<iiBBH', a, b, m, 0, len(x)))
        for d, t in x:
            o.write(struct.pack('<iB', d, t))
    for (la, lo), n, k in zip(pos, nome, ident):
        o.write(struct.pack('<ffii', la, lo, n, k))
    for r in rt:
        i32(*r[:3])
    ordem = []
    for q, l in percursos.items():
        l.sort(key=lambda v: (passagens[v][0][3], v))
        o.write(struct.pack('<HHi', len(q), 0, len(l)))
        i32(*q)
        for v in l:
            ordem.append(v)
            i32(*dados[v][:3], *(h for x in passagens[v] for h in x[2:]))
    for out in a_pe(pos):
        i32(len(out))
        for j, t in out:
            o.write(struct.pack('<iH', j, t))
    o.write(b'LIVE')
    i32(total)
    for q in (0, 1):
        o.write(struct.pack(f'<{total}I', *(dados[v][4][q] for v in ordem)))
    # cores das linhas, traçados usados e o de cada percurso
    usados, qual = {}, []
    for l in percursos.values():
        f = next((dados[v][3] for v in l if dados[v][3] >= 0 and tracados[dados[v][3]]), -1)
        qual.append(usados.setdefault(f, len(usados)) if f >= 0 else -1)
    o.write(b'FORM')
    i32(len(rt), *(r[3] for r in rt), len(usados))
    for f in usados:
        i32(len(tracados[f]), *(c for p in tracados[f] for c in p))
    i32(*qual)
    return o.getvalue(), porfonte, len(pos), total, dias_vazios(svc, exc, {dados[v][0] for v in ordem}, de, ate)


def datas(de, ate):
    d, f = (datetime.datetime.strptime(str(x), '%Y%m%d').date() for x in (de, ate))
    while d <= f:
        yield d
        d += datetime.timedelta(1)


def dias_vazios(svc, exc, usados, de, ate):
    """Dias sem viagem nenhuma: sinal de horários acabados."""
    out = []
    for d in datas(de, ate):
        n = int(d.strftime('%Y%m%d'))
        def anda(i):
            e = dict(exc[i]).get(n)
            return e == 1 or e != 2 and svc[i][0] <= n <= svc[i][1] and svc[i][2] >> d.weekday() & 1
        if not any(anda(i) for i in usados):
            out.append(n)
    return out


def ir_buscar(url, destino):
    for t in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'brutemaps-data'}), timeout=90) as r, open(destino, 'wb') as f:
                f.write(r.read())
            zipfile.ZipFile(destino).close()
            return
        except Exception as e:
            print(f'  {url}: {e}', file=sys.stderr)
            time.sleep(5 * (t + 1))
    raise SystemExit(f'sem resposta: {url}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--de', type=int)
    ap.add_argument('--dias', type=int, default=DIAS)
    ap.add_argument('--zips', help='pasta com <id>.zip já descarregados')
    ap.add_argument('--saida', default=os.path.join(AQUI, 'packs'))
    a = ap.parse_args()
    # desde ontem: de madrugada ainda andam as viagens da véspera
    d0 = datetime.datetime.strptime(str(a.de), '%Y%m%d').date() if a.de else datetime.date.today() - datetime.timedelta(1)
    de, ate = (int((d0 + datetime.timedelta(n)).strftime('%Y%m%d')) for n in (0, a.dias))
    cache = os.path.join(AQUI, 'cache', 'packs')
    os.makedirs(cache, exist_ok=True)
    os.makedirs(a.saida, exist_ok=True)
    indice = os.path.join(a.saida, 'index.json')
    velho = json.load(open(indice)) if os.path.exists(indice) else {}
    novo = {}
    for cidade, c in CIDADES.items():
        zips = []
        for fonte, _, _, url in c['fontes']:
            f = os.path.join(a.zips, fonte + '.zip') if a.zips else os.path.join(AQUI, url)
            if not a.zips and url.startswith('http'):
                f = os.path.join(cache, fonte + '.zip')
                ir_buscar(url, f)
            zips.append((fonte, f))
        b, porfonte, paragens, viagens, vazios = fazer(zips, c['zona'], de, ate)
        print(cidade, porfonte, paragens, 'paragens', viagens, 'viagens', len(b), 'bytes; dias vazios:', vazios)
        antes = velho.get(cidade, {}).get('viagens_por_fonte', {})
        maus = [f for f, n in porfonte.items() if n == 0 or n < antes.get(f, 0) * 0.4]
        if maus or len(vazios) > 2:  # Natal e Ano Novo podem parar tudo
            raise SystemExit(f'{cidade}: fontes a menos {maus}, dias vazios {vazios}; fica o pacote anterior')
        gz = gzip.compress(b, 9, mtime=0)
        with open(os.path.join(a.saida, cidade + '.rpk.gz'), 'wb') as f:
            f.write(gz)
        novo[cidade] = {
            'ficheiro': cidade + '.rpk.gz', 'zona': c['zona'], 'de': de, 'ate': ate, 'bytes': len(gz),
            'sha256': hashlib.sha256(gz).hexdigest(), 'paragens': paragens, 'viagens': viagens, 'viagens_por_fonte': porfonte,
            'fontes': [{'id': f, 'nome': n, 'licenca': l} for f, n, l, _ in c['fontes']],
        }
    with open(indice, 'w') as f:
        json.dump(novo, f, ensure_ascii=False, indent=1)
        f.write('\n')


if __name__ == '__main__':
    main()
