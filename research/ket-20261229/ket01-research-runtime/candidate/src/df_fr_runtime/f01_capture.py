"""F01 private bounded capture; exact known sources, zero network.
Reuses original F01 calendar and return parser source slices, no main/calc.
"""
import csv,datetime as dt,hashlib,io,json,math,os,re,zipfile
from decimal import Decimal as D
from pathlib import Path
from .f01_transfer import SOURCE,SCOPE,Q0,Q1,QS,target_row,validate_panel
from .contract import canonical,digest
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):
    p=Path(p);need(p.is_file() and not p.is_symlink(),"F01_INPUT_REGULAR")
    b=p.read_bytes();need(sha(b)==h,"F01_INPUT_PIN");return b
def parse_cal(b):
 out={};y=None
 for l in b.decode('ascii').splitlines():
  m=re.match(r'^\s*(?:(\d{4})\s+)?Q([1-4])\s+(\d{1,2}/\d{1,2}/\d{2,4})\**\s+(\d{1,2}/\d{1,2}/\d{2,4})\**\s*$',l)
  if not m:continue
  if m[1]:y=int(m[1])
  if y is None:raise ValueError('calendar year')
  q=y*4+int(m[2])-1
  if q<Q0-13 or q>Q1-1:continue
  if q in out:raise ValueError('duplicate calendar')
  def date(v):
   a,b,c=map(int,v.split('/'));return dt.date(c if c>=100 else 1900+c if c>=90 else 2000+c,a,b)
  release=date(m[4]);deadline=date(m[3])
  if release<deadline:raise ValueError('release precedes deadline')
  out[q]=release
 return out
def returns(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  xs=z.infolist()
  if len(xs)!=1 or xs[0].file_size>32*1024*1024:raise ValueError('return archive')
  txt=z.read(xs[0]).decode('ascii')
 rows={};header=False;started=False
 month_min=199601;month_max=202312
 for row in csv.reader(io.StringIO(txt)):
  r=[x.strip() for x in row]
  if r==['','Mkt-RF','SMB','HML','RF']:
   if header:break
   header=True;continue
  if not r or not re.fullmatch(r'\d{6}',r[0]):
   if started:break
   continue
  if not header or len(r)!=5:raise ValueError('market structure')
  started=True;m=int(r[0])
  if m>month_max:break
  if m<month_min:continue
  if m in rows:raise ValueError('duplicate market month')
  x,rf=D(r[1]),D(r[4])
  if any(not v.is_finite() or v in (D('-99.99'),D(-999)) for v in (x,rf)):raise ValueError('market missing')
  a,b=(x+rf)/100,rf/100
  if min(a,b)<=-1:raise ValueError('market bad return')
  rows[m]=(a,b)
 out={}
 for q in QS:
  y,z=divmod(q,4);m=[y*100+z*3+j for j in (1,2,3)]
  if any(i not in rows for i in m):raise ValueError('incomplete target quarter')
  out[q]=[float(math.prod(1+rows[i][j] for i in m)-1) for j in (0,1)]
 if len(rows)!=3*len(QS):raise ValueError('monthly count')
 return out
def locked_targets(raw,cal):
    need(sha(raw)==SOURCE["targets_sha256"],"F01_TARGET_SOURCE_PIN")
    a=json.loads(raw);need(type(a) is list and len(a)==112,"F01_TARGET_COUNT")
    out=[]
    for q,r in zip(QS,a):
        need(r["active"] is True and r["quarter"]==q and r["survey_quarter"]==q-1,"F01_TARGET_IDENTITY")
        pred=q-1;need(pred in cal and r["release"]==cal[pred].isoformat() and cal[pred]<dt.date(q//4,3*(q%4)+1,1),"F01_RELEASE_PIN")
        need(all(h in cal and cal[h]<cal[pred] for h in range(q-13,q-1)),"F01_TWELVE_PRIOR_CLOCKS")
        x={"quarter":q,"survey_quarter":pred,"release":r["release"],"w":r["targets"]["PIT"]}
        target_row(x,q);out.append(x)
    return out
def save_exclusive(p,b):
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,"F01_LOCK_READBACK")
def capture_private(spf,calpath,targets,prior,market,out):
    """Pass only exact authorized local source paths and fresh isolated directory."""
    out=Path(out);out.mkdir(mode=0o700,exist_ok=False)
    # Confirm source identity, earlier aggregate and target lock before opening market.
    pin(spf,SOURCE["spf_sha256"]);cal=parse_cal(pin(calpath,SOURCE["calendar_sha256"]))
    prior_bytes=pin(prior,SOURCE["prior_aggregate_sha256"])
    prev=json.loads(prior_bytes);need(prev["targets_sha256"]==SOURCE["targets_sha256"] and prev["market_sha256"]==SOURCE["market_sha256"],"F01_PRIOR_BINDING")
    target_bytes=pin(targets,SOURCE["targets_sha256"]);sch=locked_targets(target_bytes,cal)
    lock={"source":SOURCE,"scope":SCOPE,"target_projection_sha256":digest(sch),"quarters":112,"prior_clock_checks":1344,"targets":sch}
    lockbytes=canonical(lock);save_exclusive(out/"targets-locked-private.json",lockbytes)
    # Only now read exact authorized private return ZIP.
    rr=returns(pin(market,SOURCE["market_sha256"]))
    need(len(rr)==112,"F01_MARKET_QUARTERS")
    panel={"kind":SCOPE,"source":SOURCE,"target_projection_sha256":digest(sch),"rows":[{**r,"r":rr[r["quarter"]]} for r in sch]}
    ph=validate_panel(panel);save_exclusive(out/"panel-private.json",canonical(panel))
    receipt={"status":"F01_PIT25_CAPTURED_PRIVATE_PANEL","panel_sha256":ph,"target_projection_sha256":digest(sch),"target_lock_sha256":sha(lockbytes),"source":SOURCE,"quarters":112,"months":336,"prior_clock_checks":1344,"target_lock_before_market_open":True,"source_gets":0,"new_scientific_scores":0}
    save_exclusive(out/"capture-receipt.json",canonical(receipt))
    return receipt
