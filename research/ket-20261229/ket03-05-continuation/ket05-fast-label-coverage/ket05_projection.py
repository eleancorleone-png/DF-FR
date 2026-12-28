"""KET05: read-only label coverage on an already verified typed prepare receipt.
No new scores, no receipt validation substitute, no native or market outcome claim.
"""
from hashlib import sha256
import json

TEST=("independent-repeated-jump","independent-pcg64")
CAL="calibration-repeated-jump"

def digest(value):
    return sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def fail(reason):
    return {"status":"HOLD_LABEL_COVERAGE","reason":reason,"qualification":"NOT_EVALUATED","economic_opportunity":"UNKNOWN"}

def require(condition,reason):
    if not condition:raise ValueError(reason)

def typed_label_coverage(funnel,result):
    """Call only after existing receipt verification and typed_prepare_funnel.
    The pool is the finite stored development-scored representatives, not all ASTs.
    """
    if funnel.get("status")!="OBSERVED_VERIFIED_PREPARE_RECEIPT_ONLY" or result.get("status")!="PREPARED_SYNTHETIC_RANK_ONLY":
        return fail("PREPARE_NOT_VERIFIED_OR_INCOMPLETE")
    try:
        # No scoring; consume existing post4 projection, do not loosen C.select.
        rows=funnel["rows"]
        scored=[r for r in rows if r["metric_status"]=="STORED_RECEIPT_ONLY"]
        ids={r["candidate_id"] for r in scored}
        eligible={r["candidate_id"] for r in scored if r["ranking"]["eligible"] is True}
        require(len(ids)==len(scored) and len(eligible)==funnel["eligible_research_only"],"POOL_BINDING")
        nom=funnel["nominations"]
        require(nom==result["nominations"] and set(nom)=={"D","P"},"NOMINATION_BINDING")
        selected={v for v in nom.values() if v is not None}
        require(selected<=eligible,"NOMINATION_NOT_ELIGIBLE")
        scenes=result["scenes"]
        seen=set()
        for case in result["panel"]:
            cid,n=case["candidate"],case["scene"]
            require(cid in selected and n in (CAL,*TEST),"PANEL_NOT_SELECTED_OR_SCOPE")
            pair=(cid,n)
            require(pair not in seen,"DUPLICATE_PATH")
            require(case["rows_sha"]==digest(scenes[n]),"PATH_CONTEXT_MISMATCH")
            require(case["case_id"]==digest({k:case[k] for k in ("scene","candidate","rows_sha","signal_sha")}),"CASE_ID_MISMATCH")
            seen.add(pair)
        expected={(i,n) for i in selected for n in (CAL,*TEST)}
        require(seen==expected,"MISSING_SELECTED_PATH")
        observed={i for i in ids if all((i,n) in seen for n in TEST)}
        require(observed==selected,"TEST_COVERAGE_MISMATCH")
        def coverage(pool):
            missing=pool-observed
            return {"candidates":len(pool),"complete_independent_fast_paths":len(pool&observed),
                    "without_independent_fast_paths":len(missing),
                    "coverage":"EMPTY" if not pool else "COMPLETE" if not missing else "PARTIAL" if pool&observed else "NONE"}
        return {"status":"OBSERVED_VERIFIED_PARENT_FAST_LABEL_COVERAGE_ONLY",
                "qualification":"NOT_EVALUATED","independent_fast_scene_count":len(TEST),
                "unique_nominees":len(selected),"selected_test_paths":sum(n in TEST for _,n in seen),
                "calibration_paths":sum(n==CAL for _,n in seen),
                "scored_scope":coverage(ids),"eligible_scope":coverage(eligible),
                "native_outcome_coverage":"UNKNOWN_PARENT_ONLY",
                "economic_opportunity":"UNKNOWN",
                "reason":"NO_ECONOMIC_ORACLE_FROM_FAST_PATH_PRESENCE; NONREPRESENTATIVE_AND_UNSCORED_OUTCOMES_NOT_INFERRED",
                "new_scores":0}
    except (KeyError,TypeError,ValueError,AttributeError) as exc:
        return fail(str(exc))
