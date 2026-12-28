#!/usr/bin/env python3
"""Bounded continuation of the fixed seven-spot capture; old prefix read-only, no request replay."""
import argparse,csv,datetime as dt,hashlib,io,json,os,re,ssl,stat,time,urllib.request,urllib.error,zipfile
from collections import Counter
from decimal import Decimal as D,InvalidOperation
from pathlib import Path
BASE="https://data.binance.vision/data/spot/monthly/klines/"
IDENTITIES=("CELR","ZEC","IOST","DASH","NANO_XNO","OMG","THETA")
START=dt.date(2019,5,1);END=dt.date(2024,12,31)
DAY=dt.timedelta(days=1);UTC=dt.timezone.utc
FIRST_SIZES={"CELR":1878,"ZEC":1873,"IOST":1831,"DASH":1910,"NANO":1794,"OMG":1808,"THETA":1824}
PRIOR_JOURNAL_BYTES=223385
PRIOR_JOURNAL_SHA="e69bf499119e5a63b8457183b3c3469e019b212f9b3214a69da7cbe73524d2b9"
PRIOR_RAW_MANIFEST_SHA="302fa6f14d7d7fbfa3ed396a1c97fa45a2dddb01d14575f6e5bfcad4f2b3ea04"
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
        # The only exceptions are already excluded, explicitly announced event days.
        partial_excluded=((sym in ("NANO","XNO") and dt.date(2022,1,24)<=d<=dt.date(2022,1,28))
                          or (sym=="OMG" and d==dt.date(2024,6,17)))
        close_ok=b==a+86400000-1 or (partial_excluded and a<=b<a+86400000-1)
        req(a==utc_ms(d) and close_ok and d.year==mo.year and d.month==mo.month,"UTC_GRID")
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
        self.n=458;self.seen=set()
        self.allowed={u for _,sym,mo in list(slots())[229:] for u in (url(sym,mo),url(sym,mo)+".CHECKSUM")}
    def journal(self,record):
        with (self.root/"requests.private.jsonl").open("ab") as f:
            f.write(encode(record));f.flush();os.fsync(f.fileno())
    def get(self,u,limit):
        req(u in self.allowed and u not in self.seen and 458<=self.n<942,"REQUEST_SCOPE")
        self.seen.add(u)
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
def safe_regular(p,limit,required_mode=0o600):
    st=p.lstat()
    req(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==required_mode and st.st_size<=limit,"PRIOR_FILE_CONTRACT")
    b=p.read_bytes()
    req(len(b)==st.st_size and not p.is_symlink(),"PRIOR_FILE_READ")
    return b
def private_dir(p):
    return p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700
def ts(s):
    req(type(s) is str,"PRIOR_TIME")
    t=dt.datetime.fromisoformat(s)
    req(t.tzinfo is not None and t.utcoffset()==dt.timedelta(0) and t.isoformat()==s,"PRIOR_TIME")
    return t
def json_unique(pairs):
    out={}
    for k,v in pairs:
        req(k not in out,"PRIOR_DUPLICATE_JSON_KEY");out[k]=v
    return out
def validate_journal(raw,pin):
    req(type(pin) is str and re.fullmatch(r"[a-f0-9]{64}",pin) and sha(raw)==pin,"PRIOR_JOURNAL_SHA")
    st=list(slots());req(len(st)==471 and len(st[:229])==229 and st[228]==("NANO_XNO","NANO",dt.date(2022,1,1)),"FIXED_PREFIX")
    expected=[(u,limit) for _,sym,mo in st[:229] for u,limit in ((url(sym,mo),32768),(url(sym,mo)+".CHECKSUM",1024))]
    lines=raw.splitlines(keepends=True)
    req(len(lines)==916,"PRIOR_JOURNAL_COUNT")
    result=[];last=None;last_start=None
    for k,(u,limit) in enumerate(expected,1):
        ab,fb=lines[2*k-2:2*k]
        a=json.loads(ab,object_pairs_hook=json_unique);f=json.loads(fb,object_pairs_hook=json_unique)
        req(encode(a)==ab and encode(f)==fb,"PRIOR_JOURNAL_CANONICAL")
        req(set(a)=={"sequence","attempt","url","started_utc"} and type(a["sequence"]) is int and a["sequence"]==k and a["attempt"] is True and a["url"]==u,"PRIOR_ATTEMPT")
        req(set(f)=={"sequence","finished"} and type(f["sequence"]) is int and f["sequence"]==k,"PRIOR_FINISH")
        h=f["finished"]
        req(type(h) is dict and set(h)=={"http","bytes","sha256","content_type","etag","last_modified","finished_utc"} and type(h["http"]) is int and h["http"]==200 and type(h["bytes"]) is int and 0<h["bytes"]<=limit and type(h["sha256"]) is str and re.fullmatch(r"[a-f0-9]{64}",h["sha256"]),"PRIOR_HTTP_METADATA")
        req(all(h[z] is None or type(h[z]) is str for z in ("content_type","etag","last_modified")),"PRIOR_HTTP_HEADERS")
        start,end=ts(a["started_utc"]),ts(h["finished_utc"])
        req(start<=end and (last is None or last<=start) and (last_start is None or (start-last_start).total_seconds()>=1.1),"PRIOR_TIME_ORDER")
        last=end;last_start=start;result.append((u,h))
    return result
def prior_raw_manifest_sha(receipts):
    rows=sorted(({"name":u.rsplit("/",1)[1],"bytes":h["bytes"],"sha256":h["sha256"]} for u,h in receipts),key=lambda x:x["name"])
    req(len(rows)==458 and len({r["name"] for r in rows})==458,"PRIOR_RAW_FILE_SET")
    return sha(encode(rows))
def first_metadata(sym,mo,b,h):
    if mo==START:
        hh,etag=FIRST_META[sym]
        req(len(b)==FIRST_SIZES[sym] and (h["etag"] or "").strip('"')==etag and h["last_modified"]=="Tue, 22 Jun 2021 "+hh+" GMT","PRECHECK_METADATA_MISMATCH")
def checked_prior_bytes(p,h,limit):
    b=safe_regular(p,limit)
    req(len(b)==h["bytes"] and sha(b)==h["sha256"],"PRIOR_LOCAL_RECEIPT_MISMATCH")
    return b
def verified_prior(old,pin):
    req(private_dir(old) and private_dir(old/"raw"),"PRIOR_PRIVATE_DIR")
    rawdir=old/"raw";journal=old/"requests.private.jsonl"
    log=safe_regular(journal,1_000_000)
    req(pin==PRIOR_JOURNAL_SHA and len(log)==PRIOR_JOURNAL_BYTES,"FIXED_PRIOR_JOURNAL_PIN")
    receipts=validate_journal(log,pin)
    req(prior_raw_manifest_sha(receipts)==PRIOR_RAW_MANIFEST_SHA,"FIXED_PRIOR_RAW_MANIFEST_PIN")
    prefix=list(slots())[:229]
    names={filename(sym,mo)+suffix for _,sym,mo in prefix for suffix in ("",".CHECKSUM")}
    req(len(names)==458 and {p.name for p in rawdir.iterdir()}==names,"PRIOR_RAW_FILE_SET")
    verified=[]
    for i,(ident,sym,mo) in enumerate(prefix):
        name=filename(sym,mo);u=url(sym,mo)
        au,h=receipts[2*i];cu,ch=receipts[2*i+1]
        req(au==u and cu==u+".CHECKSUM","PRIOR_SLOT_BINDING")
        b=checked_prior_bytes(rawdir/name,h,32768)
        first_metadata(sym,mo,b,h)
        check=checked_prior_bytes(rawdir/(name+".CHECKSUM"),ch,1024)
        req(check_checksum(check,name)==sha(b),"OFFICIAL_SHA_MISMATCH")
        rows=parse_zip(b,sym,mo)
        r={"identity":ident,"symbol":sym,"month":mo.isoformat()[:7],"url":u,"archive_receipt":h,"checksum_receipt":ch,"origin":"REUSED_ORIGINAL_VERIFIED_PREFIX","archive_sha256":sha(b)}
        verified.append((ident,sym,rows,r))
    req(len(verified)==229,"PRIOR_VERIFIED_COUNT")
    return verified,receipts
def verify_prior_unchanged(old,pin,receipts):
    req(private_dir(old) and private_dir(old/"raw"),"PRIOR_PRIVATE_DIR")
    log=safe_regular(old/"requests.private.jsonl",1_000_000)
    req(len(log)==PRIOR_JOURNAL_BYTES and sha(log)==pin==PRIOR_JOURNAL_SHA and prior_raw_manifest_sha(receipts)==PRIOR_RAW_MANIFEST_SHA,"PRIOR_JOURNAL_CHANGED")
    names={u.rsplit("/",1)[1] for u,h in receipts}
    req(len(names)==458 and {p.name for p in (old/"raw").iterdir()}==names,"PRIOR_RAW_FILE_SET")
    for u,h in receipts:
        n=u.rsplit("/",1)[1]
        checked_prior_bytes(old/"raw"/n,h,1024 if n.endswith(".CHECKSUM") else 32768)
def merge_verified(ident,sym,rows,r,daily,stats,manifest):
    r["status"]="VERIFIED";r["rows"]=len(rows);r["event_excluded"]=0
    for d,v in rows.items():
        if not within(ident,sym,d):
            r["event_excluded"]+=1;continue
        key=d.isoformat();req(key not in daily[ident],"IDENTITY_DAY_DUPLICATE")
        daily[ident][key]=[sym]+list(v)
    stats["VERIFIED"]+=1;stats["verified_source_rows"]+=len(rows);stats["event_excluded_rows"]+=r["event_excluded"];manifest.append(r)
def capture(root,old,pin):
    req(private_dir(root) and not any(root.iterdir()),"FRESH_PRIVATE_DIR")
    rr,oo=root.resolve(),old.resolve()
    req(rr!=oo and rr not in oo.parents and oo not in rr.parents,"DISTINCT_ROOTS")
    # Verify every old journal/local archive/checksum/parsed row before constructing HTTP opener.
    verified,receipts=verified_prior(old,pin)
    daily={i:{} for i in IDENTITIES};stats=Counter();manifest=[]
    for ident,sym,rows,r in verified:merge_verified(ident,sym,rows,r,daily,stats,manifest)
    req(len(manifest)==229 and stats["VERIFIED"]==229,"PRIOR_MERGE")
    rawdir=root/"raw";rawdir.mkdir(mode=0o700)
    write_new(root/"requests.private.jsonl",b"")
    f=Fetch(root)
    st=list(slots());req(len(st)==471 and len(st[229:])==242,"SLOT_COUNT")
    for ident,sym,mo in st[229:]:
        name=filename(sym,mo);u=url(sym,mo);r={"identity":ident,"symbol":sym,"month":mo.isoformat()[:7],"url":u,"origin":"NEW_SUFFIX"}
        b,h=f.get(u,32768);r["archive_receipt"]=h
        if b is None:
            r["status"]="ARCHIVE_404";stats[r["status"]]+=1;manifest.append(r);continue
        write_new(rawdir/name,b)
        first_metadata(sym,mo,b,h)
        check,ch=f.get(u+".CHECKSUM",1024);r["checksum_receipt"]=ch
        if check is None:
            r["status"]="CHECKSUM_404";stats[r["status"]]+=1;manifest.append(r);continue
        write_new(rawdir/(name+".CHECKSUM"),check)
        req(check_checksum(check,name)==sha(b),"OFFICIAL_SHA_MISMATCH")
        rows=parse_zip(b,sym,mo);r["archive_sha256"]=sha(b)
        merge_verified(ident,sym,rows,r,daily,stats,manifest)
    req(len(manifest)==471 and sum(stats[k] for k in ("VERIFIED","ARCHIVE_404","CHECKSUM_404"))==471 and 242<=f.n-458<=484 and len(f.seen)==f.n-458,"SYMBOL_MONTH_COMPLETION")
    verify_prior_unchanged(old,pin,receipts)
    manifest_bytes=encode(manifest);write_new(root/"manifest.private.json",manifest_bytes)
    panel={"schema":"DF-FR.BINANCE.VISION.SEVEN_SPOT.DAILY.2019_2024.v1","attribution":ATTR,
           "manifest_sha256":sha(manifest_bytes),"slots":471,"requests":f.n,"counts":dict(stats),"daily":daily}
    b=encode(panel);req(len(b)<=4_000_000,"PANEL_BOUND");write_new(root/"panel.private.json",b)
    report={"status":"PASS_SCOPED_LOCAL_CAPTURE_RESUMED","slots":471,"requests":f.n,"reused_requests":458,"new_requests":f.n-458,"prior_journal_sha256":pin,"prior_raw_manifest_sha256":PRIOR_RAW_MANIFEST_SHA,"counts":dict(stats),
            "daily_counts":{i:len(daily[i]) for i in IDENTITIES},"manifest":{"bytes":len(manifest_bytes),"sha256":sha(manifest_bytes)},"panel":{"bytes":len(b),"sha256":sha(b)},"attribution":ATTR,"raw_rows_public":0}
    write_new(root/"capture-aggregate.private.json",encode(report))
    print(json.dumps({"status":report["status"],"slots":471,"requests":f.n,"reused_requests":458,"new_requests":f.n-458,"raw_rows_public":0}))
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

    # Added data-free event and continuation controls. Never call get with an admitted network URL.
    def need_fail(fn,reason):
        try:fn()
        except ValueError as e:req(str(e)==reason,"CONTROL_REASON")
        else:raise ValueError("CONTROL_ACCEPTED")
    def toy(sym,d,b,op=2,open_offset=0):
        tiny=io.BytesIO()
        row=f"{utc_ms(d)+open_offset},{op},3,1,2,10,{b},20,1,5,10,0\n".encode()
        with zipfile.ZipFile(tiny,"w") as z:z.writestr(filename(sym,d).replace(".zip",".csv"),row)
        return tiny.getvalue()
    for sym,d in (("NANO",dt.date(2022,1,24)),("XNO",dt.date(2022,1,28)),("OMG",dt.date(2024,6,17))):
        assert len(parse_zip(toy(sym,d,utc_ms(d)+3600000),sym,d.replace(day=1)))==1
        ident="OMG" if sym=="OMG" else "NANO_XNO"
        dd={v:{} for v in IDENTITIES};st=Counter();man=[]
        merge_verified(ident,sym,parse_zip(toy(sym,d,utc_ms(d)+3600000),sym,d.replace(day=1)),{},dd,st,man)
        assert not dd[ident] and st["event_excluded_rows"]==1
    for sym,d in (("NANO",dt.date(2022,1,23)),("XNO",dt.date(2022,1,29)),("OMG",dt.date(2024,6,16)),("OMG",dt.date(2024,6,18)),("CELR",dt.date(2022,1,24))):
        need_fail(lambda:parse_zip(toy(sym,d,utc_ms(d)+3600000),sym,d.replace(day=1)),"UTC_GRID")
    d=dt.date(2022,1,24);sym="NANO"
    for end in [utc_ms(d)-1,utc_ms(d)+86400000]:
        need_fail(lambda:parse_zip(toy(sym,d,end),sym,d.replace(day=1)),"UTC_GRID")
    need_fail(lambda:parse_zip(toy(sym,d,utc_ms(d)+3600000,op=0),sym,d.replace(day=1)),"OHLC_VOLUME_CONTRACT")
    need_fail(lambda:parse_zip(toy(sym,d,utc_ms(d)+3600000,open_offset=1000),sym,d.replace(day=1)),"UTC_GRID")
    # 916 entirely artificial journal records bind only the fixed first 229 public URL identities.
    lines=[];t=dt.datetime(2026,1,1,tzinfo=UTC)
    for _,sym,mo in list(slots())[:229]:
        for u in (url(sym,mo),url(sym,mo)+".CHECKSUM"):
            k=len(lines)//2+1;start=t+dt.timedelta(seconds=2*k);end=start+dt.timedelta(seconds=.1)
            lines.extend([{"sequence":k,"attempt":True,"url":u,"started_utc":start.isoformat()},
                          {"sequence":k,"finished":{"http":200,"bytes":1,"sha256":"a"*64,"content_type":"toy","etag":None,"last_modified":None,"finished_utc":end.isoformat()}}])
    def journal(rr):
        b=b"".join(encode(r) for r in rr);return b,sha(b)
    log,pin=journal(lines);r=validate_journal(log,pin);assert len(r)==458 and r[-1][0].endswith("NANOUSDT-1d-2022-01.zip.CHECKSUM")
    need_fail(lambda:validate_journal(log,"0"*64),"PRIOR_JOURNAL_SHA")
    need_fail(lambda:validate_journal(*journal(lines[:-2])),"PRIOR_JOURNAL_COUNT")
    bad=list(lines);bad[0]={**bad[0],"url":url("OMG",dt.date(2024,6,1))}
    need_fail(lambda:validate_journal(*journal(bad)),"PRIOR_ATTEMPT")
    bad=list(lines);bad[1]={"sequence":1,"failure":"synthetic"}
    need_fail(lambda:validate_journal(*journal(bad)),"PRIOR_FINISH")
    bad=list(lines);bad[1]={"sequence":1,"finished":{**bad[1]["finished"],"http":404}}
    need_fail(lambda:validate_journal(*journal(bad)),"PRIOR_HTTP_METADATA")
    bad=list(lines);bad[1]={"sequence":1,"finished":{**bad[1]["finished"],"sha256":"bad"}}
    need_fail(lambda:validate_journal(*journal(bad)),"PRIOR_HTTP_METADATA")
    bad=list(lines);bad[2]={**bad[2],"sequence":1}
    need_fail(lambda:validate_journal(*journal(bad)),"PRIOR_ATTEMPT")
    # Deliberately use an inert Fetch instance that can only fail before network I/O.
    # get() checks its allowlist before touching any opener or journal.
    f=Fetch.__new__(Fetch);f.n=458;f.seen=set();f.allowed={u for _,s,m in list(slots())[229:] for u in (url(s,m),url(s,m)+".CHECKSUM")}
    assert len(f.allowed)==484 and not any(u in f.allowed for u,_ in r)
    need_fail(lambda:f.get(r[0][0],32768),"REQUEST_SCOPE")
    u=next(iter(f.allowed));f.seen.add(u)
    need_fail(lambda:f.get(u,32768),"REQUEST_SCOPE")
    f.n=942;f.seen.clear()
    need_fail(lambda:f.get(u,32768),"REQUEST_SCOPE")
    print(json.dumps({"status":"PASS_OFFLINE_RESUME_CONTROLS","legacy_controls":8,"new_control_groups":24,"network_requests":0}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true");p.add_argument("--private-dir",type=Path);p.add_argument("--prior-private-dir",type=Path);p.add_argument("--prior-journal-sha256");p.add_argument("--execute-approved-local",action="store_true");a=p.parse_args()
    if a.control and not a.private_dir and not a.prior_private_dir and not a.prior_journal_sha256 and not a.execute_approved_local:control()
    elif a.execute_approved_local and a.private_dir and a.prior_private_dir and a.prior_journal_sha256 and not a.control:
        try:capture(a.private_dir,a.prior_private_dir,a.prior_journal_sha256)
        except (ValueError,OSError,UnicodeError,InvalidOperation,zipfile.BadZipFile,csv.Error,OverflowError,TypeError,KeyError) as e:
            print(json.dumps({"status":"HOLD_RESUMED_CAPTURE_NO_RETRY","error_type":type(e).__name__}));raise SystemExit(2)
    else:p.error("Select controls or explicitly approved local capture continuation.")
