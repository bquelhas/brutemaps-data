#!/usr/bin/env bash
# Validate every zip in gtfs/ with MobilityData GTFS Validator 9.0.1 (PT)
set -u
cd "$(dirname "$0")/.."
mkdir -p validation
for z in gtfs/*.zip; do
  name=$(basename "$z" .zip)
  out="/tmp/val_cim_alto_minho_${name}"
  rm -rf "$out"
  java -jar /tmp/opencode/gtfs-validator.jar -i "$z" -o "$out" -c PT >/dev/null 2>&1
  cp "$out/report.json" "validation/report-${name}.json"
  python3 - "$name" "$out/report.json" <<'PY'
import json,sys
name,path=sys.argv[1],sys.argv[2]
r=json.load(open(path))
err=sum(n['totalNotices'] for n in r['notices'] if n['severity']=='ERROR')
warn=sum(n['totalNotices'] for n in r['notices'] if n['severity']=='WARNING')
info=sum(n['totalNotices'] for n in r['notices'] if n['severity']=='INFO')
print(f"{name}: errors={err} warnings={warn} infos={info} counts={r['summary']['counts']}")
for n in r['notices']:
    if n['severity'] in ('ERROR','WARNING'):
        print('  ',n['severity'],n['code'],n['totalNotices'])
PY
done
