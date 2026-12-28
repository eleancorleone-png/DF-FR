"""R20 annual three-asset risk budgeting transfer, pure Python, no I/O."""
import math,statistics,random,json
from fractions import Fraction as F
YEARS=tuple(range(1991,2026))
COSTS=(0,10,25,50)
ARMS=("equal","ivol","erc")
SEED=2026122820
TOL=1e-9
MAX_SWEEPS=10000
# Exact Faber step slice, commit b456018efd9c962202169856e8b7c4e114e29f59, blob b814a8eb4b3d44dd3f12fc86e7d1fbf591141140.
def step(w,prev,ret,c,first=False):
    T=1.0 if first else sum(abs(a-b) for a,b in zip(w,prev))
    gross=sum(x*y for x,y in zip(w,ret))
    if abs(sum(w)-1)>1e-12 or min(w)<0 or gross<=-1 or not 0<=T<=2+1e-12:raise ValueError("economic identity")
    drift=[x*(1+y)/(1+gross) for x,y in zip(w,ret)]
    if abs(sum(drift)-1)>1e-12 or min(drift)<-1e-15:raise ValueError("drift")
    return (1-c*T)*(1+gross)-1,T,drift

class Hold(ValueError):pass
def need(x,k):
    if not x:raise Hold(k)
def num(v):
    need(v is not None and type(v) is not bool,"MISSING_RETURN")
    try:r=F(str(v))
    except (ValueError,ZeroDivisionError,TypeError):raise Hold("RETURN_FORMAT")
    need(r>=-1,"RETURN_DOMAIN")
    return r
def average(v):return sum(v)/len(v)
def covariance(rows):
    need(len(rows)==15 and all(len(r)==3 for r in rows),"ESTIMATOR_SHAPE")
    cols=list(zip(*rows));mu=[average(x) for x in cols]
    return [[sum((a-mu[i])*(b-mu[j]) for a,b in zip(cols[i],cols[j]))/14 for j in range(3)] for i in range(3)]
def spd(c):
    # Exact 3x3 Sylvester check (equivalent to strictly positive Cholesky pivots)
    need(len(c)==3 and all(len(row)==3 for row in c),"COV_SHAPE")
    need(all(c[i][j]==c[j][i] for i in range(3) for j in range(3)),"COV_SYMMETRY")
    need(all(c[i][i]>0 for i in range(3)),"COV_DIAG")
    # Explicit exact Cholesky D pivots; no ridge, no approximation to acceptance.
    a=c[0][0];b=c[1][1]-c[1][0]**2/a
    need(b>0,"COV_NOT_SPD")
    cross=c[2][1]-c[2][0]*c[1][0]/a
    d=c[2][2]-c[2][0]**2/a-cross**2/b
    need(d>0,"COV_NOT_SPD")
    f=[[float(x) for x in row] for row in c]
    need(all(math.isfinite(x) for row in f for x in row) and all(f[i][i]>0 for i in range(3)),"COV_NUMERIC")
    # The numerical solver also refuses a matrix whose floating Cholesky loses SPD.
    L=[[0.]*3 for _ in range(3)]
    for i in range(3):
        for j in range(i+1):
            q=f[i][j]-math.fsum(L[i][k]*L[j][k] for k in range(j))
            if i==j:
                need(q>0 and math.isfinite(q),"COV_FLOAT_NOT_SPD");L[i][j]=math.sqrt(q)
            else:L[i][j]=q/L[j][j]
    return f
def norm(x):
    need(len(x)==3 and all(math.isfinite(v) and v>0 for v in x),"WEIGHTS_POSITIVE")
    t=math.fsum(x);need(t>0 and math.isfinite(t),"WEIGHTS_SUM")
    w=[v/t for v in x]
    need(abs(math.fsum(w)-1)<=1e-12 and all(v>0 for v in w),"WEIGHTS_NORMALIZED")
    return w
def contributions(c,w):
    marg=[math.fsum(a*b for a,b in zip(row,w)) for row in c]
    rc=[w[i]*marg[i] for i in range(3)];total=math.fsum(rc)
    need(total>0 and math.isfinite(total),"RC_VARIANCE")
    ans=[x/total for x in rc]
    need(all(math.isfinite(x) for x in ans) and abs(math.fsum(ans)-1)<=1e-10,"RC_SUM")
    return ans
def ivol(c):return norm([1/math.sqrt(c[i][i]) for i in range(3)])
def erc(c):
    # Convex objective .5*x'Cov*x - sum_i (1/3)*ln x_i; normalize only after solve.
    # Solve each positive coordinate root a*x_i^2 + b*x_i - 1/3=0 deterministically.
    x=[1/math.sqrt(c[i][i]) for i in range(3)]
    maxres=math.inf
    for sweep in range(1,MAX_SWEEPS+1):
        for i in range(3):
            a=c[i][i];b=math.fsum(c[i][j]*x[j] for j in range(3) if j!=i)
            discr=math.hypot(b,2*math.sqrt(a/3))
            x[i]=(2/3)/(discr+b) if b>=0 else (discr-b)/(2*a)
        w=norm(x);rc=contributions(c,w)
        maxres=max(abs(v-1/3) for v in rc)
        if maxres<=TOL:
            # Relative normalized RC residual uses the equal RC target 1/3.
            if maxres/(1/3)<=TOL:return w,sweep,maxres/(1/3)
    raise Hold("ERC_NOT_CONVERGED")
def formation(rows,t):
    window=[rows[y] for y in range(t-16,t-1)]
    need(len(window)==15,"ESTIMATOR_CLOCK")
    cov=covariance(window);c=spd(cov)
    w,s,res=erc(c)
    return {"equal":[1/3]*3,"ivol":ivol(c),"erc":w},c,s,res
def strict_step(w,prev,ret,c,first):
    need(len(w)==len(prev)==len(ret)==3 and all(math.isfinite(x) for x in w+prev+ret+[c]),"VECTOR_SHAPE")
    need(all(x>0 for x in w) and all(x>=0 for x in prev) and all(x>=-1 for x in ret) and c>=0,"VECTOR_DOMAIN")
    gross=math.fsum(x*y for x,y in zip(w,ret))
    t0=1. if first else math.fsum(abs(x-y) for x,y in zip(w,prev))
    need(1+gross>0 and 1-c*t0>0,"EQUITY_OR_FEE_FACTOR")
    net,t,d=step(w,prev,ret,c,first)
    need(math.isclose(t,t0,abs_tol=2e-14,rel_tol=2e-14) and math.isclose(1+net,(1+gross)*(1-c*t),rel_tol=2e-14,abs_tol=2e-14),"KERNEL_BIND")
    return gross,net,t,d
def summary(g,v,t,c):
    wealth=peak=1.;dd=0.;fee_cash=0.
    for ret,turn in zip(v,t):
        fee_cash+=wealth*c*turn;wealth*=1+ret;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
    return {"years":len(v),"annual_gross_mean":statistics.mean(g),"annual_net_mean":statistics.mean(v),"annual_gross_log_mean":statistics.mean(map(math.log1p,g)),"annual_net_log_mean":statistics.mean(map(math.log1p,v)),"annual_gross_vol":statistics.stdev(g),"annual_net_vol":statistics.stdev(v),"annual_close_net_dd":dd,"annual_target_drift_l1":statistics.mean(t),"fee_cash_proxy":fee_cash,"terminal_wealth_per_unit":wealth}
def bootstrap(v,draws):
    need(len(v)==35,"BOOT_LENGTH")
    ext=v+v[:4];blocks=[math.fsum(ext[i:i+5]) for i in range(35)]
    sim=sorted(math.fsum(blocks[i] for i in draw)/35 for draw in draws)
    def q(p):
        x=(len(sim)-1)*p;i=int(x);return sim[i]+(sim[i+1]-sim[i])*(x-i)
    return [q(.025),q(.975)]
def realized(parts,gross):
    # Cov(w_i*r_i,total gross)/Var(total gross) from same 35 paired annual observations.
    vg=statistics.variance(gross);need(vg>0,"REALIZED_VARIANCE_ZERO")
    out=[statistics.covariance(col,gross)/vg for col in zip(*parts)]
    need(abs(math.fsum(out)-1)<1e-9,"REALIZED_ATTRIBUTION_SUM")
    return {"share":out,"max_abs_deviation_from_third":max(abs(x-1/3) for x in out),"sum":math.fsum(out)}
def compute(panel):
    """panel dict int year -> sequence of three decimal-fraction total/price returns. Aggregate only."""
    try:
        need(type(panel) is dict and set(panel)==set(range(1975,2026)) and all(type(y) is int for y in panel),"PANEL_CLOCK")
        rows={}
        for y,r in panel.items():
            need(type(r) in (list,tuple) and len(r)==3,"PANEL_SHAPE")
            rows[y]=[num(v) for v in r]
        paths={a:[] for a in ARMS};rc={a:[] for a in ARMS};maxres=0.;maxsweep=0
        for t in YEARS:
            w,c,s,res=formation(rows,t);maxres=max(maxres,res);maxsweep=max(maxsweep,s)
            for a in ARMS:paths[a].append(w[a]);rc[a].append(contributions(c,w[a]))
        rng=random.Random(SEED);draws=[[rng.randrange(35) for _ in range(7)] for _ in range(2000)]
        arms={};series={};attribution={}
        for a in ARMS:
            arms[a]={}
            parts=[[w[j]*float(rows[y][j]) for j in range(3)] for w,y in zip(paths[a],YEARS)]
            for bp in COSTS:
                c=bp/10000;prev=[0.]*3;gross=[];net=[];turn=[]
                for i,(w,y) in enumerate(zip(paths[a],YEARS)):
                    g,v,t,prev=strict_step(w,prev,[float(x) for x in rows[y]],c,i==0)
                    gross.append(g);net.append(v);turn.append(t)
                arms[a][str(bp)]=summary(gross,net,turn,c);series[a,bp]=(gross,net,turn)
            attribution[a]={"ex_ante_mean_rc":[statistics.mean(v) for v in zip(*rc[a])],"ex_ante_max_abs_deviation_from_third":max(abs(x-1/3) for r in rc[a] for x in r),"realized":realized(parts,series[a,0][0])}
        pairs={}
        for a,b in (("erc","ivol"),("ivol","equal"),("erc","equal")):
            key=a+"_minus_"+b;pairs[key]={}
            for bp in COSTS:
                g,v,t=series[a,bp];gb,vb,tb=series[b,bp];c=bp/10000
                gd=[math.log1p(x)-math.log1p(y) for x,y in zip(g,gb)]
                fd=[math.log1p(-c*x)-math.log1p(-c*y) for x,y in zip(t,tb)]
                d=[math.log1p(x)-math.log1p(y) for x,y in zip(v,vb)]
                need(all(math.isclose(x,y+z,abs_tol=2e-13,rel_tol=2e-13) for x,y,z in zip(d,gd,fd)),"LOG_IDENTITY")
                pairs[key][str(bp)]={"gross_log_delta":statistics.mean(gd),"fee_log_delta":statistics.mean(fd),"net_log_delta":statistics.mean(d),"paired_5year_2000_ci":bootstrap(d,draws)}
        primary=pairs["erc_minus_ivol"]["25"]
        status="SUPPORT_SCOPED_DESCRIPTIVE" if primary["net_log_delta"]>=.005 and primary["paired_5year_2000_ci"][0]>0 else "NOT_SUPPORTED_SCOPED_DESCRIPTIVE"
        return {"status":status,"input_years":51,"evaluation_years":35,"estimation_years":15,"lag_years":2,"erc_max_relative_rc_residual":maxres,"erc_max_sweeps":maxsweep,"arms":arms,"risk_attribution":attribution,"paired_differences":pairs,"primary_cost_bp":25,"primary_material_annual_log":.005,"bootstrap_seed":SEED,"bootstrap_draws":2000,"bootstrap_block_years":5,"risk_equivalence":False,"independent_oos":False,"real_orders":0}
    except (Hold,ValueError,OverflowError,ZeroDivisionError,KeyError) as e:
        why=str(e)
        return {"status":"HOLD_WHOLE_PATH","reason":why if why.isascii() and why.replace("_","").isalnum() and why.upper()==why else "INVALID_NUMERIC_OR_STATE","real_orders":0}
