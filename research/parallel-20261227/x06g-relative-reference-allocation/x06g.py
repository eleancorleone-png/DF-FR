"""X06g: fixed old reference-price relative allocation research. No trading or network."""
import argparse,datetime as dt,hashlib,json,math,os,resource,stat,time
from pathlib import Path
from fractions import Fraction
START=dt.date(2017,1,1);END=dt.date(2025,12,31);DAY=dt.timedelta(days=1);ANCHOR=dt.date(2018,1,1)
YEARS=tuple(range(2018,2026));FEES=(0.0005,0.001,0.0025)
ARMS=("RELATIVE","REVERSE","EQUAL","RANDOM_BLOCK","CASH","BTC_ONLY","ETH_ONLY")
PROTOCOL_SHA="203ae1a519c57688be7eedeff58ba915bd25483ba9377a97f83194582ad4f8aa"
PARSER_SHA={"x06d":"534b3bdc89deb9a6ccc85c48484fbd9008fa4f38e480887cb288bc15bc524975","x07a":"e0ec5e04a9e50b87d98674a63c51b89d80bb1d8da28a06169b27a71cd34516fc"}
class Hold(ValueError):pass
def need(v,r):
    if not v:raise Hold(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False).encode()+b"\n"
def pinned(p,h):
    need(p.is_file() and not p.is_symlink(),"PIN_FILE")
    b=p.read_bytes();need(sha(b)==h,"PIN_MISMATCH");return b
def load_parser(path,key):
    b=pinned(path,PARSER_SHA[key])
    ns={"__name__":"x06g_reused_"+key,"__file__":str(path)}
    exec(compile(b,str(path),"exec"),ns);return ns
def weights(t,returns):
    # exact integer quarter-unit weights; fixed binary64 fsum comparison, no tolerance/tuning
    b,e=[math.fsum(returns[a][t-i*DAY] for i in range(2,22)) for a in ("BTC","ETH")]
    r=(3,1) if b>e else ((1,3) if b<e else (2,2))
    u=hashlib.sha256(("X06g-20261228:"+str((t-ANCHOR).days//20)).encode()).digest()[0]
    return {"RELATIVE":r,"REVERSE":r[::-1],"EQUAL":(2,2),"RANDOM_BLOCK":(3,1) if u%2==0 else (1,3),"CASH":(0,0),"BTC_ONLY":(4,0),"ETH_ONLY":(0,4)}
def score(rows,fee):
    need(bool(rows),"EMPTY_YEAR")
    # Keep X06d annual cash reset and terminal exit charged to last scored day.
    prev=(0,0);g=[];t=[]
    for w,r in rows:
        need(len(w)==len(r)==2 and all(type(v) is int and 0<=v<=4 for v in w) and all(math.isfinite(v) for v in r),"ROW")
        g.append(math.fsum(wi*ri/4 for wi,ri in zip(w,r)));t.append(sum(abs(a-b) for a,b in zip(w,prev)));prev=w
    t[-1]+=sum(prev)
    n=[x-fee*y/4 for x,y in zip(g,t)]
    running=peak=0.;mindiff=0.
    for v in n:
        running+=v;peak=max(peak,running);mindiff=min(mindiff,running-peak)
    gross=math.fsum(g);turn=sum(t)/4;cost=fee*turn;net=math.fsum(n)
    need(abs(net-(gross-cost))<=1e-11,"NET_IDENTITY")
    return {"gross_log_proxy":gross,"net_log_proxy":net,"turnover":turn,"hypothetical_cost_log_units":cost,"drawdown_proxy":-math.expm1(mindiff),"worst_single_day_net_log_proxy":min(n)}
def control():
    t=ANCHOR;ret={"BTC":{t-i*DAY:0.01 for i in range(22)},"ETH":{t-i*DAY:0.0 for i in range(22)}}
    a=weights(t,ret);need(a["RELATIVE"]==(3,1) and a["REVERSE"]==(1,3),"RANK")
    ret["BTC"][t]=-999.;ret["BTC"][t-DAY]=-999.;need(weights(t,ret)==a,"CAUSAL")
    for i in range(2,22):ret["BTC"][t-i*DAY]=0.
    need(weights(t,ret)["RELATIVE"]==(2,2),"TIE")
    r=[((3,1),(0.02,-0.01)),((1,3),(-0.01,0.03))]
    s=score(r,.0025);gross=Fraction(3,4)*Fraction(2,100)-Fraction(1,4)*Fraction(1,100)-Fraction(1,4)*Fraction(1,100)+Fraction(3,4)*Fraction(3,100)
    need(s["turnover"]==3 and abs(s["gross_log_proxy"]-float(gross))<1e-15 and abs(s["net_log_proxy"]-float(gross-Fraction(3,400)))<1e-15,"TOY_COST")
    need(score([((0,0),(0.02,-0.01))],.0025)=={"gross_log_proxy":0.0,"net_log_proxy":0.0,"turnover":0.0,"hypothetical_cost_log_units":0.0,"drawdown_proxy":-0.0,"worst_single_day_net_log_proxy":0.0},"CASH")
    # Independent drawdown oracle on negative toy including entry/exit.
    d=score([((2,2),(-.01,-.03))],.0025)
    need(abs(d["drawdown_proxy"]-(-math.expm1(-.025)))<1e-15,"DD")
    need(weights(t,ret)["RANDOM_BLOCK"]==weights(t+19*DAY,{"BTC":{t+i*DAY:0. for i in range(-22,21)},"ETH":{t+i*DAY:0. for i in range(-22,21)}})["RANDOM_BLOCK"],"RANDOM_BLOCK")
    return {"status":"PASS_SCOPED_TOY","rank":True,"tie":True,"lag":True,"turnover_cost":True,"cash":True,"drawdown":True,"random_block":True,"historical_reads":0}
def aggregate(records,years):
    out={}
    for arm in ARMS:
        out[arm]={}
        for fee in FEES:
            rows=[r for r in records if r["arm"]==arm and r["fee"]==fee and r["year"] in years]
            need(len(rows)==len(years),"AGGREGATE_COUNT")
            out[arm][str(fee)]={"years":len(rows),"mean_net_log_proxy":math.fsum(r["net_log_proxy"] for r in rows)/len(rows),"max_annual_drawdown_proxy":max(r["drawdown_proxy"] for r in rows),"mean_gross_log_proxy":math.fsum(r["gross_log_proxy"] for r in rows)/len(rows),"total_turnover":math.fsum(r["turnover"] for r in rows),"total_hypothetical_cost":math.fsum(r["hypothetical_cost_log_units"] for r in rows)}
    return out
def main(args):
    start=time.perf_counter();cpu=time.process_time()
    need(sha(args.protocol.read_bytes())==PROTOCOL_SHA,"PROTOCOL_PIN")
    ctl=control()
    if args.action=="control":return ctl
    need(args.output is not None and args.output.parent.is_dir() and not args.output.parent.is_symlink() and stat.S_IMODE(args.output.parent.stat().st_mode)==0o700 and not args.output.exists(),"PRIVATE_OUTPUT")
    # Prior authorized exact paths supplied by operator; no discovery/network.
    reader=load_parser(args.reader,"x07a")["read_bytes"];parse=load_parser(args.parser,"x06d")["parse_range"]
    returns={};source={}
    for a,p in (("BTC",args.btc),("ETH",args.eth)):
        need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,"PRIVATE_INPUT")
        b=reader(p,a);source[a]={"bytes":len(b),"sha256":sha(b)}
        ret,n=parse(b,START,END);need(n==3287 and len(ret)==3286,"COVERAGE");returns[a]=ret
        b=None
    need(set(returns["BTC"])==set(returns["ETH"]),"PAIR_DATES")
    records=[];coverage={}
    for year in YEARS:
        d=dt.date(year,1,1);end=dt.date(year,12,31);rows={a:[] for a in ARMS};lead={"BTC":0,"ETH":0,"tie":0}
        while d<=end:
            w=weights(d,returns);r=(returns["BTC"][d],returns["ETH"][d]);b=w["RELATIVE"][0];lead["BTC" if b==3 else ("ETH" if b==1 else "tie")]+=1
            need(all(sum(w[a])==4 for a in ARMS if a!="CASH") and sum(w["CASH"])==0 and tuple(x+y for x,y in zip(w["RELATIVE"],w["REVERSE"]))==(4,4),"EXPOSURE")
            for a in ARMS:rows[a].append((w[a],r))
            d+=DAY
        coverage[str(year)]=lead
        for a in ARMS:
            for f in FEES:records.append({"year":year,"arm":a,"fee":f,**score(rows[a],f)})
    all_=aggregate(records,YEARS);dev=aggregate(records,YEARS[:5]);comp=aggregate(records,YEARS[5:])
    delta={}
    for fee in FEES:
        k=str(fee);r=all_["RELATIVE"][k];e=all_["EQUAL"][k]
        yy=[]
        for year in YEARS:
            x={q["arm"]:q for q in records if q["year"]==year and q["fee"]==fee}
            yy.append({"year":year,"net_delta":x["RELATIVE"]["net_log_proxy"]-x["EQUAL"]["net_log_proxy"],"drawdown_delta":x["RELATIVE"]["drawdown_proxy"]-x["EQUAL"]["drawdown_proxy"]})
        delta[k]={"mean_net_delta":r["mean_net_log_proxy"]-e["mean_net_log_proxy"],"max_annual_drawdown_delta":r["max_annual_drawdown_proxy"]-e["max_annual_drawdown_proxy"],"positive_years":sum(x["net_delta"]>0 for x in yy),"years":yy}
    primary=delta[str(.0025)]
    result={"status":"COMPLETE_SCOPED_HISTORICAL_EXPLORATION","primary":"SUPPORTED_SCOPED" if primary["mean_net_delta"]>=.01 and primary["max_annual_drawdown_delta"]<=.05 else "NOT_SUPPORTED","protocol_sha256":PROTOCOL_SHA,"source_sha256":sha(Path(__file__).read_bytes()),"parser_sha256":PARSER_SHA,"source":source,"coverage":coverage,"annual":records,"all":all_,"development_seen":dev,"comparison_seen":comp,"relative_minus_equal":delta,"control":ctl,"scope":"Coin Metrics, Inc., fixed f1a36afb reference PriceUSD, CC BY-NC 4.0, modified aggregated personal historical exploration, not self-financing NAV, first availability UNKNOWN, no independent OOS, no real order or strategy qualification","actual_get":0,"formal_qualification":0,"real_orders":0,"compute_wall_seconds":time.perf_counter()-start,"compute_cpu_seconds":time.process_time()-cpu,"process_peak_rss_KiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    b=canon(result)
    with args.output.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    return {"status":result["status"],"primary":result["primary"],"primary_delta":{k:v for k,v in primary.items() if k!="years"},"aggregate_bytes":len(b),"aggregate_sha256":sha(b),"resource":{k:result[k] for k in ("compute_wall_seconds","compute_cpu_seconds","process_peak_rss_KiB")}}
if __name__=="__main__":
    os.umask(0o077)
    a=argparse.ArgumentParser();a.add_argument("action",choices=("control","execute"));a.add_argument("--protocol",type=Path,required=True);a.add_argument("--reader",type=Path);a.add_argument("--parser",type=Path);a.add_argument("--btc",type=Path);a.add_argument("--eth",type=Path);a.add_argument("--output",type=Path);args=a.parse_args()
    try: print(canon(main(args)).decode(),end="")
    except Exception as e:print(canon({"status":"HOLD","reason":str(e) if isinstance(e,Hold) else type(e).__name__}).decode(),end="");raise SystemExit(2)
