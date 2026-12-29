#!/usr/bin/env python3
import csv,datetime as dt,hashlib,io,json,pathlib,re,sys,urllib.request,zipfile
from fractions import Fraction
NAME="6_Portfolios_ME_Prior_1_0_CSV.zip"
URL="https://mba.tuck.dartmouth.edu/pages/faculty/Ken.french/ftp_202412/"+NAME
SIZE=117230;ETAG='"32ecf8e34bcbdb1:0"'
WINDOW={"DEV":(199307,200806),"OBS":(200907,202406)}
EXPECTED=("small loprior","me1 prior2","small hiprior","big loprior","me2 prior2","big hiprior")
def sha(b):return hashlib.sha256(b).hexdigest()
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):raise ValueError("REDIRECT")
def months(a,b):
 y,m=divmod(a,100);out=[]
 while y*100+m<=b:
  out.append(y*100+m);m+=1
  if m==13:y+=1;m=1
 return out
def capture(p):
 d=p/NAME
 if d.exists():raise ValueError("EXISTS")
 req=urllib.request.Request(URL,headers={"Accept-Encoding":"identity","User-Agent":"DF-FR private academic research"})
 with urllib.request.build_opener(NoRedirect).open(req,timeout=30) as r:
  if r.status!=200 or r.geturl()!=URL or r.headers.get("ETag")!=ETAG or r.headers.get("Content-Encoding","identity")!="identity":raise ValueError("HTTP_CONTRACT")
  b=r.read(SIZE+1)
  if len(b)!=SIZE:raise ValueError("SIZE_CONTRACT")
  with d.open("xb") as f:f.write(b)
  d.chmod(0o600)
  z={"url":URL,"http":r.status,"sha256":sha(b),"bytes":len(b),"etag":ETAG,"last_modified":r.headers.get("Last-Modified"),"capture_utc":dt.datetime.now(dt.timezone.utc).isoformat()}
  (p/"source.json").write_text(json.dumps(z,indent=2)+"\n")
  return z
def read(p,phase=None):
 b=(p/NAME).read_bytes();src=json.loads((p/"source.json").read_text())
 if len(b)!=SIZE or sha(b)!=src["sha256"] or src["etag"]!=ETAG:raise ValueError("IDENTITY")
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  m=z.infolist()
  if len(m)!=1 or m[0].filename.casefold()!="6_portfolios_me_prior_1_0.csv" or m[0].file_size>2_000_000 or z.testzip() is not None:raise ValueError("ZIP")
  lines=z.read(m[0]).decode("ascii").splitlines();member=m[0].filename
 indexes=[i for i,line in enumerate(lines) if re.fullmatch(r"\s*(?:Average Value Weighted Returns|Value Weight Average Returns)\s*--\s*Monthly\s*",line,re.I)]
 if len(indexes)!=1:raise ValueError("VW_SECTION")
 idx=indexes[0];preamble=" ".join(lines[:idx]);header=next(csv.reader([lines[idx+1]]))
 if "202412" not in preamble:raise ValueError("VINTAGE")
 cols=tuple(" ".join(s.strip().lower().split()) for s in header[1:])
 if len(header)!=7 or header[0].strip() or cols!=EXPECTED:raise ValueError("HEADER")
 labels=[];values={}
 for line in lines[idx+2:]:
  if not line.strip():break
  row=next(csv.reader([line]))
  if len(row)!=7 or not re.fullmatch(r"\s*\d{6}\s*",row[0]):raise ValueError("ROW_SCHEMA")
  t=int(row[0]);labels.append(t)
  if phase and WINDOW[phase][0]<=t<=WINDOW[phase][1]:
   if not all(re.fullmatch(r"[+-]?\d+\.\d{2}",s.strip()) for s in row[1:]):raise ValueError("DECIMAL")
   x=tuple(Fraction(v.strip()) for v in row[1:])
   if any(v in (Fraction("-99.99"),Fraction("-999")) for v in x):raise ValueError("MISSING")
   values[t]=x
 if labels!=months(192602,202412):raise ValueError("LABELS")
 meta={"member":member,"columns":list(cols),"first":labels[0],"last":labels[-1],"count":len(labels),"vintage":"202412","producer":next((s.strip() for s in lines[:idx] if "202412" in s),""),"unit_explicit_percent":bool(re.search(r"returns.{0,20}percent|percent.{0,20}returns|% returns",preamble,re.I)),"coverage_sha256":sha(json.dumps([t for t in labels if any(a<=t<=b for a,b in WINDOW.values())]).encode())}
 if phase and list(values)!=months(*WINDOW[phase]):raise ValueError("WINDOW")
 return meta,values
def calc(values):
 ids=("SL","SM","SH","BL","BM","BH","EW6","CASH0")
 means=lambda xs:sum(xs,Fraction())/len(xs)
 seq={k:[] for k in ids}; seq.update({"LOW_MINUS_HIGH":[],"SL_MINUS_SH":[],"BL_MINUS_BH":[],"LOW_MINUS_EW6":[]})
 for v in values.values():
  for k,x in zip(ids[:6],v):seq[k].append(x)
  ew=means(v);low=(v[0]+v[3])/2;hi=(v[2]+v[5])/2
  seq["EW6"].append(ew);seq["CASH0"].append(Fraction(0))
  seq["LOW_MINUS_HIGH"].append(low-hi);seq["SL_MINUS_SH"].append(v[0]-v[2]);seq["BL_MINUS_BH"].append(v[3]-v[5]);seq["LOW_MINUS_EW6"].append(low-ew)
 def s(x):return str(x.numerator)+"/"+str(x.denominator)
 return {"months":len(values),"source_unit_only":True,"means_exact":{k:s(means(z)) for k,z in seq.items()},"positive_counts":{k:sum(x>0 for x in z) for k,z in seq.items()},"negative_counts":{k:sum(x<0 for x in z) for k,z in seq.items()},"arithmetic_rank_all_fixed_arms":sorted(ids,key=lambda k:(-means(seq[k]),k))}
if __name__=="__main__":
 p=pathlib.Path(sys.argv[1]);mode=sys.argv[2]
 if mode=="capture":r=capture(p)
 elif mode=="metadata":r=read(p)[0]
 elif mode in ("DEV","OBS"):
  if mode=="OBS":
   dev=p/"DEV.json"
   if len(sys.argv)!=4 or not dev.is_file() or sha(dev.read_bytes())!=sys.argv[3]:raise ValueError("DEV_SEAL")
  out=p/(mode+".json")
  if out.exists():raise ValueError("ALREADY_SCORED")
  r=calc(read(p,mode)[1]);r["phase"]=mode
  with out.open("x",encoding="utf-8") as f:f.write(json.dumps(r,indent=2)+"\n")
  r["file_sha256"]=sha(out.read_bytes())
 else:raise ValueError("MODE")
 print(json.dumps(r,indent=2))
