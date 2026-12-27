"""X06d fixed exploratory reference-price candidate screen, private noncommercial.
No real execution, price availability or strategy admission claim.
"""
import argparse,csv,datetime as dt,hashlib,importlib,io,itertools,json,math,os,random,stat,statistics,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PROTOCOL_SHA="28aa06559bc7f1660fc077180a69a80eb8c2e5c78effc05e0cc5de8c1971f212"
X06A_SHA="a9e68e20c1cbefdd543413001b393860442b72b336ced94b684dd0579669fd25"
X07A_SHA="e0ec5e04a9e50b87d98674a63c51b89d80bb1d8da28a06169b27a71cd34516fc"
SEED=2026122710
PERM_SEED=2026122711
ARMS=("UNIFORM","KNOWLEDGE","FEATURE_PERMUTED")
ASSETS=("BTC","ETH"); DEV=range(2018,2023); COMP=range(2023,2026)
COSTS=(.0005,.001,.0025)
DAY=dt.timedelta(days=1)

class Hold(Exception):pass
def need(ok,why):
    if not ok:raise Hold(why)
def sh(b):return hashlib.sha256(b).hexdigest()
def canonical(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def output(path,o):
    b=json.dumps(o,sort_keys=True,indent=2,allow_nan=False).encode()+b"\n"
    with path.open("xb") as f:f.write(b)
    return {"sha256":sh(b),"bytes":len(b)}
def pinned(path,h):
    need(path.is_file() and not path.is_symlink(),"PIN_FILE_REQUIRED")
    raw=path.read_bytes();need(sh(raw)==h,"PIN_MISMATCH");return raw
def dependencies():
    pinned(ROOT/"preregistered-protocol.json",PROTOCOL_SHA)
    pinned(ROOT/"x06a.py",X06A_SHA);pinned(ROOT/"x07a.py",X07A_SHA)
    sys.path.insert(0,str(ROOT))
    import numpy as np
    need(np.__version__=="2.3.5","NUMPY_VERSION")
    x=importlib.import_module("x06a");r=importlib.import_module("x07a")
    need(Path(x.__file__).resolve()==ROOT/"x06a.py" and Path(r.__file__).resolve()==ROOT/"x07a.py","IMPORT_ORIGIN")
    return np,x,r
def term(x):return ["term","n",x]
def cmp(op,feature,threshold):return [op,term(feature),term(str(threshold))]
def template(k):
    q=k%8;s=(k//8)%2;u=(k//16)%2
    vals=[
      cmp("gt","body",s),cmp("lt","body",-s),
      cmp("gt","delta5",s),cmp("lt","delta5",-s),
      ["and",cmp("gt","body",s),cmp("gt","delta5",u)],
      ["and",cmp("lt","body",-s),cmp("gt","delta5",u)],
      ["and",cmp("gt","delta1",s),cmp("gt","body",u)],
      ["and",cmp("gt","delta1",s),cmp("lt","body",-u)]]
    return vals[q]
def feature_permute(ast,mapping):
    if ast[0]=="term":
        return ["term",ast[1],mapping.get(ast[2],ast[2])]
    return [ast[0],*[feature_permute(y,mapping) for y in ast[1:]]]
def proposals(x):
    arms={a:[] for a in ARMS};f=("body","delta1","delta5")
    for i in range(64):
        base=x.generate(random.Random(SEED+i*100003))
        arms["UNIFORM"].append((base,{"kind":"ORIGINAL_RANDOM","seed":SEED+i*100003}))
        if i%2==0:
            for a in ARMS[1:]:arms[a].append((base,{"kind":"PAIRED_ORIGINAL_RANDOM","seed":SEED+i*100003}))
        else:
            k=(i-1)//2;g=template(k);shift=random.Random(PERM_SEED+i*100003).choice((1,2))
            perm={f[j]:f[(j+shift)%3] for j in range(3)}
            arms["KNOWLEDGE"].append((g,{"kind":"FIXED_KNOWLEDGE_TEMPLATE","template_index":k}))
            arms["FEATURE_PERMUTED"].append((feature_permute(g,perm),{"kind":"MATCHED_FEATURE_DERANGEMENT","template_index":k,"mapping":perm}))
    need(all(len(v)==64 for v in arms.values()),"PROPOSAL_BUDGET")
    return arms
def parse_range(raw,start,end):
    prices={}
    rd=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    need(rd.fieldnames is not None and {"time","PriceUSD"}<=set(rd.fieldnames),"SOURCE_COLUMNS")
    for row in rd:
        t=dt.datetime.fromisoformat(row["time"].replace("Z","+00:00"));d=t.date()
        if not start<=d<=end:continue
        need((t.hour,t.minute,t.second,t.microsecond)==(0,0,0,0) and
             (t.utcoffset() is None or t.utcoffset()==dt.timedelta(0)),"DATE_NOT_UTC_MIDNIGHT")
        need(d not in prices,"DUPLICATE_DATE")
        p=float(row["PriceUSD"]);need(math.isfinite(p) and p>0,"INVALID_PRICE");prices[d]=p
    dates=[start+i*DAY for i in range((end-start).days+1)]
    need(sorted(prices)==dates,"DATE_COVERAGE")
    ret={d:math.log(prices[d])-math.log(prices[d-DAY]) for d in dates[1:]}
    need(all(math.isfinite(v) for v in ret.values()),"NONFINITE_RETURN")
    return ret,len(prices)
def q(v):
    need(math.isfinite(v),"FEATURE_NONFINITE")
    return 0 if abs(v)<.5 else (1 if abs(v)<1.5 else 2)*(1 if v>0 else -1)
def feature(ret,t,m):
    need(math.isfinite(m) and m>0,"SCALE")
    v=ret[t-2*DAY]
    return [q(v/m),q((v-ret[t-3*DAY])/m),q(math.fsum(ret[t-k*DAY] for k in range(2,7))/(math.sqrt(5)*m))]
def panel(np,ret,m,years):
    result={}
    for year in years:
        begin=dt.date(year,1,1);end=dt.date(year,12,31)
        dates=[begin+i*DAY for i in range((end-begin).days+1)]
        f=np.asarray([feature(ret,t,m) for t in dates],dtype=np.int64);y=np.asarray([ret[t] for t in dates],dtype=float)
        need(f.shape==(len(dates),3) and np.isfinite(y).all(),"PANEL")
        result[year]=(f,y)
    return result
def score_year(np,a,y,fee):
    a=np.asarray(a,dtype=np.int64);need(len(a)==len(y) and len(a)>0 and np.isin(a,(0,1)).all(),"EXPOSURE_SHAPE")
    turn=np.abs(np.diff(np.r_[0,a,0]))
    gross=a*y;net=gross-fee*turn[:-1];net[-1]-=fee*turn[-1]
    cum=np.r_[0.,np.cumsum(net)];peak=np.maximum.accumulate(cum)
    result={"net_log_proxy":float(np.sum(net)),"gross_log_proxy":float(np.sum(gross)),
            "hypothetical_cost_log_units":float(fee*np.sum(turn)),"turnover":int(np.sum(turn)),
            "exposure_fraction":float(np.mean(a)),"drawdown_proxy":float(-np.expm1(np.min(cum-peak))),
            "worst_single_day_net_log_proxy":float(np.min(net))}
    need(all(math.isfinite(v) for v in result.values()),"SCORE_NONFINITE")
    return result
def calc_metrics(np,x,ast,panel_map,special=None):
    years=[];beh=[]
    for asset in ASSETS:
        for yr,(f,y) in sorted(panel_map[asset].items()):
            if special is None:a=x.interpret(ast,f).astype(np.int64)
            else:a=np.full(len(y),special,dtype=np.int64)
            beh.append(a)
            years.append({"asset":asset,"year":yr,
                          "cost_metrics":{str(fee):score_year(np,a,y,fee) for fee in COSTS}})
    notes={}
    for fee in COSTS:
        rs=[z["cost_metrics"][str(fee)] for z in years]
        vals=[r["net_log_proxy"] for r in rs]
        notes[str(fee)]={"worst_year_net_log_proxy":min(vals),"mean_year_net_log_proxy":math.fsum(vals)/len(vals),
                         "max_drawdown_proxy":max(r["drawdown_proxy"] for r in rs),
                         "total_turnover":sum(r["turnover"] for r in rs),
                         "total_cost_log_proxy":math.fsum(r["hypothetical_cost_log_units"] for r in rs),
                         "positive_asset_years":sum(v>0 for v in vals),"asset_years":len(vals)}
    return {"asset_year_metrics":years,"fee_summary":notes},x.fid(np.concatenate(beh))
def screen(np,x,pan):
    ledger={};selections={};cross_ast={};cross_beh={};ast_checks=0;beh_checks=0;prop=proposals(x)
    for arm in ARMS:
        rows=[];seen_ast=set();seen_beh=set();eligible=[]
        for i,(ast,provenance) in enumerate(prop[arm]):
            row={"attempt":i,"ast":ast,"provenance":provenance}
            try:
                n=x.validate(ast);cid=x.digest(ast);metrics,bh=calc_metrics(np,x,ast,pan)
                row.update({"ast_id":cid,"nodes":n,"dev_behavior_sha256":bh,"development":metrics})
                bytes_=canonical(metrics)
                if cid in cross_ast:
                    need(cross_ast[cid]==bytes_,"SHARED_AST_SCORE_MISMATCH");ast_checks+=1
                else:cross_ast[cid]=bytes_
                if bh in cross_beh:
                    need(cross_beh[bh]==bytes_,"SHARED_BEHAVIOR_SCORE_MISMATCH");beh_checks+=1
                else:cross_beh[bh]=bytes_
                if cid in seen_ast:row["status"]="STRUCTURE_DUPLICATE"
                elif bh in seen_beh:row["status"]="BEHAVIOR_DUPLICATE"
                else:row["status"]="UNIQUE_SCREENED"
                seen_ast.add(cid);seen_beh.add(bh)
                if row["status"]=="UNIQUE_SCREENED":
                    s=metrics["fee_summary"][str(COSTS[-1])]
                    if s["worst_year_net_log_proxy"]>0:
                        eligible.append(((-s["worst_year_net_log_proxy"],-s["mean_year_net_log_proxy"],s["total_turnover"],n,cid),row))
                    else:row["disposition"]="WORST_NONPOSITIVE"
                else:row["disposition"]=row["status"]
            except (ValueError,TypeError,IndexError,ArithmeticError) as e:
                # Invalid attempt is retained, no refill and no raw exception text.
                row.update({"status":"INVALID","disposition":"INVALID","reason_type":type(e).__name__})
            rows.append(row)
        ordered=[r for _,r in sorted(eligible,key=lambda item:item[0])]
        for j,row in enumerate(ordered):row["disposition"]="NOMINATED" if j<3 else "CAPACITY"
        kept=ordered[:3]
        selections[arm]=[{"ast":r["ast"],"ast_id":r["ast_id"],"attempt":r["attempt"],"nodes":r["nodes"]} for r in kept]
        need(len(rows)==64 and all("disposition" in r for r in rows),"SCREEN_LEDGER")
        ledger[arm]=rows
    return ledger,selections,{"shared_ast_metric_checks":ast_checks,"shared_behavior_metric_checks":beh_checks}
def controls(np,x):
    p=proposals(x);valid_guided=0;paired=0
    for i in range(64):
        if i%2==0:
            need(p[ARMS[0]][i][0]==p[ARMS[1]][i][0]==p[ARMS[2]][i][0],"PAIRED_RANDOM")
            paired+=1
        else:
            a,pr=p[ARMS[1]][i];b,qr=p[ARMS[2]][i]
            need(feature_permute(a,qr["mapping"])==b and x.validate(a)==x.validate(b),"GUIDED_MATCH")
            valid_guided+=1
    y=np.array([.03,-.01,.02]);a=np.array([1,0,1]);fee=.0025
    m=score_year(np,a,y,fee)
    scalar=sum(float(xi)*float(yi) for xi,yi in zip(a,y))-fee*((1-0)+abs(0-1)+abs(1-0)+1)
    need(abs(m["net_log_proxy"]-scalar)<1e-12 and m["turnover"]==4,"SCALAR_COST_CONTROL")
    cash=score_year(np,np.zeros(3,dtype=int),y,fee);hold=score_year(np,np.ones(3,dtype=int),y,fee)
    need(cash["net_log_proxy"]==0 and cash["turnover"]==0 and cash["drawdown_proxy"]==0,"CASH_CONTROL")
    need(abs(hold["net_log_proxy"]-(sum(y)-2*fee))<1e-12 and hold["turnover"]==2,"HOLD_CONTROL")
    t=dt.date(2000,1,10);ret={t-i*DAY:float((i%3)-1) for i in range(8)}
    pre=feature(ret,t,1.);ret[t]=99.;ret[t-DAY]=-99.;need(pre==feature(ret,t,1.),"CAUSAL_PREFIX")
    # Tiny identical synthetic per-asset-year panel tests reuse, not historical slices.
    f=np.array([[-2,0,1],[0,1,-1],[2,-2,2]],dtype=np.int64)
    mini={asset:{2000:(f,y)} for asset in ASSETS}
    led,sel,checks=screen(np,x,mini)
    need(all(len(led[arm])==64 and len(sel[arm])<=3 for arm in ARMS) and
         checks["shared_ast_metric_checks"]>0 and checks["shared_behavior_metric_checks"]>0,"DEDUP_CONTROL")
    return {"status":"PASS_SCOPED_NO_MARKET_TOY_CONTROLS","paired_random_attempts":paired,
            "paired_guided_template_attempts":valid_guided,"cost_scalar":True,"cash_hold_identity":True,
            "causal_prefix":True,"tiny_panel_dedup_and_shared_metrics":checks,
            "historical_input_read":False,"real_orders":0}
def run(np,x,r,input_dir,out_dir):
    need(not out_dir.exists(),"OUTPUT_EXISTS_NO_RERUN")
    need(input_dir.is_dir() and not input_dir.is_symlink() and stat.S_IMODE(input_dir.stat().st_mode)==0o700,"PRIVATE_INPUT_DIRECTORY")
    paths={a:input_dir/(a.lower()+".csv") for a in ASSETS}
    need(all(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600 for p in paths.values()),"PRIVATE_FILE_MODE")
    raws={a:r.read_bytes(paths[a],a) for a in ASSETS} # both pins before price parsing
    out_dir.mkdir(mode=0o700)
    start=time.perf_counter();cpu=time.process_time()
    devpan={};scales={};coverage={}
    for asset in ASSETS:
        ret,n=parse_range(raws[asset],dt.date(2017,1,1),dt.date(2022,12,31))
        cal=[abs(v) for d,v in ret.items() if d.year==2017];need(len(cal)==364,"CALIBRATION_COUNT")
        m=statistics.median(cal);need(m>0 and math.isfinite(m),"CALIBRATION_SCALE")
        scales[asset]=m;devpan[asset]=panel(np,ret,m,DEV);coverage[asset]={"dev_input_closes":n,"calibration_returns":len(cal)}
    ledger,selected,checks=screen(np,x,devpan)
    baseline_dev={k:calc_metrics(np,x,None,devpan,special=i)[0] for k,i in (("CASH",0),("HOLD",1))}
    lreceipt=output(out_dir/"development-ledger.json",{"attempt_ledger":ledger,"baselines":baseline_dev,"cross_arm_metric_checks":checks})
    sreceipt=output(out_dir/"selection.json",{"development_ledger_sha256":lreceipt["sha256"],"selected":selected,
             "selection_scope":"2018–2022 only; no 2023–2025 numeric parsing at this stage"})
    # First comparison-date numeric parse after durable exclusive dev artifacts.
    comp={}
    for asset in ASSETS:
        ret,n=parse_range(raws[asset],dt.date(2022,12,1),dt.date(2025,12,31))
        comp[asset]=panel(np,ret,scales[asset],COMP);coverage[asset]["comparison_input_closes_including_warmup"]=n
    comparisons={}
    for arm in ARMS:
        comparisons[arm]=[{"ast_id":a["ast_id"],"ast":a["ast"],"comparison":calc_metrics(np,x,a["ast"],comp)[0]} for a in selected[arm]]
    baselines={k:calc_metrics(np,x,None,comp,special=i)[0] for k,i in (("CASH",0),("HOLD",1))}
    creceipt=output(out_dir/"comparison-ledger.json",{"selection_sha256":sreceipt["sha256"],
                    "comparison_by_arm":comparisons,"baselines":baselines,"scope":"Previously exposed retrospective, not independent OOS"})
    arms={}
    for a in ARMS:
        rows=ledger[a]
        dispositions={k:sum(z["disposition"]==k for z in rows) for k in sorted({z["disposition"] for z in rows})}
        nominees=[]
        for kept,comp_row in zip(selected[a],comparisons[a]):
            dr=rows[kept["attempt"]]
            nominees.append({"ast_id":kept["ast_id"],"ast":kept["ast"],"nodes":kept["nodes"],
                             "dev":dr["development"]["fee_summary"],"comparison":comp_row["comparison"]["fee_summary"]})
        arms[a]={"attempts":64,"valid_evaluations":sum(z["status"]!="INVALID" for z in rows),
                 "unique_structure_count":len({z["ast_id"] for z in rows if z["status"]!="INVALID"}),
                 "unique_dev_behavior_count":len({z["dev_behavior_sha256"] for z in rows if z["status"]!="INVALID"}),
                 "dispositions":dispositions,"nominee_count":len(nominees),"nominees":nominees,
                 "cash_only":not nominees}
    pinned(ROOT/"x06a.py",X06A_SHA);pinned(ROOT/"x07a.py",X07A_SHA)
    return {"status":"COMPLETED_SCOPED_EXPLORATORY_REFERENCE_CANDIDATE_SCREEN","actual_main_runs":1,
            "protocol_sha256":PROTOCOL_SHA,"typed_source_sha256":X06A_SHA,"reader_sha256":X07A_SHA,
            "driver_sha256":sh(Path(__file__).read_bytes()),"numpy_version":np.__version__,
            "coverage":coverage,"source_commit":"f1a36afb962731c387bb03982758ab0103063da5",
            "source_sha256":{a:sh(raws[a]) for a in ASSETS},"cost_stresses":list(COSTS),
            "attempt_budget_per_arm":64,"scope":"Prior exposed reference log proxy only, hypothetical costs, no executable returns, actual availability UNKNOWN, no independent OOS or qualification.",
            "arms":arms,"cross_arm_metric_checks":checks,"development_baselines":{k:v["fee_summary"] for k,v in baseline_dev.items()},
            "comparison_baselines":{k:v["fee_summary"] for k,v in baselines.items()},
            "private_receipts":{"development_ledger":lreceipt,"selection":sreceipt,"comparison_ledger":creceipt},
            "elapsed_seconds":time.perf_counter()-start,"cpu_seconds":time.process_time()-cpu,
            "attribution":"Coin Metrics, Inc., CC BY-NC 4.0; modified dates, log changes, scaling, hypothetical exposure and aggregate costs/risk. No endorsement.",
            "new_market_requests":0,"raw_rows_exported":0,"real_orders":0,"esa_granted":False}
def main():
    os.umask(0o077)
    a=argparse.ArgumentParser();a.add_argument("action",choices=("control","execute"));a.add_argument("--private-input",type=Path);a.add_argument("--output-dir",type=Path)
    ns=a.parse_args()
    try:
        np,x,r=dependencies()
        if ns.action=="control":res=controls(np,x);output(ROOT/"toy-control-receipt.json",res)
        else:
            need(ns.private_input is not None and ns.output_dir is not None,"PRIVATE_PATH_REQUIRED")
            need((ROOT/"toy-control-receipt.json").is_file(),"CONTROL_RECEIPT_REQUIRED")
            ctrl=json.loads((ROOT/"toy-control-receipt.json").read_bytes())
            need(ctrl["status"]=="PASS_SCOPED_NO_MARKET_TOY_CONTROLS" and ctrl["historical_input_read"] is False,"CONTROL_STATUS")
            res=run(np,x,r,ns.private_input.resolve(),ns.output_dir)
        print(json.dumps(res,sort_keys=True,indent=2,allow_nan=False));return 0
    except Exception as e:
        print(json.dumps({"status":"HOLD","reason_type":type(e).__name__,"raw_rows_exported":0,"real_orders":0},sort_keys=True));return 2
if __name__=="__main__":raise SystemExit(main())
