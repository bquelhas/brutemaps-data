#!/usr/bin/env bash
# Wrapper para a actualização periódica local (timer systemd ou cron).
# Sem argumentos corre --tudo; usa flock para não haver duas execuções em paralelo.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
STATE="${BRUTEMAPS_STATE_DIR:-$HOME/.local/state/brutemaps}"
mkdir -p "$STATE"
if [ "$#" -eq 0 ]; then
  set -- --tudo
fi
exec flock "$STATE/atualizar.lock" python3 "$DIR/atualizar_mensal.py" "$@"
