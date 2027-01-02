"""Pure equivalent-reference handoff predicate; no source/registry IO.
Caller must independently validate actual adjacent registry chain, current
source epoch, each model/fee custody and predecessor durable native commit.
No callback state migration or execution occurs here. Refusal preserves
the existing immutable state, and changed-rule exposures remain unresolved.
"""
import hashlib,json
SCOPE='EQUIVALENT_VIRTUAL_REFERENCE_ROLLOVER_PREDICATE_ONLY'
def need(v,r):
 if not v:raise ValueError(r)
def i(v):return type(v)is int and v>=0
def sem_profile(p):
 # Only explicit temporal provenance fields may differ. All economic
 # semantics, instrument, basis, tiers, margin/leverage, cost are exact.
 return {k:v for k,v in p.items() if k not in ('known_at','valid_until')}
def bind_id(A,b):
 proof=b['proof']
 need(proof['bound_reference_version_id']==b['version']['version_id'] and proof['profile_digest']==A.d(b['profile']),'ROLLOVER_PROOF_BIND')
 return A.d({k:v for k,v in proof.items() if k!='bound_reference_version_id'})
def certify(A,P,W,old,new,prior,prior_commit,event,witness,cut,*,boot,clock,arm_key=None):
 # A = existing generic adapter; P = existing partial callback; W =
 # existing native pure window witness helper. No new authority claims.
 need(type(prior)is dict and prior['source_scope']==witness['source_scope'] and prior['session_id']==event['session_id']==witness['session_id'] and prior['trial_id']==prior_commit['window_id']==old['window_id']==new['window_id'],'ROLLOVER_SCOPE')
 need(prior_commit['state_digest']==W.digest(prior) and prior_commit['source_index']==prior['source_index'] and event['record_index']==witness['record_index']==prior['source_index']+1,'ROLLOVER_PREDECESSOR')
 need(all(i(v) for v in (prior['decision_cut_ns'],prior_commit['durable_witness_ns'],event['received_mono_ns'],witness['witness_ns'],cut)) and prior['decision_cut_ns']<prior_commit['durable_witness_ns']<event['received_mono_ns']<witness['witness_ns']<cut,'ROLLOVER_CAUSAL_ORDER')
 need(witness['boot']==boot and witness['clock']==clock,'ROLLOVER_CLOCK')
 v0,v1=old['version'],new['version'];p0,p1=old['profile'],new['profile'];b0,b1=bind_id(A,old),bind_id(A,new)
 need(v0['version_id']!=v1['version_id'] and v1['previous_id']==v0['version_id'] and v1['sequence']==v0['sequence']+1 and v0['boot']==v1['boot']==boot,'ROLLOVER_ADJACENT_VERSION')
 for b,v,p in ((old,v0,p0),(new,v1,p1)):
  proof=b['proof']
  need(v['status']=='REFERENCE_VERSION_ONLY' and v['actual_native_authority']=='HOLD' and v['account_authority']=='UNKNOWN' and proof['actual_native_authority']=='HOLD' and proof['account_authority']=='UNKNOWN' and proof['reference_observed_ns']==v['source_observed_ns'],'ROLLOVER_AUTHORITY')
  need(all(i(x) for x in (v['registered_cut_ns'],v['source_observed_ns'],v['local_use_until_ns'],proof['local_use_until_ns'],p['known_at'],p['valid_until'])) and v['source_observed_ns']<v['registered_cut_ns']<=event['received_mono_ns'] and v['source_observed_ns']<=p['known_at']<event['received_mono_ns'] and cut<=p['valid_until']==proof['local_use_until_ns']<=v['local_use_until_ns'],'ROLLOVER_LEASE')
  P.SR.contract(p,cut);P.units_ok(b['units']);P.F.rule_ok(b['manual_rule'],b['manual_sha'],boot,clock,cut)
 need(v0['source_observed_ns']<v1['source_observed_ns'] and v0['registered_cut_ns']<prior['decision_cut_ns'] and prior_commit['durable_witness_ns']<v1['registered_cut_ns']<event['received_mono_ns'],'ROLLOVER_FRESH_PREDECISION')
 need(sem_profile(p0)==sem_profile(p1) and old['units']==new['units'] and old['manual_rule']['terms']==new['manual_rule']['terms'] and old['manual_rule']['evidence_sha256']==new['manual_rule']['evidence_sha256'],'ROLLOVER_ECONOMIC_SEMANTICS_CHANGED')
 keys=('source_class','reference_status','quantity_model','virtual_transition_model','native_boundary','min_open_semantics','reported_min_native_meaning','documented_max_only_basis','reported_min_initial_leverage_by_tier','mode')
 need(all(old['proof'][k]==new['proof'][k] for k in keys),'ROLLOVER_MODEL_SEMANTICS_CHANGED')
 e=prior['economic'] if arm_key is None else prior['economic'][arm_key];need(e['scope']==P.SCOPE and e['status']=='REFERENCE_ACTIVE' and e['generic_reference_binding_id']==b0 and e['bound_reference_version_id']==v0['version_id'] and e.get('version_halted') is None and e['session']==event['session_id'] and e['index']==prior['source_index'],'ROLLOVER_OLD_STATE')
 # Do not claim held exposure can adopt new rules. Fixed local ledger
 # preserves it separately; transition needs complete old pending.
 pending=e['pending'];need(not e['held'] and pending is not None and pending['session']==e['session'] and pending['record_index']==e['index'] and pending['source_rx_ns']<event['received_mono_ns'] and pending['source_event_ms']<event['event_ms'],'ROLLOVER_UNRESOLVED_OR_GAP')
 need(pending['source_rx_ns']<prior['decision_cut_ns'] and e['intent_state']['last_label']+60000==event['open_ms'],'ROLLOVER_LABEL_CONTINUITY')
 for lock in pending['rule_locks'].values():
  need(lock['rule_id']==A.d(p0) and lock['rule_lock_id']==P.I.digest({k:v for k,v in lock.items() if k!='rule_lock_id'}),'ROLLOVER_OLD_LOCK_IMMUTABLE')
 return {'scope':SCOPE,'old_version_id':v0['version_id'],'new_version_id':v1['version_id'],'old_binding_id':b0,'new_binding_id':b1,'prior_state_digest':prior_commit['state_digest'],'old_economic_digest':P.I.digest(e),'old_pending_digest':P.I.digest(pending),'old_profile_digest':A.d(p0),'new_profile_digest':A.d(p1),'semantic_profile_digest':A.d(sem_profile(p0)),'source_index':event['record_index'],'event_digest':P.I.digest(event),'witness_digest':P.I.digest(witness),'cut_ns':cut,'handoff_use_until_ns':min(p0['valid_until'],p1['valid_until'],old['manual_rule']['witness_ns']+old['manual_rule']['local_reference_use_budget_ns'],new['manual_rule']['witness_ns']+new['manual_rule']['local_reference_use_budget_ns']),'pending_settlement_rule':'OLD_ORIGINAL_STILL_VALID_THROUGH_TRANSITION','new_lock_rule':'NEW_EQUIVALENT_FRESH_ONLY','state_migrated':False,'actual_authority':'HOLD','net':None}
if __name__=='__main__':raise SystemExit(78)
