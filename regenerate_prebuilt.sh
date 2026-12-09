#!/usr/bin/env bash
# Regenera os boards com gerador próprio (Metrobus M1 e Teleférico de Gaia) e
# valida-os. Sem rede, sem chaves, sem PBF: as fontes OSM do M1 estão em
# generators/fontes/ (relações 20295428/20295429) e a geometria do teleférico
# está no próprio gerador. Só usa a biblioteca padrão do Python 3.
#
# Uso: ./regenerate_prebuilt.sh [--hoje AAAA-MM-DD] [--ate AAAA-MM-DD]
#   (por omissão: ontem até 31 dez do ano seguinte)
#
# Corre todos os meses no GitHub Actions (.github/workflows/prebuilt.yml).
set -euo pipefail
cd "$(dirname "$0")"

python3 generators/metrobus_porto.py "$@"
python3 generators/teleferico_gaia.py "$@"

# Não se chama `build_boards.py` sem argumentos: isso reconstruiria as redes GTFS
# (trabalho do job diário das 02:00). Com os ids, o script só reescreve o
# index.json e mantém as entradas antigas das outras redes (`if only and ...`),
# acrescentando as pré-construídas (`prebuilt=True`).
python3 build_boards.py metrobus-porto teleferico-gaia

python3 validar_prebuilt.py
