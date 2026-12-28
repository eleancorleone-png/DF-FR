"""Independent child receipt finite arithmetic; reuse previous Decimal oracle, no DGP."""
from decimal import localcontext
import math
from .contract import canonical,digest
from . import catalog_feedback_child_protocol as C
from . import catalog_feedback_protocol as P
from .catalog_feedback_contract import update,close,fields,integer,hex64,d,need

def validate_result(profile,r):
    try:
        fields(r,("status","seed","parent","state_fingerprint_sha256","prior_applied_feedback_sha256","new_feedback","proposals","new_proposal_status","remaining_unobserved",
          "resource_counters","clock_scope","source","scientific_result","financial_inference","real_market_data","real_orders","esa_granted","no_frozen_oos_read"))
        need(len(canonical(r))<=65536 and r["status"]=="SCOPED_NEW_CHILD_MATURE_FEEDBACK_ENGINEERING_ONLY" and r["seed"]==C.SEED==profile["seed"])
        p=profile["parameters"];need(canonical(p)==canonical(C.PARAMETERS))
        need(r["parent"]==p["parent"] and r["state_fingerprint_sha256"]==p["state_fingerprint_sha256"])
        need(r["clock_scope"]=="LOGICAL_SYNTHETIC_STEPS_ONLY" and r["source"]=="NEW_PREDECLARED_SYNTHETIC_PANEL_NOT_REAL_OBSERVATION")
        need(r["scientific_result"] is False and r["financial_inference"] is False and r["real_market_data"] is False and r["esa_granted"] is False and r["no_frozen_oos_read"] is True and type(r["real_orders"]) is int and r["real_orders"]==0)
        need(r["new_proposal_status"]=="NOT_EVALUATED_NO_FEEDBACK_YET")
        need(canonical(r["resource_counters"])==canonical(C.BUDGET)==canonical(profile["budget"]))
        need(canonical(r["remaining_unobserved"])==canonical(p["remaining_unobserved"]))
        prior=[x["feedback_sha256"] for x in p["previously_applied_evidence"]]
        need(r["prior_applied_feedback_sha256"]==prior and len(set(prior))==6)
        need(type(r["new_feedback"]) is list and len(r["new_feedback"])==2 and type(r["proposals"]) is list and len(r["proposals"])==2)
        panels=set();ids_seen=set(prior);maps=[];common_keys=None
        old_panels={x["source_panel_sha256"] for x in p["previously_applied_evidence"]}
        for arm,f,pr in zip(P.ARMS,r["new_feedback"],r["proposals"]):
            fields(f,("origin_step","available_step","arm","status","proposal_sha256","parent_pending_status_sha256","source_panel_sha256","dev_errors","prior_before","prior_after","feedback_sha256"))
            old=p["parent_proposals"][arm];initial=p["prior_by_arm"][arm]
            need(f["origin_step"]==4 and f["available_step"]==6 and f["arm"]==arm and f["status"]=="MATURED_NEW_SYNTHETIC_EVIDENCE")
            need(f["proposal_sha256"]==old["proposal_sha256"] and f["parent_pending_status_sha256"]==old["pending_status_sha256"])
            need(hex64(f["source_panel_sha256"]) and f["source_panel_sha256"] not in old_panels)
            panels.add(f["source_panel_sha256"])
            need(f["feedback_sha256"] not in ids_seen and f["feedback_sha256"]==digest({k:v for k,v in f.items() if k!="feedback_sha256"}))
            ids_seen.add(f["feedback_sha256"])
            errs=f["dev_errors"];need(type(errs) is list and len(errs)==P.B and all(integer(x,0,P.DEV) for x in errs))
            need(close(f["prior_before"],initial) and close(f["prior_after"],update(initial,old["ids"],errs)))
            maps.append(dict(zip(old["ids"],errs)))
            fields(pr,("origin_step","arm","prior","ids","priority_keys","source_protocol_sha256","proposal_sha256"))
            need(pr["origin_step"]==6 and pr["arm"]==arm and close(pr["prior"],f["prior_after"]) and pr["source_protocol_sha256"]==digest(P.SOURCE))
            need(pr["proposal_sha256"]==digest({k:v for k,v in pr.items() if k!="proposal_sha256"}))
            keys=pr["priority_keys"];need(type(keys) is list and len(keys)==3*P.WIDTH and all(type(x) is float and math.isfinite(x) and x>0 for x in keys))
            if common_keys is None:common_keys=keys
            else:need(common_keys==keys)
            with localcontext() as ctx:
                ctx.prec=50
                posterior=f["prior_after"]
                weights=[d(.2)+d(.8)*(3*d(posterior[i])+d(posterior[3])) for i in range(3)]
                expected=sorted(range(3*P.WIDTH),key=lambda i:(d(keys[i])/weights[i//P.WIDTH],i))[:P.B]
            need(type(pr["ids"]) is list and all(integer(i,0,3*P.WIDTH-1) for i in pr["ids"]) and pr["ids"]==expected)
        need(len(panels)==1 and all(maps[0][i]==maps[1][i] for i in set(maps[0])&set(maps[1])))
        return True
    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError,RecursionError):return False
