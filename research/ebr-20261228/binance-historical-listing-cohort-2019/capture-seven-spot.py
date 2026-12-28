#!/usr/bin/env python3
"""Bounded only official Binance Vision 1d spot monthly public files; local research capture."""
import argparse,csv,datetime as dt,hashlib,io,json,os,re,ssl,stat,time,urllib.request,urllib.error,zipfile
from collections import Counter
from decimal import Decimal as D,InvalidOperation
from pathlib import Path
BASE="https://data.binance.vision/data/spot/monthly/klines/"
IDENTITIES=("CELR","ZEC","IOST","DASH","NANO_XNO","OMG","THETA")
START=dt.date(2019,5,1);END=dt.date(2024,12,31)
DAY=dt.timedelta(days=1);UTC=dt.timezone.utc
FIRST_SIZES={"CELR":1878,"ZEC":1873,"IOST":1831,"DASH":1910,"NANO":1794,"OMG":1808,"THETA":1824}
FIRST_META={"CELR":("16:43:36","601b68452068dff263ecf3ef8c700af9"),"ZEC":("16:39:37","7783bde579dbe04cf1f93c1185e31fae"),"IOST":("16:41:54","a210f2551026db62df458685b2a5ff4a"),"DASH":("16:46:27","14aad69e886f05b92bac908037a44414"),"NANO":("16:47:01","4351e170cc82d96b30d9a02c87bfbb93"),"OMG":("16:47:48","ee537d6b2ce17d1e2e7ee9ceff9f9340"),"THETA":("16:48:21","b590a733bd838c382fd7dc11b56648fb")}
ATTR="Binance Vision historical Spot 1d kline archives, CC BY-NC-SA 4.0; personal non-production descriptive research only."
def req(x,s):
    if not x:raise ValueError(s)
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(x):return (json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode("ascii")
def write_new(p,b):
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    req(p.read_bytes()==b,"LOCAL_READBACK")
def stamp():return dt.datetime.now(UTC).isoformat()
def slots():
    for y in range(2019,2025):
        for m in range(1,13):
            mo=dt.date(y,m,1)
            if mo<START:continue
            for ident in IDENTITIES:
                if ident=="OMG" and mo>=dt.date(2024,7,1):continue
                syms=(ident,) if ident!="NANO_XNO" else (("NANO",) if mo<dt.date(2022,1,1) else ("NANO","XNO") if mo==dt.date(2022,1,1) else ("XNO",))
                for sym in syms:yield (ident,sym,mo)
def filename(sym,mo):return f"{sym}USDT-1d-{mo:%Y-%m}.zip"
def url(sym,mo):return BASE+f"{sym}USDT/1d/"+filename(sym,mo)
def within(ident,sym,d):
    if ident=="OMG":return d<dt.date(2024,6,17)
    if ident=="NANO_XNO":
        return (sym=="NANO" and d<dt.date(2022,1,24)) or (sym=="XNO" and d>dt.date(2022,1,28))
    return True
def dec(s): 
    try:x=D(s)
    except InvalidOperation:raise ValueError("NUMERIC") from None
    req(x.is_finite(),"NUMERIC");return x
def utc_ms(d):return int(dt.datetime.combine(d,dt.time(),tzinfo=UTC).timestamp())*1000
def parse_zip(raw,sym,mo):
    name=filename(sym,mo).replace(".zip",".csv")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files=z.infolist();req(len(files)==1 and files[0].filename==name and files[0].file_size<=65536,"ZIP_CONTRACT")
        data=z.read(files[0])
    out={};prev=None
    for row in csv.reader(io.StringIO(data.decode("utf-8-sig"),newline=""),strict=True):
        req(len(row)==12,"ROW_SHAPE")
        # Spot monthly files before 2025 use 13-digit millisecond timestamps, no guessed header.
        req(re.fullmatch(r"\d{13}",row[0]) and re.fullmatch(r"\d{13}",row[6]),"TIMESTAMP")
        a,b=int(row[0]),int(row[6]);d=dt.datetime.fromtimestamp(a/1000,UTC).date()
        req(a==utc_ms(d) and b==a+86400000-1 and d.year==mo.year and d.month==mo.month,"UTC_GRID")
        req(prev is None or d>prev,"ROW_ORDER_OR_DUPLICATE");prev=d
        op,hi,lo,cl,vol,qv,tb,tq=[dec(row[i]) for i in (1,2,3,4,5,7,9,10)]
        req(min(op,hi,lo,cl)>0 and lo<=min(op,cl)<=max(op,cl)<=hi and vol>=0 and qv>=0 and 0<=tb<=vol and 0<=tq<=qv,"OHLC_VOLUME_CONTRACT")
        req(bool(re.fullmatch(r"\d+",row[8])),"TRADE_COUNT");tc=int(row[8])
        req(dec(row[11]).is_finite(),"IGNORE_FIELD")
        out[d]=(str(op),str(hi),str(lo),str(cl),str(qv),str(tq),tc)
    req(len(out)<=31,"ROW_BOUND")
    return out
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kw):return None
class Fetch:
    def __init__(self,root):
        self.root=root;self.last=None
        # Ordinary HTTPS only, no proxy alteration, no credentials or custom identity.
        self.opener=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
        self.n=0
    def journal(self,record):
        with (self.root/"requests.private.jsonl").open("ab") as f:
            f.write(encode(record));f.flush();os.fsync(f.fileno())
    def get(self,u,limit):
        req(u.startswith(BASE) and self.n<942,"REQUEST_SCOPE")
        if self.last is not None:time.sleep(max(0.0,1.1-(time.monotonic()-self.last)))
        self.n+=1;idx=self.n
        self.journal({"sequence":idx,"attempt":True,"url":u,"started_utc":stamp()})
        self.last=time.monotonic()
        try:
            with self.opener.open(urllib.request.Request(u,method="GET"),timeout=30) as r:
                req(r.status==200 and r.geturl()==u,"HTTP_IDENTITY")
                b=r.read(limit+1);req(len(b)<=limit,"RESPONSE_BOUND")
                content_length=r.headers.get("Content-Length")
                req(content_length is None or (content_length.isdigit() and int(content_length)==len(b)),"CONTENT_LENGTH")
                h={"http":r.status,"bytes":len(b),"sha256":sha(b),"content_type":r.headers.get("Content-Type"),"etag":r.headers.get("ETag"),"last_modified":r.headers.get("Last-Modified"),"finished_utc":stamp()}
                self.journal({"sequence":idx,"finished":h});return b,h
        except urllib.error.HTTPError as e:
            h={"http":int(e.code),"finished_utc":stamp()};self.journal({"sequence":idx,"finished":h})
            e.close()
            if e.code==404:return None,h
            raise ValueError("HTTP_BLOCK_OR_OTHER_STOP") from None
        except (urllib.error.URLError,TimeoutError,OSError,ValueError) as e:
            self.journal({"sequence":idx,"failure":type(e).__name__});raise ValueError("TRANSPORT_OR_CONTRACT_STOP") from None
def check_checksum(b,name):
    s=b.decode("ascii").strip();m=re.fullmatch(r"([A-Fa-f0-9]{64})[ \t]+(?:\*)?"+re.escape(name),s)
    req(m is not None,"CHECKSUM_FORMAT");return m[1].lower()
def capture(root):
    req(root.is_dir() and not root.is_symlink() and stat.S_IMODE(root.stat().st_mode)==0o700 and not any(root.iterdir()),"FRESH_PRIVATE_DIR")
    rawdir=root/"raw";rawdir.mkdir(mode=0o700)
    write_new(root/"requests.private.jsonl",b"")
    f=Fetch(root);daily={i:{} for i in IDENTITIES};stats=Counter();manifest=[]
    req(len(list(slots()))==471,"SLOT_COUNT")
    for ident,sym,mo in slots():
        name=filename(sym,mo);u=url(sym,mo);r={"identity":ident,"symbol":sym,"month":mo.isoformat()[:7],"url":u}
        b,h=f.get(u,32768);r["archive_receipt"]=h
        if b is None:
            r["status"]="ARCHIVE_404";stats[r["status"]]+=1;manifest.append(r);continue
        write_new(rawdir/name,b)
        if mo==START:
            hh,etag=FIRST_META[sym]
            req(len(b)==FIRST_SIZES[sym] and (h["etag"] or "").strip('"')==etag and h["last_modified"]=="Tue, 22 Jun 2021 "+hh+" GMT","PRECHECK_METADATA_MISMATCH")
        check,ch=f.get(u+".CHECKSUM",1024);r["checksum_receipt"]=ch
        if check is None:
            r["status"]="CHECKSUM_404";stats[r["status"]]+=1;manifest.append(r);continue
        write_new(rawdir/(name+".CHECKSUM"),check)
        req(check_checksum(check,name)==sha(b),"OFFICIAL_SHA_MISMATCH")
        rows=parse_zip(b,sym,mo)
        r["status"]="VERIFIED";r["archive_sha256"]=sha(b);r["rows"]=len(rows);r["event_excluded"]=0
        for d,v in rows.items():
            if not within(ident,sym,d):
                r["event_excluded"]+=1;continue
            key=d.isoformat();req(key not in daily[ident],"IDENTITY_DAY_DUPLICATE")
            daily[ident][key]=[sym]+list(v)
        stats["VERIFIED"]+=1;stats["verified_source_rows"]+=len(rows);stats["event_excluded_rows"]+=r["event_excluded"];manifest.append(r)
    manifest_bytes=encode(manifest);write_new(root/"manifest.private.json",manifest_bytes)
    panel={"schema":"DF-FR.BINANCE.VISION.SEVEN_SPOT.DAILY.2019_2024.v1","attribution":ATTR,
           "manifest_sha256":sha(manifest_bytes),"slots":471,"requests":f.n,"counts":dict(stats),"daily":daily}
    b=encode(panel);req(len(b)<=4_000_000,"PANEL_BOUND");write_new(root/"panel.private.json",b)
    report={"status":"PASS_SCOPED_LOCAL_CAPTURE","slots":471,"requests":f.n,"counts":dict(stats),
            "daily_counts":{i:len(daily[i]) for i in IDENTITIES},"manifest":{"bytes":len(manifest_bytes),"sha256":sha(manifest_bytes)},"panel":{"bytes":len(b),"sha256":sha(b)},"attribution":ATTR,"raw_rows_public":0}
    write_new(root/"capture-aggregate.private.json",encode(report))
    print(json.dumps({"status":report["status"],"slots":471,"requests":f.n,"raw_rows_public":0}))
def control():
    st=list(slots());assert len(st)==471
    assert sum(x[0]=="NANO_XNO" and x[2]==dt.date(2022,1,1) for x in st)==2
    assert not any(x[0]=="OMG" and x[2]>=dt.date(2024,7,1) for x in st)
    assert within("NANO_XNO","NANO",dt.date(2022,1,23)) and not within("NANO_XNO","NANO",dt.date(2022,1,24))
    assert not within("NANO_XNO","XNO",dt.date(2022,1,28)) and within("NANO_XNO","XNO",dt.date(2022,1,29))
    assert check_checksum(("a"*64+"  sample.zip\n").encode(),"sample.zip")=="a"*64
    d=START;row=f"{utc_ms(d)},2,3,1,2,10,{utc_ms(d)+86400000-1},20,1,5,10,0\n".encode()
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:z.writestr(filename("CELR",d).replace(".zip",".csv"),row)
    assert len(parse_zip(buf.getvalue(),"CELR",d))==1
    assert within("OMG","OMG",dt.date(2024,6,16)) and not within("OMG","OMG",dt.date(2024,6,17))
    print(json.dumps({"status":"PASS_OFFLINE_CAPTURE_CONTROLS","checks":8}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true");p.add_argument("--private-dir",type=Path);p.add_argument("--execute-approved-local",action="store_true");a=p.parse_args()
    if a.control and not a.private_dir and not a.execute_approved_local:control()
    elif a.execute_approved_local and a.private_dir and not a.control:
        try:capture(a.private_dir)
        except (ValueError,OSError,UnicodeError,InvalidOperation,zipfile.BadZipFile,csv.Error,OverflowError) as e:
            print(json.dumps({"status":"HOLD_CAPTURE_NO_RETRY","error_type":type(e).__name__}));raise SystemExit(2)
    else:p.error("Select controls or explicitly approved local capture.")
