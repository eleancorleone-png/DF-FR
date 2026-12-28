"""EBR13 fixed daily DMO yield-risk proxy and original River ADWIN, private inputs."""
import argparse,collections,datetime as dt,decimal as de,hashlib,importlib.metadata,importlib.util,json,math,os,pathlib,random,re,stat,statistics,sys
sys.dont_write_bytecode=True
D=de.Decimal;de.getcontext().prec=36
COB=dt.date(2013,1,2);INIT_SETTLE=dt.date(2013,1,3);START=dt.date(2013,1,1);END=dt.date(2017,1,31)
TOL=D(".000001");LIMIT=131072;BOOT_N=2000;BLOCK=20;BOOT_SEED=2026122813;RANDOM_SEED=28132016
PINS={"contract":"4f01c92429fac670d4705f70bc369c0a133651556ba0a3904731c03bc5ffef27","d1a":"b8c5e51912124758a82e98ad42e3fc9f0a5bea84cd6fdfed490d2e59ab3fad8a","calendar":"0b3741609f37adf9d1bd2d2f322e7dc494f1594f937c2dda7283c539695f2e6a","selected":"7a0f4e103d99ddc050816ee31d1e6368d518374ebbe161256154dfd85ce6366c","2013":"39d74ea51de60e1279fe47c30470b2e39dd9152d5e2cc1d4e7aa192e72f0eb58","2014":"a9e081b5c33decb22347f3d5c5f080bfe0fe85e793c9a967f94dcb7897994685","2015":"1653e2566577bbfe5ad3ad1ec58536729f75be7daefc350d74f8a3c0671c2069","2016":"6e00b4dd3be2b45440b82e42db286c3402ea7526dbd5a16d0bcdae51ef5a6127"}
WHEEL_SHA="95f523a0417949a2ab42e75094d649ade43083dd8f0b686cd4a7970e2bae5803"
HEADERS=["Gilt Name","ISIN Code","Redemption Date","Close of Business Date","Clean Price (£)","Dirty Price (£)","Accrued Interest (£)","Yield (%)","Modified Duration"]
ARMS=("STATIC_CAL","ROLL20","ROLL60","EW_MEDIAN20","ADWIN_SWITCH","RANDOM_SWITCH")
SCHEMA="ebr13-dmo-yield-risk-panel-v1"
class Hold(Exception):pass
def req(c,k):
    if not c:raise Hold(k)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path,key):
    b=pathlib.Path(path).read_bytes();req(sha(b)==PINS[key],"SOURCE_PIN_"+key);return b
def bus(d,h):
    req(START<=d<=END,"CALENDAR_SCOPE");return d.weekday()<5 and d not in h
def roll(d,h):
    while not bus(d,h):d+=dt.timedelta(days=1)
    return d
def shift(d,n,h):
    step=1 if n>=0 else -1
    while n:
        d+=dt.timedelta(days=step)
        if bus(d,h):n-=step
    return d
def sched(days,d):
    g=sorted(dt.date(y,m,k) for y in range(d.year-1,d.year+2) for m,k in days)
    return max(q for q in g if q<=d),min(q for q in g if q>d)
def annual_dates(year,hol):
    a=dt.date(year,1,1);z=dt.date(year,12,31)
    return [a+dt.timedelta(days=i) for i in range((z-a).days+1) if bus(a+dt.timedelta(days=i),hol)]
def capture(contract,d1a,calendar,selected,p2013,p2014,p2015,p2016):
    import xlrd
    pin(contract,"contract");spec=importlib.util.spec_from_file_location("fixed_dmo_contract",contract)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);pin(contract,"contract")
    def book(path,key):return xlrd.open_workbook(file_contents=pin(path,key),on_demand=True,ignore_workbook_corruption=False)
    def dat(c,b):
        if c.ctype==xlrd.XL_CELL_DATE:return xlrd.xldate_as_datetime(c.value,b.datemode).date()
        if c.ctype==xlrd.XL_CELL_TEXT:
            for f in ("%d/%m/%Y","%d-%b-%Y","%d %b %Y","%Y-%m-%d"):
                try:return dt.datetime.strptime(c.value.strip(),f).date()
                except ValueError:pass
        return None
    def ident(c):
        if c.ctype!=xlrd.XL_CELL_TEXT:return None
        x=c.value.strip().upper()
        if not re.fullmatch(r"GB[A-Z0-9]{9}[0-9]",x):return None
        d="".join(str(ord(k)-55) if k.isalpha() else k for k in x)
        if sum((int(k) if i%2==0 else (int(k)*2)//10+(int(k)*2)%10) for i,k in enumerate(d[::-1]))%10:return None
        return x
    def number(c):
        if c.ctype!=xlrd.XL_CELL_NUMBER:return None
        x=D(str(c.value));return x if x.is_finite() else None
    cb=book(calendar,"calendar");req(cb.nsheets==1,"CALENDAR_SHEET")
    cs=cb.sheet_by_index(0);req(cs.ncols==1 and any(str(cs.cell_value(i,0)).strip()=="UK BANK HOLIDAYS" for i in range(min(10,cs.nrows))),"CALENDAR_HEADER")
    dates=[]
    for i in range(cs.nrows):
        q=dat(cs.cell(i,0),cb)
        if q is not None and START<=q<=END:dates.append(q)
    supplied=json.loads(pin(selected,"selected"))
    req(type(supplied) is list and len(supplied)==33 and sorted(q.isoformat() for q in dates)==supplied and len(set(dates))==33,"CALENDAR_SELECTION")
    hol=set(dates);req(all(sum(q.year==y for q in hol)==8 for y in range(2013,2017)) and sum(q.year==2017 for q in hol)==1,"CALENDAR_COUNTS")
    cb.release_resources()
    year_dates={y:annual_dates(y,hol) for y in range(2013,2017)}
    req(all(len(v)==253 for v in year_dates.values()),"BUSINESS_COUNTS")
    all_dates=sum((year_dates[y] for y in range(2013,2017)),[]);req(len(all_dates)==1012 and all_dates[0]==COB,"FIXED_CLOCK")
    b=book(d1a,"d1a");s=b.sheet_by_index(0)
    req(b.nsheets==1 and (s.nrows,s.ncols)==(97,9) and s.cell_value(0,2).strip()=="GILTS IN ISSUE ON 02 JANUARY 2013","D1A_STRUCTURE")
    heads=[(8,"Conventional Gilts"),(53,"Index-linked Gilts (3-month Indexation Lag)"),(70,"Index-linked Gilts (8-month Indexation Lag)"),(79,'Undated Gilts (non "rump")'),(83,'"Rump" Gilts')]
    req(all(" ".join(s.cell_value(i,0).split())==k and s.cell_value(i,1).strip()=="ISIN Code" for i,k in heads),"D1A_CLASSES")
    ids={};all_ids=set()
    for j,(start,_) in enumerate(heads):
        stop=heads[j+1][0] if j+1<len(heads) else s.nrows
        for i in range(start+1,stop):
            x=ident(s.cell(i,1))
            if x is None:continue
            req(x not in all_ids,"D1A_DUPLICATE");all_ids.add(x)
            if j==0:ids[x]=i
    req(len(ids)==38 and len(all_ids)==69,"D1A_COUNTS")
    bp=book(p2013,"2013");sp=bp.sheet_by_index(0)
    def header(sheet):
        req(all(" ".join(str(sheet.cell_value(4,i)).split())==v for i,v in enumerate(HEADERS)),"PRICE_HEADER")
    header(sp);initial={}
    for i in range(5,sp.nrows-3):
        if dat(sp.cell(i,3),bp)!=COB:continue
        x=ident(sp.cell(i,1))
        if x:
            req(x not in initial,"INITIAL_DUPLICATE");initial[x]=i
    req(len(initial)==241 and all_ids<=set(initial),"INITIAL_MATCH")
    contracts={};reject=collections.Counter()
    for x,r in ids.items():
        maturity=dat(s.cell(r,2),b);issue=dat(s.cell(r,3),b);ex=dat(s.cell(r,5),b)
        if maturity is None or issue is None or ex is None or not issue<=COB<INIT_SETTLE<maturity or dat(sp.cell(initial[x],2),bp)!=maturity:
            reject["dates"]+=1;continue
        coupon=mod.coupon_name(s.cell_value(r,0),maturity)
        if coupon is None:reject["name"]+=1;continue
        days=mod.dividend_days(s.cell_value(r,4))
        if days is None or (maturity.month,maturity.day) not in days:reject["cycle"]+=1;continue
        past,nxt=sched(days,INIT_SETTLE)
        if (past-issue).days<366:reject["first_coupon"]+=1;continue
        if not past<=ex<nxt or ex.weekday()>=5 or not 1<=(nxt-ex).days<=20:reject["ex"]+=1;continue
        clean,dirty,ai=(number(sp.cell(initial[x],i)) for i in (4,5,6))
        if any(v is None for v in (clean,dirty,ai)) or clean<=0 or dirty<=0:reject["price"]+=1;continue
        predicted=mod.accrued(coupon,past,nxt,INIT_SETTLE,ex)
        ok=abs(clean-mod.quant(clean,mod.Q2))<=TOL and abs(predicted-ai)<=TOL and abs(mod.quant(clean+ai)-dirty)<=TOL and abs(mod.quant(clean+predicted)-dirty)<=TOL
        if not ok:reject["arithmetic"]+=1;continue
        req(shift(roll(nxt,hol),-7,hol)==ex,"INITIAL_CALENDAR_CONTRACT")
        contracts[x]=maturity
    req(len(contracts)==33 and dict(reject)=={"first_coupon":5},"PRIOR33_REPRODUCTION")
    b.release_resources()
    fixed={x:m for x,m in contracts.items() if m>END};req(len(fixed)>=5,"COHORT_TOO_SMALL")
    # Membership decided exclusively by original initial contract and prospective maturity rule.
    all_values={q:{} for q in all_dates};daily_bad=collections.Counter()
    for y,path in ((2013,p2013),(2014,p2014),(2015,p2015),(2016,p2016)):
        if y==2013:pb,ps=bp,sp
        else:pb=book(path,str(y));ps=pb.sheet_by_index(0);header(ps)
        seen_dates=set();seen=set()
        for i in range(5,ps.nrows-3):
            q=dat(ps.cell(i,3),pb)
            if q is None:continue
            req(q.year==y and q in all_values,"PRICE_DATE");seen_dates.add(q)
            x=ident(ps.cell(i,1))
            if x not in fixed:continue
            key=(q,x);req(key not in seen,"MEMBER_DUPLICATE");seen.add(key)
            mat=dat(ps.cell(i,2),pb);yield_pct=number(ps.cell(i,7))
            if mat!=fixed[x] or yield_pct is None or abs(yield_pct)>100:
                daily_bad["invalid_member_row"]+=1;continue
            all_values[q][x]=yield_pct
        req(seen_dates==set(year_dates[y]),"RAW_DATE_COVERAGE")
        pb.release_resources()
    rows=[];prior=None;full_days=0;valid_labels=0
    for date in all_dates:
        current=all_values[date] if len(all_values[date])==len(fixed) else None
        full_days+=current is not None
        v=None
        if current is not None and prior is not None:
            v=float(statistics.median(abs(current[x]-prior[x])*100 for x in fixed));valid_labels+=1
        rows.append({"date":date.isoformat(),"risk_bp":v})
        prior=current
    panel={"schema":SCHEMA,"source_sha256":PINS,"initial_contracts":33,"maturity_buffer_members":len(fixed),"full_days":full_days,"valid_labels":valid_labels,"invalid_member_rows":daily_bad["invalid_member_row"],"rows":rows}
    validate_panel(panel);return panel
def validate_panel(panel):
    req(type(panel) is dict and set(panel)=={"schema","source_sha256","initial_contracts","maturity_buffer_members","full_days","valid_labels","invalid_member_rows","rows"},"PANEL_FIELDS")
    req(panel["schema"]==SCHEMA and panel["source_sha256"]==PINS and panel["initial_contracts"]==33,"PANEL_IDENTITY")
    req(type(panel["maturity_buffer_members"]) is int and 5<=panel["maturity_buffer_members"]<=33,"PANEL_COHORT")
    rows=panel["rows"];req(type(rows) is list and len(rows)==1012,"PANEL_ROWS")
    seen=[];valid=0
    for r in rows:
        req(type(r) is dict and set(r)=={"date","risk_bp"} and type(r["date"]) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}",r["date"]),"PANEL_ROW")
        q=dt.date.fromisoformat(r["date"]);req(2013<=q.year<=2016 and q.weekday()<5,"PANEL_DATE");seen.append(q)
        v=r["risk_bp"]
        req(v is None or (type(v) in (int,float) and 0<=v<=20000 and math.isfinite(v)),"PANEL_RISK")
        valid+=v is not None
    req(rows[0]["risk_bp"] is None and seen==sorted(set(seen)) and seen[0]==COB and all(sum(q.year==y for q in seen)==253 for y in range(2013,2017)),"PANEL_CLOCK")
    req(valid==panel["valid_labels"] and type(panel["full_days"]) is int and valid<=max(0,panel["full_days"]-1) and panel["full_days"]<=1012 and type(panel["invalid_member_rows"]) is int and panel["invalid_member_rows"]>=0,"PANEL_COUNTS")
    raw=canon(panel);req(len(raw)<=LIMIT,"PANEL_SIZE");return sha(raw)
def river_dependency(root):
    import river
    from river import drift
    req(importlib.metadata.version("river")=="0.24.2" and importlib.metadata.version("numpy")=="2.3.5" and importlib.metadata.version("scipy")=="1.17.0" and importlib.metadata.version("pandas")=="2.2.3","DEPENDENCY_VERSION")
    p=pathlib.Path(root).resolve();req(pathlib.Path(river.__file__).resolve().is_relative_to(p),"RIVER_ISOLATION")
    return drift
def detector(drift):
    return drift.ADWIN(delta=.002,clock=32,max_buckets=5,min_window_length=5,grace_period=10)
def rank(cal,x):return (sum(z<x for z in cal)+.5*sum(z==x for z in cal))/len(cal)
def window(values,t,length):
    # t-2 inclusive; no t-1 or current target. Calendar slots, not last-n observed.
    a=values[t-length-1:t-1]
    return a if len(a)==length and all(v is not None for v in a) else None
def weighted_median(a):
    n=len(a);pairs=sorted((x,2**(-(n-1-i)/20)) for i,x in enumerate(a));total=math.fsum(w for _,w in pairs);s=0.
    for x,w in pairs:
        s+=w
        if 2*s>=total:return x
    return pairs[-1][0]
def random_alarm(label,cal_alarm_count,n):
    r=int.from_bytes(hashlib.sha256(f"{RANDOM_SEED}|{label}".encode("ascii")).digest()[:8],"big")
    return r*n<cal_alarm_count*2**64
def fast_end(current,alarm,t):return max(current,t+19) if alarm else current
def mean(v):return math.fsum(v)/len(v)
def percentile(v,p):
    a=sorted(v);x=(len(a)-1)*p;i=int(x);return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(x-i)
def block_ci(d):
    n=len(d);r=random.Random(BOOT_SEED);out=[]
    for _ in range(BOOT_N):
        ix=[]
        while len(ix)<n:
            s=r.randrange(n);ix.extend((s+j)%n for j in range(BLOCK))
        selected=[d[i] for i in ix[:n] if d[i] is not None]
        if not selected:return None
        out.append(mean(selected))
    return [percentile(out,.025),percentile(out,.975)]
def evaluate(panel,drift):
    digest=validate_panel(panel);v=[None if r["risk_bp"] is None else float(r["risk_bp"]) for r in panel["rows"]]
    # 2014 first decision at index253; 2013-12-31/index252 is not mature yet.
    cal=[x for x in v[1:252] if x is not None];req(len(cal)<=251,"CALIBRATION_BOUNDS")
    targets=sum(x is not None for x in v[253:]);base={"schema":"ebr13-dmo-risk-result-v1","panel_sha256":digest,"source_sha256":PINS,"members":panel["maturity_buffer_members"],"calibration_possible":251,"calibration_valid":len(cal),"evaluation_possible":759,"evaluation_label_valid":targets,"forecast_common":None,"hold_reason":None,"alarms":None,"arms":None,"primary":None,"status":None,"raw_rows_public":0,"real_orders":0,"esa":False,"independent_oos":False}
    if len(cal)<226 or targets<684:
        base["status"]="HOLD_LABEL_COVERAGE";base["hold_reason"]="90_PERCENT_FIXED_CLOCK";return base
    med=statistics.median(cal);ad=detector(drift);cal_alarms=0
    # Warm-up CDF is a fixed transform learned on calibration only, not a forecast evaluation.
    for z in cal:
        ad.update(rank(cal,z));cal_alarms+=bool(ad.drift_detected)
    fast=-1;rand_fast=-1;processed=251;alarms=ra=missing_updates=0;fast_common=rand_common=0
    predictions={a:[] for a in ARMS};detection_width=[];adwin_flags=[];random_flags=[]
    for t in range(253,1012):
        mature=t-2
        # First decision uses warm state through index251; later updates one newly matured label.
        if mature>processed:
            req(mature==processed+1,"MATURE_CLOCK");z=v[mature];processed=mature
            if z is None:missing_updates+=1
            else:
                ad.update(rank(cal,z));flag=bool(ad.drift_detected);alarms+=flag;fast=fast_end(fast,flag,t)
                rf=random_alarm(panel["rows"][mature]["date"],cal_alarms,len(cal));ra+=rf;rand_fast=fast_end(rand_fast,rf,t)
        detection_width.append(float(ad.width));adwin_flags.append(t<=fast);random_flags.append(t<=rand_fast)
        w20=window(v,t,20);w60=window(v,t,60)
        # Same strictly complete calendar window for all forecasts, no compression or imputation.
        if w20 is None or w60 is None:
            for a in ARMS:predictions[a].append(None)
            continue
        a20=statistics.median(w20);a60=statistics.median(w60)
        choices={"STATIC_CAL":med,"ROLL20":a20,"ROLL60":a60,"EW_MEDIAN20":weighted_median(w60),"ADWIN_SWITCH":a20 if t<=fast else a60,"RANDOM_SWITCH":a20 if t<=rand_fast else a60}
        for a,x in choices.items():predictions[a].append(x)
    matched=[i for i,t in enumerate(range(253,1012)) if v[t] is not None and predictions["ROLL60"][i] is not None]
    n=len(matched);base["forecast_common"]=n;fast_common=sum(adwin_flags[i] for i in matched);rand_common=sum(random_flags[i] for i in matched)
    base["alarms"]={"calibration_warmup":cal_alarms,"evaluation_adwin":alarms,"evaluation_random":ra,"missing_mature_updates":missing_updates,"adwin_fast_common_days":fast_common,"random_fast_common_days":rand_common,"mean_window_width":mean(detection_width)}
    if n<684:
        base["status"]="HOLD_FORECAST_COVERAGE";base["hold_reason"]="90_PERCENT_COMMON_CALENDAR";return base
    # Every forecast is precomputed by explicit lag-only access; now score shared historical targets.
    arms={};loss={}
    for a in ARMS:
        errors=[predictions[a][i]-v[253+i] for i in matched];abs_err=[abs(x) for x in errors]
        loss[a]=dict(zip(matched,abs_err));arms[a]={"mae_bp":mean(abs_err),"median_abs_error_bp":statistics.median(abs_err),"q95_abs_error_bp":percentile(abs_err,.95),"mean_error_bp":mean(errors),"matched_days":n}
    d=[loss["ROLL60"][i]-loss["ADWIN_SWITCH"][i] if i in loss["ROLL60"] else None for i in range(759)]
    gain=mean([x for x in d if x is not None]);ci=block_ci(d);den=arms["ROLL60"]["mae_bp"];rel=gain/den if den>0 else None
    base["arms"]=arms;base["primary"]={"contrast":"ROLL60_MINUS_ADWIN_SWITCH_MAE","improvement_bp":gain,"relative_improvement":rel,"ci95_bp":ci}
    if ci is None or rel is None:base["status"]="HOLD_BASELINE_OR_INTERVAL"
    else:base["status"]="SUPPORTED_SCOPED_DESCRIPTIVE" if rel>=.05 and ci[0]>0 else "NOT_SUPPORTED_SCOPED_DESCRIPTIVE"
    return base
def write_private_panel(panel,path):
    p=pathlib.Path(path);req(p.parent.is_dir() and stat.S_IMODE(p.parent.stat().st_mode)&0o077==0 and not p.exists(),"PRIVATE_DESTINATION")
    raw=canon(panel);validate_panel(panel);fd=os.open(str(p),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,"O_NOFOLLOW",0),0o600)
    with os.fdopen(fd,"wb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
    req(stat.S_IMODE(p.stat().st_mode)==0o600 and p.read_bytes()==raw,"PANEL_READBACK")
    return {"status":"PRIVATE_PANEL_CAPTURED","panel_sha256":sha(raw),"panel_bytes":len(raw),"members":panel["maturity_buffer_members"],"full_days":panel["full_days"],"valid_labels":panel["valid_labels"],"invalid_member_rows":panel["invalid_member_rows"],"science_main_runs":0,"raw_rows_public":0}
def controls(drift):
    v=list(range(100));req(window(v,70,20)==list(range(49,69)),"LAG_EXACT");v[69]=100000;v[70]=100000
    req(window(v,70,20)==list(range(49,69)),"NO_FUTURE")
    v[60]=None;req(window(v,70,20) is None,"MISSING_NO_COMPRESS")
    req(rank([0,1,1,2],1)==.5,"ECDF_TIES")
    req(weighted_median([2.]*60)==2.,"WEIGHTED_CONSTANT")
    req(fast_end(-1,True,100)==119 and fast_end(119,False,101)==119 and fast_end(119,True,110)==129,"ALARM_EXPIRY")
    req(not random_alarm("2014-01-02",0,251) and random_alarm("2014-01-02",251,251),"RANDOM_EXTREMES")
    req(block_ci([0.]*759)==[0.,0.],"BLOCK_CONSTANT")
    ad=detector(drift);n=0
    for x in [0.]*1024+[1.]*1024:ad.update(x);n+=bool(ad.drift_detected)
    req(n>=1,"ORIGINAL_ADWIN_SYNTHETIC_CHANGE")
    print(json.dumps({"status":"PASS","controls":9,"river_artificial_alarm_count":n,"actual_source_reads":0,"science_main_runs":0}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true");p.add_argument("--capture",action="store_true");p.add_argument("--evaluate",action="store_true");p.add_argument("--river-root");p.add_argument("--panel");p.add_argument("--panel-sha256")
    for k in ("contract","d1a","calendar","selected","p2013","p2014","p2015","p2016","out"):p.add_argument("--"+k)
    a=p.parse_args()
    try:
        req(sum((a.control,a.capture,a.evaluate))==1,"EXACT_ONE_MODE")
        src=[getattr(a,k) for k in ("contract","d1a","calendar","selected","p2013","p2014","p2015","p2016")]
        if a.control:
            req(a.river_root and not any(src) and not a.panel and not a.panel_sha256 and not a.out,"CONTROL_SCOPE");controls(river_dependency(a.river_root))
        elif a.capture:
            req(all(src) and a.out and not a.panel and not a.panel_sha256 and not a.river_root,"CAPTURE_SCOPE");out=pathlib.Path(a.out);req(out.parent.is_dir() and stat.S_IMODE(out.parent.stat().st_mode)&0o077==0 and not out.exists(),"PRIVATE_DESTINATION");print(json.dumps(write_private_panel(capture(*src),a.out),sort_keys=True))
        else:
            req(a.river_root and a.panel and a.panel_sha256 and not any(src) and not a.out,"EVALUATION_SCOPE")
            drift=river_dependency(a.river_root);b=pathlib.Path(a.panel).read_bytes();req(len(b)<=LIMIT and sha(b)==a.panel_sha256,"PANEL_PIN");panel=json.loads(b);req(canon(panel)==b,"PANEL_CANONICAL")
            print(json.dumps(evaluate(panel,drift),sort_keys=True,indent=2,allow_nan=False))
    except Hold as e:print(json.dumps({"status":"HOLD","reason":str(e)}));sys.exit(2)
    except Exception as e:print(json.dumps({"status":"HOLD_RUNTIME","exception_type":type(e).__name__}));sys.exit(2)
