"""Read-only, fixed-receipt DF-FR status projection. No market or execution endpoints."""
import argparse, hashlib, json, math, re
from pathlib import Path

REPO="https://github.com/eleancorleone-png/DF-FR/blob/"
KEYS={"week","current","baseline","catalog","rules","long","funding","navigation","risk","index","joint","joint_actual","pair","transfer","regime","carry","carryforecast"}
def require(ok, why):
    if not ok: raise ValueError(why)
def git_blob(s):
    b=s.encode("utf-8")
    return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest()
def project(bundle):
    require(set(bundle)==KEYS,"missing or extra evidence")
    d={}
    for k,s in bundle.items():
        require(re.fullmatch(r"[0-9a-f]{40}",s["ref"]) is not None,"invalid fixed ref")
        require(git_blob(s["data"])==s["sha"],f"{k}: blob mismatch")
        d[k]=json.loads(s["data"])
        require(d[k].get("real_orders",d[k].get("formal",{}).get("real_orders"))==0,f"{k}: real order boundary")
        require(d[k].get("raw_rows_public",0)==0,f"{k}: raw row boundary")
    w,c,b,p,r,l,f,n,risk,i=[d[x] for x in ("week","current","baseline","catalog","rules","long","funding","navigation","risk","index")]
    for x in (w,c,b,l,n,risk): require(x["qualified_strategies"]==0,"qualification conflict")
    require(i["formal"]["strategy_eligible"]==0 and c["decision"]=="NO_ELIGIBLE_STRATEGY" and c["virtual_orders"]==0,"current refusal conflict")
    require(n["stage_A"].startswith("HOLD") and n["stage_B"]=="NOT_RUN" and n["stage_C"]=="NOT_AUTHORIZED","stage scope conflict")
    require([x["id"] for x in n["dimensions"]]==[f"M{k}" for k in range(13)],"module coverage")
    require(c["overlap_exact"]+c["new_completed_hours"]==c["completed_candles"],"current data counts")
    require(p["baseline_ref"]==bundle["baseline"]["ref"],"rerun baseline mismatch")
    require(p["completed_exact"]==p["planned"]==b["actual_new_jobs"]==b["actual_distinct_executed_quantity_price_paths"]==b["noncash_negative"],"panel count conflict")
    require(p["failed"]==b["actual_job_failures"]==0,"panel failures")
    require(p["actual_book_callbacks"]==b["actual_book_callbacks"]==b["actual_new_jobs"]*b["observed_book_events_per_job"],"book callbacks mismatch")
    require(p["actual_virtual_orders"]==b["native_virtual_orders"] and p["actual_virtual_fills"]==b["native_virtual_fills"],"event counts mismatch")
    require(p["read_only_saved_output_recheck"]["exact_jobs"]==p["completed_exact"],"reopen mismatch")
    require(math.isclose(p["baseline_cached_single_process_wall_seconds"], b["external_shell_elapsed_seconds"],abs_tol=0.001),"wall baseline mismatch")
    require(math.isclose(p["observed_end_to_end_ratio"],p["baseline_cached_single_process_wall_seconds"]/p["catalog_four_process_wall_seconds"],rel_tol=1e-9),"wall ratio mismatch")
    require(r["historical_native_calls"]==0 and r["historical_resolution_unknown"]>0 and r["rule_evidence"]["historical_rule_verified"] is False,"historical assumption boundary")
    require(l["all_full_source_noncash_aggregate_negative"] is True,"long horizon sign conflict")
    pr=risk["policy_results"]
    require(sum(x["scenarios"] for x in pr)==w["scenarios"] and sum(x["negative"] for x in pr)==w["noncash_negative"] and sum(x["flat"] for x in pr)==w["cash_flat"],"risk population mismatch")
    require(sum(x["orders"] for x in pr)==w["virtual_orders"] and sum(x["fills"] for x in pr)==w["virtual_fills"],"risk ledger counts")
    require(risk["continuous_drawdown"]=="UNKNOWN","sample drawdown must not claim continuous maximum")
    pending=[x for x in i["active"] if x["status"]=="WAITING_FOR_TARGET_DAY_COMPLETION"]
    require(len({x["ref"] for x in pending})==len(pending) and all(re.fullmatch(r"[0-9a-f]{40}",x["ref"]) and x["target_end_utc"]>i["updated_utc"] for x in pending),"forecast scope mismatch")
    require(any(x["ref"]==bundle["carryforecast"]["ref"] and x["target_end_utc"]==d["carryforecast"]["target_end_utc"] for x in pending),"carry forecast not indexed")
    for k in ("joint","joint_actual","pair","transfer","regime","carry","carryforecast"):
        require(d[k]["qualified_strategies"]==0,"new evidence qualification conflict")
    joint=d["joint"];ja=d["joint_actual"]["observation"]
    require(joint["refs"]["joint-first-summary.json"]==bundle["joint_actual"]["ref"] and joint["actual_joint_input_available"]==ja["joint_input_available"],"joint evidence binding")
    require(ja["decision"]=="NO_ELIGIBLE_STRATEGY" and ja["virtual_orders"]==0 and joint["virtual_orders_at_current_observation"]==0,"joint refusal conflict")
    require(joint["actual_completed_hourly_candles"]==sum(x["candles_completed"] for x in ja["market_state"].values()),"joint candle count")
    pair=d["pair"];transfer=d["transfer"];regime=d["regime"];carry=d["carry"]
    require(joint["new_relative_value_research_ref"]==bundle["pair"]["ref"] and joint["transfer_counterexample_ref"]==bundle["transfer"]["ref"] and joint["mechanism_ref"]==bundle["regime"]["ref"],"joint research lineage")
    require(transfer["prior_result_ref"]==bundle["pair"]["ref"] and regime["kraken_transfer_receipt"]==bundle["transfer"]["ref"],"transfer lineage")
    require(carry["positive_quarters_at_10bp"]<carry["quarter_count"] and all(x<0 for x in carry["annual_after_hypothetical_1pct_hurdle"].values()),"carry limitation conflict")
    require(d["carryforecast"]["prior_carry_ref"]==bundle["carry"]["ref"] and d["carryforecast"]["actual_future_target_fetched"] is False,"carry freeze lineage")
    require(c["actual_score_ref"]==bundle["funding"]["ref"],"score binding")
    return {
        "status":"READ_ONLY_FIXED_EVIDENCE_SNAPSHOT_NOT_LIVE_CONSOLE",
        "evidence_index_utc":i["updated_utc"],
        "stage":{"A":"HOLD","B":"NOT_RUN","C":"NOT_AUTHORIZED","qualified_strategies":0,"real_orders":0},
        "market":{"observed_at":c["after_target_observed_utc"],"completed_candles":c["completed_candles"],"exact_overlap":c["overlap_exact"],"new_hours":c["new_completed_hours"],"research_matches":c["refreshed_research_matches"],"decision":c["decision"],"virtual_orders_at_observation":0,"not_current_freshness_claim":True},
        "research":{"distinct_market_samples_note":"Repeated capital paths share the same provider week; exact rerun does not add independent samples.","weekly_virtual_scenarios":w["scenarios"],"weekly_non_cash_negative":w["noncash_negative"],"weekly_cash_flat":w["cash_flat"],"weekly_policy_risk":pr,"continuous_drawdown":"UNKNOWN","long_source_hours":l["actual_public_candle_hours"],"independently_checked_hours":l["fixed_official_crosschecked_hours"],"long_horizon_noncash_negative":True,"long_horizon_price_proxy_not_native_fill_truth":True},
        "runtime":{"distinct_original_paths":b["actual_new_jobs"],"exact_reruns":p["completed_exact"],"book_callbacks_per_run":p["actual_book_callbacks"],"virtual_orders_per_run":p["actual_virtual_orders"],"virtual_fills_per_run":p["actual_virtual_fills"],"baseline_wall_seconds":b["external_shell_elapsed_seconds"],"catalog_wall_seconds":p["catalog_four_process_wall_seconds"],"observed_wall_ratio":p["observed_end_to_end_ratio"],"comparison_limit":"Different loader, uncontrolled caches and contention; no formal performance certification."},
        "latest_joint_market":{"book_received_utc":ja["book_received_utc"],"market_state":ja["market_state"],"joint_input_available":ja["joint_input_available"],"book_skew_ms":ja["book_server_time_skew_ms"],"decision":ja["decision"],"virtual_orders":0,"not_current_freshness_claim":True},
        "new_research":{"pair_cases":pair["actual_cases"],"transfer_cases":transfer["actual_cases"],"pair_mechanism_shared_dates_not_independent":regime["shared_date"],"carry_cases":carry["actual_cases"],"carry_annual_proxy":carry["annual_whole_virtual_capital_proxy_at_4_5bp"],"carry_after_hypothetical_1pct_hurdle":carry["annual_after_hypothetical_1pct_hurdle"],"qualification":0,"scope":"Research price/funding proxies only, no strategy recommendation, no entry/exit instruction."},
        "prospective":{"scored_funding_n":f["n"],"scored_funding_mae":f["mean_absolute_error"],"score_target_utc":f["target_utc"],"pending":pending,"old_lost_forecasts":[x for x in i["active"] if x["status"]=="HOLD_ORIGINAL_PRIVATE_CHECKPOINT_UNAVAILABLE"]},
        "limits":{"historical_unknown_resolutions":r["historical_resolution_unknown"],"historical_native_calls":r["historical_native_calls"],"remaining":i["formal"]["remaining_specific"],"modules":[{"id":x["id"],"status":x["status"],"remaining":x["remaining"]} for x in n["dimensions"]]},
        "evidence":{k:REPO+s["ref"]+"/"+s["path"] for k,s in bundle.items()}
    }
def main():
    ap=argparse.ArgumentParser();ap.add_argument("inputs",type=Path);ap.add_argument("output",type=Path);args=ap.parse_args()
    result=project(json.loads(args.inputs.read_bytes()))
    with args.output.open("x",encoding="utf-8") as f: json.dump(result,f,sort_keys=True,indent=2)
if __name__=="__main__": main()

