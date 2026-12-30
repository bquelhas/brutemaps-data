#!/usr/bin/env python3
"""Parse CIMLT RodoLezíria provisional authorisation PDF (Dec 2025) line list."""
import re, json, sys, subprocess, os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
pdf=os.path.join(ROOT,'pdf','cimlt','prorrogacao_autorizacoes_provisorias_rodoleziria_2025-12-03.pdf')
txt=subprocess.check_output(['pdftotext','-layout',pdf,'-']).decode('utf-8')
entries=[]
cur=None
skip_pat=re.compile(r'Quinta das Cegonhas|geral@cimlt|Benavente \. Cartaxo|Prorrogação das Autorizações|Linha\s+Autorização|^Página|^\s*\d+/12\s*$|^ANEXO|^DISPOSIÇÕES GERAIS|^Digitally signed|^Emitida em Santarém|^Secretário|^Cópias do documento|Almeirim \. Alpiarça|^2001-907|^\+351|Salvaterra de Magos|Coruche \. Golegã|^\d{3}/12|^Santarém\s+Benavente|conforme autorização inicial')
for raw in txt.splitlines():
    s=raw.rstrip()
    if not s.strip(): continue
    if skip_pat.search(s): continue
    if s.strip().startswith('ANEXO'): break
    m=re.match(r'^\s*(\d{1,4})\s*-\s*(.+)$', s)
    if m and not re.match(r'^\d+/CIMLT/', s.strip()):
        if cur is not None: entries.append(cur)
        cur={'line':m.group(1),'route':m.group(2).strip()}
        # strip auth code if on same line
        cur['route']=re.sub(r'\s*\d+/CIMLT/\S+.*$','',cur['route']).strip()
        continue
    if cur is not None:
        # strip auth codes from this line; keep any textual remainder
        rem=re.sub(r'\d+/CIMLT/\S*','',s).strip()
        if rem and not re.match(r'^\d+/\d+$', rem) and len(rem)<100:
            cur['route'] += ' ' + rem
if cur is not None: entries.append(cur)
out=[]
seen=set()
for e in entries:
    r=re.sub(r'\s+',' ',e['route']).strip().strip(' /')
    for marker in [' conforme autorização inicial', ' a) Assegurar', ' +351', '+351', ' Quinta das Cegonhas', ' geral@cimlt', ' Santarém Benavente', ' Almeirim . Alpiarça', ' Benavente . Cartaxo', ' Coruche . Golegã', ' Salvaterra de Magos']:
        if marker in r:
            r = r.split(marker)[0].strip()
    if len(r) > 120:
        r = r[:120].rsplit(' ', 1)[0].strip()
    if e['line']=='2001' or ('Santarém' in r and 'Benavente' in r): continue
    key=(e['line'],r)
    if key in seen: continue
    seen.add(key)
    out.append({'line':e['line'],'route':r})
json.dump(out, open(os.path.join(ROOT,'raw','oeste-tejo','rodoleziria_linhas.json'),'w'), ensure_ascii=False, indent=1)
print('parsed',len(out))
for x in out: print(x['line'],'|',x['route'])
