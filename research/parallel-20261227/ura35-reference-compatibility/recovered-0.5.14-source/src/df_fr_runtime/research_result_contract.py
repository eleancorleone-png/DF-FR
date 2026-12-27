"""Independent bounded arithmetic checks on the fixed compact research result.

No NumPy, RNG, data generation, search evaluation or import of the experiment.
Checks internal consistency and exact fixed protocol, not author authentication,
synthetic data truth, independent re-performance or market efficacy.
"""
import math
import statistics
from fractions import Fraction
from .contract import canonical

WORLDS=("ALIGNED_SCALE_INVARIANT","MISMATCH_ABSOLUTE","NULL")
ARMS=("uniform","knowledge","reversed")
ROW_FIELDS=["proposal_ids","dev_error_counts","selected_id","test_error_count_or_minus1_cash",
  "selected_positive_count","true_positive_count","family_feature_sign_agreement"]
METRICS=("test_brier","constant_test_brier","abstract_cost_after_utility","coverage",
 "family_feature_sign_agreement","dimensionless_proposals","rejected_to_constant","score_evaluations")
PARAMETERS={"seed":2026122704,"replicas_per_world":64,"dev_rows":256,"test_rows":256,
 "candidate_space":64,"proposal_budget_each_arm":12,"margin_brier":.005,
 "weights":{"uniform":[1,1],"knowledge":[4,1],"reversed":[1,4]},
 "thresholds":[-1.,-.5,.5,1.],"numpy_version":"2.3.5"}
COUNTERS={"candidate_scoring_calls":6912,"dev_rows_scored_candidates":1769472,
 "heldout_selected_forecast_rows":147456,"unique_generated_dev_test_rows":98304,"priority_keys_per_replica":64}
TOP=("status","parameters","arm_row_fields","joint_conditional_pattern","worlds","replicas","resource_counters","limits",
     "real_market_data","real_orders","esa_granted","no_frozen_oos_read")
Q=2.241402727604947
def need(x):
    if not x:raise ValueError("RESULT_CONTRACT_MISMATCH")
def int_in(x,lo,hi):
    need(type(x) is int and lo<=x<=hi)
def fields(x,keys):
    need(type(x) is dict and set(x)==set(keys))
def close(actual,expected):
    need(type(actual) in (int,float) and math.isfinite(actual)
         and math.isclose(actual,float(expected),rel_tol=1e-12,abs_tol=1e-12))
def mean(x):return sum(x,Fraction(0))/len(x)
def paired(records,key,left,right):
    d=[r[left][key]-r[right][key] for r in records];m=mean(d)
    se=statistics.stdev([float(x) for x in d])/math.sqrt(64)
    return float(m),[float(m)-Q*se,float(m)+Q*se]
def check_pair(actual,expected):
    fields(actual,("n","mean","ci97_5_normal_approx"));need(type(actual["n"]) is int and actual["n"]==64)
    close(actual["mean"],expected[0]);ci=actual["ci97_5_normal_approx"]
    need(type(ci) is list and len(ci)==2)
    for a,b in zip(ci,expected[1]):close(a,b)
def check_row(r,world,i):
    fields(r,("world","replica","plant","arms"));need(r["world"]==world and type(r["replica"]) is int and r["replica"]==i)
    plant=r["plant"]
    if world=="NULL":need(plant is None)
    else:
        need(type(plant) is list and len(plant)==4)
        fam,j,t,d=plant
        int_in(fam,0,1);need(fam==(1 if world=="MISMATCH_ABSOLUTE" else 0))
        int_in(j,0,3);need(type(t) is float and t in (-.6,-.4,.4,.6))
        need(type(d) is int and d in (-1,1))
    fields(r["arms"],ARMS)
    dev_shared={};test_shared={};known_test_positives=None;metrics={}
    for arm in ARMS:
        row=r["arms"][arm];need(type(row) is list and len(row)==7)
        ids,errors,cid,te,positive,tp,agree=row
        need(type(ids) is list and type(errors) is list and len(ids)==len(errors)==12)
        for q,e in zip(ids,errors):
            int_in(q,0,63);int_in(e,0,256)
            if q in dev_shared:need(dev_shared[q]==e)
            else:dev_shared[q]=e
        need(len(set(ids))==12)
        # Independent exact integer minimum + deterministic tie-break + strict cash threshold.
        best_error,best_id=min(zip(errors,ids))
        selected=best_id if 7000*best_error<2275*256 else -1
        int_in(cid,-1,63);need(cid==selected)
        int_in(positive,0,256);int_in(tp,0,positive);need(type(agree) is bool)
        if cid==-1:
            need(type(te) is int and te==-1 and positive==tp==0 and not agree)
            brier=Fraction(1,4)
        else:
            int_in(te,0,256)
            # The observed integer row implies FN and total test positives; shared test
            # across arms must agree whenever a noncash prediction provides them.
            fn=te-(positive-tp);int_in(fn,0,256-positive)
            total=fn+tp
            if known_test_positives is None:known_test_positives=total
            else:need(total==known_test_positives)
            if cid in test_shared:need(test_shared[cid]==(te,positive,tp,agree))
            else:test_shared[cid]=(te,positive,tp,agree)
            decoded=(cid//32,(cid%32)//8,-1 if cid%2==0 else 1)
            expected=plant is not None and decoded==(plant[0],plant[1],plant[3])
            need(agree==expected)
            brier=Fraction(9,400)+Fraction(7,10)*Fraction(te,256)
        metrics[arm]={"test_brier":brier,"constant_test_brier":Fraction(1,4),
           "abstract_cost_after_utility":Fraction(20*tp-11*positive,2560),"coverage":Fraction(positive,256),
           "family_feature_sign_agreement":Fraction(int(agree)),"dimensionless_proposals":Fraction(sum(q<32 for q in ids)),
           "rejected_to_constant":Fraction(int(cid==-1)),"score_evaluations":Fraction(len(errors))}
    return metrics
def validate_result(r):
    try:
        fields(r,TOP)
        need(len(canonical(r))<=524288)
        need(r["status"]=="SCOPED_SYNTHETIC_KNOWLEDGE_PRIOR_SCALE")
        need(canonical(r["parameters"])==canonical(PARAMETERS) and r["arm_row_fields"]==ROW_FIELDS)
        need(canonical(r["resource_counters"])==canonical(COUNTERS))
        need(r["real_market_data"] is False and type(r["real_orders"]) is int and r["real_orders"]==0
             and r["esa_granted"] is False and r["no_frozen_oos_read"] is True)
        need(type(r["limits"]) is list and len(r["limits"])==6 and all(type(x) is str and 0<len(x)<=500 for x in r["limits"]))
        need(type(r["joint_conditional_pattern"]) is bool)
        rows=r["replicas"];need(type(rows) is list and len(rows)==192)
        fields(r["worlds"],WORLDS);primary={}
        for wi,world in enumerate(WORLDS):
            metrics=[check_row(rows[wi*64+i],world,i) for i in range(64)]
            out=r["worlds"][world]
            fields(out,("arm_means","uniform_minus_knowledge_brier","uniform_minus_reversed_brier","knowledge_minus_uniform_abstract_utility"))
            fields(out["arm_means"],ARMS)
            for arm in ARMS:
                fields(out["arm_means"][arm],METRICS)
                for k in METRICS:close(out["arm_means"][arm][k],mean([x[arm][k] for x in metrics]))
            p=paired(metrics,"test_brier","uniform","knowledge")
            check_pair(out["uniform_minus_knowledge_brier"],p);primary[world]=p[1]
            check_pair(out["uniform_minus_reversed_brier"],paired(metrics,"test_brier","uniform","reversed"))
            check_pair(out["knowledge_minus_uniform_abstract_utility"],paired(metrics,"abstract_cost_after_utility","knowledge","uniform"))
        decision=primary[WORLDS[0]][0]>.005 and primary[WORLDS[1]][1]<-.005
        need(r["joint_conditional_pattern"]==decision)
        return True
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,RecursionError):
        return False
