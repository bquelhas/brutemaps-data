#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
JAR="${GTFS_VALIDATOR_JAR:-}"
if [ -z "$JAR" ]; then
  if [ -f /root/gtfs-validator.jar ]; then JAR=/root/gtfs-validator.jar; else JAR=/tmp/opencode/gtfs-validator.jar; fi
fi
rm -rf validation
java -jar "$JAR" -i tumg.zip -o validation -c PT >/dev/null 2>&1
python3 - <<'PY'
import json
r=json.load(open('validation/report.json'))
print('counts', r['summary']['counts'])
for n in r['notices']:
    print(n['severity'], n['code'], n['totalNotices'])
PY
