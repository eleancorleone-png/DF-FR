"""Private fixed EBR05 capture; no network or primary research computation."""
import argparse,csv,datetime as dt,hashlib,io,json,math,os,pathlib,re,stat,sys,zipfile
if __package__:
    from .ebr05_compute import SOURCE_SHA,SCHEMA,MONTHS,LIMIT,canonical,validate_panel
else:
    from ebr05_compute import SOURCE_SHA,SCHEMA,MONTHS,LIMIT,canonical,validate_panel
def need(ok,msg):
    if not ok:raise ValueError(msg)
def monthkeys(a,b):
    y,m=divmod(a,100);out=[]
    while 100*y+m<=b:
        out.append(100*y+m);m+=1
        if m==13:y+=1;m=1
    return out
KEYS=monthkeys(200001,201912)
def read_pin(path,key,size):
    p=pathlib.Path(path);need(p.is_file() and p.stat().st_size==size,"SOURCE_SIZE_"+key)
    b=p.read_bytes();need(len(b)==size and hashlib.sha256(b).hexdigest()==SOURCE_SHA[key],"SOURCE_PIN_"+key)
    return b
def ff_market(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        fs=[i for i in z.infolist() if not i.is_dir()]
        need(len(fs)==1 and fs[0].file_size<=2000000 and not fs[0].filename.startswith(("/","\\")) and ".." not in fs[0].filename.replace("\\","/").split("/") and fs[0].filename.lower().endswith(".csv"),"FF_MEMBER")
        t=z.read(fs[0]).decode("utf-8-sig",errors="strict")
    header_count=0;seen=[];out={}
    for r in csv.reader(io.StringIO(t)):
        r=[x.strip() for x in r]
        if r==["","Mkt-RF","SMB","HML","RF"]:
            header_count+=1;need(header_count<=2,"FF_HEADERS");continue
        if not header_count or not r or not re.fullmatch("[0-9]{6}",r[0]):continue
        need(header_count==1 and len(r)==5,"FF_MONTH_AFTER_ANNUAL_OR_SHAPE")
        k=int(r[0]);need(1<=k%100<=12 and k<=202407,"FF_MONTH")
        seen.append(k)
        if 200001<=k<=201912:
            v=float(r[1]);need(math.isfinite(v) and v not in (-99.99,-999,-999.99) and abs(v)<=100,"FF_SELECTED_VALUE");out[k]=v
    need(header_count==2 and seen==monthkeys(192607,202407) and len(seen)==1177 and sorted(out)==KEYS,"FF_COVERAGE")
    return out
def parse_date(v):
    for fmt in ("%Y-%m-%d","%m/%d/%Y","%Y%m%d"):
        try:return dt.datetime.strptime(v,fmt).date()
        except ValueError:pass
    raise ValueError("FEDS_DATE_FORMAT")
def feds_factors(raw):
    fields=("BMdec","Mom12m","GP")
    r=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    need(r.fieldnames and len(r.fieldnames)==206 and len(set(r.fieldnames))==206 and "date" in r.fieldnames and set(fields)<=set(r.fieldnames),"FEDS_HEADERS")
    out={};seen=set()
    for row in r:
        need(None not in row and not any(v is None for v in row.values()),"FEDS_ROW")
        d=parse_date(row["date"].strip());need(d<=dt.date(2021,6,23),"FEDS_RELEASE_RANGE")
        k=d.year*100+d.month;need(k not in seen,"FEDS_DUPLICATE");seen.add(k)
        if not 200001<=k<=201912:continue
        need(not any(row[f].strip().lower() in ("","na","nan",".") for f in fields),"FEDS_SELECTED_MISSING")
        v=[float(row[f]) for f in fields];need(all(math.isfinite(x) and abs(x)<=100 for x in v),"FEDS_SELECTED_VALUE")
        out[k]=v
    need(sorted(seen)==monthkeys(192601,202012) and len(seen)==1140 and sorted(out)==KEYS,"FEDS_COVERAGE")
    return out
def build_panel(ff,feds):
    panel={"schema":SCHEMA,"source_sha256":SOURCE_SHA,"months":[{"month":m,"market_excess":ff[k],"factor_returns":feds[k]} for m,k in zip(MONTHS,KEYS)]}
    validate_panel(panel);return panel
def private_capture(ffpath,fedspath,outpath):
    # Write only an exclusive file in a preexisting user-authorized private directory.
    p=pathlib.Path(outpath);need(p.parent.is_dir() and stat.S_IMODE(p.parent.stat().st_mode)&0o077==0 and not p.exists(),"PRIVATE_OUTDIR")
    b1=read_pin(ffpath,"fama_french",12929);b2=read_pin(fedspath,"feds2021",3055917)
    panel=build_panel(ff_market(b1),feds_factors(b2));raw=canonical(panel)
    need(len(raw)<=LIMIT,"PANEL_LIMIT")
    flags=os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0)
    fd=os.open(str(p),flags,0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(raw);f.flush();os.fsync(f.fileno())
    need(stat.S_IMODE(p.stat().st_mode)==0o600 and p.read_bytes()==raw,"PRIVATE_PANEL_READBACK")
    return {"status":"CAPTURED_PRIVATE_PANEL","source_sha256":SOURCE_SHA,"source_bytes":{"fama_french":12929,"feds2021":3055917},"panel_sha256":hashlib.sha256(raw).hexdigest(),"panel_bytes":len(raw),"shared_labels":240,"first":"2000-01","last":"2019-12","raw_rows_public":0,"new_gets":0,"science_main_runs":0}
def controls():
    if __package__:
        from . import ebr05_compute as c
    else:
        import ebr05_compute as c
    def reject(f):
        try:f()
        except (ValueError,KeyError):return True
        return False
    artificial={k:float(i%7) for i,k in enumerate(KEYS)}
    outcomes={k:[0.,0.,0.] for k in KEYS}
    # Artificial inputs are explicitly not the authorized panel; test only structural helpers.
    f={"schema":"ebr05-market-state-panel-fixture-v1","source_sha256":{"artificial":"SYNTHETIC"},"months":[{"month":m,"market_excess":artificial[k],"factor_returns":outcomes[k]} for m,k in zip(MONTHS,KEYS)]}
    need(reject(lambda:c.validate_panel(f)),"fixture_refusal")
    # Do NOT call build_panel/compute on artificial values carrying real source pins.
    need(c.risk(list(range(240)),14)==c.risk(list(range(12))+[999]*228,14),"lag_consume_only")
    need(c.endpoint([0,0,-1])==3 and c.endpoint([1,1,0])==0,"endpoint_cash_tie")
    need(c.rank_weight([1,2,2,3],2)==.5,"midrank")
    need(c.target_l1([(1.,0.,0.),(0.,1.,0.),(0.,0.,0.)])==[1.,2.,1.],"L1")
    need(c.target_l1([(1.,0.,0.)])==[2.],"first_last")
    need(c.randomized_high("2010-01",47,94)==c.randomized_high("2010-01",47,94),"hash_repeat")
    need(c.mix((1.,0.,0.),(0.,0.,0.),.5)==(.5,0.,0.),"cash_soft")
    need(KEYS[0]==200001 and KEYS[-1]==201912 and len(KEYS)==240,"month_range")
    need(c.MONTHS[24]=="2002-01" and c.MONTHS[117]=="2009-10" and c.MONTHS[120]=="2010-01","split")
    need(parse_date("2000-01-31")==parse_date("01/31/2000"),"date_contract")
    print(json.dumps({"controls":11,"status":"PASS","actual_source_reads":0,"science_main_runs":0}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true");p.add_argument("--ff");p.add_argument("--feds");p.add_argument("--out")
    a=p.parse_args()
    try:
        if a.control:
            need(not any((a.ff,a.feds,a.out)),"CONTROL_NO_PRIVATE_INPUT");controls()
        else:
            need(all((a.ff,a.feds,a.out)),"PRIVATE_INPUTS_REQUIRED");print(json.dumps(private_capture(a.ff,a.feds,a.out),sort_keys=True))
    except ValueError as e:
        # All deliberate reasons contain no private data; conversion errors can include source values,
        # so only known uppercase error codes are printed.
        reason=str(e);print(json.dumps({"status":"HOLD","reason":reason if re.fullmatch("[A-Z0-9_]+",reason) else "PARSE_FAILURE"}));sys.exit(2)
    except Exception as e:print(json.dumps({"status":"HOLD","reason":type(e).__name__}));sys.exit(2)
