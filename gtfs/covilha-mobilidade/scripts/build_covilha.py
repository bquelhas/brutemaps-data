#!/usr/bin/env python3
import json, os, glob, csv, zipfile, math, datetime as dt, subprocess, sys, collections
ROOT='/tmp/brutemaps/douro'
API=os.path.join(ROOT,'cov_api')
OUT=os.path.join(ROOT,'cov_build')
os.makedirs(OUT,exist_ok=True)
START=dt.date(2026,12,30); END=dt.date(2027,12,31)

ROUTES=[('4','UNI'),('10','10'),('11','11'),('12','12'),('20','20'),('21','21'),('22','22'),('24','24'),('25','25'),('26','26'),('27','27'),('200','SERRA'),('1001','N1'),('1002','N2'),('1003','N3'),('2121','21A')]
HOLIDAYS=set(dt.date.fromisoformat(x) for x in [
 '2026-12-08','2026-12-25',
 '2027-01-01','2027-03-26','2027-04-25','2027-05-01','2027-06-10',
 '2027-08-15','2027-10-05','2027-11-01','2027-12-01','2027-12-08','2027-12-25'])

def daterange(a,b):
    d=a
    while d<=b:
        yield d; d+=dt.timedelta(days=1)

def is_school_day(d):
    # approximate Portuguese school calendar 2026/27 and 2027/28
    if d.weekday()>=5: return False
    if d in HOLIDAYS: return False
    if dt.date(2026,12,21)<=d<=dt.date(2027,1,3): return False
    if dt.date(2027,2,8)<=d<=dt.date(2027,2,10): return False  # Carnaval
    if dt.date(2027,3,29)<=d<=dt.date(2027,4,2): return False  # Páscoa
    if dt.date(2027,7,1)<=d<=dt.date(2027,9,12): return False  # verão (+ arranque 2027/28)
    if d>=dt.date(2027,12,20): return False  # Natal 2027
    return True

def svc_active(svc,d):
    wd=d.weekday()  # Mon=0..Sun=6
    hol = d in HOLIDAYS
    if svc=='DAILY': return True
    if svc=='WEEKDAY': return wd<5 and not hol
    if svc=='SAT': return wd==5 and not hol
    if svc=='SUN_HOL': return wd==6 or hol
    # weekday service patterns
    if svc.startswith('E_'):
        if wd>=5 or not is_school_day(d): return False
        grp=svc.split('_')[1]
        return grp=='ALL' or (grp=='MW' and wd<=2) or (grp=='TF' and wd>=3)
    if svc.startswith('FE_'):
        if wd>=5 or hol or is_school_day(d): return False
        grp=svc.split('_')[1]
        return grp=='ALL' or (grp=='MW' and wd<=2) or (grp=='TF' and wd>=3)
    if svc.startswith('A_'):
        if wd>=5 or hol: return False
        grp=svc.split('_')[1]
        return grp=='ALL' or (grp=='MW' and wd<=2) or (grp=='TF' and wd>=3)
    raise ValueError(svc)

def load(rid,day): return json.load(open(f'{API}/routes_{rid}_journeys_{day}.json'))
def get_meta():
    fn=os.path.join(API,'routes_meta.json')
    if not os.path.exists(fn):
        subprocess.run(['curl','-sS','https://cov.elevensystems.pt/api/routes?active=true&passengerInfo=true','-o',fn],check=True)
    return {str(x['id']):x for x in json.load(open(fn))}

def decode_polyline(s):
    coords=[]; idx=0; lat=0; lng=0; n=len(s)
    while idx<n:
        for is_lng in (False,True):
            shift=0; result=0
            while True:
                if idx>=n: return coords
                b=ord(s[idx])-63; idx+=1
                result |= (b & 0x1f) << shift
                shift += 5
                if b < 0x20: break
            delta = ~(result >> 1) if (result & 1) else (result >> 1)
            if is_lng: lng += delta
            else: lat += delta
        coords.append((lat/1e5,lng/1e5))
    return coords

def haversine(a,b):
    lat1,lon1=a; lat2,lon2=b
    R=6371000; p1=math.radians(lat1); p2=math.radians(lat2)
    dp=p2-p1; dl=math.radians(lon2-lon1)
    h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))

def build():
    meta=get_meta()
    selected=[]  # (route_id, short, jid, service_id, direction, detail)
    # classify
    for rid,short in ROUTES:
        # route 4 UNI: weekday/Sat/Sun service sets
        if rid=='4':
            for jid,svc in [*[(str(x['id']),'WEEKDAY') for x in load(rid,'2027-03-01')],
                            *[(str(x['id']),'SAT') for x in load(rid,'2027-03-06')],
                            *[(str(x['id']),'SUN_HOL') for x in load(rid,'2027-03-07')]]:
                selected.append((rid,short,jid,svc))
            continue
        if rid=='200':
            for x in load(rid,'2027-03-01'):
                selected.append((rid,short,str(x['id']),'DAILY'))
            continue
        if rid in ('1001','1002','1003'):
            for day,svc in (('2027-03-01','WEEKDAY'),('2027-03-06','SAT'),('2027-03-07','SUN_HOL')):
                for x in load(rid,day):
                    selected.append((rid,short,str(x['id']),svc))
            continue
        sets={d:{str(x['id']) for x in load(rid,d)} for d in ['2027-03-01','2027-03-04','2027-01-04','2027-01-07','2026-12-21','2026-12-24']}
        union=set().union(*sets.values())
        for jid in sorted(union, key=lambda s:int(s)):
            mw=jid in sets['2027-03-01']; tf=jid in sets['2027-03-04']
            grp='MW' if mw and not tf else 'TF' if tf and not mw else 'ALL' if mw and tf else None
            if grp is None: continue
            sch=(jid in sets['2027-01-04']) if grp in ('MW','ALL') else (jid in sets['2027-01-07'])
            hol=(jid in sets['2026-12-21']) if grp in ('MW','ALL') else (jid in sets['2026-12-24'])
            srv='A' if sch and hol else 'E' if sch and not hol else 'FE' if hol and not sch else None
            if srv is None: raise RuntimeError(f'unclassified {rid} {jid}')
            if rid=='2121': srv='E'  # PDF: E-U Escolar (API calendar não aplica férias)
            selected.append((rid,short,jid,f'{srv}_{grp}'))
    print('selected journeys',len(selected))
    # load detail files
    trips=[]; stops={}; routes_used={}; shapes={}
    for rid,short,jid,svc in selected:
        fx=os.path.join(API,f'journey_{rid}_{jid}.json')
        if not os.path.exists(fx):
            print('MISSING DETAIL',rid,jid); continue
        x=json.load(open(fx))
        circ=x.get('circulations') or []
        if len(circ)<2: continue
        # build stop_times with time wrap
        sts=[]; prev=-1
        for c in circ:
            st=c['stage']; sid='COV_'+str(st['id'])
            if sid not in stops:
                p=st['position']
                stops[sid]={'stop_id':sid,'stop_name':st['name'],'stop_lat':round(p['lat'],6),'stop_lon':round(p['lon'],6)}
            t=int(c.get('departureTime', c.get('arrivalTime')))
            if prev>=0 and t<prev:
                cand=t+86400
                if prev>=12*3600 and t<12*3600 and cand>=prev and cand-prev<=6*3600:
                    t=cand
                else:
                    t=prev
            prev=t
            sts.append((sid,t))
        shape_id=''
        poly=x.get('shape') or ''
        if poly:
            if poly not in shapes:
                coords=decode_polyline(poly)
                if len(coords)>=2:
                    first=stops[sts[0][0]]; last=stops[sts[-1][0]]
                    d1=haversine((first['stop_lat'],first['stop_lon']),coords[0])+haversine((last['stop_lat'],last['stop_lon']),coords[-1])
                    d2=haversine((first['stop_lat'],first['stop_lon']),coords[-1])+haversine((last['stop_lat'],last['stop_lon']),coords[0])
                    if d2<d1: coords=list(reversed(coords))
                    # accept shape if endpoints not crazy far (<5km); else skip
                    if min(d1,d2)<5000:
                        shapes[poly]=(coords,len(shapes))
                    else:
                        shapes[poly]=None
                else:
                    shapes[poly]=None
            sh=shapes[poly]
            if sh is not None: shape_id=f'S_{sh[1]:04d}'
        rid_full='COV_'+rid
        routes_used[rid_full]=meta.get(rid,{'id':rid,'nameShort':short,'name':short})
        # direction: use API direction
        direction=int(x.get('direction', 0) or 0)
        trips.append({'route_id':rid_full,'short':short,'service_id':svc,'trip_id':f'COV_{rid}_{jid}','direction_id':direction,
                      'headsign':circ[-1]['stage']['name'],'shape_id':shape_id,'stoptimes':sts})
    # write files
    def w(name, header, rows):
        with open(os.path.join(OUT,name),'w',newline='',encoding='utf-8') as f:
            cw=csv.writer(f); cw.writerow(header); cw.writerows(rows)
    w('agency.txt',['agency_id','agency_name','agency_url','agency_timezone','agency_lang'],
      [['COVILHA','Covilhã Mobilidade (Transdev / Município da Covilhã)','https://covilhamobilidade.pt/','Europe/Lisbon','pt']])
    w('stops.txt',['stop_id','stop_name','stop_lat','stop_lon'],[[s['stop_id'],s['stop_name'],s['stop_lat'],s['stop_lon']] for s in sorted(stops.values(), key=lambda s:s['stop_id'])])
    rrows=[]
    for rid_full,m in sorted(routes_used.items(), key=lambda kv: kv[1].get('nameShort','')):
        color=(''.join(ch for ch in (m.get('color') or '') if ch in '0123456789abcdefABCDEF'))[:6]
        rrows.append([rid_full,m.get('nameShort') or rid_full,m.get('name') or '',color,'3'])
    w('routes.txt',['route_id','route_short_name','route_long_name','route_color','route_type'],rrows)
    trows=[]; strows=[]
    for t in trips:
        trows.append([t['route_id'],t['service_id'],t['trip_id'],t['headsign'],t['direction_id'],t['shape_id']])
        for i,(sid,sec) in enumerate(t['stoptimes'],1):
            hh=sec//3600; mm=(sec%3600)//60; ss=sec%60
            tm=f'{hh:02d}:{mm:02d}:{ss:02d}'
            strows.append([t['trip_id'],tm,tm,sid,i])
    w('trips.txt',['route_id','service_id','trip_id','trip_headsign','direction_id','shape_id'],trows)
    w('stop_times.txt',['trip_id','arrival_time','departure_time','stop_id','stop_sequence'],strows)
    # calendar_dates explicit
    svcs=sorted({t['service_id'] for t in trips})
    crows=[]
    for svc in svcs:
        ds=[d for d in daterange(START,END) if svc_active(svc,d)]
        if not ds: raise RuntimeError('empty calendar '+svc)
        for d in ds:
            crows.append([svc,d.strftime('%Y%m%d'),'1'])
    w('calendar_dates.txt',['service_id','date','exception_type'],crows)
    # already considered calendar.txt not needed (but MobilityData accepts calendar_dates-only with feed_info)
    # shapes
    shrows=[]
    for poly,sh in shapes.items():
        if sh is None: continue
        coords,idx=sh
        for i,(lat,lon) in enumerate(coords,1):
            shrows.append([f'S_{idx:04d}',round(lat,6),round(lon,6),i])
    w('shapes.txt',['shape_id','shape_pt_lat','shape_pt_lon','shape_pt_sequence'],shrows)
    w('feed_info.txt',['feed_publisher_name','feed_publisher_url','feed_lang','feed_start_date','feed_end_date','feed_version','feed_contact_email'],
      [['Recolha pessoal não oficial (horários públicos Covilhã Mobilidade)','https://covilhamobilidade.pt/','pt',START.strftime('%Y%m%d'),END.strftime('%Y%m%d'),'2026-12-30','']])
    w('attributions.txt',['organization_name','attribution_url','attribution_description'],
      [['Covilhã Mobilidade / Município da Covilhã','https://covilhamobilidade.pt/','Dados públicos ao passageiro; feed pessoal não oficial']])
    # zip
    zpath=os.path.join(ROOT,'covilha-mobilidade.zip')
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
        for fn in ['agency.txt','stops.txt','routes.txt','trips.txt','stop_times.txt','calendar_dates.txt','shapes.txt','feed_info.txt','attributions.txt']:
            z.write(os.path.join(OUT,fn),fn)
    print('routes',len(rrows),'trips',len(trows),'stops',len(stops),'stop_times',len(strows),'shapes',len([1 for v in shapes.values() if v]),'services',len(svcs))
    print('service trip counts',collections.Counter(t['service_id'] for t in trips))
    c=collections.Counter()
    for t in trips: c[svc]=c[svc]  # no avoid
    print('zip',zpath,os.path.getsize(zpath))

if __name__=='__main__':
    build()
