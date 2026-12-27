"""Independent integer/arithmetic audit of pinned Stage A receipt records, no market or holdout reads."""
import json,pathlib,statistics,hashlib
P=pathlib.Path(__file__).resolve().parent
items=json.loads((P/'frozen-audit-receipts.json').read_text()); d={x['key']:x['data'] for x in items};assert len(d)==len(items)==13
dev=d['dev'];fail=d['failure'];hys=d['hysteresis'];s2=d['s2'];p=d['perf'];f=d['fast'];b=d['backend']['actual'];ctl=d['controls'];h=d['historical'];o=d['oos'];p0=d['p0'];idx=d['gap']
def s(rows,key):return sum(x[key] for x in rows)
def check(ok,msg):
 global checks
 assert ok,msg
 checks+=1
checks=0
families=list(fail['families'].values())
check(s(families,'points')==dev['candidate_parameter_points']==1000,'attempt count')
check(s(families,'negative_both')+s(families,'positive_low_cost')==1000,'outcomes')
check(s(families,'positive_high_cost')==s(families,'positive_both')==dev['development_eligible']==0,'zero candidate')
check(dev['distinct_development_paths']==943,'path distinction')
check(dev['test_events']==dev['validation_events']==0,'no scored old outer holdout')
check(hys['points']==s(list(hys['families'].values()),'points')==1000,'matched sensitivity attempts')
check(s(list(hys['families'].values()),'stronger_gate_positive_both')==0,'no promotion')
check(s2['generation_attempts']==80 and s2['structures']==56 and s2['ledger_occurrences']==s2['generation_attempts']+s2['initial_reuses']==111,'old synthetic trial registry scope')
runs=p['passes'];check(len(runs)==8 and len(set(x['label'] for x in runs))==8,'all precision passes')
check(all(x['complete_exact']==100 and x['failed_or_guard']==0 and x['full_independent_checks']==53218 and x['book_callbacks']==12080400 for x in runs),'native fixed per-pass')
check(s(runs,'complete_exact')==p['actual_total_tasks']==800,'precision count')
check(s(runs,'book_callbacks')==p['callbacks']==96643200,'callback count')
check(s(runs,'full_independent_checks')==p['independent_checks']==425744,'accounting count')
check(s(runs,'virtual_orders')==p['virtual_orders'] and s(runs,'virtual_fills')==p['virtual_fills'],'native order/fill count')
check(p['retained_failed_attempts']['interrupted_two_cold']==12 and p['retained_failed_attempts']['missing_dependency_preflight_failed']==100 and p['retained_failed_attempts']['native_jobs_completed_in_missing_dependency_attempt']==0,'preserve incomplete and failed attempt')
check(all(x['numeric_15min_met'] for x in runs),'precision numeric')
fast=f['passes'];check(len(fast)==6 and len(set(x['label'] for x in fast))==6,'all fast passes')
check(all(x['effective_candidates']==1000 and x['events_per_candidate']==129870 and x['private_result_sha256']==f['exact_original_output_digest'] for x in fast),'same original workload/output')
check(s(fast,'candidate_event_evaluations')==f['actual_candidate_event_evaluations']==779220000,'fast count')
check(s(fast,'fee_armed_calculations')==f['actual_fee_armed_calculations']==1558440000,'fee arms separate')
check(all(x['end_to_end_seconds']<=600 for x in fast),'fast numeric')
check(s(b['jobs'],'committed')==b['cases']==64 and s(b['jobs'],'events')==b['events']==22752,'backend complete')
check(s(b['jobs'],'independent_checks')==b['independent_checks']==64704,'backend independent checks')
check(len(ctl['case_outputs'])==ctl['aggregate']['committed_controls']==7,'negative panel')
check(s(ctl['case_outputs'],'business_ledger_effects')==ctl['aggregate']['new_business_ledger_effects']==0,'expected control effects not financial results')
check(ctl['job_states']['expected-failure']['status']=='FAILED' and ctl['aggregate']['failed_job_committed']==0,'actual intentional failure')
check(h['actual_conditional_rule_audit']['fee_matches']+h['actual_conditional_rule_audit']['fee_scope_rejections']==s(b['jobs'],'proxy_order_count')==1248,'cost scope conditional vs rejected')
check(sum(h['actual_conditional_rule_audit']['fee_scope_counts'].values())==64,'market scope count')
check(p0['frozen_suite']['assets']['reasons']['cash']=='ALLOW_CASH' and p0['frozen_suite']['assets']['reasons']['fast']=='FREQUENCY' and p0['frozen_suite']['assets']['reasons']['fast_actual']=='CADENCE','M0 actual prior frozen admission')
check(p0['comparison']['frozen_vectors']==p0['comparison']['qualified_cash_contexts']+p0['comparison']['rejected'],'prior guard count')
check(p0['post_freeze_failures_before_correction']['wallet_changes']==2 and p0['post_freeze_after_correction']['direct']['wallet_changes']==0,'prior negative retained')
check(len(d['recovery']['checks'])==24 and all(d['recovery']['checks'].values()) and d['recovery']['prior_full_175_regression']=='EXACT','prior scoped crash recovery')
check(o['status']=='FROZEN_BEFORE_TARGET_NOT_RUN' and o['target_end_utc']<o['not_before_scoring_utc'],'OOS not scored')
check(idx['stage_A']=='HOLD' and idx['qualified_strategies']==0 and idx['real_orders']==0,'formal guard')
result={'status':'ACTUAL_PINNED_ATTEMPT_RESOURCE_AUDIT_SCOPED','receipt_sources':[{k:x[k] for k in ('key','ref','path','blob')} for x in items],'independent_arithmetic_checks':checks,
 'historical_development':{'actual_parameter_points':1000,'distinct_paths':943,'both_cost_negative_points':s(families,'negative_both'),'low_cost_only_positive_points':s(families,'positive_low_cost'),'high_cost_positive':0,'eligible':0,'matched_hysteresis_points':1000,'hysteresis_positive_both':0,'economic_independent_test_count':'UNKNOWN','old_outer_validation_scored_events':0,'old_outer_test_scored_events':0,'old_full_file_loading_prevents_proven_custody':True},
 'prior_synthetic_registry':{'generation_events':s2['generation_attempts'],'unique_structures':s2['structures'],'duplicate_generation_events':s2['generation_attempts']-s2['structures'],'reused_initial':s2['initial_reuses'],'ledger_occurrences':s2['ledger_occurrences'],'not_financial_independent_trials':True},
 'native_fixed_engineering_load':{'distinct_configurations':100,'complete_executions':800,'completed_passes':8,'callbacks':p['callbacks'],'checks':p['independent_checks'],'order_proxies':p['virtual_orders'],'virtual_fills':p['virtual_fills'],'interrupted_partial_executions':12,'preflight_failed_jobs':100,'preflight_native_completed':0,'actual_pass_wall_s':sum(x['wall_seconds_including_full_audit'] for x in runs),'sampled_peak_rss_kib':max(x['peak_sampled_total_rss_kib'] for x in runs),'billing':'UNKNOWN'},
 'fast_fixed_engineering_load':{'distinct_paths_per_pass':1000,'complete_repeated_path_executions':6000,'completed_passes':6,'candidate_events':f['actual_candidate_event_evaluations'],'fee_arm_computations':f['actual_fee_armed_calculations'],'actual_pass_wall_s':sum(x['end_to_end_seconds'] for x in fast),'sampled_peak_rss_kib':max(x['peak_session_rss_kib'] for x in fast),'candidate individual latency':'NOT_MEASURED_VECTOR_BATCH','billing':'UNKNOWN'},
 'integrated_backend':{'unique_actual_sized_cases':64,'events':22752,'independent_checks':64704,'complete_job_receipts':2,'expected_controls':7,'intentional_failed_job_committed':0,'control_financial_effects':0,'prior_two_actual_run_wall_s':b['observed_wall_seconds'],'market_fee_conditional_records':336,'market_fee_unknown_or_outside_scope_records':912},
 'm0_existing_evidence':{'minute_cash':'ALLOW_CASH','subminute_declared':'FREQUENCY','subminute_actual':'CADENCE','scope':'prior synthetic admission/rejection + actual frozen 4h strategies; no new generation or live activation'},
 'resource_boundary':'Known measured wall/RSS/attempt results for frozen suites; no aggregate bill or model token metering available; cost UNKNOWN, no new fees authorized. Do not sum heterogeneous candidate counts as independent financial trials. DistillFlow reuse limited to verified source navigation, pinned evidence/recovery; original raw private market records not in public archives; no claim G2.',
 'remaining':'Full historical applicable rule/cost market scope and independent untouched OOS remain HOLD; no repeat fixed performance or console usability evidence; cumulative all project costs/hardware history not inferred.',
 'stage_A':'HOLD','stage_B':'NOT_RUN','stage_C':'NOT_AUTHORIZED','qualified_strategies':0,'real_orders':0,'raw_rows_public':0}
(P/'attempt-resource-audit-summary.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({x:result[x] for x in ('status','independent_arithmetic_checks','historical_development','native_fixed_engineering_load','fast_fixed_engineering_load','integrated_backend')},sort_keys=True))
