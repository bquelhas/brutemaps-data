#!/usr/bin/env python3
import os,json,re,time,datetime
import requests,urllib3
from bs4 import BeautifulSoup
urllib3.disable_warnings()
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW=os.path.join(ROOT,"raw"); os.makedirs(RAW,exist_ok=True)
BASE="https://bus.cm-braganca.pt"
S=requests.Session(); S.headers.update({"User-Agent":"Mozilla/5.0 personal-transit-data-research/1.0"}); S.verify=False
CODES={5:("R1","Rural Bragança - Rebordãos"),6:("R2","Rural Bragança - Castrelos"),7:("R3","Rural Bragança - Alfaião"),8:("R4","Rural Bragança - Gondesende"),9:("R5","Rural Bragança - Rio de Onor"),10:("R6","Rural Bragança - Terroso"),11:("R7","Rural Bragança - Portelo"),12:("R9","Rural Bragança - Serapicos"),13:("R10","Rural Bragança - Sanceriz"),14:("R11","Rural Bragança - Sendas"),15:("R12","Rural Bragança - Laviados"),16:("R13","Rural Bragança - Pombares"),17:("R14","Rural Bragança - Refóios"),18:("LI","Zona Industrial Baçal")}
DATES=["2027-01-04","2027-01-05","2027-01-06","2027-01-07","2027-01-08","2027-01-09","2027-01-10"]
def get(path, **kw):
    for a in range(4):
        try:
            r=S.get(BASE+path,timeout=45,**kw)
            if r.status_code==200: return r
            print("HTTP",r.status_code,path[:80])
        except Exception as e: print("ERR",e)
        time.sleep(2)
    raise RuntimeError(path)
def post(path,data):
    for a in range(4):
        try:
            r=S.post(BASE+path,data=data,timeout=45)
            if r.status_code==200: return r
            print("HTTP",r.status_code,path)
        except Exception as e: print("ERR",e)
        time.sleep(2)
    raise RuntimeError(path)
# 1. pages
pages=[]
for p in [1,2]:
    fn=os.path.join(RAW,f"routes_page{p}.html")
    if os.path.exists(fn): r=s=open(fn,encoding="utf-8").read()
    else:
        r=get("/routes/pagedroutelistpartialview",params={"page":p}).text
        open(fn,"w",encoding="utf-8").write(r)
    pages.append(r)
soup=BeautifulSoup("".join(pages),"html.parser")
routes={}
for rid,(code,name) in CODES.items():
    panel=soup.find(id=f"accordionPanel-arrivalTimesP{rid}")
    if not panel: raise RuntimeError(f"missing panel {rid}")
    item=panel.find_parent(class_="accordion__list__item")
    link=item.find(class_="arrivalTimes__list__item__link")
    title=" ".join(link.get_text(" ",strip=True).split()) if link else name
    badge=item.find(class_="line__item__text") if link else None
    style=badge.get("style","") if badge else ""
    m=re.search(r"background:\s*(#[0-9A-Fa-f]{6})",style)
    color=m.group(1)[1:].upper() if m else ""
    lines={}
    for ln in ["11","12"]:
        stops=[]
        for a in panel.select("a.listTrackingItem"):
            if a.get("data-route")!=str(rid) or a.get("data-line")!=ln: continue
            stops.append({"stop_id":int(a.get("data-stop")),"name":" ".join(a.get_text(" ",strip=True).split())})
        if stops: lines[ln]=stops
    routes[str(rid)]={"route_id":rid,"code":code,"name":name,"platform_title":title,"color":color,"lines":lines}
json.dump(routes,open(os.path.join(RAW,"routes.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
# 2. stop coords unique
used=sorted({s["stop_id"] for r in routes.values() for ln in r["lines"].values() for s in ln})
stops={}
for sid in used:
    j=post("/map/stopdraw",{"iIdStop":sid}).json()
    stops[str(sid)]={"stop_id":sid,"name":j.get("sName"),"short_name":j.get("sShortName"),"code":j.get("sCode"),"lat":j.get("dLat"),"lon":j.get("dLong"),"address":j.get("sAddress")}
    time.sleep(0.01)
json.dump(stops,open(os.path.join(RAW,"stops.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("stops",len(stops))
# 3. shapes per route+line
shapes={}
for rid,r in routes.items():
    for ln in r["lines"]:
        j=post("/map/linedraw",{"iIdRoute":int(rid),"iIdLine":int(ln)}).json()
        shapes[f"{rid}_{ln}"]={"color":j.get("HtmlRouteColor"),"points":j.get("listPoints")}
        time.sleep(0.02)
json.dump(shapes,open(os.path.join(RAW,"shapes.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("shapes",len(shapes))
# 4. schedules: per route, date, unique stop id -> parse accordions
def parse_schedule_html(html, route, idx_map):
    soup=BeautifulSoup(html,"html.parser")
    panel=soup.find(id=f"tabPanelSchedules{route}")
    res={}
    if not panel: return res
    for li in panel.select("li.accordion__list__item"):
        a=li.find("a"); acc=a.get("aria-controls") if a else ""
        m=re.match(rf"accordion{route}_(\d+)_(\d+)$", acc or "")
        if not m: continue
        ln,idx=m.group(1),int(m.group(2))
        times=[]
        for col in li.select(".hoursTable__col"):
            for tr in col.select("tbody tr"):
                h=tr.select_one(".hoursTd__text")
                mins=[x.get_text(strip=True) for x in tr.select(".minutesTd__text")]
                if h:
                    hh=int(h.get_text(strip=True))
                    for mm in mins: times.append(f"{hh:02d}:{int(mm):02d}")
        journey_el=li.select_one(".arrivalTimes__journey__text")
        journey=" ".join(journey_el.get_text(" ",strip=True).split()) if journey_el else ""
        res[f"{ln}_{idx}"]={"times":times,"journey":journey}
    return res
schedules={}
for rid,r in routes.items():
    ridint=int(rid)
    # map stop_id -> occurrences (line,idx)
    occ={}
    for ln,stlist in r["lines"].items():
        for idx,s in enumerate(stlist):
            occ.setdefault(s["stop_id"],[]).append((ln,idx))
    sched_route={}
    for di,ds in enumerate(DATES):
        dsched={}
        for sid,occ_list in occ.items():
            html=get("/routes/stopsschedulespartialview",params={"iIdStop":sid,"sDate":ds,"iIdActiveRoute":ridint}).text
            parsed=parse_schedule_html(html,ridint,occ)
            for ln,idx in occ_list:
                key=f"{ln}_{idx}"
                if key in parsed:
                    dsched.setdefault(ln,{})[str(idx)]={"stop_id":sid,"name":routes[rid]["lines"][ln][idx]["name"],**parsed[key]}
                else:
                    dsched.setdefault(ln,{})[str(idx)]={"stop_id":sid,"name":routes[rid]["lines"][ln][idx]["name"],"times":[],"journey":""}
            time.sleep(0.015)
        sched_route[ds]=dsched
        print("sched",rid,ds,{ln:max((len(v["times"]) for v in d.values()),default=0) for ln,d in dsched.items()},flush=True)
    schedules[rid]=sched_route
json.dump(schedules,open(os.path.join(RAW,"schedules.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
meta={"collected_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"reference_week_dates":DATES,
      "sources":{"routes":BASE+"/routes","routes_partial":BASE+"/routes/pagedroutelistpartialview?page={1,2}","stops":BASE+"/map/stopdraw","shapes":BASE+"/map/linedraw","schedules":BASE+"/routes/stopsschedulespartialview"},
      "notes":["Certificado TLS de bus.cm-braganca.pt expirado em 2026-12-30; recolha com verificacao TLS desativada.","Linhas rurais R1-R7,R9-R14 e LI (R8 ausente da plataforma).","Horarios por dia da semana da semana-referencia 2027-01-04 a 2027-01-10."]}
json.dump(meta,open(os.path.join(RAW,"metadata.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("DONE")
