"""Published 2021 factor summary, no raw distribution or input to model."""
import csv,io,sys,json,hashlib,datetime as dt,math,statistics,random,re
from pathlib import Path
FIELDS=("BMdec","Mom12m","GP")
WINDOWS=(("early",200001,201312),("late",201401,201912))
COST_NATIVE=(0,.10,.25,.50)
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
 raw=p.read_bytes();assert len(raw)==3055917
 reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
 assert reader.fieldnames and len(reader.fieldnames)==206 and len(set(reader.fieldnames))==206 and "date" in reader.fieldnames and set(FIELDS)<=set(reader.fieldnames)
 data={};seen=set();missing=0
 for row in reader:
  assert None not in row and not any(v is None for v in row.values())
  d=parse_date(row["date"].strip());assert d<=dt.date(2021,6,23);k=d.year*100+d.month;assert k not in seen;seen.add(k)
  if not (200001<=k<=201912):continue
  if any(row[f].strip().lower() in ("","na","nan",".") for f in FIELDS):missing+=1;continue
  v=tuple(float(row[f]) for f in FIELDS);assert all(math.isfinite(a) for a in v)
  data[k]=v+(mean(v),0.)
 assert len(seen)>0
 if list(sorted(data))!=dates(200001,201912):raise ValueError("COMMON_MONTHS_INCOMPLETE")
 return raw,data,seen,missing
def calc(data):
 out=[]
 for j,(label,a,b) in enumerate(WINDOWS):
  cols=list(zip(*(data[d] for d in dates(a,b))));n=len(cols[0]);rng=random.Random(2026122803+j);boot=[[] for _ in cols]
  for rep in range(2000):
   i=[]
   while len(i)<n:
    start=rng.randrange(n);i.extend((start+k)%n for k in range(12))
   i=i[:n]
   for k,col in enumerate(cols):boot[k].append(mean([col[h] for h in i]))
  arms={}
  for k,(name,col) in enumerate(zip(FIELDS+("EqualThree","Cash"),cols)):
   mu=mean(col);sd=statistics.stdev(col);ci=[quant(boot[k],.025),quant(boot[k],.975)]
   arms[name]={"mean_native":mu,"sd_native":sd,"zero_fraction":sum(x==0 for x in col)/n,"positive_fraction":sum(x>0 for x in col)/n,"naive_iid_t_descriptive":mu/(sd/math.sqrt(n)) if sd else None,"bootstrap_mean95_native":ci,"conditional_unit_percent_monthly_cost_sensitivity_native":{str(c):mu-(0 if name=="Cash" else c) for c in COST_NATIVE}}
  out.append({"window":label,"start":a,"end":b,"months":n,"arms":arms,"pair_correlations":{f"{FIELDS[k]}_{FIELDS[l]}":statistics.correlation(cols[k],cols[l]) for k,l in ((0,1),(0,2),(1,2))}})
 return out
if __name__=="__main__":
 raw,data,seen,missing=load(Path(sys.argv[1]))
 print(json.dumps(dict(status="ACTUAL_FEDS_2021_AUTHOR_PUBLISHED_AGGREGATE_DESCRIPTION",source_bytes=len(raw),source_sha256=hashlib.sha256(raw).hexdigest(),coverage_all_month_keys=[min(seen),max(seen),len(seen)],selected_common_months=len(data),missing_selected=missing,windows=calc(data),earlier_unit_status="exact 2021 dictionary does not explicitly specify; current author data card percentages, any percent-to-bp conversion conditional only",raw_rows_public=0,real_orders=0,esa=False,formal_oos=False),indent=2,sort_keys=True,allow_nan=False))
