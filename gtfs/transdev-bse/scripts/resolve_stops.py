#!/usr/bin/env python3
import json, os, re, unicodedata, zipfile, collections, math, difflib
ROOT='/tmp/brutemaps/douro'
PARSED=json.load(open(os.path.join(ROOT,'parsed_transdev.json')))
STOPWORDS={'DE','DA','DO','DAS','DOS','E','EM','A','O','AS','OS'}
def norm(s):
    s=unicodedata.normalize('NFKD',s)
    s=''.join(c for c in s if not unicodedata.combining(c)).upper()
    s=re.sub(r'\([^)]*\)',' ',s)
    s=re.sub(r'[^A-Z0-9]+',' ',s)
    return re.sub(r'\s+',' ',s).strip()
def nsw(s):
    return ' '.join(t for t in s.split() if t not in STOPWORDS)
def base_name(name):
    n=re.sub(r'\s*\(X\)\s*$','',name,flags=re.I)
    n=re.sub(r'\s*\([^)]*\)\s*$','',n).strip()
    return n if len(n)>=3 else name
PREFIXES=[('ALTO','DE'),('ALTO','DO'),('ALTO','DA'),('VALE','DE'),('VALE','DO'),('VALE','DA'),
          ('QUINTA','DE'),('QUINTA','DO'),('QUINTA','DA'),('QUINTAS','DE'),('QUINTAS','DO'),('QUINTAS','DA'),
          ('PONTE','DE'),('PONTE','DO'),('PONTE','DA'),('MONTES','DE'),('MONTES','DO'),('MONTES','DA'),
          ('RIBEIRA','DE'),('RIBEIRA','DO'),('CASA','DE'),('CASAS','DE'),('CASAS','DO'),('MOINHOS','DE'),('MOINHOS','DO'),
          ('BARRAGEM','DE'),('BARRAGEM','DO'),('BARRAGEM','DA'),('JARDIM','DE'),('JARDIM','DO'),('LARGO','DE'),('LARGO','DO'),
          ('LARGO','DA'),('ZONA','INDUSTRIAL'),('CENTRO','DE'),('ALDEIA','DE'),('ALDEIA','DO'),('ALDEIAS','DE'),('ALDEIAS','DO')]
def variant_keys(name):
    b=base_name(name); n=norm(b); keys=[]
    def add(k):
        if k and k not in keys: keys.append(k)
    add(n)
    toks=n.split()
    for desc in ['CENTRO','GARE','CAFE','SEMINARIO','MIRANTE','BARRAGEM','ESCOLA','IGREJA','LARGO','POVOA','QUINTA','ZONA INDUSTRIAL','ALTO','BAIRRO','URBANIZACAO','SOBREIRAL','FONTE FRIA']:
        if len(toks)>1 and toks[-1]==desc: add(' '.join(toks[:-1]))
    if 'AV' in toks: add(' '.join(toks[:toks.index('AV')]))
    if 'LARGO' in toks and toks.index('LARGO')>0: add(' '.join(toks[:toks.index('LARGO')]))
    for p in PREFIXES:
        if len(toks)>len(p) and tuple(toks[:len(p)])==p:
            rest=toks[len(p):]
            add(' '.join(rest))
            add(' '.join(t for t in rest if t not in STOPWORDS))
    if len(toks)>1 and toks[0] in ('ALTO','VALE','QUINTA','QUINTAS','PONTE','MONTES','RIBEIRA','CASA','CASAS','MOINHOS','BARRAGEM','JARDIM','LARGO','ZONA','ALDEIA','ALDEIAS','URBANIZACAO','BAIRRO','SENHORA','MONTE'):
        add(' '.join(toks[1:]))
    add(' '.join(t for t in toks if t not in STOPWORDS))
    if any(any(ch.isdigit() for ch in t) for t in toks):
        add(' '.join(t for t in toks if not any(ch.isdigit() for ch in t)))
    if len(toks)>=2:
        add(' '.join(toks[:2]))
    for q in ['DO DOURO','DA BEIRA','DA SERRA','DO SUL','DO NORTE','DE CIMA','DE BAIXO','CENTRO','GARE']:
        qk=norm(q)
        if n.endswith(' '+qk) and len(n)>len(qk)+2: add(n[:-len(qk)-1])
    return keys

gaz=collections.defaultdict(list)
def add_cand(key,lat,lon,kind,pop,display):
    if not key: return
    for kk in [key, nsw(key)]:
        if not kk: continue
        if any(abs(c['lat']-lat)<1e-5 and abs(c['lon']-lon)<1e-5 for c in gaz[kk]): continue
        gaz[kk].append({'lat':lat,'lon':lon,'kind':kind,'pop':pop,'display':display})
osm=json.load(open(os.path.join(ROOT,'osm_places.json')))
for e in osm['elements']:
    t=e.get('tags',{}); nm=t.get('name')
    if not nm: continue
    if not (39.8<=e['lat']<=42.0 and -9.0<=e['lon']<=-6.0): continue
    kind={'city':5,'town':4,'village':3,'suburb':3,'hamlet':2,'locality':1,'neighbourhood':1,'isolated_dwelling':1}.get(t.get('place',''),1)
    add_cand(norm(nm),e['lat'],e['lon'],kind,0,nm)
    for alt in (t.get('alt_name','') or '').split(';'):
        if alt.strip(): add_cand(norm(alt),e['lat'],e['lon'],kind,0,alt)
z=zipfile.ZipFile('/tmp/brutemaps/PT.zip')
for line in z.open('PT.txt'):
    p=line.decode('utf-8').split('\t')
    if len(p)<15 or p[6]!='P': continue
    try: lat=float(p[4]); lon=float(p[5]); pop=int(p[14] or 0)
    except: continue
    if not (39.8<=lat<=42.0 and -9.0<=lon<=-6.0): continue
    kind={'PPLA':5,'PPLA2':4,'PPLA3':3,'PPL':2,'PPLX':1,'PPLL':1}.get(p[7],1)
    for nm in {p[1],p[2]} | set(x.strip() for x in (p[3] or '').split(',') if x.strip()):
        k=norm(nm)
        if k: add_cand(k,lat,lon,kind,pop,nm)
for f in ['geocode_photon_cache.json','geocode_nominatim_cache.json']:
    p=os.path.join(ROOT,f)
    if os.path.exists(p):
        d=json.load(open(p))
        for k,v in d.items():
            if v.get('lat') is not None and 39.8<=v['lat']<=42.0 and -9.0<=v['lon']<=-6.0:
                add_cand(norm(k),v['lat'],v['lon'],2,0,'cache')
print('gaz keys',len(gaz))
keys_by_letter=collections.defaultdict(list)
for k in gaz: keys_by_letter[k[:1]].append(k)

NAME_ALIAS={'NAGOZELO':'NAGOZELO DO DOURO'}
def get_cands_all(name):
    b=base_name(name)
    if b in NAME_ALIAS: name=NAME_ALIAS[b]
    exact_key=norm(base_name(name))
    exact_keys=[exact_key]
    if nsw(exact_key)!=exact_key: exact_keys.append(nsw(exact_key))
    out=[]; seen=set()
    def add_list(lst,src,k):
        for c in lst:
            key=(round(c['lat'],5),round(c['lon'],5))
            if key in seen: continue
            seen.add(key)
            out.append(dict(c,source=src,key=k))
    # exact
    for ek in exact_keys:
        if ek in gaz: add_list(gaz[ek],'exact',ek)
    # variants (all keys not already exact)
    seen_keys=set(exact_keys)
    for k in variant_keys(name):
        if k not in seen_keys and k in gaz:
            add_list(gaz[k],'variant',k)
    if not out:
        pool=keys_by_letter.get(exact_key[:1],[])
        for k in difflib.get_close_matches(exact_key,pool,n=3,cutoff=0.86):
            add_list(gaz[k],'fuzzy',k)
    return out

def haversine(a,b):
    lat1,lon1=a; lat2,lon2=b; R=6371000
    p1=math.radians(lat1); p2=math.radians(lat2); dp=p2-p1; dl=math.radians(lon2-lon1)
    h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
def dist_seg(p,a,b):
    lat0=math.radians((a[0]+b[0])/2)
    ax=math.radians(a[1])*math.cos(lat0); ay=math.radians(a[0])
    bx=math.radians(b[1])*math.cos(lat0); by=math.radians(b[0])
    x=math.radians(p[1])*math.cos(lat0); y=math.radians(p[0])
    dx=bx-ax; dy=by-ay; L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L))
    cx=ax+t*dx; cy=ay+t*dy
    return haversine(p,(math.degrees(cy),math.degrees(cx/max(1e-9,math.cos(lat0)))))

def table_duration_min(t):
    vals=[]
    for c in t['cols']:
        sts=c['stops']
        if len(sts)<2: continue
        def tm(x):
            h,m=x.split(':')[:2]; return int(h)*60+int(m)
        d=tm(sts[-1]['time'])-tm(sts[0]['time'])
        if d>=0: vals.append(d)
    if not vals: return 60
    vals.sort(); return vals[len(vals)//2]

def leg_delta_min(t, na, nb):
    def tm(x):
        h,m=x.split(':')[:2]; return int(h)*60+int(m)
    best=None
    for c in t['cols']:
        sts=c['stops']
        ia=next((i for i,s in enumerate(sts) if s['name']==na),None)
        ib=next((i for i,s in enumerate(sts) if s['name']==nb),None)
        if ia is None or ib is None or ib<=ia: continue
        d=tm(sts[ib]['time'])-tm(sts[ia]['time'])
        if d<0: d+=24*60
        if d>=0 and (best is None or d<best): best=d
    return best

def choose_endpoint_pair(n1,n2,inter_names=None,duration_min=60,t=None):
    c1=get_cands_all(n1); c2=get_cands_all(n2)
    if not c1 or not c2: return None,None
    # max plausible straight-line distance given scheduled duration
    d_limit=max(15000.0, duration_min/60.0*90.0*1000.0 + 9000.0)
    # if exact candidates exist, restrict endpoints to exact matches
    if any(c['source']=='exact' for c in c1): c1=[c for c in c1 if c['source']=='exact']
    if any(c['source']=='exact' for c in c2): c2=[c for c in c2 if c['source']=='exact']
    # limit candidates: keep high-rank / exact / closest? all up to 16 per endpoint
    def prio(c):
        return (0 if c['source']=='exact' else 1, -c['kind'], -min(c['pop'],100000), c['source']=='fuzzy')
    c1=sorted(c1,key=prio)[:16]; c2=sorted(c2,key=prio)[:16]
    inter_names=inter_names or []
    inter_cands={nm:get_cands_all(nm) for nm in inter_names}
    same_name = norm(base_name(n1))==norm(base_name(n2))
    best=None
    for a in c1:
        for b in c2:
            if same_name and (round(a['lat'],4)!=round(b['lat'],4) or round(a['lon'],4)!=round(b['lon'],4)):
                continue
            d=haversine((a['lat'],a['lon']),(b['lat'],b['lon']))
            if d>120000 or d>d_limit: continue
            corridor=8000.0
            seg=((a['lat'],a['lon']),(b['lat'],b['lon']))
            # leg feasibility to adjacent row stops (if candidates exist)
            leg_pen=0
            if t is not None and len(inter_names or [])>=1:
                ok_leg=True
                d1=leg_delta_min(t,n1,inter_names[0])
                if d1 is not None:
                    cs=inter_cands.get(inter_names[0]) or []
                    if cs:
                        lim=max(8000.0, d1/60.0*90.0*1000.0+5000.0)
                        if min(haversine((a['lat'],a['lon']),(c['lat'],c['lon'])) for c in cs)>lim: ok_leg=False
                d2=leg_delta_min(t,inter_names[-1],n2)
                if ok_leg and d2 is not None:
                    cs=inter_cands.get(inter_names[-1]) or []
                    if cs:
                        lim=max(8000.0, d2/60.0*90.0*1000.0+5000.0)
                        if min(haversine((b['lat'],b['lon']),(c['lat'],c['lon'])) for c in cs)>lim: ok_leg=False
                if not ok_leg: leg_pen=1
            matched=0
            for nm in inter_names:
                cs=inter_cands.get(nm) or []
                bestw=0
                for c in cs:
                    if dist_seg((c['lat'],c['lon']),seg[0],seg[1])<=corridor:
                        w=3 if c['source']=='exact' else 2 if c['source']=='variant' else 1
                        if w>bestw: bestw=w
                matched+=bestw
            pa=(0 if a['kind']>=2 else 3000)+(0 if a['pop']==0 or a['pop']>=100 else 1500)+(0 if a['source']!='fuzzy' else 2000)+(0 if a['kind']>=3 else 1000)
            pb=(0 if b['kind']>=2 else 3000)+(0 if b['pop']==0 or b['pop']>=100 else 1500)+(0 if b['source']!='fuzzy' else 2000)+(0 if b['kind']>=3 else 1000)
            # primary: more intermediate stops near segment; then endpoint quality; then shorter distance
            score=(leg_pen, -matched, pa+pb, d)
            if best is None or score<best[0]: best=(score,a,b,matched)
    if best: return best[1],best[2]
    return None,None

def tm_min(x):
    h,m=x.split(':')[:2]; return int(h)*60+int(m)
def cleanup_table(t, resolved, row_names, anchor_names):
    def dist(a,b): return haversine((a['lat'],a['lon']),(b['lat'],b['lon']))
    def name_pair_delta(na,nb):
        best=None
        for c in t['cols']:
            sts=c['stops']
            ia=next((i for i,s in enumerate(sts) if s['name']==na),None)
            ib=next((i for i,s in enumerate(sts) if s['name']==nb),None)
            if ia is None or ib is None: continue
            if ia<ib:
                d=tm_min(sts[ib]['time'])-tm_min(sts[ia]['time'])
            else:
                d=tm_min(sts[ia]['time'])-tm_min(sts[ib]['time'])
            if d<0: d+=24*60
            if d>=0 and (best is None or d<best): best=d
        return best
    for it in range(3):
        idx={nm:i for i,nm in enumerate(row_names)}
        viol=[]; score=collections.Counter()
        for i in range(len(row_names)-1):
            a,b=row_names[i],row_names[i+1]
            if not resolved.get(a) or not resolved.get(b): continue
            d=name_pair_delta(a,b)
            if d is None: continue
            lim=max(3000.0, d/60.0*80.0*1000.0 + 1500.0)
            dd=dist(resolved[a],resolved[b])
            if dd>lim:
                viol.append((a,b,dd,lim)); score[a]+=1; score[b]+=1
        if not viol: break
        bad=set()
        for a,b,dd,lim in viol:
            if a in anchor_names and b not in anchor_names: bad.add(b)
            elif b in anchor_names and a not in anchor_names: bad.add(a)
            elif a not in anchor_names and b not in anchor_names:
                if score[a]>=score[b]: bad.add(a)
                if score[b]>=score[a]: bad.add(b)
        if not bad: break
        # interpolate bad runs between good neighbors
        i=0
        while i<len(row_names):
            if row_names[i] not in bad:
                i+=1; continue
            j=i
            while j<len(row_names) and row_names[j] in bad: j+=1
            prev=resolved.get(row_names[i-1]) if i>0 else None
            nxt=resolved.get(row_names[j]) if j<len(row_names) else None
            for k in range(i,j):
                nm=row_names[k]
                if prev and nxt:
                    f=(k-(i-1))/((j)-(i-1))
                    resolved[nm]={'lat':round(prev['lat']+f*(nxt['lat']-prev['lat']),6),
                                  'lon':round(prev['lon']+f*(nxt['lon']-prev['lon']),6),
                                  'source':'interp_cleanup','key':None,'dist':None}
                elif prev:
                    resolved[nm]={'lat':prev['lat'],'lon':prev['lon'],'source':'nearest_prev','key':None,'dist':None}
                elif nxt:
                    resolved[nm]={'lat':nxt['lat'],'lon':nxt['lon'],'source':'nearest_next','key':None,'dist':None}
            i=j
    return resolved

out={}; stats=collections.Counter(); unresolved_all=collections.Counter(); endpoint_issues=[]
for rg,items in PARSED.items():
    out[rg]={}
    for it in items:
        num=it['num']; out[rg][num]=[]
        for ti,t in enumerate(it['tables']):
            row_names=[]
            for nm in t.get('rows',[]):
                if nm not in row_names: row_names.append(nm)
            if not row_names:
                for c in t['cols']:
                    for st in c['stops']:
                        if st['name'] not in row_names: row_names.append(st['name'])
            if not row_names:
                out[rg][num].append({}); continue
            inter=[nm for nm in row_names[1:-1] if nm not in (row_names[0],row_names[-1])]
            a_start,a_end=choose_endpoint_pair(row_names[0],row_names[-1],inter,table_duration_min(t),t)
            if not a_start: endpoint_issues.append((num,ti,row_names[0]))
            if not a_end: endpoint_issues.append((num,ti,row_names[-1]))
            if a_start and a_end:
                seg=((a_start['lat'],a_start['lon']),(a_end['lat'],a_end['lon']))
                d_ep=haversine(seg[0],seg[1])
            else: seg=None; d_ep=0
            corridor=max(6.0,min(25.0,0.35*d_ep/1000+4.0))*1000
            resolved={}
            # assign endpoints first
            if a_start: resolved[row_names[0]]={'lat':a_start['lat'],'lon':a_start['lon'],'source':'anchor_'+a_start['source'],'key':a_start['key'],'dist':0}
            if a_end: resolved[row_names[-1]]={'lat':a_end['lat'],'lon':a_end['lon'],'source':'anchor_'+a_end['source'],'key':a_end['key'],'dist':0}
            for nm in row_names:
                if nm in resolved: continue
                cands=get_cands_all(nm)
                if cands and seg:
                    # filter by corridor
                    near=[c for c in cands if dist_seg((c['lat'],c['lon']),seg[0],seg[1])<=corridor]
                    if near:
                        def score(c):
                            d=dist_seg((c['lat'],c['lon']),seg[0],seg[1])
                            pen=0 if c['source']=='exact' else 1500 if c['source']=='variant' else 4000
                            pen+=(0 if c['kind']>=2 else 2000) - min(c['pop'],50000)*0.02
                            return d+pen
                        best=min(near,key=score)
                        dd=dist_seg((best['lat'],best['lon']),seg[0],seg[1])
                        resolved[nm]={'lat':best['lat'],'lon':best['lon'],'source':best['source'],'key':best['key'],'dist':round(dd)}
                        stats[best['source']]+=1
                    else:
                        resolved[nm]=None; unresolved_all[nm]+=1; stats['rejected_far']+=1
                elif cands:
                    resolved[nm]={'lat':cands[0]['lat'],'lon':cands[0]['lon'],'source':cands[0]['source'],'key':cands[0]['key'],'dist':None}
                    stats['nonseg']+=1
                else:
                    resolved[nm]=None; unresolved_all[nm]+=1
            # interpolate unresolved
            for i,nm in enumerate(row_names):
                if resolved.get(nm) is not None: continue
                prev=None; nxt=None
                for j in range(i-1,-1,-1):
                    if resolved.get(row_names[j]): prev=(j,resolved[row_names[j]]); break
                for j in range(i+1,len(row_names)):
                    if resolved.get(row_names[j]): nxt=(j,resolved[row_names[j]]); break
                if prev and nxt:
                    f=(i-prev[0])/(nxt[0]-prev[0])
                    lat=prev[1]['lat']+f*(nxt[1]['lat']-prev[1]['lat']); lon=prev[1]['lon']+f*(nxt[1]['lon']-prev[1]['lon'])
                    resolved[nm]={'lat':round(lat,6),'lon':round(lon,6),'source':'interp','key':None,'dist':None}; stats['interp']+=1
                elif prev:
                    resolved[nm]={'lat':prev[1]['lat'],'lon':prev[1]['lon'],'source':'nearest_prev','key':None,'dist':None}; stats['nearest_prev']+=1
                elif nxt:
                    resolved[nm]={'lat':nxt[1]['lat'],'lon':nxt[1]['lon'],'source':'nearest_next','key':None,'dist':None}; stats['nearest_next']+=1
                else:
                    resolved[nm]={'lat':40.65,'lon':-7.45,'source':'default','key':None,'dist':None}; stats['default']+=1
            anchor_names={row_names[0],row_names[-1]}
            resolved=cleanup_table(t,resolved,row_names,anchor_names)
            out[rg][num].append(resolved)
json.dump(out,open(os.path.join(ROOT,'transdev_stops_resolved.json'),'w'),ensure_ascii=False,indent=1)
print('stats',stats)
print('unresolved',len(unresolved_all),'occ',sum(unresolved_all.values()))
print('unresolved sample',list(unresolved_all.items())[:40])
print('endpoint issues',endpoint_issues[:20],len(endpoint_issues))
