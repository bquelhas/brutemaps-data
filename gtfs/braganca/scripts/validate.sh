#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf /tmp/val_braganca
java -jar /tmp/opencode/gtfs-validator.jar -i braganca.zip -o /tmp/val_braganca -c PT >/dev/null 2>&1
mkdir -p validation
cp /tmp/val_braganca/report.json validation/report.json
python3 - <<'PY'
import json
r=json.load(open('validation/report.json'))
print('counts', r['summary']['counts'])
for n in r['notices']:
    print(n['severity'], n['code'], n['totalNotices'])
PY
