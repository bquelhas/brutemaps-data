#!/usr/bin/env python3
"""Validação interna (sem Java) do feed derivado da Carris.

Reutiliza o validador genérico dos traçados OSM (`gtfs/tracados-osm/validar.py`):
verifica ficheiros/colunas obrigatórias, IDs referenciados, sequências crescentes
em shapes e stop_times, atribuição ODbL © OpenStreetMap contributors + CC BY 4.0
e distância de cada paragem GTFS ao shape <=150 m.

Uso:
  python3 gtfs/carris/validar.py --zip gtfs/carris/carris.zip [--json relatorio.json]
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_BASE_PATH = HERE.parent / "tracados-osm" / "validar.py"
_spec = importlib.util.spec_from_file_location("tracados_osm_validar", _BASE_PATH)
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)

THRESHOLD_M = _base.THRESHOLD_M


def validar_zip(path, threshold=THRESHOLD_M):
    return _base.validar_zip(path, threshold)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True)
    ap.add_argument("--json", default=None)
    ap.add_argument("--threshold", type=float, default=THRESHOLD_M)
    args = ap.parse_args()
    res = validar_zip(args.zip, args.threshold)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
