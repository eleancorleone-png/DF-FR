#!/usr/bin/env python3
import csv, datetime as dt, hashlib, io, json, pathlib, re, sys, urllib.request, zipfile
from decimal import Decimal as D, localcontext
BASE="https://mba.tuck.dartmouth.edu/pages/faculty/Ken.french/ftp_202412/"
CONTRACT={
 "T": ("6_Portfolios_ME_DP_2x3_CSV.zip",71797,'"123cafdc4bcbdb1:0"'),
 "X": ("6_Portfolios_ME_DP_2x3_Wout_Div_CSV.zip",71749,'"14c2f6dc4bcbdb1:0"')
}
WINDOWS={"P1":(196407,199406),"P2":(199407,202406)}
EXPECTED=("small lodp","me1 dp2","small hidp","big lodp","me2 dp2","big hidp")
def sha(b):return hashlib.sha256(b).hexdigest()
def months(a,b):
 y,m=divmod(a,100); out=[]
 while y*100+m<=b:
  out.append(y*100+m);m+=1
  if m==13:y+=1;m=1
 return out
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs): raise ValueError("REDIRECT")
def capture(root):
 opener=urllib.request.build_opener(NoRedirect)
 sources={}
 for k,(filename,expected,etag) in CONTRACT.items():
  dest=root/filename
  if dest.exists(): raise ValueError("ALREADY_CAPTURED")
  req=urllib.request.Request(BASE+filename,headers={"Accept-Encoding":"identity","User-Agent":"DF-FR personal academic research"})
  with opener.open(req,timeout=30) as res:
   if res.status!=200 or res.geturl()!=BASE+filename or res.headers.get("ETag")!=etag or res.headers.get("Content-Encoding","identity")!="identity":raise ValueError("HTTP_CONTRACT")
   body=res.read(expected+1)
   if len(body)!=expected:raise ValueError("SIZE_CONTRACT")
   with dest.open("xb") as f:f.write(body)
   dest.chmod(0o600)
   sources[k]={"file":filename,"sha256":sha(body),"bytes":len(body),"etag":etag,"last_modified":res.headers.get("Last-Modified"),"http":res.status,"capture_utc":dt.datetime.now(dt.timezone.utc).isoformat()}
 (root/"source.json").write_text(json.dumps(sources,indent=2)+"\n")
 return sources
def read(root,k,metadata=False):
 filename,size,etag=CONTRACT[k];p=root/filename
 body=p.read_bytes()
 receipt=json.loads((root/"source.json").read_text())[k]
 if len(body)!=size or sha(body)!=receipt["sha256"] or receipt["etag"]!=etag:raise ValueError("IDENTITY")
 with zipfile.ZipFile(io.BytesIO(body)) as z:
  members=z.infolist()
  stem=filename.removesuffix("_CSV.zip")
  if len(members)!=1 or members[0].filename.casefold()!=(stem+".csv").casefold() or members[0].file_size>2_000_000 or z.testzip() is not None:raise ValueError("ZIP")
  txt=z.read(members[0]).decode("ascii")
 lines=txt.splitlines()
 indexes=[i for i,line in enumerate(lines) if "average value weighted returns" in line.lower() and "monthly" in line.lower()]
 if len(indexes)!=1:raise ValueError("VW_SECTION")
 i=indexes[0]
 ptext=" ".join(lines[:i])
 if "202412" not in ptext:raise ValueError("VINTAGE")
 header=next(csv.reader([lines[i+1]]))
 cols=tuple(" ".join(x.strip().lower().split()) for x in header[1:])
 if len(header)!=7 or header[0].strip() or cols!=EXPECTED:raise ValueError("HEADER")
 labels=[]; data={}
 for line in lines[i+2:]:
  if not line.strip():break
  row=next(csv.reader([line]))
  if len(row)!=7 or not re.fullmatch(r"\s*\d{6}\s*",row[0]):raise ValueError("ROW")
  t=int(row[0]);labels.append(t)
  if not metadata and any(a<=t<=b for a,b in WINDOWS.values()):
   vals=tuple(D(x.strip()) for x in row[1:])
   if any(not v.is_finite() or v in (D("-99.99"),D("-999")) for v in vals):raise ValueError("MISSING")
   data[t]=vals
 if labels!=months(192707,202412):raise ValueError("LABELS")
 return {"member":members[0].filename,"columns":list(cols),"vintage":"202412","rows":len(labels),"first":labels[0],"last":labels[-1],"window_labels_sha256":sha(json.dumps([x for x in labels if any(a<=x<=b for a,b in WINDOWS.values())]).encode()),"unit_explicit_percent":bool(re.search(r"percent|% returns",ptext,re.I)), "data":data}
def evaluate(root):
 with localcontext() as ctx:
  ctx.prec=50
  t=read(root,"T")["data"];x=read(root,"X")["data"]
  if t.keys()!=x.keys():raise ValueError("PAIR")
  result={}
  for name,(a,b) in WINDOWS.items():
   labs=months(a,b)
   if len(labs)!=360 or any(z not in t for z in labs):raise ValueError("WINDOW")
   res={}
   for name2,low,mid,high in (("small",0,1,2),("big",3,4,5)):
    vals={}
    for label,lo,hi in (("H-L",low,high),("M-L",low,mid),("H-M",mid,high)):
     spreads=[(t[q][hi]-t[q][lo],x[q][hi]-x[q][lo]) for q in labs]
     mt=sum(v[0] for v in spreads)/D(len(labs));mx=sum(v[1] for v in spreads)/D(len(labs))
     component=sum(v[0]-v[1] for v in spreads)/D(len(labs))
     if abs(mt-mx-component)>D("1e-45"):raise ValueError("IDENTITY")
     vals[label]={"mean_total_source_units":str(mt),"mean_ex_div_source_units":str(mx),"mean_distrib_related_source_units":str(component),"positive_total_months":sum(v[0]>0 for v in spreads),"negative_total_months":sum(v[0]<0 for v in spreads)}
    res[name2]=vals
   result[name]={"months":len(labs),"same_size":res}
  return result
if __name__=="__main__":
 root=pathlib.Path(sys.argv[1]);mode=sys.argv[2]
 if mode=="capture":result=capture(root)
 elif mode=="metadata":result={k:{a:b for a,b in read(root,k,True).items() if a!="data"} for k in CONTRACT}
 elif mode=="score":result=evaluate(root)
 else:raise ValueError("MODE")
 print(json.dumps(result,indent=2))
