#!/bin/bash
# Validate all island zips with MobilityData GTFS Validator 9.0.1 (PT locale)
set -u
cd "$(dirname "$0")/.."
mkdir -p validation
for pair in "terceira|terceira.zip" "faial|faial.zip" "pico|pico.zip" "graciosa|graciosa.zip" "flores|flores.zip" "santa-maria|santa-maria.zip"; do
  isl=${pair%%|*}; zip=${pair#*|}
  rm -rf "/tmp/val_acores_${isl}"
  java -jar /tmp/opencode/gtfs-validator.jar -i "out/${zip}" -o "/tmp/val_acores_${isl}" -c PT > "validation/validator_${isl}.log" 2>&1
  echo "$isl exit $?"
  python3 - "/tmp/val_acores_${isl}/report.json" "validation/report_${isl}.json" <<'PY'
import json,sys,shutil
src,dst=sys.argv[1],sys.argv[2]
d=json.load(open(src))
shutil.copy(src,dst)
for n in d.get('notices',[]):
    print(' ', n.get('severity'), n.get('code'), n.get('totalNotices'))
PY
done
