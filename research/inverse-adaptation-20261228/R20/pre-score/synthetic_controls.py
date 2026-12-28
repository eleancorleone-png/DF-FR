"""R20 minimal synthetic controls; no data loads or prior PL04 path reenactment."""
from r20 import *
from copy import deepcopy
from fractions import Fraction as F
n=0
def check(ok,k):
    global n
    assert ok,k
    n+=1
def approx(a,b):return all(math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-9) for x,y in zip(a,b))
def corr_cov(sd,corr):
    return [[sd[i]*sd[j]*corr[i][j] for j in range(3)] for i in range(3)]
def panel():
    return {y:[F(((y*7)%17)-5,100),F(((y*11)%19)-7,100),F(((y*13)%23)-8,100)] for y in range(1975,2026)}
def run():
    sd=[F(1),F(2),F(3)]
    for rho in (F(0),F(1,3)):
        cov=corr_cov(sd,[[F(1) if i==j else rho for j in range(3)] for i in range(3)])
        c=spd(cov);w,s,res=erc(c);check(approx(w,ivol(c)) and res<=TOL,"diag_or_equal_corr")
    # Two-asset identity: inverse-vol weights equal the two risk contributions, independent of correlation.
    a,b=F(2),F(5);u,v=b/(a+b),a/(a+b)
    for rho in (F(-2,5),F(4,5)):
        cross=rho*a*b
        check(u*(a*a*u+cross*v)==v*(cross*u+b*b*v),"two_asset_rc")
    c=spd(corr_cov(sd,[[F(1),F(1,5),F(-1,10)],[F(1,5),F(1),F(1,2)],[F(-1,10),F(1,2),F(1)]]))
    w,_,res=erc(c);check(not approx(w,ivol(c)) and res<=TOL,"non_equal_correlation")
    check(abs(sum(w)-1)<1e-12 and all(x>0 for x in w),"erc_normalized")
    try:spd([[F(1)]*3 for _ in range(3)])
    except Hold:check(True,"singular_refusal")
    else:raise AssertionError("singular_refusal")
    p=panel();q=deepcopy(p)
    for y in range(1990,2026):q[y]=[F(90),F(80),F(70)]
    check(formation(p,1991)[0]==formation(q,1991)[0],"future_and_t_minus_one")
    check(covariance([p[y] for y in range(1975,1990)])==covariance([q[y] for y in range(1975,1990)]),"15_clock")
    g,v,t,d=strict_step([.5,.3,.2],[0.,0.,0.],[.1,0.,0.],.005,True)
    check(math.isclose(g,.05) and math.isclose(v,(1.05)*.995-1) and t==1 and math.isclose(d[0],.55/1.05),"initial_fee_and_drift")
    g,v,t,_=strict_step([.5,.3,.2],d,[0.,0.,0.],.005,False)
    check(math.isclose(t,sum(abs(a-b) for a,b in zip([.5,.3,.2],d))) and math.isclose(v,-.005*t),"next_turn")
    try:strict_step([.5,.5],[0.,0.,0.],[.1,0.,0.],.005,True)
    except Hold:check(True,"vector_refusal")
    else:raise AssertionError("vector_refusal")
    q=deepcopy(p);q[1991][0]=None
    check(compute(q)["reason"]=="MISSING_RETURN","missing_whole_hold")
    r=compute(p)
    check(r["status"] in ("NOT_SUPPORTED_SCOPED_DESCRIPTIVE","SUPPORT_SCOPED_DESCRIPTIVE") and r["evaluation_years"]==35 and len(r["arms"])==3 and all(len(v)==4 for v in r["arms"].values()),"full_artificial_grid")
    check(r["erc_max_relative_rc_residual"]<=1e-9 and all(abs(v["realized"]["sum"]-1)<1e-9 for v in r["risk_attribution"].values()),"rc_and_realized")
    check(len(r["paired_differences"])==3 and r["bootstrap_draws"]==2000 and len(r["paired_differences"]["erc_minus_ivol"]["25"]["paired_5year_2000_ci"])==2,"bootstrap")
    print(json.dumps({"status":"PASS_SYNTHETIC","checks":n,"failures":0,"actual_data_reads":0,"source_gets":0,"scientific_score_runs":0},sort_keys=True))
if __name__=="__main__":run()
