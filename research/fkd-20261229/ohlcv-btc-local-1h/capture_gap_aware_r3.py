#!/usr/bin/env python3
"""Owner-local private bounded official Binance Vision capture; never print prices or derived values."""
import calendar,csv,datetime as dt,hashlib,io,json,os,pathlib,re,ssl,sys,time,urllib.request,zipfile
from decimal import Decimal as D
UTC=dt.timezone.utc
H=3600000
BASE="https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1h/"
SLOTS=[(y,m) for y in range(2020,2023) for m in range(1,13) if (y,m)>=(2020,3)]
def sha(x):return hashlib.sha256(x).hexdigest()
def stem(y,m):return f"BTCUSDT-1h-{y:04d}-{m:02d}.zip"
def check(b,c,name,y,m):
 if re.fullmatch(rb"([0-9a-fA-F]{64})[ \t]+\*?"+re.escape(name.encode())+rb"\r?\n?",c) is None:raise ValueError("CHECKSUM_FORMAT")
 if c[:64].decode().lower()!=sha(b):raise ValueError("CHECKSUM_MISMATCH")
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  fs=z.infolist()
  if len(fs)!=1 or fs[0].filename!=name[:-4]+".csv" or fs[0].file_size>500000 or z.testzip()!=None:raise ValueError("ZIP_CONTRACT")
  rows=list(csv.reader(io.StringIO(z.read(fs[0]).decode("ascii"))))
 n=calendar.monthrange(y,m)[1]*24;start=int(dt.datetime(y,m,1,tzinfo=UTC).timestamp())*1000
 if not 0<len(rows)<=n:raise ValueError("MONTH_COVERAGE")
 out=[];prev=None
 for i,r in enumerate(rows):
  if len(r)!=12 or not re.fullmatch(r"\d{13}",r[0]) or not re.fullmatch(r"\d{13}",r[6]) or not re.fullmatch(r"\d+",r[8]):raise ValueError("ROW_SHAPE")
  a=int(r[0]);end=int(r[6]);v=tuple(D(r[j]) for j in (1,2,3,4,5,7,9,10))
  o,hi,lo,cl,vol,qv,tb,tq=v
  if not start<=a<start+n*H or (a-start)%H or prev is not None and a<=prev or not all(z.is_finite() for z in v) or min(o,hi,lo,cl)<=0 or not lo<=min(o,cl)<=max(o,cl)<=hi or not 0<=tb<=vol or not 0<=tq<=qv:raise ValueError("UTC_OR_OHLC")
  prev=a
  if end!=a+H-1:continue
  out.append((a,*v,int(r[8])))
 return out
def agg(rows):
 buckets={}
 for r in rows:buckets.setdefault(r[0]//(4*H)*(4*H),[]).append(r)
 for t,z in sorted(buckets.items()):
  if len(z)!=4 or [q[0] for q in z]!=[t+j*H for j in range(4)]:continue
  a,b,c,d=z
  z=(a,b,c,d)
  yield (a[0],a[1],max(q[2] for q in z),min(q[3] for q in z),d[4],sum(q[5] for q in z),a[0]+4*H-1,sum(q[6] for q in z),sum(q[9] for q in z),sum(q[7] for q in z),sum(q[8] for q in z),0)
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):raise ValueError("REDIRECT")
def main(p,mode):
 os.umask(0o077)
 if mode not in ("requalify","resume"):raise ValueError("MODE")
 raw=p/"raw";raw.mkdir(mode=0o700,exist_ok=True)
 journal=p/"requests.private.jsonl";notes=p/"sources.private.jsonl";last=None;get_count=0
 session=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
 def log(path,obj):
  with path.open("a",encoding="ascii") as f:f.write(json.dumps(obj,separators=(",",":"))+"\n");f.flush();os.fsync(f.fileno())
 def get(name,limit):
  nonlocal last,get_count
  if get_count>=72:raise ValueError("REQUEST_LIMIT")
  if last is not None:time.sleep(max(0,1.1-(time.monotonic()-last)))
  last=time.monotonic();get_count+=1
  log(journal,{"name":name,"attempt_utc":dt.datetime.now(UTC).isoformat()})
  with session.open(urllib.request.Request(BASE+name,method="GET"),timeout=25) as r:
   if r.status!=200 or r.geturl()!=BASE+name or r.headers.get("Content-Encoding","identity")!="identity":raise ValueError("HTTP_IDENTITY")
   b=r.read(limit+1);n=r.headers.get("Content-Length")
   if len(b)>limit or n is not None and (not n.isdigit() or int(n)!=len(b)):raise ValueError("SIZE")
   log(journal,{"name":name,"http":200,"bytes":len(b),"sha256":sha(b),"etag":r.headers.get("ETag"),"last_modified":r.headers.get("Last-Modified")})
   return b
 def create(path,b):
  with path.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
  if path.read_bytes()!=b:raise ValueError("READBACK")
 prior=set()
 if notes.exists():
  for line in notes.read_text().splitlines():prior.add(json.loads(line)["slot"])
 # Never auto-retry partially attempted/failed old requests. Existing verified pilot is reused and checked.
 if journal.exists():
  attempted={json.loads(line)["name"].split(".zip")[0]+".zip" for line in journal.read_text().splitlines()}
  if attempted-prior and not (mode=="requalify" and attempted-prior=={stem(*SLOTS[0])}):raise ValueError("UNRESOLVED_PRIOR_ATTEMPT")
 if mode=="requalify" and prior:raise ValueError("PILOT_EXISTS")
 slots=SLOTS[:1] if mode=="requalify" else SLOTS
 if mode=="resume" and stem(*SLOTS[0]) not in prior:raise ValueError("PILOT_REQUIRED")
 n1=n4=expected1=expected4=0
 for y,m in slots:
  name=stem(y,m);a=raw/name;c=raw/(name+".CHECKSUM")
  if name in prior:
   rows=check(a.read_bytes(),c.read_bytes(),name,y,m)
  else:
   if mode=="requalify":
    if name!=stem(*SLOTS[0]) or not a.is_file() or not c.is_file():raise ValueError("PILOT_REQUIRED")
    b=a.read_bytes();checksum=c.read_bytes()
   else:
    if a.exists() or c.exists():raise ValueError("UNEXPECTED_SOURCE")
    b=get(name,128000);checksum=get(name+".CHECKSUM",512)
    create(a,b);create(c,checksum)
   rows=check(b,checksum,name,y,m)
   log(notes,{"slot":name,"zip_bytes":len(b),"zip_sha256":sha(b),"checksum_verified":True,"rows":len(rows)})
  expected1+=calendar.monthrange(y,m)[1]*24;expected4+=calendar.monthrange(y,m)[1]*6
  n1+=len(rows);z=list(agg(rows));n4+=len(z)
  dest=p/(name.replace("1h","4h")[:-4]+".private.csv")
  if not dest.exists():
   with dest.open("x",encoding="ascii",newline="") as f:csv.writer(f).writerows(z)
  else:
   with dest.open("r",encoding="ascii",newline="") as f:
    if list(csv.reader(f))!=[[str(x) for x in r] for r in z]:raise ValueError("LOCAL_AGGREGATE_READBACK")
 print(json.dumps({"status":"PASS_PRIVATE_CAPTURE","source":"Binance Vision official spot BTCUSDT 1h","mode":mode,"verified_months":len(slots),"requests_new":get_count,"valid_hours":n1,"missing_hours":expected1-n1,"complete_four_hour_buckets":n4,"incomplete_four_hour_buckets":expected4-n4,"raw_values_displayed":0,"economic_values_displayed":0,"derived_hashes_displayed":0,"archive_scope":"source identity and technical coverage only"}))
if __name__=="__main__":
 try:main(pathlib.Path(sys.argv[1]),sys.argv[2])
 except Exception as e:
  # Never reveal exception detail from raw numeric cells or response bodies; keep scope stopped without retry.
  print(json.dumps({"status":"HOLD_CAPTURE","error_type":type(e).__name__,"reason":str(e) if type(e) is ValueError and str(e) in {"CHECKSUM_FORMAT","CHECKSUM_MISMATCH","ZIP_CONTRACT","MONTH_COVERAGE","ROW_SHAPE","UTC_OR_OHLC","BUCKET","BUCKET_CLOCK","REDIRECT","MODE","REQUEST_LIMIT","HTTP_IDENTITY","SIZE","READBACK","UNRESOLVED_PRIOR_ATTEMPT","PILOT_EXISTS","PILOT_REQUIRED","UNEXPECTED_SOURCE","LOCAL_AGGREGATE_READBACK"} else "OTHER","raw_values_displayed":0,"economic_values_displayed":0}))
  raise SystemExit(1)
