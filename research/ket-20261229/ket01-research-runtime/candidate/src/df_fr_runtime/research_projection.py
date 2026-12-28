"""Read-only Owner seven-domain research detail, based on verified task receipts.

No local record is represented as a real-market execution or private Site's
pinned Git snapshot. This only connects typed metadata for the current page.
No model calls, scoring, market access, or registry/asset writes.
"""
from .research_evidence import EvidenceSpec
from .research_experiment import ExperimentSpec
from .research_catalog import CatalogSpec,MINI_FAMILY
from .catalog_feedback_protocol import FAMILY as FEEDBACK_FAMILY
from .catalog_feedback_child_protocol import FAMILY as FEEDBACK_CHILD_FAMILY

# Fixed public result-pack receipt at commit 697fff4d867e167dcf630073eb46754393703b39,
# blob 5c83815b907c8ff7f9fdad65897e2a495fc41d97. The aggregate omits replica rows.
# This binding cannot be generalized by experiment name or approximate metrics.
PACK={
 "experiment_id":"KNOWLEDGE_PRIOR_SCALE",
 "result_sha256":"35246254de083def0ead5ff62af545a281f392fba9fb1149621611e43841a00d",
 "aggregate_sha256":"dec4574612344ccb753cc1681bc8bdc0cb5069350708283fa532fb485ae9bcc5",
 "implementation_sha256":"6c8bd469cb9544a4fd945cefea964b4b0439a1c8523f35475db0f954f0c47b17",
 "source_sha256":"923f2bc5d0e509676d94e6879d5ecfda74a578ca34fcdda7904b5cf83bdb9026",
 "commit":"697fff4d867e167dcf630073eb46754393703b39",
 "receipt_blob":"5c83815b907c8ff7f9fdad65897e2a495fc41d97",
 "aggregate_blob":"2e41a5ccf6d4f3910b6f9c03cd928fe5134a3931"}
DIRECT={
 "X06a":("X06","URA-X06A-20261227-1","synthetic_negative_joint_result_research_only"),
 "X01a":("X01","URA-X01A-20261227-1","actual_development_descriptive_observation_research_only")}
def is_research(spec):return isinstance(spec,(EvidenceSpec,ExperimentSpec))

def kind(spec):
    from .f01_transfer import F01Spec,SCOPE as F01_SCOPE,FIXTURE_SCOPE as F01_FIXTURE
    if type(spec) is F01Spec:return F01_FIXTURE if spec.fixture else F01_SCOPE
    from .portfolio_target import PortfolioSpec,SCOPE as PORTFOLIO_SCOPE
    if type(spec) is PortfolioSpec:return PORTFOLIO_SCOPE
    from .faber_fixed import FaberSpec,SCOPE as FABER_SCOPE,FIXTURE_SCOPE as FABER_FIXTURE_SCOPE
    if type(spec) is FaberSpec:return FABER_FIXTURE_SCOPE if spec.fixture else FABER_SCOPE
    from .ebr05_fixed import Ebr05Spec,SCOPE as EBR05_SCOPE
    if type(spec) is Ebr05Spec:return EBR05_SCOPE
    from .reference_donor import DonorSpec
    from .active_probe import ProbeSpec
    if type(spec) is DonorSpec:return "FIXED_EXPOSED_REFERENCE_DONOR_PANEL_RESEARCH_ONLY"
    if type(spec) is ProbeSpec:return "SYNTHETIC_ACTIVE_MECHANISM_PROBE_RESEARCH_ONLY"
    from .typed_rank_batch_contract import BatchRankSpec
    if isinstance(spec,BatchRankSpec):return "SYNTHETIC_TYPED_RANK_BATCH_"+spec.role.upper()+"_RESEARCH_ONLY"
    from .typed_rank_contract import TypedRankSpec
    if isinstance(spec,TypedRankSpec):return "SYNTHETIC_TYPED_RANK_"+spec.role.upper()+"_RESEARCH_ONLY"
    if isinstance(spec,CatalogSpec):
        if spec.captured_profile()["family"]==FEEDBACK_CHILD_FAMILY:return "SYNTHETIC_MATURE_FEEDBACK_CHILD_ENGINEERING_ONLY"
        if spec.captured_profile()["family"]==FEEDBACK_FAMILY:return "SYNTHETIC_MATURE_FEEDBACK_ENGINEERING_ONLY"
        return "SYNTHETIC_SCALE_FAMILY_ENGINEERING_ONLY" if spec.captured_profile()["family"]==MINI_FAMILY else "SYNTHETIC_INTEGER_CONTRACT_FIXTURE_ONLY"
    if isinstance(spec,EvidenceSpec):
        return spec.plan()["source_class"]
    return "SYNTHETIC_FIXED_RESEARCH_ONLY"

def claim_detail(db,key,worker_state,state):
    if worker_state!="PRESENT":
        return {"state":"NOT_INITIALIZED" if worker_state=="NOT_INITIALIZED" else "UNKNOWN","generation":None}
    row=db.execute("SELECT claim_state,generation FROM fixture_worker_claims WHERE task_key=?",(key,)).fetchone()
    if row is None:
        return {"state":"UNCLAIMED" if state=="PENDING" else "COMPLETED_NO_WORKER_CLAIM","generation":None}
    return {"state":row[0],"generation":row[1]}

def take(result,keys):return {k:result[k] for k in keys}

def summary(spec,receipt):
    if receipt is None:return {"status":"NO_COMPLETED_RECEIPT"}
    r=receipt["result"]
    from .f01_transfer import F01Spec
    if type(spec) is F01Spec:
        return {"status":r["status"],"scientific_result":False,"quarters":r["quarters"],"new_scientific_result":False,"metrics":r["metrics"],"decision_eligible":False,"real_orders":0}
    from .portfolio_target import PortfolioSpec
    if type(spec) is PortfolioSpec:
        return {"status":r["status"],"scientific_result":False,"periods":len(r["rows"]),"cost_scope":r["cost_scope"],"decision_eligible":False,"real_orders":0}
    from .faber_fixed import FaberSpec
    if type(spec) is FaberSpec:
        return {"status":r["status"],"scientific_result":not spec.fixture,"evaluation_n":r["evaluation_months"],"panel_n":r["panel_months"],"hold5_strict_25bp":r["paired_differences"]["hold5_minus_strict"]["25"],"decision_eligible":False,"real_orders":0}
    from .ebr05_fixed import Ebr05Spec
    if type(spec) is Ebr05Spec:
        return {"status":r["status"],"scientific_result":True,"n_panel":r["n_panel"],"train_n":r["train"]["n"],
                "evaluation_n":r["evaluation"]["n"] if r["evaluation"] else 0,
                "primary":r["primary"]["conditional_cost_25bps"] if r["primary"] else None,
                "decision_eligible":False,"real_orders":0}
    from .typed_rank_batch_contract import BatchRankSpec
    if isinstance(spec,BatchRankSpec):
        return {"status":r["status"],"slot":spec.slot,"nominations":r.get("nominations",spec.nominations),"case_count":len(r.get("cases",r.get("panel",[]))),"attempts":len(r.get("outcomes",[])),"real_orders":0}
    from .typed_rank_contract import TypedRankSpec
    if isinstance(spec,TypedRankSpec):
        return {"status":r["status"],"nominations":r.get("nominations",spec.nominations),"case_count":len(r.get("cases",r.get("panel",[]))),"attempts":len(r.get("outcomes",[])),"real_orders":0}
    if isinstance(spec,CatalogSpec):
        if spec.captured_profile()["family"]==FEEDBACK_CHILD_FAMILY:
            return {"status":"ENGINEERING_MATURE_FEEDBACK_CHILD_ONLY",**take(r,("seed","resource_counters","scientific_result","financial_inference","clock_scope","parent","state_fingerprint_sha256"))}
        if spec.captured_profile()["family"]==FEEDBACK_FAMILY:
            return {"status":"ENGINEERING_MATURE_FEEDBACK_ONLY",**take(r,("seed","resource_counters","scientific_result","financial_inference","clock_scope","cross_task_feedback"))}
        if spec.captured_profile()["family"]==MINI_FAMILY:
            return {"status":"ENGINEERING_CALCULATION_ONLY",**take(r,("seed","replicas_per_world","resource_counters",
                "scientific_result","financial_inference","joint_scientific_criterion")),
                "heldout_counter_includes_cash_constant":True}
        return {"status":"ENGINEERING_CONTRACT_FIXTURE_ONLY",**take(r,("count","sum","min","max","scientific_result","search_attempts"))}
    if isinstance(spec,EvidenceSpec):
        if spec.experiment_id=="X06a":
            return {"status":"ARCHIVED_SYNTHETIC_EVIDENCE_CHECK_ONLY",**take(r,("checked_edge_replicas","checked_arm_summary_rows",
                "archived_attempt_count","retention_recovery_mean","retention_recovery_ci97_5","retention_static_mean",
                "retention_static_ci97_5","supports_joint_increment","new_search_attempts","new_historical_reads"))}
        return {"status":"ARCHIVED_EXPOSED_HISTORICAL_DESCRIPTION_ONLY",**take(r,("archived_target_count",
            "historical_first_availability","baseline_mae_bps","challenger_mae_bps","paired_delta_bps","relative_delta_fraction",
            "archived_ci72","disposition","new_search_attempts","new_historical_reads"))}
    if spec.experiment_id==PACK["experiment_id"]:
        return {"status":"FIXED_SYNTHETIC_RESEARCH_ONLY",**take(r,("joint_conditional_pattern","resource_counters")),
            "world_primary":{k:v["uniform_minus_knowledge_brier"] for k,v in r["worlds"].items()},
            "heldout_counter_includes_cash_constant":True}
    # Future fixed experiment types need an explicit display contract; no opaque/arbitrary result.
    return {"status":"VERIFIED_RESULT_NO_DISPLAY_CONTRACT"}

def detail(db,key,spec,state,receipt,worker_state):
    p=spec.plan();classification=kind(spec)
    info={"task_key":key,"experiment_id":spec.experiment_id,"run_id":spec.run_id,"branch":spec.branch,
          "scope":p["scope"],"classification":classification,"state":state,"worker":claim_detail(db,key,worker_state,state),
          "spec_sha256":spec.spec_sha256,"source_sha256":spec.source_sha256,
          "result_sha256":receipt["result_sha256"] if receipt else None,
          "receipt_status":"VERIFIED_LOCAL_RECEIPT" if receipt else "PENDING_NO_RECEIPT",
          "qualification":"NOT_EVALUATED","esa_granted":False,"real_execution_authorized":False,
          "real_orders":0,"decision_eligible":False,"formal_acceptance":"NOT_ESTABLISHED",
          "result_summary":summary(spec,receipt)}
    for k in ("protocol_sha256","implementation_sha256","catalog_sha256","catalog_release","profile_sha256"):
        if k in p:info[k]=p[k]
    info["limits"]=["local task/receipt identity and bounded internal consistency, not provenance against hostile storage",
                    "read-only projection; no market access, synthetic research or search execution by this read"]
    if classification in ("FIXED_EXPOSED_F01_PIT25_ENGINEERING_REPLAY_ONLY","SYNTHETIC_F01_PIT25_TRANSFER_FIXTURE_ONLY"):
        info["limits"]+=["fixed captured F01 historical engineering replay or synthetic fixture; no new science, qualification or actual trading; original survey vintage UNKNOWN"]
        for k in ("panel_sha256","kernel_sha256","capture_sha256","target_projection_sha256"):
            info[k]=p[k]
    if classification in ("FIXED_EXPOSED_FABER_TRANSFER_RESEARCH_ONLY","SYNTHETIC_FABER_WORKER_FIXTURE_ONLY"):
        info["limits"]+=["fixed captured research panel; fixture or exposed historical source, first availability UNKNOWN; no current or formal strategy/ESA; bounded invariant verification not independent re-score"]
        for k in ("panel_sha256","compute_sha256","capture_sha256","kernel_sha256"):
            info[k]=p[k]
    elif classification=="FIXED_EXPOSED_EBR05_REFERENCE_STATE_RESEARCH_ONLY":
        info["limits"]+=["previously exposed historical factor reference panel, first availability UNKNOWN; captured-panel calculation not authenticated solely by local hashes; not OOS/strategy/ESA"]
        for k in ("panel_sha256","compute_sha256","capture_sha256"):
            info[k]=p[k]
    elif classification=="FIXED_EXPOSED_REFERENCE_DONOR_PANEL_RESEARCH_ONLY":
        info["limits"]+=["fixed exposed-reference donor panel contract; captured aggregates only, no raw data, no independent OOS or executable evidence; this classification does not authenticate the panel"]
    elif classification=="EXPOSED_HISTORICAL_ARCHIVED_AGGREGATES":
        info["limits"]+=["previously exposed historical description; not independent OOS; historical first availability UNKNOWN"]
    elif classification.endswith("ENGINEERING_ONLY") or classification.endswith("FIXTURE_ONLY"):
        info["limits"]+=["engineering fixture/check only; no scientific or financial inference"]
    else:
        info["limits"]+=["synthetic research or its archived arithmetic only; no real financial validity"]
    return info

def bind_ura(info,updates,manifest_pin):
    ident=info["experiment_id"]
    if info["classification"] in ("SYNTHETIC_SCALE_FAMILY_ENGINEERING_ONLY","SYNTHETIC_INTEGER_CONTRACT_FIXTURE_ONLY","SYNTHETIC_MATURE_FEEDBACK_ENGINEERING_ONLY","SYNTHETIC_MATURE_FEEDBACK_CHILD_ENGINEERING_ONLY"):
        return {"status":"ENGINEERING_ONLY_NO_URA_EVIDENCE_LINK"}
    if info["receipt_status"]!="VERIFIED_LOCAL_RECEIPT":
        return {"status":"WAITING_LOCAL_RECEIPT"}
    if updates is None:
        return {"status":"URA_REFERENCE_NOT_PROVIDED"}
    proof=None
    if ident in DIRECT and info["scope"]=="FIXED_RESEARCH_EVIDENCE_CHECK_ONLY":
        experiment,asset_id,role=DIRECT[ident];want=info["source_sha256"];binding="EXACT_ARCHIVED_SOURCE_SHA256"
    elif (ident==PACK["experiment_id"] and info.get("result_sha256")==PACK["result_sha256"] and
          info.get("implementation_sha256")==PACK["implementation_sha256"] and info.get("source_sha256")==PACK["source_sha256"]):
        experiment="X06";asset_id="URA-X06-KNOWLEDGE-20261227-1";role="synthetic_fixed_research_worker_observation_research_only"
        want=PACK["aggregate_sha256"];binding="FIXED_RESULT_PACK_RECEIPT_BINDING"
        proof={k:PACK[k] for k in ("commit","receipt_blob","aggregate_blob","result_sha256","aggregate_sha256")}
    else:return {"status":"NO_FIXED_URA_IDENTITY_BINDING","manifest_sha256":manifest_pin}
    matches=[e for e in updates.get(experiment,[]) if e.get("new_asset_id")==asset_id and
         e.get("raw_result_sha256")==want and e.get("new_evidence_role")==role and
         e.get("esa_granted") is False and e.get("real_execution_authorized") is False]
    if proof is not None:matches=[e for e in matches if e.get("new_source_result_ref")=="git:blob:"+PACK["aggregate_blob"]]
    if len(matches)!=1:return {"status":"NO_EXACT_URA_EVIDENCE_MATCH" if not matches else "AMBIGUOUS_URA_EVIDENCE_HOLD","manifest_sha256":manifest_pin}
    e=matches[0];out={"status":"EXACT_RESEARCH_ONLY_EVIDENCE_REFERENCE","binding":binding,"manifest_sha256":manifest_pin,
        "experiment_id":experiment,"asset_id":asset_id,"asset_content_hash":e["new_asset_content_hash"],
        "raw_result_sha256":want,"result_ref":e["new_source_result_ref"],"evidence_role":role,
        "parent_asset_ids":e["base_assets"],"registry_admission":False,"esa_granted":False}
    if proof is not None:out["pack_receipt_binding"]=proof
    return out
