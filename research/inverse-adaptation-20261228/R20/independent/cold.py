#!/usr/bin/env python3
"""Independent R20 exact covariance, ERC Newton and path verifier. No primary imports/network."""
import argparse,hashlib,json,math,os,random,re,stat,sys
from pathlib import Path
from html.parser import HTMLParser
from fractions import Fraction as Q
YEARS=tuple(range(1991,2026))
ARMS=("equal","ivol","erc")
BPS=(0,10,25,50)
SOURCE="127c772f0fea8763391dbf2c1c7d3ecd3a07ca2b23f81ab47af58b529e2b5647"
PARSER="9e4b9aec5fe85d23a47076d2d8ffe098f1c57c7f1c2632fb9a99b28ea4bb2d52"
ENGINE="1e8960c2d489bef6daf54cfed91c687d39989b89180ea0ccf31410411319a033"
def need(x,r):
    if not x:raise ValueError(r)
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(p,h,n):
    need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,"PRIVATE")
    b=p.read_bytes();need((len(b),sha(b))==(n,h),"PIN");return b
class Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.rows=[];self.inrow=self.incell=False
    def handle_starttag(self,t,a):
        if t=="tr":need(not self.inrow,"NESTED");self.inrow=True;self.cells=[]
        elif self.inrow and t in ("td","th"):need(not self.incell,"CELL");self.incell=True;self.parts=[]
    def handle_data(self,v):
        if self.incell:self.parts.append(v)
    def handle_endtag(self,t):
        if t in ("td","th") and self.incell:self.cells.append(" ".join("".join(self.parts).split()));self.incell=False
        elif t=="tr" and self.inrow:need(not self.incell,"UNCLOSED");self.rows.append(tuple(self.cells));self.inrow=False
def parse(b):
    p=Rows();p.feed(b.decode("utf-8"));p.close()
    need(not p.inrow and not p.incell,"UNCLOSED")
    h=[r for r in p.rows if r and r[0].lower()=="year"]
    need(len(h)==1 and len(h[0])==15 and h[0][1]=="S&P 500 (includes dividends)" and h[0][4]=="US T. Bond (10-year)" and h[0][7]=="Gold*","HEADER")
    rows=[r for r in p.rows if r and len(r[0])==4 and r[0].isdigit()]
    need([int(r[0]) for r in rows]==list(range(1928,2026)) and all(len(r)==15 for r in rows),"CLOCK")
    out={}
    for r in rows:
        y=int(r[0])
        if not 1975<=y<=2025:continue
        v=[r[j] for j in (1,4,7)]
        need(all(re.fullmatch(r"[-+]?\d+(?:\.\d+)?%",x) for x in v),"PERCENT")
        rr=tuple(Q(x[:-1])/100 for x in v);need(min(rr)>=-1,"RETURN")
        out[y]=rr
    return out
def qmean(a):return sum(a,Q(0))/len(a)
def cov(x,y):
    n=len(x);return (sum(a*b for a,b in zip(x,y))-sum(x)*sum(y)/n)/(n-1)
def mcov(rows):
    cols=list(zip(*rows));return [[cov(x,y) for y in cols] for x in cols]
def spd(c):
    a,b,d=c[0];_,e,f=c[1];_,_,g=c[2]
    det=a*(e*g-f*f)-b*(b*g-d*f)+d*(b*f-d*e)
    need(a>0 and a*e-b*b>0 and det>0,"COV_SPD")
    return [[float(v) for v in r] for r in c]
def dot(x,y):return math.fsum(a*b for a,b in zip(x,y))
def rc(c,w):
    z=[w[i]*dot(c[i],w) for i in range(3)];s=math.fsum(z)
    need(s>0,"RC");return [a/s for a in z]
def norm(x):
    s=math.fsum(x);need(s>0 and min(x)>0,"POSITIVE");return [v/s for v in x]
def linear(A,b):
    # Pivoting elimination, independent of primary coordinate root or Cholesky.
    M=[r[:]+[v] for r,v in zip(A,b)]
    for i in range(3):
        j=max(range(i,3),key=lambda j:abs(M[j][i]));M[i],M[j]=M[j],M[i]
        need(abs(M[i][i])>0,"LINEAR")
        d=M[i][i];M[i]=[a/d for a in M[i]]
        for j in range(3):
            if j==i:continue
            k=M[j][i];M[j]=[a-k*b for a,b in zip(M[j],M[i])]
    return [r[3] for r in M]
def newton(c):
    # Scalar covariance rescaling preserves normalized ERC weights.
    scale=max(c[i][i] for i in range(3));a=[[v/scale for v in r] for r in c]
    x=[1/math.sqrt(3*a[i][i]) for i in range(3)]
    def obj(z):return .5*math.fsum(z[i]*dot(a[i],z) for i in range(3))-math.fsum(math.log(v)/3 for v in z)
    def grad(z):return [dot(a[i],z)-1/(3*z[i]) for i in range(3)]
    def resid(z):return max(abs(v-1/3)*3 for v in rc(a,norm(z)))
    for it in range(1,201):
        g=grad(x);err=resid(x)
        if err<5e-12 and max(abs(z) for z in g)<1e-10:return norm(x),err,it
        h=[[a[i][j]+(1/(3*x[i]**2) if i==j else 0) for j in range(3)] for i in range(3)]
        d=linear(h,[-v for v in g]);dg=dot(g,d);need(dg<=0,"NON_DESCENT")
        v=obj(x);alpha=1.
        for ls in range(80):
            z=[q+alpha*u for q,u in zip(x,d)]
            if min(z)>0 and (obj(z)<=v+1e-4*alpha*dg or (err<1e-7 and resid(z)<err)):
                x=z;break
            alpha*=.5
        else:raise ValueError("LINE_SEARCH")
    raise ValueError("NEWTON_NOT_CONVERGED")
def qweights(w):
    a=list(map(Q,w));s=sum(a);return [v/s for v in a]
def fmean(v):return math.fsum(v)/len(v)
def summary(g,n,t,fee,dd,wealth,lg,ln):
    return {"years":35,"annual_gross_mean":float(qmean(g)),"annual_net_mean":float(qmean(n)),
    "annual_gross_log_mean":fmean(lg),"annual_net_log_mean":fmean(ln),
    "annual_gross_vol":math.sqrt(float(cov(g,g))),"annual_net_vol":math.sqrt(float(cov(n,n))),
    "annual_close_net_dd":float(dd),"annual_target_drift_l1":float(qmean(t)),
    "fee_cash_proxy":float(fee),"terminal_wealth_per_unit":float(wealth)}
def calculate(rows):
    need(set(rows)==set(range(1975,2026)),"CLOCK")
    W={a:[] for a in ARMS};RC={a:[] for a in ARMS};maxerr=0.;maxit=0
    for y in YEARS:
        est=[rows[k] for k in range(y-16,y-1)];need(len(est)==15,"WINDOW")
        c=spd(mcov(est))
        x,err,it=newton(c);maxerr=max(maxerr,err);maxit=max(maxit,it)
        w={"equal":[Q(1,3)]*3,"ivol":qweights(norm([1/math.sqrt(c[j][j]) for j in range(3)])),"erc":qweights(x)}
        for a in ARMS:W[a].append(w[a]);RC[a].append(rc(c,list(map(float,w[a]))))
    arms={a:{} for a in ARMS};attr={};paths={}
    for a in ARMS:
        parts=[[w[i]*rows[y][i] for i in range(3)] for w,y in zip(W[a],YEARS)]
        gross=list(map(sum,parts));vg=cov(gross,gross);need(vg>0,"REALIZED_VARIANCE")
        rrc=[cov(p,gross)/vg for p in zip(*parts)];need(sum(rrc)==1,"REALIZED_SUM")
        rrf=list(map(float,rrc))
        attr[a]={"ex_ante_mean_rc":[fmean(z) for z in zip(*RC[a])],"ex_ante_max_abs_deviation_from_third":max(abs(v-1/3) for r in RC[a] for v in r),
         "realized":{"share":rrf,"max_abs_deviation_from_third":max(abs(v-1/3) for v in rrf),"sum":1.}}
        for bp in BPS:
            c=Q(bp,10000);wealth=peak=Q(1);dd=fee_cash=Q(0);prev=None
            n=[];t=[];lg=[];ln=[];fl=[]
            for w,y,g in zip(W[a],YEARS,gross):
                turn=Q(1) if prev is None else sum(abs(v-r) for v,r in zip(w,prev))
                factor=1+g;ff=1-c*turn;need(0<=turn<=2 and factor>0 and ff>0,"STEP")
                fee_cash+=wealth*c*turn;wealth*=factor*ff;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
                prev=[w[i]*(1+rows[y][i])/factor for i in range(3)]
                need(sum(prev)==1 and min(prev)>=0,"DRIFT")
                n.append(factor*ff-1);t.append(turn);lg.append(math.log(float(factor)));ln.append(math.log(float(factor*ff)));fl.append(math.log(float(ff)))
            arms[a][str(bp)]=summary(gross,n,t,fee_cash,dd,wealth,lg,ln)
            paths[a,bp]=(lg,ln,fl)
    rng=random.Random(2026122820)
    draws=[tuple((start+k)%35 for start in [rng.randrange(35) for _ in range(7)] for k in range(5)) for _ in range(2000)]
    def ci(v):
        z=sorted(math.fsum(v[i] for i in ids)/35 for ids in draws)
        return [z[49]*.025+z[50]*.975,z[1949]*.975+z[1950]*.025]
    pairs={}
    for a,b in (("erc","ivol"),("ivol","equal"),("erc","equal")):
        k=a+"_minus_"+b;pairs[k]={}
        for bp in BPS:
            l,n,f=paths[a,bp];l0,n0,f0=paths[b,bp]
            gd=[x-y for x,y in zip(l,l0)];nd=[x-y for x,y in zip(n,n0)];fd=[x-y for x,y in zip(f,f0)]
            need(all(abs(x-y-z)<1e-12 for x,y,z in zip(nd,gd,fd)),"LOG")
            pairs[k][str(bp)]={"gross_log_delta":fmean(gd),"fee_log_delta":fmean(fd),"net_log_delta":fmean(nd),"paired_5year_2000_ci":ci(nd)}
    p=pairs["erc_minus_ivol"]["25"]
    res={"status":"SUPPORT_SCOPED_DESCRIPTIVE" if p["net_log_delta"]>=.005 and p["paired_5year_2000_ci"][0]>0 else "NOT_SUPPORTED_SCOPED_DESCRIPTIVE",
     "input_years":51,"evaluation_years":35,"estimation_years":15,"lag_years":2,"arms":arms,"risk_attribution":attr,"paired_differences":pairs,"primary_cost_bp":25,"primary_material_annual_log":.005,"bootstrap_seed":2026122820,"bootstrap_draws":2000,"bootstrap_block_years":5,"risk_equivalence":False,"independent_oos":False,"real_orders":0}
    return res,maxerr,maxit
def audit(expected,actual):
    n=bad=0;worst=worst_scaled=0.
    def walk(x,y):
        nonlocal n,bad,worst,worst_scaled
        if type(x)==dict:
            need(type(y)==dict and set(x)<=set(y),"FIELDS")
            for k,v in x.items():walk(v,y[k])
        elif type(x)==list:
            need(type(y)==list and len(x)==len(y),"LIST")
            for p,q in zip(x,y):walk(p,q)
        else:
            n+=1
            if type(x)==float:
                need(type(y) in (int,float) and math.isfinite(y),"NUMBER")
                e=abs(x-y);worst=max(worst,e);scaled=e/max(1.,abs(x));worst_scaled=max(worst_scaled,scaled)
                bad+=int(not math.isclose(x,y,abs_tol=2e-9,rel_tol=1e-8))
            else:bad+=int(type(x)!=type(y) or x!=y)
    walk(expected,actual);return n,bad,worst,worst_scaled
def controls():
    c=[[4.,0.,0.],[0.,1.,0.],[0.,0.,9.]]
    x,e,it=newton(c);need(max(abs(a-b) for a,b in zip(x,norm([.5,1.,1/3])))<1e-11 and e<5e-12,"DIAGONAL")
    c=[[.04,.01,-.004],[.01,.02,.001],[-.004,.001,.03]]
    x,e,it=newton(c);need(e<5e-12 and min(x)>0,"NONDIA")
    try:spd([[Q(1)]*3 for _ in range(3)])
    except ValueError:pass
    else:raise AssertionError("SINGULAR")
    rng=random.Random(4321);r={y:tuple(Q(rng.randrange(-200,251),1000) for _ in range(3)) for y in range(1975,2026)}
    res,e,it=calculate(r);n,b,w,ws=audit(res,res);need(b==0 and e<5e-12,"PATH")
    z=dict(res);z["evaluation_years"]=36;need(audit(res,z)[1]==1,"AUDIT_MUTATION")
    print(json.dumps({"status":"PASS_SYNTHETIC","controls":5,"aggregate_leaves":n,"actual_data_reads":0,"original_engine_runs":0}))
def main():
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument("--control",action="store_true");g.add_argument("--verify-approved-local",action="store_true")
    p.add_argument("--source",type=Path);p.add_argument("--aggregate",type=Path);p.add_argument("--aggregate-sha");p.add_argument("--aggregate-bytes",type=int);a=p.parse_args()
    if a.control:controls();return 0
    need(os.getuid()!=0 and all((a.source,a.aggregate,a.aggregate_sha,a.aggregate_bytes)),"ARGS")
    raw=pinned(a.source,SOURCE,656121);ab=pinned(a.aggregate,a.aggregate_sha,a.aggregate_bytes);actual=json.loads(ab)
    need(actual.get("source_pins")=={"source":SOURCE,"parser":PARSER,"engine":ENGINE} and actual.get("actual_scoring_runs")==1 and actual.get("source_gets")==0,"PRIMARY_IDENTITY")
    need(type(actual.get("erc_max_sweeps"))==int and 1<=actual["erc_max_sweeps"]<=10000 and 0<=actual["erc_max_relative_rc_residual"]<=1e-9,"PRIMARY_SOLVER_BOUND")
    expected,e,it=calculate(parse(raw));n,b,w,ws=audit(expected,actual)
    need(pinned(a.source,SOURCE,656121)==raw and pinned(a.aggregate,a.aggregate_sha,a.aggregate_bytes)==ab,"MUTATION")
    print(json.dumps({"status":"PASS_SCOPED_INDEPENDENT" if b==0 else "HOLD_DIFFERENCES","primary_result":expected["status"],"aggregate_leaves":n,"discrepancies":b,"max_abs_error":w,"max_scaled_error":ws,
      "newton_formations":35,"newton_max_relative_rc_residual":e,"newton_max_iterations":it,"primary_solver_bounds_verified":True,
      "path_steps":420,"paired_intervals":12,"source_unchanged":True,"source_gets":0,"original_engine_runs":0},sort_keys=True))
    return 0 if b==0 else 3
if __name__=="__main__":
    try:sys.exit(main())
    except Exception as e:print(json.dumps({"status":"HOLD","error_type":type(e).__name__,"source_gets":0}));sys.exit(2)
