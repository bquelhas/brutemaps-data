#!/usr/bin/env python3
import json, os, sys, re, csv, zipfile, math, datetime as dt, collections, hashlib
ROOT='/tmp/brutemaps/douro'
PARSED=json.load(open(os.path.join(ROOT,'parsed_transdev.json')))
CACHE=json.load(open(os.path.join(ROOT,'geocode_nominatim_cache.json')))
FIXES={}
fxpath=os.path.join(ROOT,'transdev_stop_fixes.json')
if os.path.exists(fxpath): FIXES=json.load(open(fxpath))
RESOLVED=json.load(open(os.path.join(ROOT,'transdev_stops_resolved.json')))
START=dt.date(2026,12,30); END=dt.date(2027,12,31)
HOLIDAYS=set(dt.date.fromisoformat(x) for x in [
 '2026-12-08','2026-12-25','2027-01-01','2027-03-26','2027-04-25','2027-05-01','2027-06-10',
 '2027-08-15','2027-10-05','2027-11-01','2027-12-01','2027-12-08','2027-12-25'])

def daterange(a,b):
    d=a
    while d<=b: yield d; d+=dt.timedelta(days=1)
def is_school_day(d):
    if d.weekday()>=5 or d in HOLIDAYS: return False
    if dt.date(2026,12,21)<=d<=dt.date(2027,1,3): return False
    if dt.date(2027,2,8)<=d<=dt.date(2027,2,10): return False
    if dt.date(2027,3,29)<=d<=dt.date(2027,4,2): return False
    if dt.date(2027,7,1)<=d<=dt.date(2027,9,12): return False
    if d>=dt.date(2027,12,20): return False
    return True
def base_name(name):
    n=re.sub(r'\s*\(X\)\s*$','',name,flags=re.I)
    n=re.sub(r'\s*\([^)]*\)\s*$','',n).strip()
    return n if len(n)>=3 else name

def get_coord(name):
    if name in FIXES: return FIXES[name]
    b=base_name(name)
    if b in FIXES: return FIXES[b]
    v=CACHE.get(b)
    if v and v.get('lat') is not None:
        return {'lat':v['lat'],'lon':v['lon'],'source':'geocode'}
    return None

def decode_service(header,code):
    # header day mask (Python weekday: Mon=0..Sun=6)
    hdr=header or 'Dias úteis'
    if hdr=='Sábados': hmask={5}; kind_base='SAT'
    elif hdr.startswith('6'): hmask={4}; kind_base='ANNUAL'
    else: hmask={0,1,2,3,4}; kind_base='ANNUAL'
    if code is None:
        return (kind_base, hmask)
    code=code.strip()
    digits_map={str(d):d-2 for d in range(2,7)}  # '2'->0 Mon ... '6'->4 Fri
    if code=='E': return ('SCHOOL',hmask & {0,1,2,3,4})
    if code=='FE': return ('HOLIDAY',hmask & {0,1,2,3,4})
    if code=='A': return ('AUG',hmask & {0,1,2,3,4})
    if code=='XA': return ('NOAUG',hmask & {0,1,2,3,4})
    if code=='XJA': return ('NOJULAUG',hmask & {0,1,2,3,4})
    if re.match(r'^[2-6]+$',code):
        mask={digits_map[c] for c in code}
        return ('SAT' if hdr=='Sábados' else 'ANNUAL', mask & (hmask if hdr!='Sábados' else {5}))
    m=re.match(r'^([2-6]+)(E|FE)$',code)
    if m:
        mask={digits_map[c] for c in m.group(1)}
        kind='SCHOOL' if m.group(2)=='E' else 'HOLIDAY'
        return (kind, mask & hmask)
    m=re.match(r'^([2-6])A([2-6])(E|FE)$',code)
    if m:
        a,b=int(m.group(1)),int(m.group(2))
        mask={d-2 for d in range(a,b+1)}
        kind='SCHOOL' if m.group(3)=='E' else 'HOLIDAY'
        return (kind, mask & hmask)
    if code in ('MT','EMT','FEMT'):
        kind={'MT':'ANNUAL','EMT':'SCHOOL','FEMT':'HOLIDAY'}[code]
        return (kind,{4})
    if code=='FT':
        return ('SAT',{5})
    if code in ('FP','EFP','FEFP','FEMC','FEFS'):
        kind={'FP':'ANNUAL','EFP':'SCHOOL','FEFP':'HOLIDAY','FEMC':'HOLIDAY','FEFS':'HOLIDAY'}[code]
        return (kind,{0,1,2,3,4})
    if code=='35MF':
        return ('ANNUAL',{1,3})
    raise ValueError(f'unknown code {code!r} header {header!r}')

def service_id_for(kind,mask):
    if kind=='SAT': return 'SAT'
    letters='MTWTFSS'
    d=''.join(letters[d] for d in sorted(mask))
    return f'{kind}_{d}'

def service_active(kind,mask,d):
    wd=d.weekday(); hol=d in HOLIDAYS
    if kind=='SAT': return wd==5 and not hol
    if wd not in mask: return False
    if kind=='ANNUAL': return wd<5 and not hol
    if kind=='SCHOOL': return is_school_day(d)
    if kind=='HOLIDAY': return wd<5 and not hol and not is_school_day(d)
    if kind=='AUG': return wd<5 and not hol and d.month==8
    if kind=='NOAUG': return wd<5 and not hol and d.month!=8
    if kind=='NOJULAUG': return wd<5 and not hol and d.month not in (7,8)
    raise ValueError(kind)

def haversine(a,b):
    lat1,lon1=a; lat2,lon2=b; R=6371000
    p1=math.radians(lat1); p2=math.radians(lat2); dp=p2-p1; dl=math.radians(lon2-lon1)
    h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))

def dist_to_segment(p,a,b):
    # approximate planar
    x=math.radians(p[1])*math.cos(math.radians((a[0]+b[0])/2)); y=math.radians(p[0])
    ax=math.radians(a[1])*math.cos(math.radians((a[0]+b[0])/2)); ay=math.radians(a[0])
    bx=math.radians(b[1])*math.cos(math.radians((a[0]+b[0])/2)); by=math.radians(b[0])
    dx=bx-ax; dy=by-ay; L=dx*dx+dy*dy
    if L==0: t=0
    else: t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L))
    cx=ax+t*dx; cy=ay+t*dy
    return haversine(p,(math.degrees(cy),math.degrees(cx)))

def build_region(region):
    items=PARSED[region]
    trips=[]; used_stops={}; routes_rows=[]
    services=set(); missing=set(); suspicious=collections.Counter()
    for item in items:
        num=item['num']
        route_id='TD_'+num
        long_name=(item['name']+(' '+item['via'] if item.get('via') else '')).strip()
        routes_rows.append([route_id,num,long_name,'3'])
        for ti,t in enumerate(item['tables']):
            res_table=RESOLVED[region][num][ti] if ti<len(RESOLVED[region].get(num,[])) else {}
            for ci,col in enumerate(t['cols']):
                kind,mask=decode_service(col.get('header'),col.get('code'))
                if not mask: raise RuntimeError(f'empty mask {num} {col}')
                svc=service_id_for(kind,mask); services.add(svc)
                sts=[]
                for stop in col['stops']:
                    nm=stop['name']; r=res_table.get(nm)
                    if not r:
                        c=get_coord(nm)
                        if not c: missing.add(nm); continue
                        lat=round(c['lat'],6); lon=round(c['lon'],6)
                    else:
                        lat=round(r['lat'],6); lon=round(r['lon'],6)
                    key=(nm,lat,lon)
                    used_stops[key]=None
                    sts.append((key,stop['time']))
                if len(sts)<2: continue
                trips.append({'route_id':route_id,'service_id':svc,'trip_id':f'TD_{num}_{ti}_{ci}',
                              'headsign':col['stops'][-1]['name'],'direction_id':ti if ti<2 else 0,'stops':sts})
    # assign stop ids sorted
    items_sorted=sorted(used_stops.keys(), key=lambda k:(k[0],k[1],k[2]))
    stop_id_map={}
    stop_rows=[]
    for i,k in enumerate(items_sorted,1):
        nm,lat,lon=k; sid=f'TD_{i:04d}'
        stop_id_map[k]=sid
        stop_rows.append([sid,nm,lat,lon])
    # write
    outdir=os.path.join(ROOT,'build_'+region); os.makedirs(outdir,exist_ok=True)
    def w(name,header,rows):
        with open(os.path.join(outdir,name),'w',newline='',encoding='utf-8') as f:
            cw=csv.writer(f); cw.writerow(header); cw.writerows(rows)
    w('agency.txt',['agency_id','agency_name','agency_url','agency_timezone','agency_lang'],
      [['TRANSDEV','Transdev Portugal / Transdev Interior, S.A.','https://www.transdev.pt/','Europe/Lisbon','pt']])
    w('stops.txt',['stop_id','stop_name','stop_lat','stop_lon'],stop_rows)
    w('routes.txt',['route_id','route_short_name','route_long_name','route_type'],routes_rows)
    trows=[]; strows=[]
    for t in trips:
        trows.append([t['route_id'],t['service_id'],t['trip_id'],t['headsign'],t['direction_id']])
        for i,(k,tm) in enumerate(t['stops'],1):
            hhmm=tm if len(tm.split(':'))==3 else tm+':00'
            strows.append([t['trip_id'],hhmm,hhmm,stop_id_map[k],i])
    w('trips.txt',['route_id','service_id','trip_id','trip_headsign','direction_id'],trows)
    w('stop_times.txt',['trip_id','arrival_time','departure_time','stop_id','stop_sequence'],strows)
    crows=[]
    for svc in sorted(services):
        kind=svc.split('_')[0]
        if svc=='SAT': mask={5}
        else:
            letters=svc.split('_',1)[1] if '_' in svc else ''
            mp={'M':0,'T':1,'W':2,'T':3,'F':4,'S':5,'S':6}
            # careful T/F duplicates; parse using our letters string unique? letters MTWTFSS has duplicate T/S!
            # derive mask by brute force mapping back via service_id_for
            mask=None
            for m in range(1,32):
                ms={i for i in range(5) if m&(1<<i)}
                if service_id_for(kind,ms)==svc: mask=ms; break
        ds=[d for d in daterange(START,END) if service_active(kind,mask,d)]
        if not ds: print('EMPTY SERVICE',svc); continue
        for d in ds: crows.append([svc,d.strftime('%Y%m%d'),'1'])
    w('calendar_dates.txt',['service_id','date','exception_type'],crows)
    w('feed_info.txt',['feed_publisher_name','feed_publisher_url','feed_lang','feed_start_date','feed_end_date','feed_version'],
      [['Recolha pessoal não oficial (horários públicos Transdev, PDFs oficiais)','https://www.transdev.pt/','pt',START.strftime('%Y%m%d'),END.strftime('%Y%m%d'),'2026-12-30']])
    w('attributions.txt',['organization_name','attribution_url','attribution_description'],
      [['Transdev Portugal / Transdev Interior, S.A.','https://www.transdev.pt/','Dados públicos ao passageiro; feed pessoal não oficial; coordenadas aproximadas via OpenStreetMap/Nominatim']])
    zpath=os.path.join(ROOT,f'transdev-{region}.zip')
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
        for fn in ['agency.txt','stops.txt','routes.txt','trips.txt','stop_times.txt','calendar_dates.txt','feed_info.txt','attributions.txt']:
            z.write(os.path.join(outdir,fn),fn)
    print(f'== {region}: routes {len(routes_rows)} trips {len(trips)} stops {len(stop_rows)} stop_times {len(strows)} services {len(services)} missing {len(missing)} suspicious {len(suspicious)}')
    print('zip',zpath,os.path.getsize(zpath))
    if missing: print('MISSING:', sorted(missing)[:80])
    if suspicious:
        print('SUSPICIOUS sample:', suspicious.most_common(30))
    return missing, suspicious

if __name__=='__main__':
    regions=sys.argv[1:] or ['beiras-serra-estrela','douro']
    for rg in regions:
        build_region(rg)
