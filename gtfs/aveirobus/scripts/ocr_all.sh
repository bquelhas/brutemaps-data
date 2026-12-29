#!/bin/bash
set -e
cd "$(dirname "$0")/.."
mkdir -p out/ocr
export OMP_NUM_THREADS=4 OMP_WAIT_POLICY=PASSIVE
for n in 6 7 8 9 10 11 12 13 14 16; do
  if [ -s out/ocr/m${n}_300.tsv ] && [ $(wc -l < out/ocr/m${n}_300.tsv) -gt 100 ]; then
    continue
  fi
  if [ ! -f out/ocr/m${n}_300.png ]; then
    pdftoppm -f 1 -l 1 -r 300 -gray -png -singlefile pdf/media_${n}.pdf out/ocr/m${n}_300
  fi
  echo "start $n $(date +%T)" >> out/ocr/ocr.log
  tesseract out/ocr/m${n}_300.png out/ocr/m${n}_300 -l por --psm 6 tsv txt >/dev/null 2>&1
  echo "done $n $(date +%T)" >> out/ocr/ocr.log
done
echo all_done >> out/ocr/ocr.log
