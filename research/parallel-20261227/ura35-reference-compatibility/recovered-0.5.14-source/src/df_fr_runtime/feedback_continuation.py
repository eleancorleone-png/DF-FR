"""Read-only export of bounded next-generation state from one fixed local parent receipt.

No new task, database, candidate scoring, posterior update, model, market time or execution.
Uses installed 0.5.7 _load within one read transaction plus the independent fixed supplement.
"""
import argparse
import hashlib
import json
from pathlib import Path
from df_fr_runtime import task_store,contract,worker
from df_fr_runtime.research_catalog import CatalogSpec,FB_IMPLEMENTATION_SHA
from df_fr_runtime.catalog_feedback_protocol import FAMILY,SCOPE,BUDGET,DUE,ARMS
from df_fr_runtime.catalog_feedback_contract import validate_result
from . import verify_panel_consistency as panel

PARENT_KEY="b475816115154a10ca3449aceb69e60a820280f042b9abf7c56895b52794b010"
PARENT_SPEC_SHA="2bbbf80be92c543aa0ee789f22b5e087de4570286f0746e69e900b619537c020"
PARENT_RESULT_SHA="8acafa050ee84cc7711c48d38f8c9566035b30cd182fc3e3d799f378ff69efc7"
PARENT_RECEIPT_SHA="2ff8bf30e8703a2be5c5e0e8d214fe883edc00e1bb2a464cdd8f5fea4f710213"
PARENT_PROFILE_SHA="5c06f55ae3b5f745810df791dc90dfac06b08c489be51490ac826bdbf9236e28"
PARENT_FAMILY_SHA="da41cb07b43c455097c287340f3f5028f1579b2eba7cffaa31d7baa311c85287"
SUPPLEMENT_SOURCE_SHA="2d20f639043fc431f2f1e8ee6e87a04c44cbe1bae68280500ffa60b38e21e236"
CUTOFF=5

def need(ok,reason):
    if not ok:raise ValueError(reason)
def derive_state(r):
    """Read last verified prior, never advance the posterior or evaluate a proposal."""
    proposals={}
    by_digest={}
    for step in r["steps"]:
        for p in step["proposals"]:
            key=(p["origin_step"],p["arm"])
            need(key not in proposals,"DUPLICATE_PROPOSAL_IDENTITY")
            proposals[key]=p
    seen=set()
    for e in r["feedback"]:
        key=(e["origin_step"],e["arm"])
        need(key not in seen and e["feedback_sha256"] not in by_digest,"DUPLICATE_FEEDBACK_IDENTITY")
        seen.add(key);by_digest[e["feedback_sha256"]]=e
        need(e["proposal_sha256"]==proposals[key]["proposal_sha256"],"PROPOSAL_IDENTITY_CONFLICT")
    need(seen=={(origin,arm) for origin in range(len(DUE)) for arm in ARMS},"FEEDBACK_COVERAGE")
    applied=[];consumed=set()
    for step in r["steps"]:
        t=step["logical_step"]
        need(type(t) is int and 0<=t<=CUTOFF,"LOGICAL_CUTOFF_CONFLICT")
        for sha in step["applied_feedback_sha256"]:
            need(sha not in consumed and sha in by_digest,"FEEDBACK_REAPPLICATION_OR_UNKNOWN")
            e=by_digest[sha]
            need(e["status"]=="MATURED_EVALUATED" and e["available_step"]==t and t<=CUTOFF,
                 "NON_MATURE_FEEDBACK_APPLIED")
            need(e["source_panel_sha256"] is not None and e["dev_errors"] is not None,"MATURE_EVIDENCE_MISSING")
            consumed.add(sha)
            applied.append({k:e[k] for k in ("origin_step","available_step","arm","proposal_sha256","feedback_sha256","source_panel_sha256")})
    unobserved=[]
    for e in r["feedback"]:
        sha=e["feedback_sha256"]
        if sha in consumed:continue
        due=DUE[e["origin_step"]]
        need(e["available_step"]==due,"SCHEDULE_IDENTITY_CONFLICT")
        need(e["status"]==("MISSING_NO_EVALUATION" if due is None else "NOT_MATURED_NO_EVALUATION") and
             (due is None or due>CUTOFF),"UNOBSERVED_STATUS_CONFLICT")
        need(all(e[k] is None for k in ("source_panel_sha256","dev_errors","prior_before","prior_after")),"UNOBSERVED_MUST_NOT_HAVE_MEASUREMENT")
        unobserved.append({k:e[k] for k in ("origin_step","available_step","arm","proposal_sha256","feedback_sha256","status")})
    need(len(applied)==6 and len(unobserved)==6,"FIXED_FEEDBACK_COUNTS")
    need([s["logical_step"] for s in r["steps"]]==list(range(CUTOFF+1)),"LOGICAL_STEP_COVERAGE")
    last={p["arm"]:{"prior":p["prior"],"last_proposal_sha256":p["proposal_sha256"]} for p in r["steps"][-1]["proposals"]}
    need(set(last)==set(ARMS),"LAST_PRIOR_IDENTITIES")
    return {"source_logical_cutoff":CUTOFF,"planned_next_logical_step":CUTOFF+1,
            "clock_scope":"LOGICAL_SYNTHETIC_STEPS_ONLY","next_step_observation":"NOT_OBSERVED_NOT_MATURED",
            "last_prior_by_arm":last,"applied_evidence":applied,"unobserved_status_records":unobserved,
            "resource_counters_parent_only":r["resource_counters"],
            "new_evidence_applied":0,"new_scoring_calls":0,"new_proposals_generated":0,
            "task_admission":False,"registry_admission":False,"esa_granted":False,
            "real_execution_authorized":False,"financial_inference":False,"real_orders":0}

def validate_and_export(spec,state,receipt,claim):
    need(state=="COMPLETED" and receipt is not None,"PARENT_NOT_COMPLETED")
    need(claim is not None and claim[0]==1 and claim[2]=="COMMITTED","PARENT_CLAIM_NOT_COMMITTED")
    need(isinstance(spec,CatalogSpec) and task_store.task_key(spec)==PARENT_KEY and spec.spec_sha256==PARENT_SPEC_SHA and
         spec.profile_sha256==PARENT_PROFILE_SHA and spec.implementation_sha256==PARENT_FAMILY_SHA==FB_IMPLEMENTATION_SHA,
         "PARENT_SPEC_IDENTITY")
    p=spec.captured_profile()
    need(p["family"]==FAMILY and p["scope"]==SCOPE and p["budget"]==BUDGET,"PARENT_PROFILE_SCOPE")
    need(receipt["result_sha256"]==PARENT_RESULT_SHA and contract.digest(receipt["result"])==PARENT_RESULT_SHA and
         contract.digest(receipt)==PARENT_RECEIPT_SHA,"PARENT_RECEIPT_PIN")
    r=receipt["result"]
    need(validate_result(p,r),"PARENT_ORIGINAL_RESULT_ORACLE")
    need(hashlib.sha256(Path(panel.__file__).read_bytes()).hexdigest()==SUPPLEMENT_SOURCE_SHA,"SUPPLEMENT_SOURCE_PIN")
    checks=panel.verify_panel_consistency(r)
    need(checks["distinct_panel_digests"]==3 and checks["shared_candidate_comparisons"]==13,"PARENT_SUPPLEMENT_ORACLE")
    obj={"schema":"df-fr/fixed-feedback-continuation/v0.1","status":"READ_ONLY_NEXT_GENERATION_STATE_NOT_ADMITTED",
         "parent":{"task_key":PARENT_KEY,"spec_sha256":PARENT_SPEC_SHA,"profile_sha256":PARENT_PROFILE_SHA,
                   "implementation_sha256":PARENT_FAMILY_SHA,"result_sha256":PARENT_RESULT_SHA,"receipt_sha256":PARENT_RECEIPT_SHA,
                   "worker_generation":claim[0],"worker_state":claim[2]},
         "state":derive_state(r)}
    return {**obj,"state_fingerprint_sha256":contract.digest(obj)}

def export(path,key=PARENT_KEY,result_pin=PARENT_RESULT_SHA,receipt_pin=PARENT_RECEIPT_SHA):
    need((key,result_pin,receipt_pin)==(PARENT_KEY,PARENT_RESULT_SHA,PARENT_RECEIPT_SHA),"PARENT_EXPECTED_PIN_MISMATCH")
    with task_store._open(path,'ro') as db:
        db.execute('BEGIN')
        spec,state,result=task_store._load(db,key)
        claim=worker._claim(db,key)
        return validate_and_export(spec,state,result,claim)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("database",type=Path);ap.add_argument("--parent-task-key",required=True)
    ap.add_argument("--parent-result-sha256",required=True);ap.add_argument("--parent-receipt-sha256",required=True)
    args=ap.parse_args()
    try: out=export(args.database,args.parent_task_key,args.parent_result_sha256,args.parent_receipt_sha256)
    except (ValueError,TypeError,KeyError,OSError) as exc:
        # fixed protocol failures are short reason codes; never log raw receipt/payload
        import sys
        print(json.dumps({"status":"REFUSED_NO_CHANGE","reason":str(exc) if str(exc).isupper() and len(str(exc))<=100 else "PARENT_READ_OR_FORMAT_UNKNOWN"}),file=sys.stderr)
        return 2
    print(contract.canonical(out).decode('utf8'))
    return 0
if __name__=="__main__":raise SystemExit(main())
