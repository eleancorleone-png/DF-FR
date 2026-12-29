"""FKD daily Supertrend study. Local-only, private outputs, no network.
Input: existing seven-spot daily panel exact pinned bytes; this is not Binance Original.
One session safety lag beyond next boundary; no intrabar fills or orders.
"""
import argparse, datetime as dt, hashlib, importlib.util, json, math, os, pathlib, stat, statistics, sys
from fractions import Fraction as F
DAY=dt.timedelta(days=1)
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
PANEL_ASSETS=("CELR","ZEC","IOST","DASH","NANO_XNO","OMG","THETA")
ASSETS=PANEL_ASSETS[:2]
WARM=dt.date(2019,5,1)
PHASES={"development":("2020-01-01","2021-12-31"),"observation":("2022-01-01","2024-12-31")}
FEES=(0,5,25,50)
ARMS=("TV_ST10_3","SMA20","DONCHIAN20","HOLD","CASH")
def need(v,code):
    if not v:raise ValueError(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def iso(s):return dt.date.fromisoformat(s)
def days(a,b):return [a+i*DAY for i in range((b-a).days+1)]
def kernel(path):
    b=path.read_bytes();need(sha(b)==KERNEL_SHA,"KERNEL_PIN")
    spec=importlib.util.spec_from_file_location("fixed_faber_kernel",path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m.step
def signal(rows):
    """Rows chronological OHLC. Fixed TV reference, not claimed exact vendor parity."""
    p=None;a=None;up=None;low=None;direction=1;trs=[];closes=[];highs=[];lows=[];br=0;out=[]
    for o,h,l,c in rows:
        need(0<l<=min(o,c)<=max(o,c)<=h,"OHLC")
        tr=h-l if p is None else max(h-l,abs(h-p),abs(l-p))
        trs.append(tr)
        if len(trs)>=10:
            first=a is None
            a=sum(trs[-10:])/10 if first else (a*9+tr)/10
            bu=(h+l)/2+3*a;bl=(h+l)/2-3*a
            up=bu if first or bu<up or p>up else up
            low=bl if first or bl>low or p<low else low
            direction=1 if first else (-1 if c>up else 1) if direction==1 else (1 if c<low else -1)
            st=int(direction==-1)
        else:st=None
        # Prior completed 20 bars' high/low, strict crossing; no intrabar trigger.
        if len(highs)>=20:
            if c>max(highs[-20:]):br=1
            elif c<min(lows[-20:]):br=0
            breakout=br
        else:breakout=None
        closes.append(c);highs.append(h);lows.append(l)
        sma=int(c>sum(closes[-20:])/20) if len(closes)>=20 else None
        out.append((st,sma,breakout,1,0))
        p=c
    return out
def parse_rows(data,phase,asset):
    """Read only the requested phase+warm-up OHLC strings from exposed panel."""
    a,b=map(iso,PHASES[phase]);warm=WARM;labels=days(warm,b)
    rows=[];symbols=set()
    for d in labels:
        row=data.get(d.isoformat());need(type(row) is list and len(row)==8,"MISSING_DAY_OR_ROW")
        sym=row[0];want=("NANO" if phase=="development" else "XNO") if asset=="NANO_XNO" else asset
        need(sym==want,"SYMBOL_BOUNDARY")
        symbols.add(sym)
        need(all(type(x) is str for x in row[1:5]),"PRICE_TYPE")
        vals=tuple(F(x) for x in row[1:5])
        need(0<vals[2]<=min(vals[0],vals[3])<=max(vals[0],vals[3])<=vals[1],"OHLC")
        rows.append(vals)
    need(len(symbols)==1,"SYMBOL_BOUNDARY")
    return labels,rows,a,b
def metrics(step,rows,labels,a,b):
    decisions=signal(rows);day_idx={d:i for i,d in enumerate(labels)}
    out={}
    for k,arm in enumerate(ARMS):
        target=[]
        for execution in days(a,b-DAY):
            j=day_idx[execution]
            # Signal e-2 has closed before e-1 open; leave a full daily session.
            s=decisions[j-2][k];need(s in (0,1),"WARMUP")
            rr=rows[j+1][0]/rows[j][0]-1
            target.append((s,float(rr)))
        fee_rows={}
        for bp in FEES:
            prev=[0.,1.];wealth=peak=1.;dd=0.;turn=0.;cost=0.;netlog=0.;switches=0;positions=[];last=0
            for s,r in target:
                w=[float(s),float(1-s)];net,z,prev=step(w,prev,[r,0.],bp/10000)
                need(math.isfinite(net) and net>-1,"WEALTH");wealth*=1+net;peak=max(peak,wealth);dd=min(dd,wealth/peak-1);turn+=z;cost+=bp*z/10000
                netlog+=math.log1p(net);switches+=s!=last;last=s;positions.append(s)
            fee_rows[str(bp)]={"periods":len(target),"net_log":netlog,"net_wealth":wealth,"max_drawdown":dd,"gross_l1":turn,"fee_rate_sum":cost,"position_switch_count":switches,"long_periods":sum(positions),"terminal_target_long":last,"terminal_mark_to_open_no_forced_sale":True}
        out[arm]=fee_rows
    return out
def score(panel,phase,step):
    need(panel.get("schema")=="DF-FR.BINANCE.VISION.SEVEN_SPOT.DAILY.2019_2024.v1" and panel.get("slots")==471,"PANEL_SCHEMA")
    need(set(panel["daily"])==set(PANEL_ASSETS),"IDENTITIES")
    result={}
    for asset in ASSETS:
        labels,rows,a,b=parse_rows(panel["daily"][asset],phase,asset)
        result[asset]=metrics(step,rows,labels,a,b)
    return {"phase":phase,"fixed_dates":PHASES[phase],"fee_bp":FEES,"arms":ARMS,"status":"EXPOSED_HISTORICAL_DESCRIPTIVE_ONLY","independent_financial_evidence":"NOT_ESTABLISHED","formal_qualification":"NOT_EVALUATED","individual_asset_results":result}
def write_private(path,obj):
    b=(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    with path.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(path.read_bytes()==b,"WRITE_READBACK");return sha(b)
def controls(step):
    checks=0
    a=iso("2020-01-01");b=a+5*DAY;labels=days(a-60*DAY,b)
    rows=[(F(100),F(101),F(99),F(100)) for _ in labels]
    # Clock: flip close after signal, only later target may change. Synthetic.
    x=list(rows);j=labels.index(a);x[j]=(F(100),F(200),F(99),F(199))
    assert signal(x)[:j]==signal(rows)[:j];checks+=1
    assert signal(x)[j][1:3]==(1,1);checks+=1
    # If price gap immediately at signal open, the later executed target never receives it.
    x[j]=(F(100),F(200),F(99),F(199));x[j+1]=(F(200),F(201),F(199),F(200));x[j+2]=(F(200),F(201),F(199),F(200))
    assert signal(x)[j][1]==1;checks+=1
    q=metrics(step,rows,labels,a,b)
    assert q["CASH"]["25"]["net_wealth"]==1 and q["CASH"]["25"]["gross_l1"]==0;checks+=1
    assert abs(q["HOLD"]["25"]["net_wealth"]-.995)<1e-12 and q["HOLD"]["25"]["gross_l1"]==2;checks+=1
    assert all(q[k]["0"]["periods"]==5 for k in ARMS);checks+=1
    assert metrics(step,x,labels,a,b)["SMA20"]["0"]["long_periods"]<5;checks+=1
    # No replay of original narrow/wide counterexample; new exact-boundary control.
    z=[(F(100),F(101),F(99),F(100))]*10+[(F(100),F(106),F(99),F(106))]
    assert signal(z)[-1][0]==0;checks+=1
    assert ASSETS==("CELR","ZEC") and WARM==iso("2019-05-01");checks+=1
    assert (iso(PHASES["development"][1])-iso(PHASES["development"][0])).days==730 and (iso(PHASES["observation"][1])-iso(PHASES["observation"][0])).days==1095;checks+=1
    syn={d.isoformat():["CELR","100","101","99","100","0","0",1] for d in days(WARM,iso("2021-12-31"))}
    xx,yy,aa,bb=parse_rows(syn,"development","CELR");assert xx[0]==WARM and xx[-1]==bb and len(yy)==len(xx);checks+=1
    try:parse_rows({},"development","CELR");raise AssertionError("missing must reject")
    except ValueError:checks+=1
    print(json.dumps({"status":"PASS_SYNTHETIC_ONLY","checks":checks,"real_market_reads":0,"worker_runs":0,"new_gets":0}))
def main():
    p=argparse.ArgumentParser();p.add_argument("phase",choices=("controls",*PHASES))
    p.add_argument("--kernel",type=pathlib.Path,required=True);p.add_argument("--panel",type=pathlib.Path);p.add_argument("--panel-sha256");p.add_argument("--contract",type=pathlib.Path);p.add_argument("--contract-sha256");p.add_argument("--out",type=pathlib.Path)
    p.add_argument("--development-receipt",type=pathlib.Path);p.add_argument("--development-receipt-sha256")
    n=p.parse_args();os.umask(0o077);sys.dont_write_bytecode=True
    step=kernel(n.kernel)
    if n.phase=="controls":controls(step);return
    # Source eligibility is external, exact contract reviewed before any panel read.
    cb=n.contract.read_bytes();need(sha(cb)==n.contract_sha256,"CONTRACT_PIN");c=json.loads(cb)
    need(c=={"panel_sha256":n.panel_sha256,"schema":"DF-FR.BINANCE.VISION.SEVEN_SPOT.DAILY.2019_2024.v1","history":"EXPOSED_HISTORICAL_REVIEWED","processing":"ORIGINAL_HOST_LOCAL_ONLY_APPROVED","output":"PRIVATE_AGGREGATES_NO_TRANSFER","protocol_sha256":c.get("protocol_sha256"),"manifest_sha256":c.get("manifest_sha256")} and all(type(c[k]) is str and len(c[k])==64 for k in ("protocol_sha256","manifest_sha256")),"CONTRACT_FIELDS")
    if n.phase=="observation":
        d=n.development_receipt.read_bytes();need(sha(d)==n.development_receipt_sha256,"DEV_RECEIPT_PIN");dev=json.loads(d)
        need(dev["phase"]=="development" and dev["protocol_sha256"]==c["protocol_sha256"] and dev["panel_sha256"]==n.panel_sha256 and dev["contract_sha256"]==n.contract_sha256 and dev["status"]=="LOCAL_COMPLETE_PRIVATE_ONLY","DEV_RECEIPT")
    need(n.panel.is_file() and not n.panel.is_symlink() and stat.S_IMODE(n.panel.stat().st_mode)==0o600,"PANEL_FILE")
    raw=n.panel.read_bytes();need(sha(raw)==c["panel_sha256"] and len(raw)<=4000000,"PANEL_PIN")
    panel=json.loads(raw);need(panel["manifest_sha256"]==c["manifest_sha256"],"MANIFEST_PIN")
    r=score(panel,n.phase,step)
    n.out.mkdir(mode=0o700,exist_ok=False)
    write_private(n.out/"private-summary.json",r)
    # Do not emit economic values or derived economics outside the original host.
    receipt={"status":"LOCAL_COMPLETE_PRIVATE_ONLY","phase":n.phase,"protocol_sha256":c["protocol_sha256"],"panel_sha256":n.panel_sha256,"contract_sha256":n.contract_sha256,"economic_values_exported":0,"raw_rows_exported":0,"new_gets":0,"real_orders":0,"formal_qualification":"NOT_EVALUATED"}
    write_private(n.out/"safe-receipt.json",receipt)
    print(json.dumps({"status":"LOCAL_COMPLETE_PRIVATE_ONLY","phase":n.phase,"asset_count":len(ASSETS),"arms_per_asset":len(ARMS),"fee_scenarios":len(FEES),"periods_per_asset":(iso(PHASES[n.phase][1])-iso(PHASES[n.phase][0])).days,"economic_values_exported":0}))
if __name__=="__main__":
    try:main()
    except Exception:
        # No private row values or traceback transfer.
        print(json.dumps({"status":"HOLD_LOCAL_SOURCE_OR_CONTRACT","economic_values_exported":0}));raise SystemExit(1)
