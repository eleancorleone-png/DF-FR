#!/usr/bin/env python3
"""Fixed descriptive term spread and US industry allocation; no FRED access."""
import csv,datetime as dt,hashlib,importlib.util,io,json,math,os,re,statistics,sys,urllib.request,zipfile
from decimal import Decimal as D
from pathlib import Path
os.umask(0o077)
ROOT=Path(__file__).resolve().parent
URL="https://home.treasury.gov/system/files/276/yield-curve-rates-1990-2024.csv"
LICENSE="https://catalog.data.gov/dataset/interest-rate-statistics-daily-treasury-yield-curve-rates"
F=Path("/home/northstarlab/df-fr-ebr-r-faber-industry10-20261228-private")
SHAS={"study.py":"c7bc6843cb51d39309ef3599b997ae1331e6f9c8b432e7afe60fb958e87d175f","source.zip":"1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f"}
PERIODS={"DEV":(199201,200512),"OBS":(200601,201912)}
NAMES=("nodur","durbl","manuf","enrgy","hitec","telcm","shops","hlth","utils","other","cash")
ID=("INVERT_D_ELSE_C","INVERT_C_ELSE_D","STATIC_EW6","STATIC_D","STATIC_C","CASH_ZERO")
COSTS=(0,25,50)
DEC=tuple(D(x) for x in ("0","1","2"))
def sha(x):return hashlib.sha256(x).hexdigest()
def save(n,x):
 p=ROOT/n
 with p.open("x") as f: json.dump(x,f,sort_keys=True,indent=2,allow_nan=False);f.write("\n");f.flush();os.fsync(f.fileno())
 return sha(p.read_bytes())
def lag(m,n):
 q=m//100*12+m%100-1-n
 return q//12*100+q%12+1
def months(a,b):
 while a<=b:yield a;a=lag(a,-1)
def acquire():
 assert not (ROOT/"curve.csv").exists()
 save("capture-attempt.json",{"url":URL,"source":"US Department of Treasury, Office of Debt Management; CC0 catalog","retrieval_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"attempts":1})
 class NoRedirect(urllib.request.HTTPRedirectHandler):
  def redirect_request(self,*a,**k):return None
 req=urllib.request.Request(URL,headers={"User-Agent":"DF-FR independent personal research","Accept":"text/csv,*/*","Accept-Encoding":"identity"})
 with urllib.request.build_opener(NoRedirect).open(req,timeout=30) as r:
  assert r.status==200 and r.geturl()==URL
  raw=r.read(2_000_001);assert 0<len(raw)<=2_000_000
  meta={"url":URL,"bytes":len(raw),"sha256":sha(raw),"type":r.headers.get("Content-Type"),"last_modified":r.headers.get("Last-Modified"),"license":LICENSE,"fetched_utc":dt.datetime.now(dt.timezone.utc).isoformat()}
 with (ROOT/"curve.csv").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 save("capture-receipt.json",meta);print(json.dumps(meta))
def rates(raw):
 reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
 assert len(reader.fieldnames)==len(set(reader.fieldnames)) and set(("Date","3 Mo","10 Yr"))<=set(reader.fieldnames),reader.fieldnames
 out={};ds=set();daycounts={}
 for r in reader:
  date=dt.datetime.strptime(r["Date"],"%m/%d/%y").date(); assert 1990<=date.year<=2024
  assert date not in ds;ds.add(date)
  key=date.year*100+date.month
  if key<199111 or key>201910:continue
  assert date.weekday()<5 and key>=199111
  a,b=r["3 Mo"].strip(),r["10 Yr"].strip()
  if a in ("","N/A") or b in ("","N/A"):continue
  x,y=D(a),D(b);assert x.is_finite() and y.is_finite() and x>=0 and y>=0
  out.setdefault(key,[]).append(y-x)
 for key in months(199111,201910):
  assert 15<=len(out.get(key,[]))<=23,("monthly coverage",key,len(out.get(key,[])))
  daycounts[key]=len(out[key])
 return {k:sum(v)/len(v) for k,v in out.items()},daycounts
def fixed_weights(kind):
 idx={"D":(0,7,8),"C":(1,2,6),"EW":(0,1,2,6,7,8),"CASH":(10,)}[kind]
 return [D(1)/len(idx) if i in idx else D(0) for i in range(11)]
def state(m,spread):
 start=m//100*100+(m%100-1)//3*3+1
 return spread[lag(start,2)]<0
def target(a,s):
 return fixed_weights({"INVERT_D_ELSE_C":"D" if s else "C","INVERT_C_ELSE_D":"C" if s else "D","STATIC_EW6":"EW","STATIC_D":"D","STATIC_C":"C","CASH_ZERO":"CASH"}[a])
def cold_parse(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert len(z.infolist())==1 and z.infolist()[0].file_size<=10_000_000
  lines=z.read(z.infolist()[0]).decode("utf-8-sig").splitlines()
 k=next(i for i,l in enumerate(lines) if re.search(r"average\s+value\s+weighted\s+returns\s*[-–]+\s*monthly",l,re.I))
 seq=list(csv.reader(lines[k+1:]));header=next(i for i,r in enumerate(seq) if [x.strip().lower() for x in r[1:]]==list(NAMES[:-1]))
 out={}
 for row in seq[header+1:]:
  if len(row)!=11 or not re.fullmatch(r"\d{6}",row[0].strip()):
   if out:break
   continue
  n=int(row[0].strip())
  if n>201912:break
  if 199201<=n<=201912:
   assert n not in out
   a=[D(x.strip()) for x in row[1:]];assert all(x.is_finite() and x not in (D("-99.99"),D("-999")) and x>-100 for x in a)
   out[n]=[x/100 for x in a]+[D(0)]
 assert list(out)==list(months(199201,201912))
 return out
def main():
 meta=json.loads((ROOT/"capture-receipt.json").read_bytes());raw=(ROOT/"curve.csv").read_bytes();assert meta["sha256"]==sha(raw)
 for n,z in SHAS.items():assert sha((F/n).read_bytes())==z
 spread,counts=rates(raw)
 spec=importlib.util.spec_from_file_location("faber",F/"study.py");kernel=importlib.util.module_from_spec(spec);spec.loader.exec_module(kernel)
 # Existing independently-reviewed float parser and step, with explicit cash sleeve and prior cash.
 existing=kernel.parse((F/"source.zip").read_bytes())
 exact=cold_parse((F/"source.zip").read_bytes())
 out={};checks=0
 for ph,(first,last) in PERIODS.items():
  dates=list(months(first,last));assert len(dates)==168
  states=[state(m,spread) for m in dates];assert len(dates)%3==0 and all(len(set(states[i:i+3]))==1 for i in range(0,len(dates),3))
  info={"months":len(dates),"quarters_inverted":sum(states[::3]),"quarters_not_inverted":56-sum(states[::3]),"results":{}}
  # Conditional event evidence, quarterly group paths themselves (nonoverlapping).
  delta={False:[],True:[]}
  for i in range(0,len(dates),3):
   a,b=1.,1.
   for k in range(i,i+3):
    rr=existing[dates[k]]
    a*=1+sum(rr[j] for j in (0,7,8))/3;b*=1+sum(rr[j] for j in (1,2,6))/3
   delta[states[i]].append(math.log(a)-math.log(b))
  info["quarterly_gross_D_minus_C_mean_log"]={str(s):statistics.mean(v) if v else None for s,v in delta.items()}
  for arm in ID:
   for fee in COSTS:
    f=D(fee)/10000;prev=target("CASH_ZERO",False);prevf=[float(x) for x in prev];wealth=D(1);peak=D(1);dd=D(0);total=D(0);wf=1.;peakf=1.;ddf=0.;totf=0.
    for m,s in zip(dates,states):
     w=target(arm,s);r=exact[m];q=sum(x*y for x,y in zip(w,r));T=sum(abs(x-y) for x,y in zip(w,prev))
     assert abs(sum(w)-1)<D("1e-24") and 0<=T<=D("2.000000000000000000000001") and q>-1
     net=(1-f*T)*(1+q);assert net>0
     prev=[x*(1+y)/(1+q) for x,y in zip(w,r)]
     wealth*=net;peak=max(peak,wealth);dd=min(dd,wealth/peak-1);total+=T
     ret,t,prevf=kernel.step([float(x) for x in w],prevf,existing[m]+[0.],float(f),False)
     wf*=1+ret;peakf=max(peakf,wf);ddf=min(ddf,wf/peakf-1);totf+=t
     assert abs(float(net)-(1+ret))<1e-10 and abs(float(T)-t)<1e-10 and abs(float(wealth)-wf)<1e-7 and all(abs(float(x)-y)<1e-10 for x,y in zip(prev,prevf));checks+=4+len(prev)
    assert abs(float(dd)-ddf)<1e-10 and abs(float(total)-totf)<1e-8;checks+=2
    info["results"][f"{arm}:{fee}"]={"net_log":math.log(wf),"net_wealth":wf,"max_drawdown":ddf,"gross_drift_L1":totf}
  info["primary_net_log_increment_25bp"]=info["results"]["INVERT_D_ELSE_C:25"]["net_log"]-info["results"]["STATIC_EW6:25"]["net_log"]
  out[ph]=info
 result={"status":"EXPOSED_HISTORICAL_DESCRIPTIVE_ONLY","tests":"Independent Decimal accounting and existing pinned Faber float path, independent return parsing; same rates normalization","checks":checks,"source":meta,"source_rows_used":sum(counts.values()),"monthly_signal_coverage":len(spread),"phases":out,"formal_qualification":"NOT_EVALUATED","independent_financial_evidence":"NOT_ESTABLISHED","new_trade_orders":0,"raw_output":0,"no_source_paths_redistributed":True}
 save("economic-summary.json",result);print(json.dumps(result,allow_nan=False))
if __name__=="__main__":
 if sys.argv[1:]==["capture"]:acquire()
 elif sys.argv[1:]==["score"]:main()
 else:raise SystemExit(2)

