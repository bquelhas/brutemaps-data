#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
JAR="${GTFS_VALIDATOR_JAR:-/tmp/opencode/gtfs-validator.jar}"
OUT="${TMPDIR:-/tmp}/val_braganca_rural"
rm -rf "$OUT"
java -jar "$JAR" -i braganca-rural.zip -o "$OUT" -c PT >/dev/null 2>&1
mkdir -p validation
rm -rf validation/braganca-rural
cp -r "$OUT" validation/braganca-rural
python3 - <<'PY'
import json
r=json.load(open('validation/braganca-rural/report.json'))
print('counts', r['summary']['counts'])
for n in r.get('notices', []):
    print(n['severity'], n['code'], n['totalNotices'])
PY
