#!/usr/bin/env bash
# Recolhe os dados públicos usados para construir o GTFS pessoal do MUV Viseu.
# Uso: bash scripts/fetch_data.sh   (a partir da raiz do projecto)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p raw/pdfs/completa raw/pdfs/reduzida raw/lines raw/txt/completa raw/txt/reduzida

API='https://muv.pt/publictransportation/public'

echo '[1/4] API MUV: linhas e tipos de dia...'
curl -sS -L -o raw/lines.json \
  "$API/publictransportationline/simple/sortedbylinenr?archived=false&page=0&size=2000&path=true&language=pt"
curl -sS -L -o raw/stophourtypes.json "$API/stophourtype?language=pt"

echo '[2/4] API MUV: paragens e detalhe das 24 linhas...'
curl -sS -L -o raw/stops.json \
  "$API/publictransportationstop?archived=false&page=0&size=2000&language=pt"
curl -sS -L -o raw/stops_archived.json \
  "$API/publictransportationstop?archived=true&page=0&size=2000&language=pt"
python3 - <<'PY' > raw/line_ids.txt
import json
for l in json.load(open('raw/lines.json'))['content']:
    print(l['id'], l['lineNr'].replace('/', '_'))
PY
while read -r id nr; do
  curl -sS -L -o "raw/lines/${id}_${nr}.json" \
    "$API/publictransportationline/${id}?stophours=true&language=pt"
done < raw/line_ids.txt

echo '[3/4] PDFs oficiais da Câmara Municipal de Viseu...'
curl -sS -L -o raw/cm_viseu_page.html \
  'https://www.cm-viseu.pt/pt/areas-servicos/mobilidade-urbana-estacionamento/tarifarios-e-horarios'
grep -oiE 'href="[^"]*\.pdf[^"]*"' raw/cm_viseu_page.html \
  | sed 's/^href="//;s/"$//' > raw/pdf_urls.txt
while read -r u; do
  case "$u" in http*) url="$u" ;; *) url="https://www.cm-viseu.pt$u" ;; esac
  fn=$(basename "$u")
  case "$u" in
    *versao_completa*) out="raw/pdfs/completa/$fn" ;;
    *versao_reduzida*) out="raw/pdfs/reduzida/$fn" ;;
    *) out="raw/pdfs/$fn" ;;
  esac
  curl -sS -L -o "$out" "$url"
done < raw/pdf_urls.txt

echo '[4/4] Texto de apoio (pdftotext -layout)...'
for f in raw/pdfs/completa/*.pdf; do
  [ -e "$f" ] || continue
  b=$(basename "$f" .pdf)
  pdftotext -layout "$f" "raw/txt/completa/${b}.txt"
done
for f in raw/pdfs/reduzida/*.pdf; do
  [ -e "$f" ] || continue
  b=$(basename "$f" .pdf)
  pdftotext -layout "$f" "raw/txt/reduzida/${b}.txt"
done
echo 'OK: dados em raw/'
