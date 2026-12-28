"""One new artificial origin-4 feedback at declared logical step 6; no old feedback replay."""
import numpy as np
from . import catalog_feedback_child_protocol as C
from . import catalog_feedback_protocol as P
from .catalog_feedback_family import posterior,proposal,source_panel
from .contract import canonical,digest

def calculate(profile):
    if np.__version__!="2.3.5" or profile["seed"]!=C.SEED or canonical(profile["parameters"])!=canonical(C.PARAMETERS):
        raise ValueError("FIXED_CHILD_PROFILE")
    state=profile["parameters"]; origin=state["maturing_origin"]; step=state["child_logical_step"]
    panel,label,panel_sha=source_panel(profile["seed"],origin)  # previously not evaluated
    if panel_sha in {v["source_panel_sha256"] for v in state["previously_applied_evidence"]}:
        raise ValueError("PANEL_REUSED")
    keys=np.random.default_rng(np.random.SeedSequence([profile["seed"],step,19])).exponential(size=3*P.WIDTH)
    feedback=[];proposals=[]
    for arm in P.ARMS:
        p=state["parent_proposals"][arm];ids=np.array(p["ids"],dtype=int)
        errors=(panel[ids]!=label).sum(1)
        before=np.array(state["prior_by_arm"][arm],dtype=float);after=posterior(before,ids,errors)
        body={"origin_step":origin,"available_step":step,"arm":arm,"status":"MATURED_NEW_SYNTHETIC_EVIDENCE",
              "proposal_sha256":p["proposal_sha256"],"parent_pending_status_sha256":p["pending_status_sha256"],
              "source_panel_sha256":panel_sha,"dev_errors":errors.tolist(),"prior_before":before.tolist(),"prior_after":after.tolist()}
        feedback.append({**body,"feedback_sha256":digest(body)})
        proposals.append(proposal(after,keys,step,arm))
    score_count=sum(len(x["dev_errors"]) for x in feedback)
    resources={"logical_step":step,"arm_count":len(P.ARMS),"mature_parent_origin":origin,"mature_feedback_events":len(feedback),
     "candidate_scoring_calls":score_count,"dev_rows_scored_candidates":score_count*P.DEV,
     "unique_new_synthetic_dev_panels":len({x["source_panel_sha256"] for x in feedback}),
     "new_proposal_slots":sum(len(x["ids"]) for x in proposals),"new_proposal_scoring_calls":0,
     "prior_feedback_reapplied":0,"remaining_unobserved_events":len(state["remaining_unobserved"])}
    if resources!=C.BUDGET:raise ValueError("CHILD_BUDGET")
    return {"status":"SCOPED_NEW_CHILD_MATURE_FEEDBACK_ENGINEERING_ONLY","seed":profile["seed"],
     "parent":state["parent"],"state_fingerprint_sha256":state["state_fingerprint_sha256"],
     "prior_applied_feedback_sha256":[x["feedback_sha256"] for x in state["previously_applied_evidence"]],
     "new_feedback":feedback,"proposals":proposals,"new_proposal_status":"NOT_EVALUATED_NO_FEEDBACK_YET",
     "remaining_unobserved":state["remaining_unobserved"],"resource_counters":resources,
     "clock_scope":"LOGICAL_SYNTHETIC_STEPS_ONLY","source":"NEW_PREDECLARED_SYNTHETIC_PANEL_NOT_REAL_OBSERVATION",
     "scientific_result":False,"financial_inference":False,"real_market_data":False,"real_orders":0,"esa_granted":False,"no_frozen_oos_read":True}
