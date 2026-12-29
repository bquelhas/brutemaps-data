#!/usr/bin/env bash
# Valida o zip GTFS com MobilityData gtfs-validator 9.0.1 (0 erros esperados).
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf /tmp/val_muv
java -jar /tmp/opencode/gtfs-validator.jar -i muv-viseu.zip -o /tmp/val_muv -c PT
cp /tmp/val_muv/report.json raw/validation_report.json
cp /tmp/val_muv/report.html raw/validation_report.html
python3 - <<'PY'
import json
from collections import Counter
r = json.load(open('raw/validation_report.json'))
c = Counter((n.get('severity'), n.get('code'), n.get('totalNotices'))
            for n in r.get('notices', []))
errors = [(s, code) for s, code, _ in c if s == 'ERROR']
print('ERROR:', len(errors))
for k, v in sorted(c.items()):
    print(k, v)
PY
