"""Pure bounded SR02-derived proposal/update engine with a logical delayed feedback queue."""
import numpy as np
from hashlib import sha256
from .contract import digest
from . import catalog_feedback_protocol as P

def posterior(prior,ids,errors):
    # Exact single-replica form of fixed SR02 posterior; missing candidates contribute LR=1.
    lr=(2*P.ETA)**errors*(2*(1-P.ETA))**(P.DEV-errors)
    L=np.ones(4)
    for f in range(3): L[f]+=np.where(ids//P.WIDTH==f,lr-1,0).sum()/P.WIDTH
    q=prior*L
    q=q/q.sum()
    return (1-P.RESET)*q+P.RESET/4

def proposal(prior,keys,step,arm):
    weights=P.FLOOR+(1-P.FLOOR)*(3*prior[:3]+prior[3])
    ids=np.argsort(keys/weights.repeat(P.WIDTH),kind='stable')[:P.B]
    body={"origin_step":step,"arm":arm,"prior":prior.tolist(),"ids":ids.tolist(),
          "priority_keys":keys.tolist(),"source_protocol_sha256":digest(P.SOURCE)}
    return {**body,"proposal_sha256":digest(body)}

def source_panel(seed,origin):
    rng=np.random.default_rng(np.random.SeedSequence([seed,origin,73]))
    x,y,z=rng.integers(0,2,(3,P.WIDTH,P.DEV),dtype=np.int8)*2-1
    panel=np.concatenate((x,x*y,z),axis=0)
    label=(panel[P.PLANTS[origin]]*np.where(rng.random(P.DEV)<P.ETA,-1,1)).astype(np.int8)
    payload=panel.tobytes(order='C')+label.tobytes(order='C')
    return panel,label,sha256(payload).hexdigest()

def calculate(profile):
    if np.__version__!="2.3.5" or profile["seed"]!=P.SEED: raise ValueError("FIXED_FEEDBACK_DEPENDENCY")
    priors={a:np.array(P.INITIAL[a],dtype=float) for a in P.ARMS}
    proposed={}; feedback=[]; steps=[]
    for t in range(P.STEPS):
        applied=[]
        # Mature first, then issue next proposal. Late packets are ordered by availability, not origin.
        for origin,due in enumerate(P.DUE):
            if due!=t: continue
            panel,label,panel_sha=source_panel(profile["seed"],origin)
            for arm in P.ARMS:
                old=proposed[origin,arm]; ids=np.array(old["ids"],dtype=int)
                errors=(panel[ids]!=label).sum(1)
                before=priors[arm].tolist()
                priors[arm]=posterior(priors[arm],ids,errors)
                body={"origin_step":origin,"available_step":t,"arm":arm,"status":"MATURED_EVALUATED",
                      "proposal_sha256":old["proposal_sha256"],"source_panel_sha256":panel_sha,
                      "dev_errors":errors.tolist(),"prior_before":before,"prior_after":priors[arm].tolist()}
                event={**body,"feedback_sha256":digest(body)}
                feedback.append(event);applied.append(event["feedback_sha256"])
        keys=np.random.default_rng(np.random.SeedSequence([profile["seed"],t,19])).exponential(size=3*P.WIDTH)
        for arm in P.ARMS: proposed[t,arm]=proposal(priors[arm],keys,t,arm)
        steps.append({"logical_step":t,"applied_feedback_sha256":applied,
                      "proposals":[proposed[t,a] for a in P.ARMS]})
    for origin,due in enumerate(P.DUE):
        if due is not None and due<P.STEPS: continue
        for arm in P.ARMS:
            body={"origin_step":origin,"available_step":due,"arm":arm,
                   "status":"MISSING_NO_EVALUATION" if due is None else "NOT_MATURED_NO_EVALUATION",
                   "proposal_sha256":proposed[origin,arm]["proposal_sha256"],"source_panel_sha256":None,
                   "dev_errors":None,"prior_before":None,"prior_after":None}
            feedback.append({**body,"feedback_sha256":digest(body)})
    matured=[x for x in feedback if x["status"]=="MATURED_EVALUATED"]
    count=sum(len(x["dev_errors"]) for x in matured)
    resources={"logical_steps":len(steps),"arm_count":len(P.ARMS),"candidate_space":3*P.WIDTH,
       "proposal_budget_each_arm":P.B,"proposal_slots":sum(len(x["ids"]) for x in proposed.values()),
       "mature_feedback_events":len(matured),"missing_feedback_events":sum(x["status"]=="MISSING_NO_EVALUATION" for x in feedback),
       "not_matured_feedback_events":sum(x["status"]=="NOT_MATURED_NO_EVALUATION" for x in feedback),
       "candidate_scoring_calls":count,"dev_rows_scored_candidates":count*P.DEV,
       "unique_synthetic_dev_panels":len({x["source_panel_sha256"] for x in matured}),"dev_rows_per_panel":P.DEV}
    if resources!=P.BUDGET:raise ValueError("FIXED_FEEDBACK_BUDGET")
    return {"status":"SCOPED_MATURE_FEEDBACK_ENGINEERING_ONLY","seed":profile["seed"],"source":P.SOURCE,
      "initial_priors":P.INITIAL,"steps":steps,"feedback":feedback,
      "resource_counters":resources,"scientific_result":False,"financial_inference":False,
      "joint_scientific_criterion":"NOT_EVALUATED_ENGINEERING_ONLY","real_market_data":False,
      "real_orders":0,"esa_granted":False,"no_frozen_oos_read":True,
      "clock_scope":"LOGICAL_SYNTHETIC_STEPS_ONLY","cross_task_feedback":"NOT_EVALUATED"}
