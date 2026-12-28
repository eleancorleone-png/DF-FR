"""Scoped HMA receipt consumer / label-maturity diagnostic. No strategy or execution."""
from datetime import timedelta
from fractions import Fraction
from df_fr_runtime import contract,task_store,worker
from hma_profile import verify_sidecar
from df_fr_runtime.contract import canonical,digest,_fields,_utc,ContractError

def need(ok,reason):
    if not ok:raise ContractError(reason)

def verify_task(db,sidecar,feature_panel,expected_sidecar_sha,expected_source_sha):
    need(digest(sidecar)==expected_sidecar_sha,"HMA_SIDECAR_PIN")
    spec=verify_sidecar(sidecar,feature_panel)
    need(spec.source_sha256==expected_source_sha,"HMA_SOURCE_PIN")
    key=task_store.task_key(spec)
    found=task_store.inspect(db,key)
    need(found["spec_sha256"]==spec.spec_sha256,"HMA_STORED_SPEC_PIN")
    return spec,key,found

def consume(db,sidecar,feature_panel,expected_sidecar_sha,expected_source_sha):
    spec,key,found=verify_task(db,sidecar,feature_panel,expected_sidecar_sha,expected_source_sha)
    need(found["state"]=="COMPLETED" and found["receipt"] is not None,"HMA_NO_COMMITTED_RECEIPT")
    status=worker.status(db,key)
    need(status["task_state"]=="COMPLETED" and status["claim"] and status["claim"]["state"]=="COMMITTED","HMA_NO_COMMITTED_WORKER")
    receipt=found["receipt"]
    # Native TaskStore inspect already rechecked receipt against source/spec and original integer oracle.
    r=receipt["result"]
    _fields(r,("fixture_count","fixture_sum","fixture_min","fixture_max"),"HMA_RESULT_FIELDS")
    need(type(r["fixture_count"]) is int and r["fixture_count"]==len(spec.rows)>0 and type(r["fixture_sum"]) is int,"HMA_RESULT_INVALID")
    return {"scope":"RESEARCH_ONLY_SCALAR_MEAN_NOT_STRATEGY","task_key":key,"receipt_sha256":digest(receipt),"spec_sha256":spec.spec_sha256,
            "feature_source_sha256":spec.source_sha256,"sidecar_sha256":expected_sidecar_sha,"profile_sha256":sidecar["profile_sha256"],
            "candidate_id":sidecar["candidate_id"],"decision_at":spec.decision_at,"count":r["fixture_count"],"sum":r["fixture_sum"],
            "mean_exact":str(Fraction(r["fixture_sum"],r["fixture_count"]))}

def evaluate_mature_label(db,sidecar,feature_panel,expected_sidecar_sha,expected_source_sha,label_panel,label_pin,evaluation_at):
    evidence=consume(db,sidecar,feature_panel,expected_sidecar_sha,expected_source_sha)
    need(digest(label_panel)==label_pin,"HMA_LABEL_SOURCE_PIN")
    decision=_utc(evidence["decision_at"],"HMA_DECISION")
    target=decision+timedelta(seconds=sidecar["profile"]["label_horizon_seconds"])
    cutoff=_utc(evaluation_at,"HMA_EVALUATION_AT")
    need(cutoff>=target,"HMA_LABEL_TARGET_NOT_MATURE")
    need(type(label_panel) is list and 1<=len(label_panel)<=1024,"HMA_LABEL_PANEL_SIZE")
    matches=[]
    for row in label_panel:
        _fields(row,("event_time","available_time","role","value"),"HMA_LABEL_ROW_FIELDS")
        if _utc(row["event_time"],"HMA_LABEL_EVENT")==target:
            matches.append(row)
    need(len(matches)==1,"HMA_LABEL_TARGET_MISSING_OR_DUPLICATE")
    row=matches[0]
    need(row["role"]=="LABEL_OFFLINE_ONLY","HMA_LABEL_ROLE")
    availability=_utc(row["available_time"],"HMA_LABEL_UNKNOWN_AVAILABILITY")
    need(target<=availability<=cutoff,"HMA_LABEL_NOT_AVAILABLE")
    need(type(row["value"]) is int and -10**12<=row["value"]<=10**12,"HMA_LABEL_VALUE")
    error=abs(Fraction(evidence["mean_exact"])-row["value"])
    return {**evidence,"scope":"POSTHOC_SYNTHETIC_SCALAR_ERROR_ONLY","label_source_sha256":label_pin,"label_target_at":row["event_time"],"label_available_at":row["available_time"],"evaluation_at":evaluation_at,"label_value":row["value"],"absolute_error_exact":str(error),"qualification":"NOT_EVALUATED","real_orders":0}
