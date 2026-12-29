#!/bin/bash
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OMP_WAIT_POLICY=PASSIVE
ls out/diagram/*_rot.png | xargs -P 4 -I{} bash -c 'f="{}"; tesseract "$f" "${f%.png}" -l por --psm 6 >/dev/null 2>&1; echo done "$f"'
