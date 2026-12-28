#!/usr/bin/env python3
"""Offline capture: two explicitly identified AEMO historical monthly CSVs only."""
import argparse,csv,datetime as dt,hashlib,io,json,os,re,stat
from collections import Counter
from decimal import Decimal as D,InvalidOperation,localcontext
from pathlib import Path
HEADER=["REGION","SETTLEMENTDATE","TOTALDEMAND","RRP","PERIODTYPE"]
PREFIX="https://www.nemweb.com.au/Reports/CURRENT/WebData/NEM/PRICEANDDEMAND/"
SOURCES={"2024-01":("PRICE_AND_DEMAND_202401_VIC1.CSV",408883),
         "2024-07":("PRICE_AND_DEMAND_202407_VIC1.CSV",412875)}
HOUR=dt.timedelta(hours=1); STEP=dt.timedelta(minutes=5)
def require(x,label):
    if not x: raise ValueError(label)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x): return (json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode("ascii")
def write_new(p,b):
    fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    require(p.read_bytes()==b,"READBACK")
def start(m):
    return dt.datetime.strptime(m,"%Y-%m")
def stamp(s):
    require(re.fullmatch(r"\d{4}/\d{2}/\d{2} \d{2}:\d{2}(:00)?",s or "") is not None,"TIMESTAMP_FORMAT")
    return dt.datetime.strptime(s,"%Y/%m/%d %H:%M:%S" if len(s)==19 else "%Y/%m/%d %H:%M")
def num(s):
    if s.strip().upper() in ("","NA","N/A","NULL"): return None
    try: v=D(s)
    except InvalidOperation: return None
    return v if v.is_finite() else None
def parse(raw,m):
    rows=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    require(next(rows,None)==HEADER,"HEADER")
    lo=start(m); hi=lo+dt.timedelta(days=31)
    expected={lo+STEP*i for i in range(1,31*288+1)}
    seen={}; c=Counter(); c["expected_intervals"]=31*288
    for row in rows:
        c["source_rows"]+=1
        require(len(row)==5,"ROW_SHAPE")
        region,ts,d,p,flag=row
        require(region=="VIC1","REGION")
        t=stamp(ts); require(t in expected,"OUT_OF_GRID"); require(t not in seen,"DUPLICATE")
        demand,price=num(d),num(p)
        if flag!="TRADE": c["non_trade"]+=1;seen[t]=None
        elif demand is None or demand<0 or price is None: c["invalid_numeric"]+=1;seen[t]=None
        else:
            c["valid_intervals"]+=1;c["negative_rrp_intervals"]+=int(price<0);c["zero_rrp_intervals"]+=int(price==0)
            seen[t]=(demand,price)
    c["absent_intervals"]=len(expected)-len(seen)
    hours=[]
    for i in range(31*24):
        t=lo+i*HOUR
        vv=[seen.get(t+j*STEP) for j in range(1,13)]
        if any(v is None for v in vv):
            hours.append([t.isoformat(timespec="minutes"),None,None])
        else:
            with localcontext() as ctx:
                ctx.prec=40
                demand=sum(v[0] for v in vv)/D(12); price=sum(v[1] for v in vv)/D(12)
            hours.append([t.isoformat(timespec="minutes"),str(demand),str(price)])
            c["valid_hours"]+=1
    c["expected_hours"]=744;c["absent_or_invalid_hours"]=744-c["valid_hours"]
    require(c["source_rows"]==c["valid_intervals"]+c["non_trade"]+c["invalid_numeric"],"COUNT_CONTRACT")
    return hours,{k:c[k] for k in ("expected_intervals","source_rows","valid_intervals","negative_rrp_intervals","zero_rrp_intervals","non_trade","invalid_numeric","absent_intervals","valid_hours","expected_hours","absent_or_invalid_hours")}
def collect(jan,jul,private_dir):
    require(private_dir.is_dir() and not private_dir.is_symlink() and stat.S_IMODE(private_dir.stat().st_mode)==0o700 and not any(private_dir.iterdir()),"FRESH_PRIVATE_DIR_0700")
    archive={"schema":"AEMO.VIC1.HOURLY.2024.JAN_JUL.v1","timezone":"+10:00","header":HEADER,"sources":{},"hours":{}}
    for m,path in (("2024-01",jan),("2024-07",jul)):
        f,n=SOURCES[m]
        require(path.name==f and path.is_file() and not path.is_symlink() and path.stat().st_size==n,"SOURCE_SIZE_OR_NAME")
        raw=path.read_bytes();require(len(raw)==n,"SOURCE_SIZE_CHANGED")
        hh,c=parse(raw,m)
        archive["sources"][m]={"url":PREFIX+f,"bytes":n,"sha256":sha(raw),"counts":c}
        archive["hours"][m]=hh
    b=canonical(archive);require(len(b)<=300000,"PANEL_BOUND")
    write_new(private_dir/"hourly-panel.json",b)
    status="PASS_SCOPED_SOURCE_PANEL" if all(archive["sources"][m]["counts"]["valid_hours"]*100>=95*744 for m in SOURCES) else "HOLD_SOURCE_COVERAGE"
    print(json.dumps({"status":status,"sources":archive["sources"],"panel":{"bytes":len(b),"sha256":sha(b)},"raw_rows_public":0},sort_keys=True,indent=2,allow_nan=False))
def control():
    line="REGION,SETTLEMENTDATE,TOTALDEMAND,RRP,PERIODTYPE\n"
    l=start("2024-01")
    for i in range(1,13):line+="VIC1,"+(l+i*STEP).strftime("%Y/%m/%d %H:%M:%S")+",120,-3,TRADE\n"
    hh,c=parse(line.encode(),"2024-01")
    assert hh[0]==["2024-01-01T00:00","120","-3"] and c["negative_rrp_intervals"]==12
    assert hh[1][1:] == [None,None] and c["absent_intervals"]==8928-12
    bad=line.replace(",TRADE",",FORECAST",1)
    hh,c=parse(bad.encode(),"2024-01");assert hh[0][1:]==[None,None] and c["non_trade"]==1
    bad=line+line.splitlines()[1]+"\n"
    try:parse(bad.encode(),"2024-01")
    except ValueError as e:assert str(e)=="DUPLICATE"
    else:raise AssertionError("duplicate not rejected")
    print(json.dumps({"status":"PASS_OFFLINE_CAP_CONTROLS","checks":4}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--control",action="store_true");p.add_argument("--jan",type=Path);p.add_argument("--jul",type=Path);p.add_argument("--private-dir",type=Path);a=p.parse_args()
    if a.control and not any((a.jan,a.jul,a.private_dir)):control()
    elif not a.control and all((a.jan,a.jul,a.private_dir)):
        try:collect(a.jan,a.jul,a.private_dir)
        except (ValueError,UnicodeError,InvalidOperation,csv.Error,OSError) as e:
            print(json.dumps({"status":"HOLD_CAPTURE","error_type":type(e).__name__}));raise SystemExit(2)
    else:p.error("Choose control or exact local sources and fresh private directory.")
