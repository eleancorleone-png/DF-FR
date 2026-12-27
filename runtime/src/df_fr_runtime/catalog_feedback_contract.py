"""Independent finite receipt arithmetic; no NumPy, synthetic DGP, or adapter execution."""
from decimal import Decimal, localcontext
import math,re
from .contract import canonical,digest
from . import catalog_feedback_protocol as P

def need(x):
    if not x: raise ValueError("FEEDBACK_RESULT_CONTRACT")
def fields(x,keys): need(type(x) is dict and set(x)==set(keys))
def integer(x,a,b):return type(x) is int and a<=x<=b
def hex64(x):return type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None
def close(a,b):return type(a) is list and len(a)==4 and all(type(x) is float and math.isfinite(x) and 0<=x<=1 and abs(x-float(y))<=1e-12 for x,y in zip(a,b)) and abs(sum(a)-1)<=1e-12
def d(x):return Decimal(str(x))

def update(prior,ids,errors):
    # Independently calculate finite likelihoods and normalization in Decimal.
    with localcontext() as ctx:
        ctx.prec=50
        likelihood=[Decimal(1)]*4
        for cid,err in zip(ids,errors):
            likelihood[cid//P.WIDTH]+=(d(.64)**err*d(1.36)**(P.DEV-err)-1)/P.WIDTH
        posterior=[d(a)*b for a,b in zip(prior,likelihood)]
        total=sum(posterior)
        return [d(.85)*x/total+d(.15)/4 for x in posterior]

def validate_result(profile,r):
    try:
        fields(r,("status","seed","source","initial_priors","steps","feedback","resource_counters","scientific_result","financial_inference",
                  "joint_scientific_criterion","real_market_data","real_orders","esa_granted","no_frozen_oos_read","clock_scope","cross_task_feedback"))
        need(len(canonical(r))<=65536 and r["status"]=="SCOPED_MATURE_FEEDBACK_ENGINEERING_ONLY" and r["seed"]==profile["seed"]==P.SEED)
        need(canonical(r["source"])==canonical(P.SOURCE) and canonical(r["initial_priors"])==canonical(P.INITIAL))
        need(r["scientific_result"] is False and r["financial_inference"] is False and r["real_market_data"] is False and r["esa_granted"] is False and r["no_frozen_oos_read"] is True and type(r["real_orders"]) is int and r["real_orders"]==0)
        need(r["joint_scientific_criterion"]=="NOT_EVALUATED_ENGINEERING_ONLY" and r["clock_scope"]=="LOGICAL_SYNTHETIC_STEPS_ONLY" and r["cross_task_feedback"]=="NOT_EVALUATED")
        need(canonical(r["resource_counters"])==canonical(P.BUDGET)==canonical(profile["budget"]))
        steps=r["steps"];fb=r["feedback"];need(type(steps) is list and len(steps)==P.STEPS and type(fb) is list and len(fb)==P.STEPS*2)
        feedback={};proposals={};prior={a:P.INITIAL[a] for a in P.ARMS}
        mature_order=[(origin,arm) for t in range(P.STEPS) for origin,due in enumerate(P.DUE) if due==t for arm in P.ARMS]
        other_order=[(origin,a) for origin,due in enumerate(P.DUE) if due is None or due>=P.STEPS for a in P.ARMS]
        for event,identity in zip(fb,mature_order+other_order):
            fields(event,("origin_step","available_step","arm","status","proposal_sha256","source_panel_sha256","dev_errors","prior_before","prior_after","feedback_sha256"))
            origin,arm=identity;need(event["origin_step"]==origin and event["arm"]==arm and event["available_step"]==P.DUE[origin])
            need(digest({k:v for k,v in event.items() if k!="feedback_sha256"})==event["feedback_sha256"])
            feedback[identity]=event
        need(len(feedback)==P.STEPS*2)
        for t,step in enumerate(steps):
            fields(step,("logical_step","applied_feedback_sha256","proposals"));need(step["logical_step"]==t)
            applied=[]
            for origin,due in enumerate(P.DUE):
                if due!=t:continue
                shared=None
                for arm in P.ARMS:
                    event=feedback[origin,arm];p=proposals[origin,arm]
                    need(event["status"]=="MATURED_EVALUATED" and event["proposal_sha256"]==p["proposal_sha256"] and hex64(event["source_panel_sha256"]))
                    if shared is None:shared=event["source_panel_sha256"]
                    else:need(shared==event["source_panel_sha256"])
                    errs=event["dev_errors"];need(type(errs) is list and len(errs)==P.B and all(integer(x,0,P.DEV) for x in errs))
                    need(close(event["prior_before"],prior[arm]) and close(event["prior_after"],update(prior[arm],p["ids"],errs)))
                    prior[arm]=event["prior_after"];applied.append(event["feedback_sha256"])
            need(applied==step["applied_feedback_sha256"] and type(step["proposals"]) is list and len(step["proposals"])==2)
            common=None
            for arm,pr in zip(P.ARMS,step["proposals"]):
                fields(pr,("origin_step","arm","prior","ids","priority_keys","source_protocol_sha256","proposal_sha256"))
                need(pr["origin_step"]==t and pr["arm"]==arm and close(pr["prior"],prior[arm]) and pr["source_protocol_sha256"]==digest(P.SOURCE))
                need(digest({k:v for k,v in pr.items() if k!="proposal_sha256"})==pr["proposal_sha256"])
                keys=pr["priority_keys"];need(type(keys) is list and len(keys)==3*P.WIDTH and all(type(x) is float and math.isfinite(x) and x>0 for x in keys))
                if common is None:common=keys
                else:need(common==keys)
                with localcontext() as ctx:
                    ctx.prec=50
                    weights=[d(.2)+d(.8)*(3*d(prior[arm][f])+d(prior[arm][3])) for f in range(3)]
                    expected=sorted(range(3*P.WIDTH),key=lambda i:(d(keys[i])/weights[i//P.WIDTH],i))[:P.B]
                need(type(pr["ids"]) is list and all(integer(i,0,3*P.WIDTH-1) for i in pr["ids"]) and pr["ids"]==expected)
                proposals[t,arm]=pr
        for origin,arm in other_order:
            e=feedback[origin,arm]
            need(e["status"]==("MISSING_NO_EVALUATION" if P.DUE[origin] is None else "NOT_MATURED_NO_EVALUATION") and e["proposal_sha256"]==proposals[origin,arm]["proposal_sha256"])
            need(all(e[k] is None for k in ("source_panel_sha256","dev_errors","prior_before","prior_after")))
        return True
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,RecursionError):return False
