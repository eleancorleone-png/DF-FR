"""Research-only cadence arithmetic on fixed author-signed monthly factor spreads."""
import csv,io,sys,json,hashlib,datetime as dt,math,random,resource,time
from pathlib import Path
FIELDS=("BMdec","Mom12m","GP")
ARMS=("MONTH","QUARTER","HALF","EQUAL","CASH")+FIELDS
SIZES=(1,3,6)
COSTS=(0.,.10,.25,.50)
SHA="4a4bcdf5694c254b2c372d9694a28a8581103a0dcdf10fc36b60231edee8984d"
def dates(a,b):
 y,m=divmod(a,100);out=[]
 while 100*y+m<=b:
  out.append(100*y+m);m+=1
  if m==13:y+=1;m=1
 return out
def parse_date(v):
 for fmt in ("%Y-%m-%d","%m/%d/%Y","%Y%m%d"):
  try:return dt.datetime.strptime(v,fmt).date()
  except ValueError:pass
 raise ValueError("UNKNOWN_DATE_FORMAT")
def mean(x):return math.fsum(x)/len(x)
def quant(v,p):
 x=sorted(v);a=(len(x)-1)*p;i=int(a);return x[i]+(x[min(i+1,len(x)-1)]-x[i])*(a-i)
def load(p):
 raw=p.read_bytes()
 if len(raw)!=3055917 or hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError("SOURCE_IDENTITY_HOLD")
 reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
 if not(reader.fieldnames and len(reader.fieldnames)==206 and len(set(reader.fieldnames))==206 and "date" in reader.fieldnames and set(FIELDS)<=set(reader.fieldnames)):raise ValueError("SCHEMA_HOLD")
 data={};seen=set()
 for row in reader:
  if None in row or any(v is None for v in row.values()):raise ValueError("ROW_SCHEMA_HOLD")
  d=parse_date(row["date"].strip());k=d.year*100+d.month
  if d>dt.date(2021,6,23) or k in seen:raise ValueError("DATE_IDENTITY_HOLD")
  seen.add(k)
  if not 200001<=k<=201912:continue
  if any(row[f].strip().lower() in ("","na","nan",".") for f in FIELDS):raise ValueError("MISSING_COMMON_HOLD")
  v=tuple(float(row[f]) for f in FIELDS)
  if not all(math.isfinite(a) for a in v):raise ValueError("FINITE_HOLD")
  data[k]=v
 if sorted(data)!=dates(200001,201912):raise ValueError("COMMON_MONTHS_INCOMPLETE")
 return data
ZERO=(0.,0.,0.)
def one(j):return tuple(float(i==j) for i in range(3))
def choose(history):
 if len(history)!=12:raise ValueError("INCOMPLETE_HISTORY")
 m=[mean([r[j] for r in history]) for j in range(3)]
 j=min(range(3),key=lambda j:(-m[j],j))
 return one(j) if m[j]>0 else ZERO
def make_arms(panel,start):
 if start<14 or start>=len(panel):raise ValueError("INVALID_START")
 out={k:[] for k in ARMS};prev={k:ZERO for k in ARMS};now=dict(prev);n=len(panel)-start
 for idx in range(start,len(panel)):
  t=idx-start
  for name,step in zip(ARMS[:3],SIZES):
   if t%step==0:now[name]=choose(panel[idx-14:idx-2])
  now.update(dict(zip(ARMS[3:],[(1/3,)*3,ZERO]+[one(j) for j in range(3)])))
  for name in ARMS:
   w=now[name];turn=math.fsum(abs(a-b) for a,b in zip(w,prev[name]))
   if t==n-1:turn+=sum(w) # terminal liquidation charged in last target month
   gross=math.fsum(a*b for a,b in zip(w,panel[idx]))
   out[name].append((w,turn,gross))
   prev[name]=w
 return out
def summary(path,decisions):
 weights=[r[0] for r in path];turn=[r[1] for r in path];gross=[r[2] for r in path];n=len(path)
 switches=sum(a!=b for a,b in zip(weights,weights[1:]))
 runs=1+switches
 return {"months":n,"decision_slots":decisions,"target_month_counts":{k:sum(w==one(j) for w in weights) for j,k in enumerate(FIELDS)}|{"cash":sum(w==ZERO for w in weights),"equal":sum(w==(1/3,)*3 for w in weights)},"internal_target_changes":switches,"calendar_target_runs":runs,"mean_calendar_labels_per_run":n/runs,"total_target_L1":math.fsum(turn),"gross_mean_native":mean(gross),"gross_sum_native":math.fsum(gross),"conditional_cost":{str(c):{"total_deduction_native":c*math.fsum(turn),"net_mean_native":mean([g-c*d for g,d in zip(gross,turn)]),"net_sum_native":math.fsum(g-c*d for g,d in zip(gross,turn))} for c in COSTS}}
def compare(paths):
 n=len(paths["MONTH"]); rng=random.Random(202612280609);boot=[]
 for _ in range(2000):
  x=[]
  while len(x)<n:
   k=rng.randrange(n);x.extend((k+j)%n for j in range(12))
  boot.append(x[:n])
 out={}
 for name in ("QUARTER","HALF","EQUAL","CASH")+FIELDS:
  out[name+"_minus_MONTH"]={}
  for c in COSTS:
   dd=[g-c*t-(g0-c*t0) for (_,t,g),(_,t0,g0) in zip(paths[name],paths["MONTH"])]
   m=mean(dd);b=[mean([dd[j] for j in ix]) for ix in boot]
   out[name+"_minus_MONTH"][str(c)]={"mean_difference_native":m,"paired_block95_native":[quant(b,.025),quant(b,.975)]}
 return out
def control():
 assert choose([(1.,1.,0.)]*12)==one(0)
 assert choose([(-1.,0.,-2.)]*12)==ZERO
 x=[(1.,0.,0.)]*14+[(0.,100.,0.)]*3
 p=make_arms(x,14)
 assert p["MONTH"][0]==(one(0),1.,0.) and p["MONTH"][-1][0]==one(0)
 assert math.fsum(r[1] for r in p["EQUAL"])==2.
 assert math.fsum(r[1] for r in p["CASH"])==0.
 # t-1 and t-2 cannot change target at t; changing later return only changes outcome
 y=x.copy();y[12]=(0.,999.,0.);y[13]=(0.,999.,0.)
 assert make_arms(y,14)["MONTH"][0][0]==p["MONTH"][0][0]
 return {"checks":6,"raw_reads":0}
def run(path):
 begin=time.perf_counter();cpu=time.process_time()
 data=load(path);panel=[data[d] for d in dates(200001,201912)];start=24
 paths=make_arms(panel,start);n=len(paths["MONTH"])
 if n!=216:raise ValueError("COUNT_HOLD")
 a={k:summary(v,216//SIZES[i] if i<3 else 1) for i,(k,v) in enumerate(paths.items())}
 return {"status":"ACTUAL_RESEARCH_ONLY_HISTORICAL_CADENCE","source_sha256":SHA,"coverage_common":240,"score_window":[200201,201912],"score_months":216,"arms":a,"comparisons":compare(paths),"raw_rows_public":0,"unit_status":"native; cost conversion conditional only if source unit is percent","formal_oos":False,"esa":False,"real_orders":0,"resource":{"wall_sec":time.perf_counter()-begin,"cpu_sec":time.process_time()-cpu,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}}
if __name__=="__main__":
 try:
  if sys.argv[1:]==["--control"]: print(json.dumps(control(),sort_keys=True))
  elif len(sys.argv)==3 and sys.argv[1]=="--execute":print(json.dumps(run(Path(sys.argv[2])),sort_keys=True,allow_nan=False))
  else:raise ValueError("EXPLICIT_MODE_REQUIRED")
 except (OSError,ValueError,UnicodeError,csv.Error) as e:
  print(json.dumps({"status":"HOLD","class":type(e).__name__}));sys.exit(1)
