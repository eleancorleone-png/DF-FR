"""EBR11/HMA07 descriptive stability of selection in the fixed 2021 author factor file."""
import csv,io,sys,json,hashlib,datetime as dt,math,random,statistics,time,resource
from pathlib import Path
SHA="4a4bcdf5694c254b2c372d9694a28a8581103a0dcdf10fc36b60231edee8984d"
COSTS=(0.,.25)
def dates(a,b):
 y,m=divmod(a,100);out=[]
 while 100*y+m<=b:
  out.append(100*y+m);m+=1
  if m==13:y+=1;m=1
 return out
def date(v):
 for fmt in ("%Y-%m-%d","%m/%d/%Y","%Y%m%d"):
  try:return dt.datetime.strptime(v,fmt).date()
  except ValueError:pass
 raise ValueError("DATE_FORMAT")
def mean(v):return math.fsum(v)/len(v)
def quant(v,p):
 s=sorted(v);a=(len(s)-1)*p;i=int(a);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(a-i)
def load(path):
 raw=path.read_bytes()
 if len(raw)!=3055917 or hashlib.sha256(raw).hexdigest()!=SHA:raise ValueError("IDENTITY")
 rdr=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
 if not(rdr.fieldnames and len(rdr.fieldnames)==206 and len(set(rdr.fieldnames))==206 and "date" in rdr.fieldnames):raise ValueError("SCHEMA")
 fields=[f for f in rdr.fieldnames if f!="date"];data={};seen=set()
 for r in rdr:
  if None in r or any(v is None for v in r.values()):raise ValueError("ROW")
  d=date(r["date"].strip());k=d.year*100+d.month
  if d>dt.date(2021,6,23) or k in seen:raise ValueError("DATE_IDENTITY")
  seen.add(k)
  if not 200001<=k<=201912:continue
  vals=[]
  for f in fields:
   s=r[f].strip()
   if s.lower() in ("","na","nan","."):vals.append(None)
   else:
    x=float(s)
    if not math.isfinite(x):raise ValueError("NONFINITE")
    vals.append(x)
  data[k]=vals
 if sorted(data)!=dates(200001,201912):raise ValueError("MONTH_COVERAGE")
 return fields,[data[k] for k in dates(200001,201912)]
def family(fields,panel):
 dev=panel[:120];later=panel[120:];meta=[];rows=[]
 for j,f in enumerate(fields):
  d=[x[j] for x in dev];l=[x[j] for x in later]
  dm=d.count(None);lm=l.count(None)
  complete=dm==lm==0;reason="INCOMPLETE"
  if complete:
   sd=statistics.stdev(d)
   if sd>0:
    reason="INCLUDED";rows.append((j,d,l,mean(d),mean(l),sd/math.sqrt(120)))
   else:reason="ZERO_DEVELOPMENT_VARIANCE"
  meta.append({"column":f,"missing_dev":dm,"missing_later":lm,"eligibility":reason})
 return meta,rows
def bootstrap(rows,seed=202612281107,B=2000):
 # centered joint month vectors, circular 12-month blocks; fixed original SE denominator.
 # Cache block sums for all factors, then same 10 starts per draw.
 blocks=[]
 for k in range(120):
  blocks.append([math.fsum(d[(k+h)%120]-mu for h in range(12))/(120*se) for _,d,_,mu,_,se in rows])
 rng=random.Random(seed);mx=[]
 for _ in range(B):
  draw=[blocks[rng.randrange(120)] for _ in range(10)]
  mx.append(max(math.fsum(v) for v in zip(*draw)))
 return mx
def group(rows,selected):
 chosen=set(selected)
 def sub(index):
  return {"n":len(index),"later_positive_gross":sum(rows[i][4]>0 for i in index),"later_positive_conditional_25bp":sum(rows[i][4]>.25 for i in index),"later_mean_of_factor_means_native":mean([rows[i][4] for i in index]) if index else None}
 return {"selected":sub(sorted(chosen)),"not_selected":sub([i for i in range(len(rows)) if i not in chosen])}
def calculate(fields,panel):
 meta,rows=family(fields,panel)
 if len(rows)<2:raise ValueError("INSUFFICIENT_FAMILY")
 mx=bootstrap(rows);crit=quant(mx,.95);stats={}
 for cost in COSTS:
  t=[(r[3]-cost)/r[5] for r in rows]
  sets={"POSITIVE_MEAN":[i for i,x in enumerate(t) if x>0],"NAIVE_T":[i for i,x in enumerate(t) if x>1.96],"BLOCK_MAXT":[i for i,x in enumerate(t) if x>crit]}
  stats[str(cost)]={k:group(rows,ix) for k,ix in sets.items()}
  a=set(sets["NAIVE_T"]);b=set(sets["BLOCK_MAXT"]);g=set(sets["POSITIVE_MEAN"])
  stats[str(cost)]["intersections"]={"naive_maxT":len(a&b),"naive_only_vs_maxT":len(a-b),"maxT_only_vs_naive":len(b-a),"positive_mean_only_vs_naive":len(g-a),"positive_mean_only_vs_maxT":len(g-b)}
 return {"columns":len(fields),"dev_months":120,"later_months":120,"eligible":len(rows),"column_missingness":meta,"missing_cells_dev":sum(x["missing_dev"] for x in meta),"missing_cells_later":sum(x["missing_later"] for x in meta),"complete_columns":sum(x["missing_dev"]==x["missing_later"]==0 for x in meta),"maxT_fixed_se": {"critical95":crit,"draws":len(mx),"seed":202612281107,"block_months":12,"distribution_quantiles":[quant(mx,p) for p in (.025,.5,.95,.975)]},"full_family_later_positive_gross":sum(r[4]>0 for r in rows),"full_family_later_positive_conditional25":sum(r[4]>.25 for r in rows),"selection":stats}
def control():
 f=["a","b","c"];p=[[float(i%7),-float(i%5),2.] for i in range(240)]
 p[0][1]=None
 meta,rows=family(f,p)
 assert len(rows)==1 and meta[1]["missing_dev"]==1 and meta[2]["eligibility"]=="ZERO_DEVELOPMENT_VARIANCE"
 q=bootstrap(rows,seed=9,B=3);assert len(q)==3 and all(math.isfinite(x) for x in q)
 assert group(rows,[])["not_selected"]["n"]==1 and group(rows,[0])["selected"]["n"]==1
 assert abs(quant([0.,1.],.95)-.95)<1e-12
 return {"checks":4,"raw_reads":0}
def run(path):
 a=time.perf_counter();b=time.process_time();fields,panel=load(path);r=calculate(fields,panel)
 r.update({"status":"ACTUAL_HISTORICAL_SELECTION_STABILITY_DESCRIPTION","source_sha256":SHA,"source_bytes":3055917,"unit":"native; .25 deduction conditional on unit percent","raw_rows_public":0,"formal_oos":False,"esa":False,"real_orders":0,"resource":{"wall_sec":time.perf_counter()-a,"cpu_sec":time.process_time()-b,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}})
 return r
if __name__=="__main__":
 try:
  if sys.argv[1:]==["--control"]:print(json.dumps(control(),sort_keys=True))
  elif len(sys.argv)==3 and sys.argv[1]=="--execute":print(json.dumps(run(Path(sys.argv[2])),sort_keys=True,allow_nan=False))
  else:raise ValueError("MODE")
 except (OSError,ValueError,UnicodeError,csv.Error) as e:
  print(json.dumps({"status":"HOLD","error_class":type(e).__name__}));sys.exit(1)
