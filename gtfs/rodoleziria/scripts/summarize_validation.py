#!/usr/bin/env python3
"""Summarise MobilityData validator report.json files."""
import json, os, sys
from collections import Counter

def summarize(report_path):
    d = json.load(open(report_path))
    notices = d.get('notices', []) if isinstance(d, dict) else []
    sev = Counter(); codes = Counter(); examples = {}
    for n in notices:
        s = n.get('severity', 'UNKNOWN')
        c = n.get('code', 'UNKNOWN')
        sev[s] += 1
        codes[(s, c)] += 1
        examples.setdefault((s, c), n.get('totalNotices', ''))
    return sev, codes

if __name__ == '__main__':
    base = sys.argv[1] if len(sys.argv) > 1 else '.'
    for name in sorted(os.listdir(base)):
        rp = os.path.join(base, name, 'report.json')
        if os.path.exists(rp):
            sev, codes = summarize(rp)
            print(name, dict(sev))
            for (s, c), n in sorted(codes.items()):
                print('   ', s, c, n)
