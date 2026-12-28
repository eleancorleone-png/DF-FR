#!/usr/bin/env python3
"""Independent R17 replay of arithmetic only; never imports primary modules."""
from fractions import Fraction as Q
from html.parser import HTMLParser
from pathlib import Path
import argparse,csv,io,json,hashlib,math,random,stat,os,sys
Y=tuple(range(1971,2021))
BPS=(0,10,25,50)
ARMS=("base","acceleration","opposite","masked_random","static_low","static_high")
PINS={"stock":(656121,"127c772f0fea8763391dbf2c1c7d3ecd3a07ca2b23f81ab47af58b529e2b5647"),"cpi":(11683,"7dcdcd53d05d3b24f6a1fb348480969bff29dcca7d24cf0823785ee33be1e925")}
SEED="DF-FR/R17/US-ANNUAL/FIXED/20261228"
def req(ok,why):
    if not ok:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def read_pin(path,pin,size):
    req(path.is_file() and not path.is_symlink() and stat.S_IMODE(path.stat().st_mode)==0o600,"PRIVATE")
    b=path.read_bytes();req((len(b),sha(b))==(size,pin),"PIN");return b
class RowReader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.active=False;self.incell=False;self.rows=[]
    def handle_starttag(self,name,attrs):
        if name=="tr":req(not self.active,"NESTED");self.active=True;self.cells=[]
        elif self.active and name in ("th","td"):req(not self.incell,"CELL");self.incell=True;self.fragments=[]
    def handle_data(self,s):
        if self.incell:self.fragments.append(s)
    def handle_endtag(self,name):
        if name in ("th","td") and self.incell:self.cells.append(" ".join("".join(self.fragments).split()));self.incell=False
        elif name=="tr" and self.active:req(not self.incell,"UNCLOSED");self.rows.append(tuple(self.cells));self.active=False
def panel(stock,cpi):
    rdr=RowReader();rdr.feed(stock.decode("utf-8"));rdr.close()
    req(not rdr.active and not rdr.incell,"UNCLOSED")
    heads=[r for r in rdr.rows if r and r[0].lower()=="year"]
    req(len(heads)==1 and len(heads[0])==15 and heads[0][1]=="S&P 500 (includes dividends)" and heads[0][4]=="US T. Bond (10-year)","HEADER")
    rows=[r for r in rdr.rows if r and len(r[0])==4 and r[0].isdigit()]
    req([int(r[0]) for r in rows]==list(range(1928,2026)) and all(len(r)==15 for r in rows),"STOCK_CLOCK")
    ret={}
    for r in rows:
        y=int(r[0])
        if y not in Y:continue
        req(r[1].endswith("%") and r[4].endswith("%"),"UNIT")
        rr=(Q(r[1][:-1])/100,Q(r[4][:-1])/100)
        req(min(rr)>=-1 and max(rr)>-1,"RETURN_DOMAIN");ret[y]=rr
    cr=list(csv.reader(io.StringIO(cpi.decode("utf-8-sig"))))
    req(cr[0]==["observation_date","CPIAUCNS"] and len(cr)==625,"CPI_HEADER")
    means={}
    for y in range(1967,2019):
        block=cr[1+(y-1967)*12:1+(y-1967)*12+12]
        req(all(len(r)==2 and r[0]==f"{y:04d}-{m:02d}-01" for m,r in enumerate(block,1)),"CPI_CLOCK")
        vals=[Q(r[1]) for r in block];req(min(vals)>0,"CPI_DOMAIN");means[y]=sum(vals)/12
    return ret,means
def signs(means):
    ds={a:[] for a in ARMS}
    for y in Y:
        # No inflation calculation or engine usage, exact cross-product equivalence.
        left=means[y-2]*means[y-4];right=means[y-3]**2
        s=int(left>right)-int(left<right)
        rand=0 if not s else (1 if int(hashlib.sha256((SEED+"|"+str(y)).encode("ascii")).hexdigest()[:2],16)%2 else -1)
        for a,v in zip(ARMS,(0,s,-s,rand,-1,1)):ds[a].append(v)
    return ds
def fmean(v):return math.fsum(v)/len(v)
def std(v):
    m=fmean(v);return math.sqrt(math.fsum((x-m)**2 for x in v)/(len(v)-1))
def exact_mean(v):return sum(v,Q(0))/len(v)
def calculate(ret,means):
    sg=signs(means);mask=[abs(s) for s in sg["acceleration"]]
    x=[ret[y][0]-ret[y][1] for y in Y]
    oracle=Q(1,5)*exact_mean([m*abs(v) for m,v in zip(mask,x)])
    fixed=Q(1,5)*abs(exact_mean([m*v for m,v in zip(mask,x)]))
    ex=exact_mean(x)
    arithmetic={}
    for a,ss in sg.items():
        d=Q(1,5)*exact_mean([s*v for s,v in zip(ss,x)])
        bias=Q(1,5)*exact_mean(ss)*ex
        cv=Q(1,5)*exact_mean([(s-exact_mean(ss))*(v-ex) for s,v in zip(ss,x)])
        req(d==bias+cv and oracle>=fixed,"EXACT_IDENTITY")
        bound=all(abs(s)<=m for s,m in zip(ss,mask))
        req(not bound or abs(d)<=oracle,"EXACT_BOUND")
        arithmetic[a]={"delta_arithmetic":float(d),"allocation_bias":float(bias),"covariance":float(cv),"oracle_eligible_hindsight_upper":float(oracle),"best_fixed_eligible_direction":float(fixed),"flexible_hindsight_gap":float(oracle-fixed),"mask_bound_applies":bound}
    path={};metrics={}
    for a in ARMS:
        metrics[a]={}
        for bp in BPS:
            rate=Q(bp,10000);cash=Q(1);peak=Q(1);dd=Q(0);fees=Q(0);prev=Q(0);g=[];n=[];t=[];fl=[];lg=[];ln=[]
            for i,y in enumerate(Y):
                stock=Q(3+sg[a][i],5);bond=1-stock
                s,b=ret[y];turn=Q(1) if i==0 else 2*abs(stock-prev)
                factor=stock*(1+s)+bond*(1+b)
                fee=1-rate*turn
                req(factor>0 and fee>0 and 0<=turn<=2,"STEP")
                fees+=cash*(1-fee);cash*=factor*fee;peak=max(peak,cash);dd=min(dd,cash/peak-1)
                prev=stock*(1+s)/factor
                req(0<=prev<=1,"DRIFT")
                g.append(factor-1);n.append(factor*fee-1);t.append(turn)
                fl.append(math.log(float(fee)));lg.append(math.log(float(factor)));ln.append(math.log(float(factor*fee)))
            fg=list(map(float,g));fn=list(map(float,n))
            path[a,bp]=(g,n,t,lg,ln,fl)
            metrics[a][str(bp)]={"years":50,"annual_gross_arithmetic_mean":float(exact_mean(g)),"annual_net_arithmetic_mean":float(exact_mean(n)),
             "annual_gross_log_mean":fmean(lg),"annual_net_log_mean":fmean(ln),"annual_gross_sample_vol":std(fg),"annual_net_sample_vol":std(fn),
             "annual_close_net_drawdown":float(dd),"annual_target_drift_l1":float(exact_mean(t)),"cumulative_start_wealth_fee_cash_proxy":float(fees),"terminal_net_wealth_per_unit":float(cash)}
    rng=random.Random(2026122817)
    # Direct sample indices, not primary precomputed block sums; fixed common draws.
    draws=[]
    for i in range(2000):
        starts=[rng.randrange(50) for _ in range(10)]
        draws.append(tuple((s+k)%50 for s in starts for k in range(5)))
    def interval(v):
        z=sorted(math.fsum(v[i] for i in idx)/50 for idx in draws)
        return [z[49]*(1-.975)+z[50]*.975,z[1949]*(1-.025)+z[1950]*.025]
    diff={}
    for a in ARMS[1:]:
        diff[a]={}
        for bp in BPS:
            g,n,t,lg,ln,fl=path[a,bp];gb,nb,tb,lgb,lnb,flb=path["base",bp]
            ar=[float(u-v) for u,v in zip(g,gb)]
            grosslog=[u-v for u,v in zip(lg,lgb)]
            curvature=[u-v for u,v in zip(grosslog,ar)]
            fee=[u-v for u,v in zip(fl,flb)]
            net=[u-v for u,v in zip(ln,lnb)]
            req(all(abs(v-(w+x+y))<1e-12 for v,w,x,y in zip(net,ar,curvature,fee)),"LOG_IDENTITY")
            diff[a][str(bp)]={"arithmetic_spread_mean":fmean(ar),"gross_log_delta":fmean(grosslog),"gross_log_curvature":fmean(curvature),"fee_log_delta":fmean(fee),"net_log_delta":fmean(net),"paired_5year_2000_ci":interval(net)}
    primary=diff["acceleration"]["25"]
    return {"status":"SUPPORT_SCOPED_DESCRIPTIVE" if primary["net_log_delta"]>=.005 and primary["paired_5year_2000_ci"][0]>0 else "NOT_SUPPORTED_SCOPED_DESCRIPTIVE",
            "years":50,"eligible_years":sum(mask),"unknown_years":0,"tie_years":50-sum(mask),"arithmetic_information":arithmetic,"arms":metrics,"differences_vs_base":diff,
            "primary_cost_bp":25,"primary_material_log_annual":.005,"bootstrap_draws":2000,"bootstrap_block_years":5,"bootstrap_seed":2026122817,
            "independent_oos":False,"real_orders":0,"risk_equivalence":False}
def audit(exp,actual):
    checks=0;bad=0;worst=0.
    def walk(x,y):
        nonlocal checks,bad,worst
        if type(x)==dict:
            req(type(y)==dict and set(x)<=set(y),"AGGREGATE_FIELDS")
            for k,v in x.items():walk(v,y[k])
        elif type(x)==list:
            req(type(y)==list and len(x)==len(y),"AGGREGATE_LIST")
            for p,q in zip(x,y):walk(p,q)
        else:
            checks+=1
            if type(x)==float:
                req(type(y) in (int,float) and math.isfinite(y),"NUMERIC")
                err=abs(x-y);worst=max(worst,err)
                bad+=int(not math.isclose(x,y,abs_tol=5e-12,rel_tol=2e-12))
            else:bad+=int(type(x)!=type(y) or x!=y)
    walk(exp,actual)
    return checks,bad,worst
def main():
    ap=argparse.ArgumentParser();g=ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--control",action="store_true");g.add_argument("--verify-approved-local",action="store_true")
    for key in ("stock","cpi","aggregate"):ap.add_argument("--"+key,type=Path)
    ap.add_argument("--aggregate-sha");ap.add_argument("--aggregate-bytes",type=int)
    a=ap.parse_args()
    if a.control:
        r={y:(Q(1,10),Q(1,20)) for y in Y}
        c={y:Q(100+y-1967) for y in range(1967,2019)}
        result=calculate(r,c)
        req(result["eligible_years"]==50 and result["status"]=="NOT_SUPPORTED_SCOPED_DESCRIPTIVE","CONTROL")
        n,b,w=audit(result,result);req(b==0,"SELF")
        mutated=dict(result);mutated["years"]=51;req(audit(result,mutated)[1]==1,"MUTATE")
        print(json.dumps({"status":"PASS_SYNTHETIC","checks":3,"aggregate_leaves":n,"actual_data_reads":0,"original_engine_runs":0}));return 0
    req(os.getuid()!=0 and all((a.stock,a.cpi,a.aggregate,a.aggregate_sha,a.aggregate_bytes)),"ARGS")
    stock=read_pin(a.stock,PINS["stock"][1],PINS["stock"][0]);cpi=read_pin(a.cpi,PINS["cpi"][1],PINS["cpi"][0])
    actual=json.loads(read_pin(a.aggregate,a.aggregate_sha,a.aggregate_bytes))
    req(actual.get("source_pins")=={"stock":PINS["stock"][1],"cpi":PINS["cpi"][1],"parser":"04a6f6b9a8d91767f21531622e499e667268d86d991b1dc6edf268479987b7de","engine":"5721b28e2fe369fe6ca16816bbbeef437738bee8d3c020fbb71423aa9ecaba99"} and actual.get("actual_scoring_runs")==1 and actual.get("source_gets")==0,"PRIMARY_IDENTITY")
    ret,means=panel(stock,cpi);exp=calculate(ret,means);n,b,w=audit(exp,actual)
    req(read_pin(a.stock,PINS["stock"][1],PINS["stock"][0])==stock and read_pin(a.cpi,PINS["cpi"][1],PINS["cpi"][0])==cpi,"SOURCE_MUTATION")
    read_pin(a.aggregate,a.aggregate_sha,a.aggregate_bytes)
    print(json.dumps({"status":"PASS_SCOPED_INDEPENDENT" if b==0 else "HOLD_DIFFERENCES","primary_result":exp["status"],"aggregate_leaves":n,"discrepancies":b,"worst_abs_error":w,"exact_path_steps":6*4*50,"paired_intervals":5*4,"source_unchanged":True,"original_engine_runs":0,"source_gets":0},sort_keys=True))
    return 0 if b==0 else 3
if __name__=="__main__":
    try:sys.exit(main())
    except Exception as e:print(json.dumps({"status":"HOLD","error_type":type(e).__name__,"source_gets":0}));sys.exit(2)
