"""Sole actual private capture path. Fixed ZIP identity; no upstream GET."""
import csv,hashlib,io,json,re,stat,zipfile,os
from decimal import Decimal
from pathlib import Path
from .contract import canonical,digest,LIMIT_BYTES
from .faber_compute import NAMES,DATES,SOURCE_SHA,validate_panel
def need(x,r):
 if not x:raise ValueError(r)
def private_capture(path,out):
 f=Path(path);st=f.lstat();need(stat.S_ISREG(st.st_mode) and st.st_mode&0o077==0 and st.st_size==116861,"FABER_PRIVATE_SOURCE")
 raw=f.read_bytes();need(hashlib.sha256(raw).hexdigest()==SOURCE_SHA,"FABER_SOURCE_PIN")
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  infos=z.infolist();need(len(infos)==1 and not infos[0].is_dir() and infos[0].file_size<=10000000 and infos[0].filename.lower().endswith(".csv"),"FABER_ZIP_STRUCTURE")
  text=z.read(infos[0]).decode("utf-8-sig")
 found={};marker=False;header=False;previous=0
 for line in text.splitlines():
  s=line.strip()
  if not marker:
   if re.search(r"average\s+value\s+weighted\s+returns\s*[-\u2013]+\s*monthly",s,re.I):marker=True
   continue
  v=[x.strip() for x in next(csv.reader([line]))]
  if not header:
   if len(v)==11 and [x.lower() for x in v[1:]]==NAMES:header=True
   elif s and len(v)>1:raise ValueError("FABER_HEADER")
   continue
  if len(v)!=11 or not re.fullmatch(r"\d{6}",v[0]):
   if previous:break
   continue
  m=int(v[0]);need(m>previous and 1<=m%100<=12,"FABER_DATE_ORDER");previous=m
  if m>DATES[-1]:break
  if m<DATES[0]:continue
  ticks=[]
  for t in v[1:]:
   d=Decimal(t);need(d.is_finite() and d not in (Decimal("-99.99"),Decimal("-999")) and d>-100 and d*100==(d*100).to_integral_value(),"FABER_RETURN_DOMAIN")
   ticks.append(int(d*100))
  found[m]=ticks
 need(list(found)==DATES,"FABER_COVERAGE")
 panel={"schema":"df-fr/faber-panel/v0.1","kind":"FIXED_EXPOSED_HISTORICAL_ONLY","source_sha256":SOURCE_SHA,"names":NAMES,"dates":DATES,"ticks":[found[d] for d in DATES]}
 validate_panel(panel);b=canonical(panel);need(len(b)<=LIMIT_BYTES,"FABER_PANEL_LIMIT")
 need(hashlib.sha256(f.read_bytes()).hexdigest()==SOURCE_SHA,"FABER_SOURCE_CHANGED")
 fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
 with os.fdopen(fd,"wb") as stream:stream.write(b);stream.flush();os.fsync(stream.fileno())
 return {"status":"CAPTURED_PRIVATE_PANEL","source_sha256":SOURCE_SHA,"source_bytes":len(raw),"panel_sha256":digest(panel),"panel_bytes":len(b),"panel_months":72,"new_gets":0,"science_main_runs":0,"raw_rows_public":0}
