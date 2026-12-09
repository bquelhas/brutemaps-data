#!/usr/bin/env python3
"""Valida os boards pré-construídos (metrobus-porto, teleferico-gaia).

Reproduz, sem a app, as invariantes que `LocalBoards.kt` assume e uma
simulação do `plan()` (paragem -> viagem -> chegada), para uma data de 2027.
Corre no workflow mensal antes do commit; sai com código 1 se algo falhar.

Uso: python3 validar_prebuilt.py [--boards boards] [--fim 20271231]
"""
import argparse
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

FALHAS = []
TILE = 0.02


def ok(cond, msg):
    print(("  ok    " if cond else "  FALHA ") + msg)
    if not cond:
        FALHAS.append(msg)


def hav(a, b):
    r = 6371000.0
    la1, lo1 = map(math.radians, a)
    la2, lo2 = map(math.radians, b)
    d = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(d))


def decode(s, p=5):
    out, i, lat, lon = [], 0, 0, 0
    while i < len(s):
        for k in range(2):
            shift, res = 0, 0
            while True:
                b = ord(s[i]) - 63
                i += 1
                res |= (b & 0x1f) << shift
                shift += 5
                if b < 0x20:
                    break
            v = ~(res >> 1) if res & 1 else res >> 1
            if k == 0:
                lat += v
            else:
                lon += v
        out.append((lat / 10 ** p, lon / 10 ** p))
    return out


def pascoa(ano):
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
    fixos = ((1, 1), (4, 25), (5, 1), (6, 10), (8, 15), (10, 5),
             (11, 1), (12, 1), (12, 8), (12, 25))
    return {date(ano, mes, dia) for mes, dia in fixos} | {pascoa(ano) + timedelta(days=60)}


def dkey(k):
    return date.fromisoformat(f"{k[:4]}-{k[4:6]}-{k[6:]}")


def carregar(boards, net):
    p = Path(boards) / net
    meta = json.loads((p / "meta.json").read_text())
    tiles = {}
    for f in sorted((p / "t").glob("*.json")):
        x, y = map(int, f.stem.split("_"))
        tiles[(x, y)] = json.loads(f.read_text())
    stops = {s["i"]: s for ss in tiles.values() for s in ss}
    v = json.loads((p / "v" / "0.json").read_text())
    shapes = {d: decode((p / "s" / f"0_{d}.txt").read_text().strip()) for d in (0, 1)}
    return p, meta, tiles, stops, v, shapes


def comum(net, p, meta, tiles, stops, v, shapes, fim):
    print(f"\n=== {net} ===")
    req = {"id", "name", "agencies", "tile", "lines", "heads", "sets", "days", "approx"}
    ok(req <= set(meta), "meta tem as chaves do schema do LocalBoards")
    ok(meta["tile"] == TILE, "tile = 0,02°")
    ok(meta["id"] == net, "id do meta")
    ok(len(meta["lines"]) >= 1 and all(len(l) >= 2 for l in meta["lines"]), "linhas [nome, cor, …]")
    ok(len(meta["heads"]) >= 2, "destinos")

    # dias contíguos e janela
    d = sorted(meta["days"])
    primeira, ultima = dkey(d[0]), dkey(d[-1])
    # única falha permitida: 25 dez fechado (feriado em que o serviço não circula)
    saltos = [dkey(d[i + 1]) - dkey(d[i]) for i in range(len(d) - 1)]
    ok(all(s == timedelta(days=1) or (s == timedelta(days=2) and dkey(d[i]).month == 12 and dkey(d[i]).day == 24)
           for i, s in enumerate(saltos)),
       f"dias contíguos, só 25 dez em falta ({len(d)} dias: {primeira}..{ultima})")
    ok(dkey(fim) <= ultima, f"a janela cobre {fim} (último dia {ultima})")
    ok(all(isinstance(meta["days"][k], list) and meta["days"][k] for k in d),
       "todos os dias têm serviços ativos")
    ok(all(isinstance(meta["sets"][s], list) and meta["sets"][s] for k in d for s in meta["days"][k]),
       "days aponta para sets não vazios")
    ok(sorted(meta["approx"]) == d, "todas as datas marcadas approx (frequências, não horário real)")
    ok(all(0 <= s < len(meta["sets"]) for k in d for s in meta["days"][k]), "índices de set válidos")

    # quadrículas e paragens
    ok(all(math.floor(s["p"][0] / TILE) == x and math.floor(s["p"][1] / TILE) == y
           for (x, y), ss in tiles.items() for s in ss), "cada paragem no ficheiro da sua quadrícula")
    ok(all({"n", "i", "p", "l", "d"} <= set(s) for s in stops.values()), "paragens com n,i,p,l,d")
    ok(all(all(0 <= li < len(meta["lines"]) for li in s["l"]) for s in stops.values()), "linhas das paragens válidas")
    ok(all(all(0 <= dep[0] < len(meta["lines"]) and 0 <= dep[1] < len(meta["heads"])
               and 0 <= dep[3] < len(meta["sets"]) and 0 <= dep[2] < 24 * 3600 for dep in s["d"])
           for s in stops.values()), "partidas com índices e horas válidos")
    ok(all([x[2] for x in s["d"]] == sorted(x[2] for x in s["d"]) for s in stops.values()),
       "partidas ordenadas por hora")

    # viagens
    vs = v["s"]
    ok(len(vs) == len(stops), f"v tem as mesmas {len(vs)} paragens dos tiles")
    mau = []
    for k, variants in v["t"].items():
        for start, seq, service, head in variants:
            if not (0 <= service < len(meta["sets"]) and 0 <= head < len(meta["heads"])):
                mau.append(k)
            if len(seq) < 2 or seq[0][1] != start:
                mau.append(k)
            if any(seq[i + 1][1] <= seq[i][1] for i in range(len(seq) - 1)):
                mau.append(k)
            if any(not (0 <= si < len(vs)) for si, _ in seq):
                mau.append(k)
    ok(not mau, f"viagens coerentes (más: {sorted(set(mau))[:5] or 'nenhuma'})")

    # traçados
    for direction in (0, 1):
        g = shapes[direction]
        ok(len(g) >= 2, f"traçado {direction}: {len(g)} pontos")
    ok(all(dist_paragem(s["p"], shapes[0]) < 45 and dist_paragem(s["p"], shapes[1]) < 45
           for s in stops.values()), "todas as paragens a menos de 45 m do traçado")


def dist_seg(p, a, b):
    lat0 = math.radians((a[0] + b[0]) / 2)
    def xy(q):
        return ((q[1] - a[1]) * 111320 * math.cos(lat0), (q[0] - a[0]) * 111320)
    px, py = xy(p)
    bx, by = xy(b)
    dd = bx * bx + by * by
    t = 0.0 if dd == 0 else max(0.0, min(1.0, (px * bx + py * by) / dd))
    return math.hypot(px - t * bx, py - t * by)


def dist_paragem(p, g):
    return min(dist_seg(p, g[i], g[i + 1]) for i in range(len(g) - 1))


def simular_plan(meta, v, linha, de_paragem, para_paragem, dia, relogio):
    """Igual ao planNow(): viagens do serviço ativo, a partir de [relogio] (s do dia)."""
    ativos = set(meta["days"][dia])
    opcoes = []
    for k, variants in v["t"].items():
        for ini, seq, svc, _head in variants:  # LocalBoards.trips(): lista de variantes
            if svc not in ativos:
                continue
            a = next((t for i, t in seq if v["s"][i][0] == de_paragem), None)
            b = next((t for i, t in seq if v["s"][i][0] == para_paragem), None)
            if a is None or b is None or b <= a:
                continue
            if a < relogio:
                continue
            opcoes.append((a, b, k))
    return sorted(opcoes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--boards", default="boards")
    ap.add_argument("--fim", default="20271231")
    a = ap.parse_args()
    fim = a.fim

    # --- Metrobus M1 ---------------------------------------------------------
    p, meta, tiles, stops, v, shapes = carregar(a.boards, "metrobus-porto")
    comum("metrobus-porto", p, meta, tiles, stops, v, shapes, fim)
    print("  M1: serviços e feriados")
    fer = set()
    for k in meta["days"]:
        fer |= feriados(dkey(k).year)
    erros = []
    for k in meta["days"]:
        dd = dkey(k)
        esperado = [1] if dd.weekday() >= 5 or dd in fer else [0]
        if meta["days"][k] != esperado:
            erros.append(k)
    ok(not erros, f"cada dia com o serviço certo, incl. Corpo de Deus (erros: {erros[:5] or 'nenhum'})")
    ok(len(stops) == 9, f"9 plataformas: {len(stops)}")
    cdm = next(s for s in stops.values() if s["n"] == "Casa da Música")
    du = sorted(x[2] for x in cdm["d"] if 0 in meta["sets"][x[3]])
    fds = sorted(x[2] for x in cdm["d"] if 1 in meta["sets"][x[3]] and 0 not in meta["sets"][x[3]])
    dif = lambda l: sorted({b - a for a, b in zip(l, l[1:])})
    ok(dif(du) == [600, 900], f"dias úteis: intervalos de 10/15 min {[x // 60 for x in dif(du)]}")
    ok(dif(fds) == [900], f"fins de semana/feriados a 15 min {[x // 60 for x in dif(fds)]}")
    ok(du[0] == 6 * 3600 + 30 * 60 and du[-1] == 22 * 3600, "primeira 06:30, última 22:00")

    # plan(): uma quarta-feira de 2027, 09:05 -> próxima partida 09:10, chegada +12 min
    dia = next(k for k in sorted(meta["days"]) if k.startswith("2027")
               and meta["days"][k] == [0] and dkey(k).weekday() == 2)
    r = simular_plan(meta, v, 0, "1314938953", "1506370850", dia, 9 * 3600 + 5 * 60)
    ok(bool(r), f"plan({dia} 09:05): há viagens")
    if r:
        a0, b0, k = r[0]
        ok(a0 == 9 * 3600 + 10 * 60, f"09:05 -> primeira partida 09:10 ({k})")
        ok(b0 - a0 == 12 * 60, "chegada 12 min depois (09:22)")

    # --- Teleférico de Gaia --------------------------------------------------
    p, meta, tiles, stops, v, shapes = carregar(a.boards, "teleferico-gaia")
    comum("teleferico-gaia", p, meta, tiles, stops, v, shapes, fim)
    print("  Teleférico: sazonalidade e fecho")
    ok(shapes[0][0] == shapes[1][-1] and shapes[0][-1] == shapes[1][0],
       "traçados 0/1 são inversos exatos")
    ok(len(stops) == 2, f"2 estações: {len(stops)}")
    ok(meta["days"].get("20261225") is None and meta["days"].get("20271225") is None,
       "25 dez sem serviço (fechado)")

    def servico_esperado(dd):
        if (dd.month, dd.day) == (12, 25):
            return None
        if (dd.month, dd.day) == (6, 23):
            return [1]
        md = (dd.month, dd.day)
        if (4, 26) <= md <= (9, 24):
            return [0]
        if (3, 24) <= md <= (4, 25) or (9, 25) <= md <= (10, 24):
            return [1]
        return [2]

    erros = [k for k in meta["days"] if servico_esperado(dkey(k)) != meta["days"][k]]
    ok(not erros, f"horário sazonal certo em todos os dias (erros: {erros[:5] or 'nenhum'})")
    ok(meta["run_time_s"] == 300 and meta["headway_s"] == 60, "5 min a bordo, 60 s de intervalo")

    # plan(): verão (20:00) tem partidas que o inverno (18:00) não tem
    dia = next(k for k in sorted(meta["days"]) if k.startswith("2027")
               and meta["days"][k] == [0])
    r = simular_plan(meta, v, 0, "TEL_JDM", "TEL_CAIS", dia, 19 * 3600 + 30 * 60)
    ok(bool(r), f"plan({dia} 19:30): o verão ainda tem cabinas")
    if r:
        a0, b0, k = r[0]
        ok(a0 == 19 * 3600 + 30 * 60 and b0 - a0 == 300, f"partida 19:30, chegada +5 min ({k})")
    dia_inv = next(k for k in sorted(meta["days"]) if k.startswith("2027") and meta["days"][k] == [2])
    ok(not simular_plan(meta, v, 0, "TEL_JDM", "TEL_CAIS", dia_inv, 19 * 3600 + 30 * 60),
       f"plan({dia_inv} 19:30): no inverno está fechado")

    # --- index.json: os dois boards continuam lá, com a entrada completa --------
    idx = json.loads((Path(a.boards) / "index.json").read_text())
    por_id = {n["id"]: n for n in idx["networks"]}
    ok({"metrobus-porto", "teleferico-gaia"} <= set(por_id), "index.json lista as duas redes pré-construídas")
    ok(all(por_id[n].get("bbox") and por_id[n].get("licence") for n in ("metrobus-porto", "teleferico-gaia")),
       "entradas do index com bbox e licença")
    ok(por_id.get("metrobus-porto", {}).get("vehicleMode") == "BUS"
       and por_id.get("teleferico-gaia", {}).get("vehicleMode") == "GONDOLA",
       "vehicleMode preservado no index (BUS / GONDOLA)")
    ok(len(idx["networks"]) >= 12, f"o index não perdeu outras redes ({len(idx['networks'])} redes)")

    print()
    if FALHAS:
        print(f"{len(FALHAS)} FALHAS")
        return 1
    print("Tudo passou.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
