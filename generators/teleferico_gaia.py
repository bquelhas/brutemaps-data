#!/usr/bin/env python3
"""Gera o board local (LocalBoards) do **Teleférico de Gaia** (GONDOLA).

Derivado de brutemaps-agente/docs/relatorios/funicular-teleferico/build.py, só
com o teleférico (o funicular está encerrado e não entra no index).

Formato: o mesmo de `brutemaps-data/boards/<rede>/` consumido por
`app/src/main/java/com/brute/maps/data/LocalBoards.kt`:
  meta.json, t/<x>_<y>.json, v/<linha>.json, s/<linha>_<sentido>.txt

Geometria: OSM (way 107436948 + estações 332760565/332760531), copiada como
constantes — não usa Overpass nem PBF em runtime.

Horário (Gaia Cable Car, consultado a 9 dez 2026), aplicado como padrão anual:
  25 out-23 mar   10:00-18:00
  24 mar-25 abr   10:00-19:00
  26 abr-24 set   10:00-20:00   (23 jun: 10:00-19:00)
  25 set-24 out   10:00-19:00
  25 dez          fechado
A frequência (60 s) é derivada da capacidade oficial, não publicada: todas as
datas vão em `approx` (a app mostra "~").

Uso: python3 generators/teleferico_gaia.py [--hoje AAAA-MM-DD] [--ate AAAA-MM-DD]
     (por omissão: ontem até 31 dez do ano seguinte)
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "boards" / "teleferico-gaia"
TILE = 0.02

TELEFERICO = [
    (41.1378871, -8.6097456),  # estação alta / Jardim do Morro
    (41.1378777, -8.6098497),
    (41.1374786, -8.6145310),
    (41.1373513, -8.6159887),
    (41.1373443, -8.6160771),  # estação baixa / Cais de Gaia
]
TEL_STOPS = [
    ("TEL_JDM", 41.1379249, -8.6095756, "Jardim do Morro (Teleférico)"),
    ("TEL_CAIS", 41.1373339, -8.6161949, "Cais de Gaia (Teleférico)"),
]

# set -> (hora de abertura, hora de fecho), em segundos
SERVICOS = {
    0: (10 * 3600, 20 * 3600),  # verão
    1: (10 * 3600, 19 * 3600),  # intermédio + 23 jun
    2: (10 * 3600, 18 * 3600),  # inverno
}
RUN_S = 300   # 5 min ponta a ponta
HEADWAY_S = 60


def hav(a, b):
    r = 6371000.0
    la1, lo1 = map(math.radians, a)
    la2, lo2 = map(math.radians, b)
    dla, dlo = la2 - la1, lo2 - lo1
    h = math.sin(dla / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dlo / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def length(points):
    return sum(hav(points[i], points[i + 1]) for i in range(len(points) - 1))


def encode_polyline(points, precision=5):
    factor = 10 ** precision
    out = []
    plat = plon = 0
    for lat, lon in points:
        ilat, ilon = round(lat * factor), round(lon * factor)
        for d in (ilat - plat, ilon - plon):
            v = d << 1 if d >= 0 else ~(d << 1)
            while v >= 0x20:
                out.append(chr((0x20 | (v & 0x1F)) + 63))
                v >>= 5
            out.append(chr(v + 63))
        plat, plon = ilat, ilon
    return "".join(out)


def tile_of(lat, lon, tile=TILE):
    return math.floor(lat / tile), math.floor(lon / tile)


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def make_trips(service_specs, run_s, headway_s):
    """service_specs: [(serviço, abertura, fecho)]; (viagens, partidas por paragem)."""
    trips = {}
    deps = {0: [], 1: []}
    for service, open_s, close_s in service_specs:
        last = close_s - run_s
        t = open_s
        while t <= last:
            # sentido 0: 0 -> 1 ; sentido 1: 1 -> 0 (as duas cabinas cruzam-se)
            for direction, (a, b, head) in enumerate(((0, 1, 0), (1, 0, 1))):
                key = f"S{service}D{direction}T{t}"
                trips[key] = [t, [[a, t], [b, t + run_s]], service, head]
                deps[a].append([0, head, t, service])
            t += headway_s
    return trips, deps


def servico_do_dia(d):
    """Índice do serviço sazonal, ou None se estiver fechado (25 dez)."""
    if (d.month, d.day) == (12, 25):
        return None
    if (d.month, d.day) == (6, 23):
        return 1  # 23 jun: 10:00-19:00
    md = (d.month, d.day)
    if (4, 26) <= md <= (9, 24):
        return 0  # verão 10:00-20:00
    if (3, 24) <= md <= (4, 25) or (9, 25) <= md <= (10, 24):
        return 1  # intermédio 10:00-19:00
    return 2      # inverno 10:00-18:00


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hoje", default=date.today().isoformat())
    ap.add_argument("--ate", default=None, help="último dia (por omissão 31 dez do ano seguinte)")
    ap.add_argument("--dias", type=int, default=None, help="alternativa a --ate")
    a = ap.parse_args()
    hoje = datetime.strptime(a.hoje, "%Y-%m-%d").date()
    inicio = hoje - timedelta(days=1)
    if a.dias:
        fim = inicio + timedelta(days=a.dias - 1)
    elif a.ate:
        fim = datetime.strptime(a.ate, "%Y-%m-%d").date()
    else:
        fim = date(hoje.year + 1, 12, 31)

    trips, raw_deps = make_trips([(s, o, c) for s, (o, c) in sorted(SERVICOS.items())], RUN_S, HEADWAY_S)

    # a mesma hora em vários serviços sazonais fica uma só partida, com o conjunto de serviços
    sets, set_ix = [], {}
    def set_ix_of(combo):
        if combo not in set_ix:
            set_ix[combo] = len(sets)
            sets.append(list(combo))
        return set_ix[combo]

    deps = {}
    for idx, lst in raw_deps.items():
        merged = defaultdict(set)
        for li, hi, t, svc in lst:
            merged[(li, hi, t)].add(svc)
        deps[idx] = [[li, hi, t, set_ix_of(tuple(sorted(svcs)))]
                     for (li, hi, t), svcs in sorted(merged.items(), key=lambda kv: kv[0][2])]

    dias = {}
    d = inicio
    while d <= fim:
        s = servico_do_dia(d)
        if s is not None:
            dias[d.strftime("%Y%m%d")] = [s]
        d += timedelta(days=1)

    tel_len = length(TELEFERICO)
    geometry = {
        "type": "LineString",
        "coordinates": [[round(lon, 7), round(lat, 7)] for lat, lon in TELEFERICO],
        "stops": [
            {"id": "TEL_JDM", "name": "Jardim do Morro (Teleférico)", "lat": 41.1379249, "lon": -8.6095756,
             "osm": "way/332760565", "kind": "aerialway=station, top"},
            {"id": "TEL_CAIS", "name": "Cais de Gaia (Teleférico)", "lat": 41.1373339, "lon": -8.6161949,
             "osm": "way/332760531", "kind": "aerialway=station, bottom"},
        ],
        "length_horizontal_m": round(tel_len, 1),
        "official_length_m": 600.0,
        "rise_m": 58.5,
        "length_3d_m": round(math.hypot(tel_len, 58.5), 1),
    }

    meta = {
        "id": "teleferico-gaia",
        "name": "Teleférico de Gaia",
        "agencies": ["Telef - Transportes por Cabo e Concessões, S.A."],
        "tile": TILE,
        "vehicleMode": "GONDOLA",
        "lines": [["TEL", "A4442F", "Jardim do Morro ↔ Cais de Gaia"]],
        "heads": ["Cais de Gaia", "Jardim do Morro"],
        "sets": sets,
        "days": dias,
        "approx": sorted(dias),  # frequência derivada: nenhuma hora é exata
        "bbox": [41.1372, -8.6163, 41.138, -8.6094],
        "service_status": "open",
        "run_time_s": RUN_S,
        "headway_s": HEADWAY_S,
        "headway_source": "derivado: capacidade oficial 850 pph / 8 por cabina = ~106 cabinas/h (~34 s no máximo); adotam-se 60 s como intervalo de planeamento conservador",
        "headway_confidence": "derived",
        "opening_hours": "26 abr-24 set 10:00-20:00 (23 jun 10:00-19:00); 24 mar-25 abr e 25 set-24 out 10:00-19:00; 25 out-23 mar 10:00-18:00; 25 dez fechado",
        "length_m": round(tel_len, 1),
        "official_length_m": 600.0,
        "rise_m": 58.5,
        "length_3d_m": round(math.hypot(tel_len, 58.5), 1),
        "capacity_pph": 850,
        "capacity_per_cabin": 8,
        "cabins": 12,
        "osm_way": 107436948,
        "osm_station_ways": [332760565, 332760531],
        "sources": [
            "https://gaiacablecar.com/en/experience/",
            "https://gaiacablecar.com/en/prices-and-timetable/",
            "https://www.openstreetmap.org/way/107436948",
        ],
    }

    # meta.json
    write_json(SAIDA / "meta.json", meta)

    # quadrículas
    tiles = {}
    for idx, (sid, lat, lon, name) in enumerate(TEL_STOPS):
        x, y = tile_of(lat, lon)
        tiles.setdefault((x, y), []).append({
            "n": name, "i": sid, "p": [round(lat, 7), round(lon, 7)],
            "l": [0], "d": deps.get(idx, []), "a": 1,
        })
    for (x, y), items in tiles.items():
        write_json(SAIDA / "t" / f"{x}_{y}.json", items)

    # viagens
    write_json(SAIDA / "v" / "0.json", {
        "s": [[sid, round(lat, 7), round(lon, 7), name] for sid, lat, lon, name in TEL_STOPS],
        "t": {k: [v] for k, v in trips.items()},
    })

    # traçados
    for direction, points in enumerate([TELEFERICO, list(reversed(TELEFERICO))]):
        p = SAIDA / "s" / f"0_{direction}.txt"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(encode_polyline(points))

    write_json(SAIDA / "geometry.json", geometry)

    print(json.dumps({
        "teleferico_length_m": round(tel_len, 1),
        "dias": [inicio.isoformat(), fim.isoformat()],
        "dias_ativos": len(dias),
        "trips": len(trips),
        "departures": sum(len(v) for v in deps.values()),
    }, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
