#!/usr/bin/env python3
import re, sys, json, glob, os
import xml.etree.ElementTree as ET

TIME_RE = re.compile(r'^\d{1,2}:\d{2}$')
LEGEND_RE = re.compile(r'(Escolar|Férias|Segundas?|Terças?|Quartas?|Quintas?|Sextas?|Sábados?|Domingos?|Mercado|Dia de|Em vigor|transdev|HORÁRIO|Anula|substitui|edição|Todos os dias|Diário|Fins de semana)', re.I)
HEADER_RE = re.compile(r'(Dias úteis|Sábados?|Domingos?(?: e Feriados)?|Feriados?|Diário|Todos os dias|Fins de semana)', re.I)
NSU='{http://www.w3.org/1999/xhtml}'

def is_time(t): return bool(TIME_RE.match(t))
def is_tok_time(t): return is_time(t) or t in ('–','—','-')

def parse_xml(path):
    tree=ET.parse(path); root=tree.getroot()
    pages=[]
    for pg in root.iter(NSU+'page'):
        words=[]
        for w in pg.iter(NSU+'word'):
            txt=(w.text or '').strip()
            if not txt: continue
            words.append({'t':txt,'x0':float(w.attrib['xMin']),'x1':float(w.attrib['xMax']),
                          'y0':float(w.attrib['yMin']),'y1':float(w.attrib['yMax'])})
        pages.append({'w':float(pg.attrib.get('width','595')),'words':words})
    return pages

def group_lines(words, ytol=3.5):
    ws=sorted(words,key=lambda w:(w['y0'],w['x0']))
    lines=[]
    for w in ws:
        yc=(w['y0']+w['y1'])/2
        for ln in lines:
            if abs(ln['yc']-yc)<=ytol:
                ln['words'].append(w); ln['ys'].append(yc); ln['yc']=sum(ln['ys'])/len(ln['ys']); break
        else:
            lines.append({'yc':yc,'ys':[yc],'words':[w]})
    for ln in lines: ln['words'].sort(key=lambda w:w['x0'])
    lines.sort(key=lambda l:l['yc'])
    return lines

def line_text(ln): return ' '.join(w['t'] for w in ln['words'])

def is_footer_line(ln):
    txt=line_text(ln)
    if re.search(r'(transdev\.pt|HORÁRIO|Em vigor|Este horário|1\.ª edição)',txt): return True
    # rotated footer words: lower-case words at far left x (<45) and no time tokens
    if not any(is_tok_time(w['t']) for w in ln['words']):
        if all(w['x0']<45 for w in ln['words']) and all(w['t'][0].islower() or w['t'][0].isdigit() or w['t'].startswith('Em') for w in ln['words']):
            return True
    return False

def parse_header_phrases(ln):
    ws=ln['words']
    phrases=[]
    i=0
    while i<len(ws):
        t=ws[i]['t']
        tl=t.lower()
        grp=None; label=None
        if tl=='dias' and i+1<len(ws) and ws[i+1]['t'].lower()=='úteis':
            grp=ws[i:i+2]; label='Dias úteis'; i+=2
        elif tl in ('sábado','sábados'):
            grp=[ws[i]]; label='Sábados'; i+=1
        elif tl in ('domingo','domingos'):
            grp=[ws[i]]
            if i+2<len(ws) and ws[i+1]['t'].lower()=='e' and ws[i+2]['t'].lower().startswith('feriado'):
                grp=ws[i:i+3]; label='Domingos e Feriados'; i+=3
            else:
                label='Domingos'; i+=1
        elif tl in ('feriado','feriados'):
            grp=[ws[i]]; label='Feriados'; i+=1
        elif tl=='todos' and i+2<len(ws) and ws[i+1]['t'].lower()=='os' and ws[i+2]['t'].lower()=='dias':
            grp=ws[i:i+3]; label='Todos os dias'; i+=3
        elif tl in ('diário','diario'):
            grp=[ws[i]]; label='Diário'; i+=1
        elif tl=='fins' and i+2<len(ws) and ws[i+1]['t'].lower()=='de' and ws[i+2]['t'].lower()=='semana':
            grp=ws[i:i+3]; label='Fins de semana'; i+=3
        elif re.match(r'^[1-7]\.$', tl) and i+2<len(ws) and ws[i+1]['t'].lower()=='as' and ws[i+2]['t'].lower() in ('feira','feiras'):
            grp=ws[i:i+3]; label=tl.replace('.','')+'ª feira'; i+=3
        if grp:
            cx=(min(w['x0'] for w in grp)+max(w['x1'] for w in grp))/2
            phrases.append({'label':label,'cx':cx,'x0':min(w['x0'] for w in grp),'x1':max(w['x1'] for w in grp),'nw':len(grp)})
        else: i+=1
    return phrases

def parse_words(pages):
    result=[]
    for pi,pg in enumerate(pages):
        width=pg['w'] if isinstance(pg,dict) else 595.0
        words=pg['words'] if isinstance(pg,dict) else pg
        lines=group_lines(words)
        sections=[]; cur={'headers':[], 'rows':[], 'other':[]}
        def flush():
            nonlocal cur
            if cur['rows'] or cur['headers']:
                sections.append(cur)
            cur={'headers':[], 'rows':[], 'other':[]}
        pending_header_y=None
        for ln in lines:
            ln['words']=[w for w in ln['words'] if w['x0']<=width-30]
            if not ln['words']: continue
            if is_footer_line(ln): continue
            txt=line_text(ln)
            toks=[w['t'] for w in ln['words']]
            has_time=any(is_time(t) for t in toks)
            has_tok_time=any(is_tok_time(t) for t in toks)
            # header phrase line
            ph=parse_header_phrases(ln)
            if ph and not has_time and sum(p['nw'] for p in ph) == len(ln['words']):
                if cur['rows']: flush()
                cur['headers'].extend([dict(p, y=ln['yc']) for p in ph])
                continue
            # legend line (with dash but no actual time) skip
            if LEGEND_RE.search(txt) and not has_time:
                continue
            if has_time:
                cur['rows'].append(ln)
                continue
            # other line inside section (candidate code line)
            if cur['rows']:
                cur['other'].append(ln)
        flush()
        for sec in sections:
            if not sec['rows']: continue
            # rows of this section (might include stacked tables? header reset already)
            # build columns from HH:MM tokens only
            xs=[]
            for ln in sec['rows']:
                for w in ln['words']:
                    if is_time(w['t']):
                        xs.append((w['x0']+w['x1'])/2)
            xs.sort()
            clusters=[]
            for x in xs:
                if clusters and x-clusters[-1][-1]<=6:
                    clusters[-1].append(x)
                else: clusters.append([x])
            centers=[sum(cl)/len(cl) for cl in clusters]
            groups=[]
            for c in centers:
                if groups and c-groups[-1][-1]<=45: groups[-1].append(c)
                else: groups.append([c])
            all_cols=[c for g in groups for c in g]
            # determine page vertical bounds of rows
            row_y_min=min(l['yc'] for l in sec['rows']); row_y_max=max(l['yc'] for l in sec['rows'])
            for gi,g in enumerate(groups):
                c0=all_cols.index(g[0]); c1=c0+len(g)
                # header: choose phrase nearest group midpoint (prefer phrase lines above/near)
                hdr=None
                if sec['headers']:
                    gmid=(g[0]+g[-1])/2
                    # filter phrases from line closest above group (min abs y - row_y_min)
                    # choose phrase with closest cx; prefer y <= row_y_min + 100
                    cands=sec['headers']
                    best=min(cands, key=lambda h: abs(h['cx']-gmid))
                    # if two phrases close? require within half page? just use
                    hdr=best['label']
                prev_g_max = all_cols[c0-1] if c0>0 else -1e9
                rows=[]
                # stop rows
                for ln in sec['rows']:
                    gt=[]
                    for w in ln['words']:
                        if is_tok_time(w['t']):
                            cx=(w['x0']+w['x1'])/2
                            idx=min(range(len(g)), key=lambda i: abs(g[i]-cx))
                            if abs(g[idx]-cx)<=7:
                                gt.append((idx,w))
                    has_time=any(is_time(w['t']) for w in ln['words'])
                    if gt and has_time:
                        vals={idx:w['t'] for idx,w in gt}
                        name_ws=[]
                        for w in ln['words']:
                            if is_tok_time(w['t']): continue
                            if w['x0'] < g[0]-8 and w['x0'] > prev_g_max+3:
                                name_ws.append(w)
                        name=' '.join(w['t'] for w in name_ws).strip()
                        if name and not re.match(r'^\d+$',name):
                            rows.append({'name':name,'times':vals,'y':ln['yc']})
                if not rows: continue
                # code candidates per column from non-time lines ('other'); filter footer/connection notes
                code_tokens=[[] for _ in range(c1-c0)]
                for ln in sec['other']:
                    if not (row_y_min-30 <= ln['yc'] <= row_y_max+150): continue
                    # ignore rotated footer words at far right (x0>560) and words with lowercase text (connection notes/legend)
                    relevant=[w for w in ln['words'] if w['x0']<=width-30]
                    if not relevant: continue
                    # line must consist only of code-like tokens
                    if not all(re.match(r'^[0-9A-Z]{1,8}$', w['t']) for w in relevant):
                        continue
                    for w in relevant:
                        t=w['t']
                        if w['x0'] < g[0]-18: continue
                        cx=(w['x0']+w['x1'])/2
                        idx=min(range(len(g)), key=lambda i: abs(g[i]-cx))
                        if abs(g[idx]-cx)<=16:
                            code_tokens[idx].append((w['y0'],w['x0'],t))
                codes=[None]*(c1-c0)
                for idx in range(c1-c0):
                    toks=code_tokens[idx]
                    if not toks: continue
                    # cluster by y (within 8pt)
                    clusters=[]
                    for tok in sorted(toks,key=lambda t:t[0]):
                        if clusters and abs(clusters[-1][0]-tok[0])<=8:
                            clusters[-1][1].append(tok)
                        else:
                            clusters.append([tok[0],[tok]])
                    clusters.sort(key=lambda c:c[0])
                    cand=clusters[-1][1]
                    cand.sort(key=lambda t:t[1])
                    codes[idx]=''.join(t[2] for t in cand)
                # header per column: partition columns contiguously among header phrases (DP on centre distance)
                col_headers=[None]*len(g)
                if sec['headers']:
                    # choose phrases relevant to this table group (near its x span), from header line(s)
                    # headers already filtered by y? take all within section whose cx near group span
                    cand=[h for h in sec['headers'] if g[0]-70 <= h['cx'] <= g[-1]+70]
                    if not cand:
                        cand=sec['headers']
                    # keep one header line: pick y closest above rows? choose most frequent y
                    from collections import Counter
                    ycnt=Counter(h.get('y') for h in cand)
                    besty=min(ycnt, key=lambda y: (abs(y-row_y_min), -ycnt[y]))
                    phs=[h for h in cand if h.get('y')==besty]
                    # dedupe by cx/label and sort cx
                    seen=set(); uniq=[]
                    for h in sorted(phs,key=lambda h:h['cx']):
                        key=(h['label'],round(h['cx'],1))
                        if key not in seen: seen.add(key); uniq.append(h)
                    phs=uniq
                    T=len(phs); N=len(g)
                    if T==0: col_headers=[None]*N
                    elif T==1: col_headers=[phs[0]['label']]*N
                    elif T<=N:
                        # dp[i][t] min cost assigning first i cols to first t phrases
                        INF=1e18
                        dp=[[INF]*(T+1) for _ in range(N+1)]
                        par=[[None]*(T+1) for _ in range(N+1)]
                        dp[0][0]=0
                        def cost(i,j,t):
                            c=sum(g[i:j])/(j-i)
                            return abs(c-phs[t]['cx'])
                        for i in range(1,N+1):
                            for t in range(1,min(T,i)+1):
                                for k in range(t-1,i):
                                    if dp[k][t-1]<INF:
                                        val=dp[k][t-1]+cost(k,i,t-1)
                                        if val<dp[i][t]:
                                            dp[i][t]=val; par[i][t]=k
                        if dp[N][T]<INF:
                            labels=[]; i=N; t=T
                            while t>0:
                                k=par[i][t]
                                labels=[phs[t-1]['label']]*(i-k)+labels
                                i=k; t-=1
                            col_headers=labels
                        else:
                            col_headers=[min(phs,key=lambda h:abs(h['cx']-x))['label'] for x in g]
                    else:
                        col_headers=[min(phs,key=lambda h:abs(h['cx']-x))['label'] for x in g]
                result.append({'page':pi,'hdr':col_headers,'cols':g,'rows':rows,'codes':codes,'y0':row_y_min,'y1':row_y_max})
    return result

if __name__=='__main__':
    for f in sorted(glob.glob(sys.argv[1])):
        tabs=parse_words(parse_xml(f))
        print('====',os.path.basename(f),'tables',len(tabs))
        for t in tabs:
            print(' hdr=',t['hdr'],'cols',len(t['cols']),'stops',len(t['rows']),'codes',t['codes'],'first',t['rows'][0]['name'],'last',t['rows'][-1]['name'])
            if '-v' in sys.argv:
                for r in t['rows']: print('   ',r['name'], [r['times'].get(i) for i in range(len(t['cols']))])
