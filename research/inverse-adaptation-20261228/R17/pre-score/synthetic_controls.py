"""R17 synthetic-only controls; no external data."""
from r17 import *
from fractions import Fraction as F
from copy import deepcopy
n=0
def check(b,k):
    global n
    assert b,k
    n+=1
def synth():
    r={}
    for y in range(1968,2023):
        r[y]={"stockTR":str(F((y%7)-2,20)),"bondTR":str(F((y%3)+1,100)),"inflation_simple":str(F(y%5,100))}
    return r
def run():
    r=synth()
    s=annual_signs(r)
    check(all(d["opposite"]==-d["acceleration"] for _,d in s),"sign_symmetry")
    check(all(abs(d["masked_random"])==abs(d["acceleration"]) for _,d in s),"masked_random")
    x=[F(1),F(-1),F(1),F(-1)];z=[1,1,-1,-1];e=[1]*4
    a=exact_decomposition(x,z,e)
    check(a["delta_arithmetic"]==0 and a["covariance"]==0 and a["oracle_eligible_hindsight_upper"]==.2 and a["flexible_hindsight_gap"]==.2,"zero_cov_positive_hindsight")
    a=exact_decomposition(x,[1,-1,1,-1],e)
    check(a["delta_arithmetic"]==a["oracle_eligible_hindsight_upper"]==.2,"oracle_tight")
    a=exact_decomposition(x,[-1,1,-1,1],e)
    check(a["delta_arithmetic"]==-.2,"negative_sign")
    rr=deepcopy(r);rr[1969]["inflation_simple"]=None
    check(state(rr,1971)==(0,"UNKNOWN"),"missing_abstain")
    rr[1969]["inflation_simple"]=rr[1968]["inflation_simple"]
    check(state(rr,1971)==(0,"TIE"),"tie_abstain")
    check(annual_signs(rr)[0][1]["masked_random"]==0,"random_tie_neutral")
    rr=deepcopy(r);rr[1971]["stockTR"]=None
    check(compute(rr)=={"status":"HOLD_WHOLE_PATH","reason":"HELD_RETURN_UNKNOWN","real_orders":0},"held_missing_whole_path")
    rr=deepcopy(r);rr[1971]["stockTR"]=rr[1971]["bondTR"]="-1"
    check(compute(rr)["reason"]=="NONPOSITIVE_GROSS","both_total_loss")
    g,v,t,d=strict_step([.6,.4],[0.,0.],[.1,0.],.005,True)
    check(math.isclose(t,1) and math.isclose(v,(1.06)*.995-1) and math.isclose(d[0],.66/1.06),"initial_cost_and_drift")
    g,v,t,_=strict_step([.6,.4],d,[0.,0.],.005,False)
    check(math.isclose(t,2*abs(.6-d[0])) and math.isclose(v,-.005*t),"next_turn")
    try:strict_step([.6,.4],[0.],[.1,.1],.005,True)
    except Hold:check(True,"vector_shape")
    else:raise AssertionError("vector_shape")
    try:strict_step([.6,.4],[0.,0.],[.1,.1],1.,True)
    except Hold:check(True,"nonpositive_fee")
    else:raise AssertionError("nonpositive_fee")
    rr=deepcopy(r);rr[2010]["inflation_simple"]="9";rr[2010]["stockTR"]="30"
    z=annual_signs(rr)
    check(s[:YEARS.index(2010)+2]==z[:YEARS.index(2010)+2],"future_mutation_invariance")
    rr=deepcopy(r)
    for y in YEARS:rr[y]["stockTR"]=rr[y]["bondTR"]=".05"
    z=compute(rr)
    check(z["status"]=="NOT_SUPPORTED_SCOPED_DESCRIPTIVE" and z["arithmetic_information"]["acceleration"]["delta_arithmetic"]==0,"identical_no_advantage")
    check(z["differences_vs_base"]["acceleration"]["25"]["net_log_delta"]<=1e-13,"identical_nonpositive_cost")
    rr=deepcopy(r)
    for y in YEARS:
        sig,_=state(rr,y)
        rr[y]["stockTR"]="-0.2" if sig>0 else "0.2" if sig<0 else "0"
        rr[y]["bondTR"]="0"
    z=compute(rr)
    check(z["status"]=="NOT_SUPPORTED_SCOPED_DESCRIPTIVE" and z["arithmetic_information"]["acceleration"]["delta_arithmetic"]<0,"negative_actual_case")
    check(z["differences_vs_base"]["acceleration"]["25"]["net_log_delta"]<0,"negative_net")
    check(z["eligible_years"]+z["tie_years"]+z["unknown_years"]==50 and len(z["arms"])==6 and all(len(v)==4 for v in z["arms"].values()),"full_grid")
    check(z["bootstrap_draws"]==2000 and z["bootstrap_block_years"]==5 and len(z["differences_vs_base"]["acceleration"]["25"]["paired_5year_2000_ci"])==2,"bootstrap")
    print(json.dumps({"status":"PASS_SYNTHETIC","checks":n,"failures":0,"actual_data_reads":0,"source_gets":0,"real_orders":0},sort_keys=True))
if __name__=="__main__":run()
