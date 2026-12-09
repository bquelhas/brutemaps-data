#!/usr/bin/env python3
"""Gera o board local (LocalBoards) do **Metrobus M1** (Casa da Música <-> Império).

Copiado de brutemaps/docs/relatorios/metrobus-m1/gerar.py para o repo dos dados,
para que a regeneração mensal corra sem a app nem o repositório da app.

Fontes (as mesmas de sempre, sem PBF nacional e sem Overpass em runtime):
  * geometria/paragens: relações OSM 20295428 (Casa da Música => Império) e
    20295429 (Império => Casa da Música), descarregadas uma vez para
    `generators/fontes/osm-relation-<id>-full.json` (ODbL, © OpenStreetMap);
  * horário: frequências oficiais de https://metrobus.metrodoporto.pt/
    (06:30-22:00; dias úteis 10 min em 07:30-10:00 e 16:30-19:30, 15 min no
    resto; fins de semana e feriados nacionais a 15 min);
  * tempo de percurso: 2 min entre paragens (12 min ponta a ponta), como o GTFS
    publicado em brutal-data/gtfs/metrobus-porto e o Transitous.

O horário é por frequência, não por viagem real: todas as datas vão em `approx`
(a app mostra "~"). Feriados nacionais de data fixa + Corpo de Deus (Páscoa + 60).
Carnaval não é feriado nacional e fica como dia útil.

Uso: python3 generators/metrobus_porto.py [--hoje AAAA-MM-DD] [--ate AAAA-MM-DD]
     (por omissão: ontem até 31 dez do ano seguinte)
"""
import argparse
import json
import math
import os
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "boards" / "metrobus-porto"
FONTES = Path(__file__).resolve().parent / "fontes"
TILE = 0.02
REDE = "metrobus-porto"
NOME = "Metrobus do Porto"
AGENCIA = "metroBus do Porto (Metro do Porto / STCP)"
LINHA = ["M1", "00A8B0", "Casa da Música – Império"]  # [nome curto, cor, nome longo]
OFFSETS = [i * 120 for i in range(7)]  # 2 min entre paragens -> 720 s ponta a ponta
SERVICOS = ["DU", "FDS"]  # 0 = dias úteis, 1 = fins de semana e feriados
# Frequências oficiais (metrobus.metrodoporto.pt), em segundos
FREQ_DU = [(6 * 3600 + 30 * 60, 7 * 3600 + 30 * 60, 900),
           (7 * 3600 + 30 * 60, 10 * 3600, 600),
           (10 * 3600, 16 * 3600 + 30 * 60, 900),
           (16 * 3600 + 30 * 60, 19 * 3600 + 30 * 60, 600),
           (19 * 3600 + 30 * 60, 22 * 3600, 900)]
FREQ_FDS = [(6 * 3600 + 30 * 60, 22 * 3600, 900)]


def hav(a, b):
    r = 6371000.0
    la1, lo1 = map(math.radians, a)
    la2, lo2 = map(math.radians, b)
    d = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(d))


def encode(points):
    """Polyline do Google, precisão 5 (igual ao build_boards.py)."""
    out, plat, plon = [], 0, 0
    for lat, lon in points:
        ilat, ilon = round(lat * 1e5), round(lon * 1e5)
        for v in (ilat - plat, ilon - plon):
            v = ~(v << 1) if v < 0 else v << 1
            while v >= 0x20:
                out.append(chr((0x20 | (v & 0x1f)) + 63))
                v >>= 5
            out.append(chr(v + 63))
        plat, plon = ilat, ilon
    return "".join(out)


def simplify(pts, tol=0.00004):
    """Douglas-Peucker (~4 m), iterativo (igual ao build_boards.py)."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (y1, x1), (y2, x2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1e-12
        best, idx = 0, -1
        for i in range(a + 1, b):
            y, x = pts[i]
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / n
            if d > best:
                best, idx = d, i
        if best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def carregar_relacao(caminho):
    o = json.load(open(caminho))
    rel = [e for e in o["elements"] if e["type"] == "relation"][0]
    nodes = {e["id"]: e for e in o["elements"] if e["type"] == "node"}
    ways = {e["id"]: e for e in o["elements"] if e["type"] == "way"}
    for w in ways.values():
        w["_c"] = [(nodes[n]["lat"], nodes[n]["lon"]) for n in w["nodes"] if n in nodes]
    return rel, ways


def tracado(rel, ways):
    """Liga as ways da rota pela ponta mais próxima (a relação não vem sempre ordenada)."""
    seq = [(m["ref"], ways[m["ref"]]["_c"]) for m in rel["members"]
           if m["type"] == "way" and m["role"] == ""]
    pts = list(seq[0][1])
    usados = {seq[0][0]}
    while len(usados) < len(seq):
        cand = [(i, c) for i, c in seq if i not in usados]
        i, c = min(cand, key=lambda ic: min(hav(pts[-1], ic[1][0]), hav(pts[-1], ic[1][-1])))
        usados.add(i)
        if hav(pts[-1], c[-1]) < hav(pts[-1], c[0]):
            c = c[::-1]
        pts += c[1:]
    return pts


def paragens(rel, ways):
    """(id, nome, lat, lon) das plataformas, pela ordem em que aparecem na relação."""
    out = []
    for m in rel["members"]:
        if m["type"] == "way" and m["role"].startswith("platform"):
            w = ways[m["ref"]]
            c = w["_c"]
            out.append((str(w["id"]), w["tags"]["name"],
                        round(sum(p[0] for p in c) / len(c), 6),
                        round(sum(p[1] for p in c) / len(c), 6)))
    return out


def partidas(freq, dia_fim=22 * 3600):
    """Segundos de partida no terminal, do primeiro ao último serviço do dia."""
    out = []
    for ini, fim, passo in freq:
        t = ini
        while t < fim:
            out.append(t)
            t += passo
    if out and out[-1] != dia_fim:
        out.append(dia_fim)  # 22:00, a última partida publicada
    return sorted(set(out))


def pascoa(ano):
    """Domingo de Páscoa (algoritmo de Meeus/Jones/Butcher), para o Corpo de Deus."""
    a = ano % 19
    b, c = divmod(ano, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    return date(ano, mes, dia + 1)


def feriados(ano):
    """Feriados nacionais de Portugal: 10 de data fixa + Corpo de Deus."""
    fixos = ((1, 1), (4, 25), (5, 1), (6, 10), (8, 15), (10, 5),
             (11, 1), (12, 1), (12, 8), (12, 25))
    return {date(ano, mes, dia) for mes, dia in fixos} | {pascoa(ano) + timedelta(days=60)}


def dias_ativos(inicio, fim):
    """{AAAAMMDD: [0]/[1]} — 1 (fim de semana/feriado) tem frequência de 15 min."""
    fer = set()
    for ano in range(inicio.year, fim.year + 1):
        fer |= feriados(ano)
    out = {}
    d = inicio
    while d <= fim:
        fds = d.weekday() >= 5 or d in fer
        out[d.strftime("%Y%m%d")] = [1 if fds else 0]
        d += timedelta(days=1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hoje", default=date.today().isoformat())
    ap.add_argument("--ate", default=None, help="último dia (por omissão 31 dez do ano seguinte)")
    ap.add_argument("--dias", type=int, default=None, help="alternativa a --ate")
    a = ap.parse_args()
    hoje = datetime.strptime(a.hoje, "%Y-%m-%d").date()
    inicio = hoje - timedelta(days=1)  # ontem: viagens que passam da meia-noite
    if a.dias:
        fim = inicio + timedelta(days=a.dias - 1)
    elif a.ate:
        fim = datetime.strptime(a.ate, "%Y-%m-%d").date()
    else:
        fim = date(hoje.year + 1, 12, 31)

    rel0, ways0 = carregar_relacao(FONTES / "osm-relation-20295428-full.json")
    rel1, ways1 = carregar_relacao(FONTES / "osm-relation-20295429-full.json")
    geo0 = tracado(rel0, ways0)   # Casa da Música -> Império
    geo1 = tracado(rel1, ways1)   # Império -> Casa da Música
    st0 = paragens(rel0, ways0)
    st1 = paragens(rel1, ways1)

    stops = {}  # id -> (id, nome, lat, lon)
    for st in st0 + st1:
        stops.setdefault(st[0], st)
    print(f"OSM: {len(st0)} plataformas ida, {len(st1)} volta, {len(stops)} únicas")
    print(f"comprimento OSM: ida {sum(hav(geo0[i], geo0[i+1]) for i in range(len(geo0)-1))/1000:.3f} km, "
          f"volta {sum(hav(geo1[i], geo1[i+1]) for i in range(len(geo1)-1))/1000:.3f} km")

    dias = dias_ativos(inicio, fim)

    ids, iix = [], {}
    for sts in (st0, st1):
        for sid, *_ in sts:
            if sid not in iix:
                iix[sid] = len(ids)
                ids.append([sid, stops[sid][2], stops[sid][3], stops[sid][1]])

    dep = defaultdict(list)  # stop_id -> [[linha, destino, s, serviço]]
    trips = {}               # chave -> [início, [[idx, s], ...], serviço, destino]
    for direcao, sts in ((0, st0), (1, st1)):
        for svc, freq in ((0, FREQ_DU), (1, FREQ_FDS)):
            for p in partidas(freq):
                for i, (sid, *_rest) in enumerate(sts[:-1]):  # não se apanha na última paragem
                    dep[sid].append([0, direcao, p + OFFSETS[i], svc])
                seq = [[iix[sid], p + OFFSETS[i]] for i, (sid, *_rest) in enumerate(sts)]
                trips[f"M1-{SERVICOS[svc]}-{direcao}-{p//3600:02d}{p%3600//60:02d}"] = [p, seq, svc, direcao]

    meta = {
        "id": REDE,
        "name": NOME,
        "agencies": [AGENCIA],
        "tile": TILE,
        "lines": [LINHA],
        "heads": ["Império", "Casa da Música"],
        "sets": [[0], [1]],
        "days": dias,
        "approx": sorted(dias),  # horário por frequência: nenhuma hora é exata
        "vehicleMode": "BUS",    # route_type=3 do GTFS
    }

    (SAIDA / "t").mkdir(parents=True, exist_ok=True)
    (SAIDA / "s").mkdir(parents=True, exist_ok=True)
    (SAIDA / "v").mkdir(parents=True, exist_ok=True)
    for f in (SAIDA / "t").glob("*.json"):
        f.unlink()

    tiles = defaultdict(list)
    for sid, (_, nome, lat, lon) in stops.items():
        ds = sorted(dep.get(sid, []), key=lambda d: d[2])
        if not ds:
            continue
        tiles[(math.floor(lat / TILE), math.floor(lon / TILE))].append(
            {"n": nome, "i": sid, "p": [lat, lon], "l": [0], "d": ds})
    for (x, y), ss in tiles.items():
        (SAIDA / "t" / f"{x}_{y}.json").write_text(
            json.dumps(ss, ensure_ascii=False, separators=(",", ":")))

    for d, geo in ((0, geo0), (1, geo1)):
        (SAIDA / "s" / f"0_{d}.txt").write_text(encode(simplify(geo, 1e-5)))  # ~1 m

    # v/<linha>.json: `t` = {chave: [variante, …]} e cada variante é
    # [partida, [[paragem, hora], …], serviço, destino] — a lista por fora é
    # obrigatória: LocalBoards.trips() faz getJSONArray(0) ao valor de cada chave.
    v = {"s": ids, "t": {k: [[t[0], t[1], t[2], t[3]]] for k, t in trips.items()}}
    (SAIDA / "v" / "0.json").write_text(json.dumps(v, ensure_ascii=False, separators=(",", ":")))
    (SAIDA / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")))

    print(f"{len(dias)} dias ({inicio}..{fim}), {len(tiles)} quadrículas, {len(stops)} paragens, "
          f"{sum(len(d) for d in dep.values())} partidas, {len(trips)} viagens")
    print(f"feriados no intervalo: Corpo de Deus {pascoa(fim.year) + timedelta(days=60)}")


if __name__ == "__main__":
    main()
