"""EBR03 fixed-vintage scholarly summary statistics; raw data stays local."""
import csv,io,zipfile,sys,json,hashlib,datetime,math,statistics,random,re
from pathlib import Path
COSTS=(0,5,25,50)
NAMES=("Mkt-RF","SMB","HML","FixedHalfSMBHalfHML","Cash")
WIN=(("pre_publication",196307,199212),("post_publication_early",199301,200812),("post_publication_late",200901,202407))
def months(a,b):
 y,m=divmod(a,100);out=[]
 while 100*y+m<=b:
  out.append(y*100+m);m+=1
  if m==13:y+=1;m=1
 return out
def q(v,p):
 z=sorted(v);a=(len(z)-1)*p;i=int(a);return z[i]+(z[min(i+1,len(z)-1)]-z[i])*(a-i)
def mean(x):return math.fsum(x)/len(x)
def read(p):
 raw=p.read_bytes();assert len(raw)<=2000000
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  fs=[i for i in z.infolist() if not i.is_dir()]
  assert len(fs)==1 and fs[0].file_size<=2000000 and not fs[0].filename.startswith(("/","\\")) and ".." not in fs[0].filename.replace("\\","/").split("/") and fs[0].filename.lower().endswith(".csv")
  t=z.read(fs[0]).decode("utf-8-sig",errors="strict")
 header_count=0;data={}
 for r in csv.reader(io.StringIO(t)):
  r=[x.strip() for x in r]
  if r==["","Mkt-RF","SMB","HML","RF"]:
   header_count+=1;assert header_count<=2;continue
  if not header_count:continue
  if not r or not re.fullmatch(r"[0-9]{6}",r[0]): continue
  assert header_count==1, 'MONTHLY_ROW_AFTER_ANNUAL_HEADER'
  assert len(r)==5
  key=int(r[0]);assert key%100 in range(1,13) and key<=202407 and key not in data
  vals=[float(x) for x in r[1:]]
  assert all(math.isfinite(x) and x not in (-99.99,-999,-999.99) for x in vals)
  # Source monthly percentage units -> basis points; fixed long-short spreads and cash excess reference.
  m,s,h,rf=[x*100 for x in vals];data[key]=(m,s,h,(s+h)/2,0.0)
 assert header_count in (1,2) and data and max(data)==202407 and min(data)<=196307
 assert list(data)==months(min(data),max(data))
 return raw,data
def summarize(data):
 summaries=[]
 for j,(name,a,b) in enumerate(WIN):
  dates=months(a,b);arr=[data[d] for d in dates];n=len(arr)
  cols=list(zip(*arr));rng=random.Random(20261228+j);boot=[[] for _ in range(6)]
  for _ in range(2000):
   ix=[]
   while len(ix)<n:
    k=rng.randrange(n);ix.extend((k+i)%n for i in range(12))
   ix=ix[:n];v=[mean([c[i] for i in ix]) for c in cols]
   for k,x in enumerate(v+[v[3]-v[0]]):boot[k].append(x)
  out={}
  for k,(label,col) in enumerate(zip(NAMES,cols)):
   bci=[q(boot[k],.025),q(boot[k],.975)]
   out[label]={"mean_bp":mean(col),"sample_sd_bp":statistics.stdev(col),"positive_month_fraction":sum(x>0 for x in col)/n,"bootstrap_mean95_bp":bci,"cost_sensitivity_mean_bp":{str(c):(mean(col)-(0 if label=="Cash" else c)) for c in COSTS},"cost_sensitivity_mean95_bp":{str(c):[v-(0 if label=="Cash" else c) for v in bci] for c in COSTS}}
  summaries.append({"window":name,"start":a,"end":b,"months":n,"arms":out,"smb_hml_corr":statistics.correlation(cols[1],cols[2]),"equal_mix_minus_market_mean_bp":mean(cols[3])-mean(cols[0]),"equal_mix_minus_market_bootstrap95_bp":[q(boot[5],.025),q(boot[5],.975)]})
 return summaries
if __name__=="__main__":
 p=Path(sys.argv[1]);raw,data=read(p)
 r={"status":"ACTUAL_DESCRIPTIVE_FIXED_HISTORICAL_BENCHMARK","source_sha256":hashlib.sha256(raw).hexdigest(),"source_bytes":len(raw),"monthly_coverage":[min(data),max(data),len(data)],"raw_rows_public":0,"actual_orders":0,"strategy_oos":False,"esa":False,"research_only":True,"first_known_underlying":"UNKNOWN","windows":summarize(data),"scope":"Published factor portfolio monthly return summaries; hypothetical monthly bp deductions, not executable NAV, no real cost/turnover or signal timing proof."}
 print(json.dumps(r,sort_keys=True,indent=2,allow_nan=False))
