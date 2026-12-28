"""Research-only international Fama-French factor aggregate description."""
import csv,hashlib,io,json,math,re,random,statistics,sys,time,resource,urllib.request,urllib.error,zipfile
BASE="https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
FILES=(
 ("EUROPE","HML","Europe_3_Factors_CSV.zip",5000,"22:41:27",'"9ddebeef1b81dd1:0"'),
 ("EUROPE","WML","Europe_Mom_Factor_CSV.zip",2257,"22:41:29",'"b1dd1f01b81dd1:0"'),
 ("JAPAN","HML","Japan_3_Factors_CSV.zip",5095,"22:41:32",'"7f5d85f21b81dd1:0"'),
 ("JAPAN","WML","Japan_Mom_Factor_CSV.zip",2260,"22:41:34",'"badb86f31b81dd1:0"'),
 ("APAC_EX_JP","HML","Asia_Pacific_ex_Japan_3_Factors_CSV.zip",5103,"22:41:11",'"3dd318e61b81dd1:0"'),
 ("APAC_EX_JP","WML","Asia_Pacific_ex_Japan_MOM_Factor_CSV.zip",2280,"22:41:13",'"eb3e7e71b81dd1:0"'))
REGIONS=("EUROPE","JAPAN","APAC_EX_JP")
FAMILIES=("HML","WML")
def dates(a,b):
 y,m=divmod(a,100);o=[]
 while 100*y+m<=b:
  o.append(100*y+m);m+=1
  if m==13:y+=1;m=1
 return o
KEYS=dates(200001,201912)
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):return None
def fetch(f,op,receipt):
 region,kind,name,size,stamp,etag=f
 x={"name":name,"region":region,"factor":kind,"requested":True};receipt.append(x)
 try:
  with op.open(urllib.request.Request(BASE+name,method="GET"),timeout=30) as r:
   x.update({"http_status":r.status,"length":r.headers.get("Content-Length"),"last_modified":r.headers.get("Last-Modified"),"etag":r.headers.get("ETag"),"content_type":r.headers.get("Content-Type")})
   if r.status!=200 or r.geturl()!=BASE+name or x["length"]!=str(size) or x["last_modified"]!="Mon, 30 Nov 2026 "+stamp+" GMT" or x["etag"]!=etag or x["content_type"]!="application/x-zip-compressed":raise ValueError("METADATA_MISMATCH")
   raw=r.read(size+1)
 except urllib.error.HTTPError as e:
  x["http_status"]=e.code;raise ValueError("HTTP_HOLD")
 if len(raw)!=size:raise ValueError("BYTES_MISMATCH")
 x["zip_bytes"]=len(raw);x["zip_sha256"]=hashlib.sha256(raw).hexdigest()
 return raw
def parse(raw,kind):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  names=z.infolist()
  if len(names)!=1 or not re.fullmatch(r"[^/\\]+\.csv",names[0].filename,re.I) or names[0].file_size>200000:raise ValueError("ZIP_MEMBER_HOLD")
  content=z.read(names[0]);member=names[0].filename
 text=content.decode("utf-8-sig")
 header=None;idx=None;seen=[];out={};preamble=[];annual=False
 for row in csv.reader(io.StringIO(text)):
  row=[s.strip() for s in row]
  if not row or not any(row):continue
  label=row[0]
  if re.fullmatch(r"\d{6}",label):
   if header is None or annual:raise ValueError("MONTH_HEADER_OR_ORDER")
   m=int(label);y,mo=divmod(m,100)
   if not 1<=mo<=12 or m>202610 or (seen and m<=seen[-1]):raise ValueError("MONTH_DATE_HOLD")
   seen.append(m)
   if 200001<=m<=201912:
    if len(row)!=len(header):raise ValueError("MONTH_WIDTH")
    v=float(row[idx])
    if not math.isfinite(v) or v in (-99.99,-999.):raise ValueError("MISSING_COMMON")
    out[m]=v
  elif re.fullmatch(r"\d{4}",label):
   annual=True
   if int(label)>2025:raise ValueError("ANNUAL_DATE_HOLD")
  elif not seen:
   if kind=="HML" and [s.upper() for s in row]==["","MKT-RF","SMB","HML","RF"]:header=row;idx=3
   elif kind=="WML" and [s.upper() for s in row] in (["","WML"],["","MOM"]):header=row;idx=1
   else:preamble.append(" ".join(row).lower())
 if sorted(out)!=KEYS or not seen or seen[-1]>202610:raise ValueError("MONTH_COVERAGE_HOLD")
 p=" ".join(preamble)
 if re.search(r"\blocal currency\b|\bnon-us dollar\b|\beuros?\b|\byen\b",p):raise ValueError("CURRENCY_CONFLICT")
 unit="PERCENT" if re.search(r"\bpercent(?:age)?\b|\bpercents\b",p) else "DECIMAL" if re.search(r"\bdecimal(?:s)?\b",p) else "NATIVE_UNSPECIFIED"
 return out,{"member":member,"member_sha256":hashlib.sha256(content).hexdigest(),"member_bytes":len(content),"monthly_first":seen[0],"monthly_last":seen[-1],"monthly_rows":len(seen),"selected_common_months":len(out),"unit_header":unit}
def mean(x):return math.fsum(x)/len(x)
def quant(x,p):
 s=sorted(x);z=(len(s)-1)*p;i=int(z);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(z-i)
def calc(cols,seed):
 n=len(next(iter(cols.values())))
 if n!=120:raise ValueError("WINDOW_LENGTH")
 x=dict(cols)
 for r in REGIONS:x[r+"_MIX"]=[(.5*a+.5*b) for a,b in zip(x[r+"_HML"],x[r+"_WML"])]
 rng=random.Random(seed);boot={k:[] for k in x}
 for _ in range(2000):
  ix=[(s+j)%n for s in [rng.randrange(n) for i in range(10)] for j in range(12)]
  for k,v in x.items():boot[k].append(mean([v[i] for i in ix]))
 a={k:{"mean_native":mean(v),"negative_months":sum(y<0 for y in v),"zero_months":sum(y==0 for y in v),"positive_months":sum(y>0 for y in v),"sd_native":statistics.stdev(v),"block_mean95_native":[quant(boot[k],.025),quant(boot[k],.975)]} for k,v in x.items()}
 pairs={}
 for i,k in enumerate(x):
  for l in list(x)[i+1:]:
   if statistics.stdev(x[k])==0 or statistics.stdev(x[l])==0:raise ValueError("CONSTANT_SERIES_HOLD")
   pairs[k+"|"+l]={"corr":statistics.correlation(x[k],x[l]),"joint_negative_months":sum(a<0 and b<0 for a,b in zip(x[k],x[l])),"same_sign_months":sum((a>0 and b>0) or (a<0 and b<0) or a==b==0 for a,b in zip(x[k],x[l]))}
 allneg={k:sum(all(x[r+"_"+k][i]<0 for r in REGIONS) for i in range(n)) for k in ("HML","WML","MIX")}
 return {"months":n,"arms":a,"pairs":pairs,"three_region_joint_negative_months":allneg}
def fixture(kind):
 s=io.StringIO();w=csv.writer(s)
 w.writerow(["","Mkt-RF","SMB","HML","RF"] if kind=="HML" else ["","WML"])
 for i,d in enumerate(KEYS):w.writerow([d,0,0,i%7-3,0] if kind=="HML" else [d,i%7-3])
 b=io.BytesIO()
 with zipfile.ZipFile(b,"w") as z:z.writestr("fixture.csv",s.getvalue())
 return b.getvalue()
def control():
 h,meta=parse(fixture("HML"),"HML");w,_=parse(fixture("WML"),"WML")
 assert h==w and meta["selected_common_months"]==240
 assert dates(200001,200012)==[200001+i for i in range(12)]
 assert quant([0.,1.],.95)==.95
 return {"checks":3,"real_gets":0}
def run():
 start=time.perf_counter();cpu=time.process_time();receipts=[];data={}
 try:
  op=urllib.request.build_opener(NoRedirect())
  for f in FILES:
   raw=fetch(f,op,receipts);v,m=parse(raw,f[1]);receipts[-1].update(m);data[f[0]+"_"+f[1]]=v
  explicit={r["unit_header"] for r in receipts if r["unit_header"]!="NATIVE_UNSPECIFIED"}
  if len(explicit)>1:raise ValueError("UNIT_CONFLICT")
  out=[]
  for j in range(2):
   keys=KEYS[j*120:(j+1)*120];a=calc({k:[v[t] for t in keys] for k,v in data.items()},202612281200+j)
   a.update({"start":keys[0],"end":keys[-1]});out.append(a)
  return {"status":"ACTUAL_INTERNATIONAL_FACTOR_DESCRIPTIVE","receipts":receipts,"windows":out,"total_common_months":240,"source_unit":"native, no conversion; USD simple return per official methodology","raw_rows_public":0,"formal_oos":False,"real_orders":0,"esa":False,"resource":{"wall_sec":time.perf_counter()-start,"cpu_sec":time.process_time()-cpu,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}}
 except (OSError,ValueError,UnicodeError,csv.Error,zipfile.BadZipFile) as e:
  return {"status":"HOLD","error_class":type(e).__name__,"receipts":receipts,"windows":[],"raw_rows_public":0}
if __name__=="__main__":
 if sys.argv[1:]==["--control"]:print(json.dumps(control(),sort_keys=True))
 elif sys.argv[1:]==["--execute"]:
  r=run();print(json.dumps(r,sort_keys=True,allow_nan=False));sys.exit(0 if r["status"].startswith("ACTUAL") else 1)
 else:raise SystemExit("EXPLICIT_MODE_REQUIRED")
