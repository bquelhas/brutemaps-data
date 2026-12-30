#!/usr/bin/env python3
import json, os, glob, csv, zipfile, math, datetime as dt, collections
ROOT='/tmp/brutemaps/douro'
API=os.path.join(ROOT,'lam_api')
OUT=os.path.join(ROOT,'lam_build')
os.makedirs(OUT,exist_ok=True)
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
def load_routes(): return json.load(open(f'{API}/routes_meta.json'))
def load_js(rid,d):
    fn=f'{API}/routes_{rid}_journeys_{d}.json'
    return json.load(open(fn)) if os.path.exists(fn) else []
def decode_polyline(s):
    coords=[]; idx=0; lat=0; lng=0; n=len(s)
    while idx<n:
        for is_lng in (False,True):
            shift=0; result=0
            while True:
                if idx>=n: return coords
                b=ord(s[idx])-63; idx+=1
                result |= (b & 0x1f) << shift; shift += 5
                if b < 0x20: break
            delta=~(result>>1) if (result & 1) else (result>>1)
            if is_lng: lng+=delta
            else: lat+=delta
        coords.append((lat/1e5,lng/1e5))
    return coords
def haversine(a,b):
    lat1,lon1=a; lat2,lon2=b; R=6371000
    p1=math.radians(lat1); p2=math.radians(lat2)
    dp=p2-p1; dl=math.radians(lon2-lon1)
    h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))

def build():
    routes=load_routes()
    school_dates=['2027-01-04','2027-01-05','2027-01-06','2027-01-07','2027-01-08','2027-03-01','2027-03-02','2027-03-03','2027-03-04','2027-03-05']
    holiday_dates=['2026-12-21','2026-12-22','2026-12-23','2026-12-24','2026-12-28','2026-12-29','2026-12-30','2026-12-31']
    sat_date='2027-03-06'; sun_date='2027-03-07'
    selected=[]; service_preds={}
    stats=collections.Counter()
    for r in routes:
        rid=str(r['id']); short=r.get('nameShort') or rid
        all_dates=school_dates+holiday_dates+[sat_date,sun_date,'2026-12-14','2026-12-15','2026-12-16','2026-12-17','2026-12-18']
        sets={d:{str(x['id']) for x in load_js(rid,d)} for d in all_dates}
        union=set().union(*sets.values())
        sat=sets[sat_date]; sun=sets[sun_date]
        for jid in sorted(union,key=lambda s:int(s)):
            school_days={}
            for d in school_dates:
                if jid in sets[d]: school_days.setdefault(dt.date.fromisoformat(d).weekday(),0); school_days[dt.date.fromisoformat(d).weekday()]+=1
            hol_days={}
            for d in holiday_dates:
                if jid in sets[d]: hol_days.setdefault(dt.date.fromisoformat(d).weekday(),0); hol_days[dt.date.fromisoformat(d).weekday()]+=1
            in_sat=jid in sat; in_sun=jid in sun
            # weekday presence requires active on both occurrences where applicable (Jan+Mar for each weekday)
            smask=set()
            for w in range(5):
                dates_w=[d for d in school_dates if dt.date.fromisoformat(d).weekday()==w]
                if dates_w and all(jid in sets[d] for d in dates_w): smask.add(w)
                elif dates_w and any(jid in sets[d] for d in dates_w):
                    # partial inconsistency: include if active in Jan and Mar? log
                    stats['partial_school']+=1; smask.add(w)
            hmask=set()
            for w in range(4):  # Mon-Thu observed
                dates_w=[d for d in holiday_dates if dt.date.fromisoformat(d).weekday()==w]
                if dates_w and all(jid in sets[d] for d in dates_w): hmask.add(w)
                elif dates_w and any(jid in sets[d] for d in dates_w):
                    stats['partial_hol']+=1; hmask.add(w)
            has_school=bool(smask); has_hol=bool(hmask)
            if in_sat and not has_school and not has_hol:
                svc='SAT'; service_preds[svc]=('SAT',None)
                selected.append((rid,short,jid,svc)); continue
            if in_sun and not has_school and not has_hol:
                svc='SUN_HOL'; service_preds[svc]=('SUN_HOL',None)
                selected.append((rid,short,jid,svc)); continue
            if in_sat and has_school: stats['sat+wkday']+=1
            if in_sat: smask_sat=True
            if not has_school and not has_hol:
                stats['unclassified']+=1
                print('UNCLASSIFIED',rid,short,jid,'sat',in_sat,'sun',in_sun,flush=True)
                continue
            if has_school and has_hol:
                kind='A'
                mask=smask if smask else hmask
                if smask!=hmask:
                    stats['A_mask_diff']+=1
                    # intersection/union? use smask; log details
                    print('A_MASK_DIFF',rid,short,jid,'school',sorted(smask),'hol',sorted(hmask),flush=True)
                    # treat holiday-only weekdays as A too? use union for annual
                    mask=smask|hmask
            elif has_school:
                kind='E'; mask=smask
            else:
                kind='FE'; mask=set(hmask)
                # extend to Friday only if all Mon-Thu active
                if mask=={0,1,2,3}: mask.add(4)
            mask_tuple=tuple(sorted(mask))
            svc=f'{kind}_'+''.join(str(w+1) for w in mask_tuple)
            service_preds[svc]=(kind,set(mask))
            selected.append((rid,short,jid,svc))
            stats[kind]+=1
    print('selected',len(selected),'stats',dict(stats))
    # load details, build
    trips=[]; stops={}; routes_used={}; shapes={}
    for rid,short,jid,svc in selected:
        fx=f'{API}/journey_{rid}_{jid}.json'
        if not os.path.exists(fx):
            print('MISSING',rid,jid); continue
        x=json.load(open(fx)); circ=x.get('circulations') or []
        if len(circ)<2: continue
        sts=[]; prev=-1
        for c in circ:
            st=c['stage']; sid='LAM_'+str(st['id'])
            if sid not in stops:
                p=st['position']
                stops[sid]={'stop_id':sid,'stop_name':st['name'],'stop_lat':round(p['lat'],6),'stop_lon':round(p['lon'],6)}
            t=int(c.get('departureTime',c.get('arrivalTime')))
            if prev>=0 and t<prev:
                cand=t+86400
                if prev>=12*3600 and t<12*3600 and cand>=prev and cand-prev<=6*3600: t=cand
                else: t=prev
            prev=t; sts.append((sid,t))
        shape_id=''; poly=x.get('shape') or ''
        if poly:
            if poly not in shapes:
                coords=decode_polyline(poly)
                if len(coords)>=2:
                    first=stops[sts[0][0]]; last=stops[sts[-1][0]]
                    d1=haversine((first['stop_lat'],first['stop_lon']),coords[0])+haversine((last['stop_lat'],last['stop_lon']),coords[-1])
                    d2=haversine((first['stop_lat'],first['stop_lon']),coords[-1])+haversine((last['stop_lat'],last['stop_lon']),coords[0])
                    if d2<d1: coords=list(reversed(coords))
                    shapes[poly]=(coords,len(shapes)) if min(d1,d2)<5000 else None
                else: shapes[poly]=None
            sh=shapes[poly]
            if sh is not None: shape_id=f'S_{sh[1]:04d}'
        rid_full='LAM_'+rid
        routes_used[rid_full]=r
        trips.append({'route_id':rid_full,'short':short,'service_id':svc,'trip_id':f'LAM_{rid}_{jid}','direction_id':int(x.get('direction',0) or 0),
                      'headsign':circ[-1]['stage']['name'],'shape_id':shape_id,'stoptimes':sts})
    def w(name,header,rows):
        with open(os.path.join(OUT,name),'w',newline='',encoding='utf-8') as f:
            cw=csv.writer(f); cw.writerow(header); cw.writerows(rows)
    w('agency.txt',['agency_id','agency_name','agency_url','agency_timezone','agency_lang'],
      [['VALEDOAVE','Vale do Ave Transportes, Lda. (Lamego — Verdinho)',  'https://valedoavelamego.pt/','Europe/Lisbon','pt']])
    w('stops.txt',['stop_id','stop_name','stop_lat','stop_lon'],[[s['stop_id'],s['stop_name'],s['stop_lat'],s['stop_lon']] for s in sorted(stops.values(),key=lambda s:s['stop_id'])])
    rrows=[]
    for rid_full,m in sorted(routes_used.items(),key=lambda kv:(kv[1].get('nameShort') or '')):
        color=''.join(ch for ch in (m.get('color') or '') if ch in '0123456789abcdefABCDEF')[:6]
        rrows.append([rid_full,(m.get('nameShort') or '').strip(),(m.get('name') or '').strip(),color,'3'])
    w('routes.txt',['route_id','route_short_name','route_long_name','route_color','route_type'],rrows)
    trows=[]; strows=[]
    for t in trips:
        trows.append([t['route_id'],t['service_id'],t['trip_id'],t['headsign'],t['direction_id'],t['shape_id']])
        for i,(sid,sec) in enumerate(t['stoptimes'],1):
            tm=f'{sec//3600:02d}:{(sec%3600)//60:02d}:{sec%60:02d}'
            strows.append([t['trip_id'],tm,tm,sid,i])
    w('trips.txt',['route_id','service_id','trip_id','trip_headsign','direction_id','shape_id'],trows)
    w('stop_times.txt',['trip_id','arrival_time','departure_time','stop_id','stop_sequence'],strows)
    # calendars
    def active(kind,mask,d):
        wd=d.weekday(); hol=d in HOLIDAYS
        if kind=='SAT': return wd==5 and not hol
        if kind=='SUN_HOL': return wd==6 or hol
        if mask is not None and wd not in mask: return False
        if kind=='E': return is_school_day(d)
        if kind=='FE': return wd<5 and not hol and not is_school_day(d)
        if kind=='A': return wd<5 and not hol
        raise ValueError(kind)
    crows=[]
    for svc,(kind,mask) in sorted(service_preds.items()):
        ds=[d for d in daterange(START,END) if active(kind,mask,d)]
        if not ds: print('EMPTY SERVICE',svc); continue
        for d in ds: crows.append([svc,d.strftime('%Y%m%d'),'1'])
    w('calendar_dates.txt',['service_id','date','exception_type'],crows)
    shrows=[]
    for poly,sh in shapes.items():
        if sh is None: continue
        coords,idx=sh
        for i,(lat,lon) in enumerate(coords,1): shrows.append([f'S_{idx:04d}',round(lat,6),round(lon,6),i])
    w('shapes.txt',['shape_id','shape_pt_lat','shape_pt_lon','shape_pt_sequence'],shrows)
    w('feed_info.txt',['feed_publisher_name','feed_publisher_url','feed_lang','feed_start_date','feed_end_date','feed_version'],
      [['Recolha pessoal não oficial (dados públicos Vale do Ave / app Eleven Lamego)','https://valedoavelamego.pt/','pt',START.strftime('%Y%m%d'),END.strftime('%Y%m%d'),'2026-12-30']])
    w('attributions.txt',['organization_name','attribution_url','attribution_description'],
      [['Vale do Ave Transportes, Lda. / Município de Lamego','https://valedoavelamego.pt/','Dados públicos ao passageiro; feed pessoal não oficial']])
    zpath=os.path.join(ROOT,'lamego.zip')
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
        for fn in ['agency.txt','stops.txt','routes.txt','trips.txt','stop_times.txt','calendar_dates.txt','shapes.txt','feed_info.txt','attributions.txt']:
            z.write(os.path.join(OUT,fn),fn)
    print('routes',len(rrows),'trips',len(trows),'stops',len(stops),'stop_times',len(strows),'shapes',len([1 for v in shapes.values() if v]),'services',len(service_preds))
    print('zip',zpath,os.path.getsize(zpath))
    print(collections.Counter(t['service_id'].split('_')[0] for t in trips))
if __name__=='__main__': build()
