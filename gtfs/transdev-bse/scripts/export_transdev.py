#!/usr/bin/env python3
import json, glob, os, sys, re, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parse_transdev_bbox as P

ROOT='/tmp/brutemaps/douro'
CAT=json.load(open(os.path.join(ROOT,'raw','transdev_catalog.json')))
CATMAP={}
for region,items in CAT.items():
    for it in items:
        CATMAP[it['num']]=dict(it, region=region)

def hhmm_to_min(t):
    h,m=t.split(':'); return int(h)*60+int(m)

def clean_name(n):
    return re.sub(r'\s+',' ',n).strip()

def export(region):
    out=[]
    for num,meta in sorted(CATMAP.items()):
        if meta['region']!=region: continue
        xml=os.path.join(ROOT,'raw','tdp_bbox',f'tdp_{region}_pdf__{num}.xml')
        if not os.path.exists(xml):
            print('MISSING',num); continue
        tabs=P.parse_words(P.parse_xml(xml))
        tables=[]
        for ti,t in enumerate(tabs):
            cols=[]
            for ci in range(len(t['cols'])):
                stops=[]
                for row in t['rows']:
                    tv=row['times'].get(ci)
                    if tv is None or tv in ('–','—','-'): continue
                    stops.append({'name':clean_name(row['name']),'time':tv})
                if len(stops)<2: continue
                # fix times monotonic
                mins=[]
                prev=-1
                fixed=[]
                for st in stops:
                    m=hhmm_to_min(st['time'])
                    if prev>=0 and m<prev:
                        if m+24*60-prev < 6*60:
                            m+=24*60
                        else:
                            # non-monotonic likely official typo: keep prev
                            m=prev
                    mins.append(m); prev=m
                    h=m//60; mm=m%60
                    fixed.append({'name':st['name'],'time':f'{h:02d}:{mm:02d}'})
                cols.append({'code':t['codes'][ci] if ci<len(t['codes']) else None,
                             'header':t['hdr'][ci] if ci<len(t['hdr']) else None,
                             'stops':fixed})
            if cols:
                tables.append({'index':ti,'header':t['hdr'],'cols':cols,'raw_cols':len(t['cols']),'rows':[clean_name(r['name']) for r in t['rows']]})
        out.append({'num':num,'name':meta['name'],'via':meta['via'],'media':meta['media'],'url':meta['url'],'tables':tables})
    return out

if __name__=='__main__':
    region=sys.argv[1] if len(sys.argv)>1 else 'all'
    res={}
    for rg in ('beiras-serra-estrela','douro'):
        if region in ('all',rg):
            res[rg]=export(rg)
    json.dump(res,open(os.path.join(ROOT,'parsed_transdev.json'),'w'),ensure_ascii=False,indent=1)
    stops=set(); ntrips=0; nroutes=0; bad=0
    for rg,items in res.items():
        for it in items:
            nroutes+=1
            for t in it['tables']:
                for c in t['cols']:
                    ntrips+=1
                    for s in c['stops']: stops.add(s['name'])
    print('routes',nroutes,'trips',ntrips,'unique stops',len(stops))
    for rg,items in res.items():
        print('==',rg,len(items))
        for it in items:
            nt=sum(len(t['cols']) for t in it['tables'])
            if nt==0 or len(it['tables'])==0: print('  NOTRIPS',it['num'])
            if len(it['tables'])!=2: print('  TABLES',it['num'],len(it['tables']),[(len(t['cols']),len(t['header'])) for t in it['tables']])
