from fractions import Fraction as F
from itertools import pairwise
import json, traceback
import numpy as np
import pandas as pd
import skfolio
from skfolio import Portfolio
from skfolio.optimization import MeanRisk, ObjectiveFunction
from skfolio.model_selection import WalkForward, cross_val_predict
T=1e-7
S=1e-5
out={}
raw=[[".1",".0"],[".0",".2"],["-.1",".1"]]
x=[[F(x) for x in r] for r in raw]
X=pd.DataFrame([[float(v) for v in row] for row in x],columns=["A","B"])
w=[F(".5"),F(".5")]
prev=[F(".2"),F(".8")]
rates=[F(".01"),F(".02")]
tc=sum(c*abs(a-b) for a,b,c in zip(w,prev,rates))
l1=sum(abs(a-b) for a,b in zip(w,prev))
def eq(a,b,t=T):
    np.testing.assert_allclose(a,b,atol=t,rtol=0)
def to_f(v):
    return F(str(float(v)))
def record(name,fn):
    try:
        out[name]={"status":"PASS_SCOPED","evidence":fn()}
    except Exception as e:
        out[name]={"status":"HOLD","error":type(e).__name__,"message":str(e)[:1000]}
def fixed():
    p=Portfolio(X,weights=list(map(float,w)),previous_weights=list(map(float,prev)),transaction_costs=list(map(float,rates)))
    expect=[sum(a*b for a,b in zip(w,r))-tc for r in x]
    eq(p.total_cost,float(tc)); eq(p.turnover,float(l1)); eq(p.returns,list(map(float,expect)))
    return dict(cost=float(p.total_cost),turnover=float(p.turnover),returns=p.returns.tolist())
def once():
    p=Portfolio(X,weights=list(map(float,w)),previous_weights=list(map(float,prev)),transaction_costs=list(map(float,rates)))
    gross=[sum(a*b for a,b in zip(w,r)) for r in x]; one=[gross[0]-tc,*gross[1:]]
    per=[v-tc for v in gross]; eq(p.returns,list(map(float,per)))
    assert sum(one)-sum(per)==2*tc
    return {"single_cost_sum":float(sum(one)), "period_cost_sum":float(sum(per)),"difference":float(2*tc),"note":"different accounting models; not ledger"}
def drift():
    p=Portfolio(X,weights=list(map(float,w)),previous_weights=list(map(float,prev)),transaction_costs=list(map(float,rates)),weight_drift=True,compounded=True)
    pos=w.copy(); gross_history=[]; last=sum(pos)
    for row in x:
        pos=[a*(1+b) for a,b in zip(pos,row)]
        wealth=sum(pos); gross_history.append(wealth/last-1); last=wealth
    weights_end=[a/last for a in pos]
    eq(p.returns,[float(g-tc) for g in gross_history]); eq(p.ending_weights,list(map(float,weights_end))); eq(p.turnover,float(l1))
    return {"gross_wealth":float(last),"ending_weights":p.ending_weights.tolist(),"returns_after_per_period_proxy":p.returns.tolist()}
def exited():
    before={"A":.3,"B":.5,"C":.2}; c={"A":.01,"B":.02,"C":.03}
    p=Portfolio(X,weights={"A":.5,"B":.5},previous_weights=before,transaction_costs=c)
    expected=F(".2")*F(".01")+F(".2")*F(".03")
    eq(p.turnover,.4); eq(p.total_cost,float(expected))
    return {"turnover":p.turnover,"cost":float(p.total_cost),"excluded_C_full_liquidation":True}
def cap():
    p=MeanRisk(objective_function=ObjectiveFunction.MAXIMIZE_RETURN, max_turnover=.2,previous_weights=[.5,.5],solver="CLARABEL").fit(X.assign(A=[.2,.1,.3],B=[.0,.01,.02])).predict(X)
    eq(p.weights,[.7,.3],S); eq(p.turnover,.4,S)
    assert p.turnover>.2 and max(abs(p.weights-np.array([.5,.5])))<=.2+S
    return {"weights":p.weights.tolist(),"total_l1":p.turnover,"per_asset_cap":.2,"not_global_cap":True}
def walk():
    # 12 observations -> four 2-observation windows following 4 training observations.
    rows=[[F(str(a)),F(str(b))] for a,b in [(0.02,-.01),(.01,.03),(.03,-.02),(-.01,.02),(.02,.01),(.03,-.01),(.01,.02),(-.02,.03),(.03,.02),(-.01,-.02),(.02,-.01),(.01,.01)]]
    df=pd.DataFrame([[float(v) for v in r] for r in rows],columns=["A","B"])
    cv=WalkForward(train_size=4,test_size=2)
    splits=list(cv.split(df))
    assert len(splits)==4
    for tr,te in splits: assert max(tr)<min(te)
    result=cross_val_predict(MeanRisk(objective_function=ObjectiveFunction.MAXIMIZE_RETURN,transaction_costs=.001,previous_weights=[.5,.5],max_turnover=.2,solver="CLARABEL"),df,cv=cv,portfolio_params={"weight_drift":True,"compounded":True},n_jobs=1)
    assert len(result)==4
    prior=[F(".5"),F(".5")]; actual=[]
    for (tr,te),p in zip(splits,result):
        eq(p.previous_weights,list(map(float,prior)),S)
        new=[to_f(v) for v in p.weights]; cost=F(".001")*sum(abs(a-b) for a,b in zip(new,prior))
        eq(p.total_cost,float(cost),S); eq(p.turnover,float(cost/F(".001")),S)
        pos=new.copy(); gross=[]
        for z in te:
            old=sum(pos); pos=[a*(1+b) for a,b in zip(pos,rows[z])]; gross.append(sum(pos)/old-1)
        end=[a/sum(pos) for a in pos]; eq(p.ending_weights,list(map(float,end)),S)
        eq(p.returns,[float(g-cost) for g in gross],S)
        actual.append(dict(train=[int(i) for i in tr],test=[int(i) for i in te],weights=p.weights.tolist(),prior=p.previous_weights.tolist(),end=p.ending_weights.tolist(),cost=float(p.total_cost)))
        prior=end
    return actual
for k,fn in [("fixed_periodized",fixed),("one_time_distinct",once),("gross_drift",drift),("excluded_liquidation",exited),("asset_cap_not_global",cap),("walk_four_folds",walk)]:
    record(k,fn)
print(json.dumps({"package":skfolio.__version__,"cases":out},indent=2))
if any(v["status"]!="PASS_SCOPED" for v in out.values()): raise SystemExit(1)
