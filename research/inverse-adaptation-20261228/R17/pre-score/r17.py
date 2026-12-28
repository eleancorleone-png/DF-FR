"""R17 fixed US annual information decomposition; pure stdlib, no network or data loading."""
import hashlib,json,math,random,statistics
from fractions import Fraction as F

START,END=1971,2020
YEARS=tuple(range(START,END+1))
COSTS=(0,10,25,50)
SEED="DF-FR/R17/US-ANNUAL/FIXED/20261228"
BOOT_SEED=2026122817
DELTA=F(1,5)
ARM_NAMES=("base","acceleration","opposite","masked_random","static_low","static_high")

# Exact Faber kernel step slice; source commit b456018efd9c962202169856e8b7c4e114e29f59,
# Git blob b814a8eb4b3d44dd3f12fc86e7d1fbf591141140.
def step(w,prev,ret,c,first=False):
    T=1.0 if first else sum(abs(a-b) for a,b in zip(w,prev))
    gross=sum(x*y for x,y in zip(w,ret))
    if abs(sum(w)-1)>1e-12 or min(w)<0 or gross<=-1 or not 0<=T<=2+1e-12:raise ValueError("economic identity")
    drift=[x*(1+y)/(1+gross) for x,y in zip(w,ret)]
    if abs(sum(drift)-1)>1e-12 or min(drift)<-1e-15:raise ValueError("drift")
    return (1-c*T)*(1+gross)-1,T,drift

class Hold(ValueError):pass
def require(x,k):
    if not x:raise Hold(k)
def numeric(x,k):
    require(type(x) is not bool and x is not None,k)
    try:v=F(str(x))
    except (ValueError,TypeError,ZeroDivisionError):raise Hold(k) from None
    return v
def avg(x):
    require(bool(x),"EMPTY")
    return sum(x)/len(x)
def safe_fraction(x):return float(x)
def state(rows,t):
    # log1p strictly increasing for x>-1. Exact rational comparison is equivalent.
    v=[]
    for y in (t-2,t-3):
        z=rows.get(y,{}).get("inflation_simple")
        if z is None:return 0,"UNKNOWN"
        q=numeric(z,"CPI_INVALID")
        require(q>-1,"CPI_DOMAIN")
        v.append(q)
    s=(v[0]>v[1])-(v[0]<v[1])
    return s,"KNOWN_DIRECTION" if s else "TIE"
def masked_random(t,s):
    if not s:return 0
    return 1 if hashlib.sha256(f"{SEED}|{t}".encode("ascii")).digest()[0]&1 else -1
def annual_signs(rows):
    out=[]
    for t in YEARS:
        s,status=state(rows,t)
        out.append((status,{"base":0,"acceleration":s,"opposite":-s,"masked_random":masked_random(t,s),"static_low":-1,"static_high":1}))
    return out
def exact_decomposition(xs,signs,eligible):
    require(len(xs)==len(signs)==len(eligible)>0,"DECOMP_LENGTH")
    ex=avg(xs);es=avg([F(s) for s in signs])
    cross=avg([F(s)*x for s,x in zip(signs,xs)])
    allocation=DELTA*es*ex;cov=DELTA*(cross-es*ex)
    actual=DELTA*cross
    require(actual==allocation+cov,"ARITHMETIC_IDENTITY")
    oracle=DELTA*avg([a*abs(x) for a,x in zip(eligible,xs)])
    fixed=DELTA*abs(avg([a*x for a,x in zip(eligible,xs)]))
    gap=oracle-fixed
    require(gap>=0,"ORACLE_GAP")
    if all(abs(s)<=a for a,s in zip(eligible,signs)):
        require(abs(actual)<=oracle,"ORACLE_BOUND")
    return {"delta_arithmetic":float(actual),"allocation_bias":float(allocation),"covariance":float(cov),
            "oracle_eligible_hindsight_upper":float(oracle),"best_fixed_eligible_direction":float(fixed),
            "flexible_hindsight_gap":float(gap),"mask_bound_applies":all(abs(s)<=a for a,s in zip(eligible,signs))}
def strict_step(w,prev,ret,c,first):
    require(len(w)==len(prev)==len(ret)==2 and all(math.isfinite(x) for x in w+prev+ret+[c]),"VECTOR_CONTRACT")
    require(all(x>0 for x in w) and all(x>=0 for x in prev) and all(x>=-1 for x in ret) and c>=0,"VECTOR_DOMAIN")
    gross=math.fsum(x*y for x,y in zip(w,ret))
    require(1+gross>0,"NONPOSITIVE_GROSS")
    turn=1.0 if first else sum(abs(a-b) for a,b in zip(w,prev))
    require(1-c*turn>0,"NONPOSITIVE_FEE_FACTOR")
    net,t,drift=step(w,prev,ret,c,first)
    require(math.isclose(t,turn,rel_tol=0,abs_tol=1e-15) and math.isclose(1+net,(1+gross)*(1-c*t),rel_tol=2e-14,abs_tol=2e-14),"KERNEL_BIND")
    return gross,net,t,drift
def metrics(gross,net,turn,c):
    wealth=peak=1.;dd=0.;fee_cash=0.
    for g,v,t in zip(gross,net,turn):
        fee_cash+=wealth*c*t
        wealth*=1+v;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
    return {"years":len(net),"annual_gross_arithmetic_mean":statistics.mean(gross),"annual_net_arithmetic_mean":statistics.mean(net),
            "annual_gross_log_mean":statistics.mean(map(math.log1p,gross)),"annual_net_log_mean":statistics.mean(map(math.log1p,net)),
            "annual_gross_sample_vol":statistics.stdev(gross),"annual_net_sample_vol":statistics.stdev(net),
            "annual_close_net_drawdown":dd,"annual_target_drift_l1":statistics.mean(turn),
            "cumulative_start_wealth_fee_cash_proxy":fee_cash,"terminal_net_wealth_per_unit":wealth}
def qtile(sorted_values,q):
    p=(len(sorted_values)-1)*q;i=int(p)
    return sorted_values[i]+(sorted_values[min(i+1,len(sorted_values)-1)]-sorted_values[i])*(p-i)
def bootstrap(v,draws):
    require(len(v)==50,"BOOT_LENGTH")
    circ=v+v[:4];blocks=[math.fsum(circ[i:i+5]) for i in range(50)]
    vals=sorted(math.fsum(blocks[i] for i in row)/50 for row in draws)
    return [qtile(vals,.025),qtile(vals,.975)]
def compute(rows):
    """No I/O. Input mapping of integer years to decimal fractions or None. Output aggregate only."""
    try:
        require(type(rows) is dict and all(type(k) is int and type(v) is dict for k,v in rows.items()),"PANEL_SCHEMA")
        signs=annual_signs(rows);elig=[int(status=="KNOWN_DIRECTION") for status,_ in signs]
        values=[];xs=[]
        for y in YEARS:
            r=rows.get(y,{})
            require(r.get("stockTR") is not None and r.get("bondTR") is not None,"HELD_RETURN_UNKNOWN")
            v=[numeric(r[k],"RETURN_INVALID") for k in ("stockTR","bondTR")]
            require(all(x>=-1 for x in v),"RETURN_DOMAIN")
            require(any(x>-1 for x in v),"NONPOSITIVE_GROSS")
            values.append(v);xs.append(v[0]-v[1])
        ss={a:[d[a] for _,d in signs] for a in ARM_NAMES}
        exact={a:exact_decomposition(xs,ss[a],elig) for a in ARM_NAMES}
        if exact["acceleration"]["mask_bound_applies"] is not True:raise Hold("SIGN_MASK")
        rng=random.Random(BOOT_SEED);draws=[[rng.randrange(50) for _ in range(10)] for _ in range(2000)]
        arms={};series={}
        for a in ARM_NAMES:
            arms[a]={}
            for bp in COSTS:
                c=bp/10000;prev=[0.,0.];gross=[];net=[];turn=[]
                for i,(s,r) in enumerate(zip(ss[a],values)):
                    fw=F(3,5)+DELTA*s;w=[float(fw),float(1-fw)]
                    g,v,t,prev=strict_step(w,prev,[float(x) for x in r],c,i==0)
                    gross.append(g);net.append(v);turn.append(t)
                arms[a][str(bp)]=metrics(gross,net,turn,c)
                series[a,bp]=(gross,net,turn)
        differences={}
        for a in ARM_NAMES:
            if a=="base":continue
            differences[a]={}
            for bp in COSTS:
                c=bp/10000;g,v,t=series[a,bp];gb,vb,tb=series["base",bp]
                ard=[x-y for x,y in zip(g,gb)];lg=[math.log1p(x)-math.log1p(y) for x,y in zip(g,gb)]
                fee=[math.log1p(-c*x)-math.log1p(-c*y) for x,y in zip(t,tb)]
                paired=[math.log1p(x)-math.log1p(y) for x,y in zip(v,vb)]
                curv=[x-y for x,y in zip(lg,ard)]
                require(all(math.isclose(n,x+z+f,abs_tol=2e-13,rel_tol=2e-13) for n,x,z,f in zip(paired,ard,curv,fee)),"LOG_IDENTITY")
                require(math.isclose(statistics.mean(ard),exact[a]["delta_arithmetic"],abs_tol=2e-13,rel_tol=2e-13),"EXACT_VS_PATH")
                differences[a][str(bp)]={"arithmetic_spread_mean":statistics.mean(ard),"gross_log_delta":statistics.mean(lg),
                    "gross_log_curvature":statistics.mean(curv),"fee_log_delta":statistics.mean(fee),
                    "net_log_delta":statistics.mean(paired),"paired_5year_2000_ci":bootstrap(paired,draws)}
        primary=differences["acceleration"]["25"]
        status="SUPPORT_SCOPED_DESCRIPTIVE" if primary["net_log_delta"]>=.005 and primary["paired_5year_2000_ci"][0]>0 else "NOT_SUPPORTED_SCOPED_DESCRIPTIVE"
        return {"status":status,"scope":"US historical annual descriptive information decomposition; no qualification","years":50,
                "eligible_years":sum(elig),"unknown_years":sum(s=="UNKNOWN" for s,_ in signs),"tie_years":sum(s=="TIE" for s,_ in signs),
                "arithmetic_information":exact,"arms":arms,"differences_vs_base":differences,"primary_cost_bp":25,
                "primary_material_log_annual":.005,"bootstrap_draws":2000,"bootstrap_block_years":5,"bootstrap_seed":BOOT_SEED,
                "independent_oos":False,"real_orders":0,"risk_equivalence":False}
    except (Hold,ValueError,OverflowError,ZeroDivisionError) as e:
        why=str(e)
        return {"status":"HOLD_WHOLE_PATH","reason":why if why.isascii() and why.replace("_","").isalnum() and why.upper()==why else "INVALID_NUMERIC_OR_STATE","real_orders":0}
