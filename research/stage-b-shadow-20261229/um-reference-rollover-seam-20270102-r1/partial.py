"""Source-only signed reference gross and modeled taker-fee components.
No actual fill, net, settled funding, account/venue risk permission or trading. Per-symbol virtual rule profile only.
Existing native shared Writer is sole state/receipt authority.
"""
import hashlib,importlib.util,sys,copy
from pathlib import Path
from fractions import Fraction as Q
H=Path.home()
I_PATH=H/'df-fr-um-windowed-cultivation-20270102-source-only-r1/intent.py'
F_PATH=H/'df-fr-um-owner-manual-fee-reference-20270101-source-only-r1/manual_fee.py'
R_PATH=H/'df-fr-um-same-tier-reversal-reference-20270102-source-only-r1/contract.py'
PINS={R_PATH:'a8c0f69f2ecbc687d61d0fca9c88675ce0b845bdeae4d69ed21d49734197d6b9',I_PATH:'726e0d05a93ad68c07f36022a84ffb2779ca21fbd60e806d603c30f83ff7d243',F_PATH:'d382d5a8daa7fa1eec737046af9b97ef29367cd19ea078f8cc694080c4a00093'}
def need(x,c):
 if not x:raise ValueError(c)
def load(p,name):
 need(p.resolve()==p and p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==PINS[p],'PIN')
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
I=load(I_PATH,'pinned_signed_ratio_intent');F=load(F_PATH,'pinned_manual_standard_fee');G=I.G;E=G.E;SR=load(R_PATH,'pinned_virtual_tier_search')
QP=H/'df-fr-um-same-tier-reversal-reference-20270102-source-only-r1/quantity.py';PINS[QP]='a4587644e0ee686772c8b2dba240d0879ef3eac2cce12e24c18cf22df81fe712';QTY=load(QP,'typed_market_quantity_delta')
G.RISK_HOLDS.add('HOLD_QUANTITY_REFERENCE_DOMAIN')
SCOPE='UM_SAME_TIER_REVERSAL_PARTIAL_GROSS_MODELED_FEE_ONLY_NO_NET'
def units_ok(u):
 need(type(u)is dict and set(u)=={'basis','capital_anchor','quantity_step','max_abs_qty','fixed_comparator_ratio','order_contract'} and u['basis']=='TYPED_MARKET_DELTA_VIRTUAL_AGGREGATE_NOT_VENUE_POSITION_CAP' and u['capital_anchor']=='1000' and 0<G.q(u['quantity_step'])<=G.q(u['max_abs_qty']) and G.q(u['fixed_comparator_ratio'])>0,'VIRTUAL_UNITS')
def model_from_rule(profile,cut,units):
 units_ok(units);SR.contract(profile,cut)
 paths=SR.search_flat(profile,cut,equity=units['capital_anchor'],directions=[-1,1])
 need(paths,'NO_VIRTUAL_TIER_RANGE')
 sup=max(G.q(x['hypothetical_upper_notional']) for x in paths)/G.q(units['capital_anchor'])
 need(sup>0 and G.q(units['fixed_comparator_ratio'])<=sup,'HOLD_COMPARATOR_OUTSIDE_VIRTUAL_PROFILE')
 # This is the hypothetical tier/equity envelope, not a universal venue cap.
 return I.profile({'basis':'HYPOTHETICAL_RATIO_SEARCH_SPACE_NOT_MARGIN_PERMISSION','risk_cap':str(sup),'fixed_target_ratio':units['fixed_comparator_ratio'],'attempts_per_arm_per_cycle':2,'cycle':3,'pool_cap':8})
def product_for_plan(profile,units,model,j,lev):
 # Exact R4 fixed-entry-reserve kernel can use only an explicit constant
 # IM within the selected tier; prefix tiers retained for maintenance
 # continuity, no silent remargin across variable tiers.
 tier=profile['tiers'][j];L=G.q(lev)
 im=max(Q(1)/L,G.q(tier['initial_margin_ratio']) if tier['initial_margin_ratio'] is not None else Q(0))
 ts=[{'floor':t['floor'],'cap':t['cap'],'rate':t['mmr'],'cum':t['cum'],'max_leverage':t['max_initial_leverage']} for t in profile['tiers'][:j+1]]
 cap=min(G.q(model['risk_cap']),L);p=G.L.product()
 p.update(quantity_step=units['quantity_step'],max_abs_qty=units['max_abs_qty'],max_nominal_exposure_ratio=str(cap),max_leverage=ts[0]['max_leverage'],initial_margin_ratio=str(im),maintenance_margin_ratio=ts[0]['rate'],maintenance_tiers=ts,fixed_target_ratio=str(min(cap,G.q(model['fixed_target_ratio']))),fee_rate=profile['fixed_fee_reference'])
 G.check_product(p);return p
def select_plan(profile,units,model,cut,old,t,prior_plan,ref):
 # Called at source-event decision, BEFORE any later close reference.
 eq=G.q(units['capital_anchor']);ratio=G.q(t['ratio']);old_qty=E.rational(old['quantity'])
 old_n=old_qty*ref;desired=ratio*eq
 try:j,tier=SR.selected_tier(profile,abs(desired))
 except ValueError as exc:
  if str(exc)=='HOLD_TIER_COVERAGE':return None,'VIRTUAL_OUTSIDE_DECLARED_TIER_COVERAGE'
  raise
 if old_qty:
  need(prior_plan is not None,'OPEN_REFERENCE_RULE_MISSING');choices=[G.q(prior_plan['chosen_leverage'])]
 else:
  choices=sorted({max(Q(1),G.q(tier['max_initial_leverage'])*G.q(f)) for f in profile['leverage_fractions']})
  # Stable candidate identity explores explicitly declared initial-leverage
  # choices; select only feasible, never a real exchange setting.
  shift=int(t['intent_id'][:12],16)%len(choices);choices=choices[shift:]+choices[:shift]
 reasons=[]
 for lev in choices:
  raw=SR.evaluate(profile,cut,equity=str(eq),old_signed_notional=str(old_n),target_ratio=str(ratio),chosen_leverage=str(lev),prior_rule_id=G.E.digest(profile) if old_qty else None)
  if raw['status']!='VIRTUAL_NOTIONAL_COMPONENT_FEASIBILITY_ONLY':
   reasons.extend(raw.get('reasons',[]) or [raw['status']]);continue
  p=product_for_plan(profile,units,model,j,str(lev))
  if old_qty and p!=prior_plan['product']:return None,'HOLD_OPEN_POSITION_RULE_PROFILE_TRANSITION'
  def sizing():
   out=G.target(new_book(str(ref)),str(ratio),p,0,str(ref));QTY.check(G.A,units['order_contract'],old_qty,G.q(out['quantity']),ref);return out
  lock,err=G.held(sizing)
  if err:reasons.append(err);continue
  qty=G.q(lock['quantity'])
  # Rounding is a hypothetical grid; re-evaluate exact rounded notional.
  proof=SR.evaluate(profile,cut,equity=str(eq),old_signed_notional=str(old_n),target_ratio=str(qty*ref/eq),chosen_leverage=str(lev),prior_rule_id=G.E.digest(profile) if old_qty else None)
  if proof['status']!='VIRTUAL_NOTIONAL_COMPONENT_FEASIBILITY_ONLY' or proof['tier_index']!=j:
   reasons.extend(proof.get('reasons',[]) or ['VIRTUAL_ROUNDING_TIER_SHIFT']);continue
  out={'intent_id':t['intent_id'],'chosen_leverage':str(lev),'tier_index':j,'product':p,'quantity':str(qty),'reference_at_lock':str(ref),'rule_id':G.E.digest(profile),'decision_cut_ns':cut,'model_feasibility':proof}
  out['rule_lock_id']=I.digest(out);return out,None
 return None,','.join(sorted(set(reasons))) or 'NO_VIRTUAL_FEASIBLE_LEVERAGE'
def new_book(mark):
 b=G.new_book(mark);b.pop('funding');return b # no funding field = not a settled balance
def gross(book,price):
 qty=E.rational(book['quantity']);entry=E.rational(book['entry'])
 return E.rational(book['realized'])+qty*(price-entry)
def held_price_reference(old,new,prev_ref,refp):
 # Caller has proven same contiguous source pair and failed/no model fill.
 # Value a frozen book only, not a completed account settlement.
 need(old==new and E.rational(old['quantity'])!=0,'HELD_UNCHANGED_BOOK_ONLY')
 change=gross(old,refp)-gross(old,prev_ref)
 need(change==E.rational(old['quantity'])*(refp-prev_ref),'HELD_GROSS_PARITY')
 return {'kind':'RETAINED_VIRTUAL_BOOK_PRICE_ATTRIBUTION_ONLY_NO_FILL','price_reference_gross_interval':str(change),'modeled_fee_component_interval':None,'funding':None,'actual_fill':None,'actual_risk':None,'net':None,'qualification':'NOT_EVALUATED'}
def bind(route,cfg,prelock_digest,rule_profile,virtual_units,rule,expected_rule_sha256,boot,clock,*,mode,window_id=None,transition=None):
 units=copy.deepcopy(virtual_units);profile=copy.deepcopy(rule_profile);x=cfg['identity']
 need(profile['instrument']==['BINANCE','UM_PERPETUAL',x['symbol'],x['base_asset'],x['quote_asset'],x['settle_asset']],'RULE_PROFILE_INSTRUMENT')
 need(profile['fixed_fee_reference']==F.rate_for('USDT','taker',F.STD),'MODEL_FEE_REFERENCE')
 # Factory accepts a model as-of local profile witness+1, every event rechecks.
 model=model_from_rule(profile,profile['known_at']+1,units)
 # No synthetic Version passed as an actual source. Rate is the manually
 # stated standard reference in the exact fee module; check only local
 # observation admissibility/budget from the host's bound boot/clock.
 need(type(rule)is dict and F.R.digest(rule)==expected_rule_sha256,'MANUAL_FEE_RULE_PIN')
 rule=copy.deepcopy(rule)
 target_consume=I.bind(route,cfg,prelock_digest,model,mode=mode,window_id=window_id);core=E.pure_c5()
 pid=I.digest({'virtual_rule_profile':profile,'virtual_units':units,'manual_rule_sha256':expected_rule_sha256,'model':model,'source_prelock':prelock_digest,'window_id':window_id})
 if transition is not None:
  # Outer caller must independently certify the full predecessor native
  # receipt and version chain with rollover.certify, not labels alone.
  trans=copy.deepcopy(transition);cert=trans['certificate'];op=trans['old_profile'];ou=trans['old_units'];of=trans['old_manual_rule'];ofs=trans['old_manual_sha']
  need(cert['scope']=='EQUIVALENT_VIRTUAL_REFERENCE_ROLLOVER_PREDICATE_ONLY' and cert['state_migrated'] is False and cert['actual_authority']=='HOLD' and cert['net'] is None,'ROLLOVER_CERT_SCOPE')
  need(cert['old_profile_digest']==G.E.digest(op) and cert['new_profile_digest']==G.E.digest(profile) and {k:v for k,v in op.items() if k not in ('known_at','valid_until')}=={k:v for k,v in profile.items() if k not in ('known_at','valid_until')} and ou==units and of['terms']==rule['terms'] and of['evidence_sha256']==rule['evidence_sha256'],'ROLLOVER_SEMANTICS')
  old_model=model_from_rule(op,op['known_at']+1,ou)
  need(old_model==model,'ROLLOVER_MODEL_EQUIVALENCE')
  oldpid=I.digest({'virtual_rule_profile':op,'virtual_units':ou,'manual_rule_sha256':ofs,'model':old_model,'source_prelock':prelock_digest,'window_id':window_id})
 else:trans=cert=op=ou=of=ofs=oldpid=None
 def consume(state,event,*,window_phase='NORMAL'):
  need(window_phase=='NORMAL' or window_id is not None and window_phase in ('FLAT_LOCK','FINAL_SETTLE'),'WINDOW_PHASE')
  rolling=(trans is not None and state is not None and state['policy_id']==oldpid)
  need(trans is None or state is not None,'ROLLOVER_NEW_STATE_FORBIDDEN')
  if rolling:
   need(cert['old_economic_digest']==I.digest(state) and cert['source_index']==event['record_index'] and cert['event_digest']==I.digest(event) and cert['old_pending_digest']==I.digest(state['pending']) and state['status']=='REFERENCE_ACTIVE' and not state['held'],'ROLLOVER_PRIOR_IMMUTABLE')
   need(cert['old_binding_id']==state['generic_reference_binding_id'] and cert['old_version_id']==state['bound_reference_version_id'],'ROLLOVER_BINDING')
   # Both original lease and fresh lease valid at settlement; never re-age.
   need(event['received_mono_ns']<=cert['cut_ns'],'ROLLOVER_CUT')
   F.rule_ok(of,ofs,boot,clock,cert['cut_ns']);SR.contract(op,cert['cut_ns'])
   F.rule_ok(rule,expected_rule_sha256,boot,clock,cert['cut_ns']);SR.contract(profile,cert['cut_ns'])
  settlement_profile=op if rolling else profile
  # First validate manual reference still available, not actual fee freshness.
  F.rule_ok(rule,expected_rule_sha256,boot,clock,event['received_mono_ns']);SR.contract(profile,event['received_mono_ns'])
  intent=target_consume(None if state is None else state['intent_state'],event,window_phase=window_phase)
  ri=intent['receipt'];sid=ri['session'];idx=ri['record_index'];refp=G.q(event['close'])
  if state is None:
   # Fresh isolated research DB only. Native Writer creates a new segment on
   # gap/reconnect and retains old state. Do NOT initialize a fresh wallet in
   # that new segment, do not merge or close previous exposures.
   active=sid=='GEN-1-SEG-1' or window_id is not None
   s={'scope':SCOPE,'policy_id':pid,'session':sid,'index':0,'status':'REFERENCE_ACTIVE' if active else 'HOLD_NEW_SEGMENT_WITHOUT_GAP_RECONCILIATION','component_books':{},'component_rules':{},'held':{},'pending':None,'intent_state':None}
  else:
   need(state['scope']==SCOPE and state['policy_id']==(oldpid if rolling else pid) and state['session']==sid and state['index']+1==idx,'COMPONENT_STATE')
   s=copy.deepcopy(state)
  result={};held_diagnostics={}
  if s['status']=='REFERENCE_ACTIVE' and s['pending'] is not None:
   prior=s['pending'];need(prior['session']==sid and prior['record_index']+1==idx and prior['source_event_ms']<event['event_ms'] and prior['source_rx_ns']<event['received_mono_ns'],'PARTIAL_REFERENCE_CAUSALITY')
   # Prior input and decisions were atomically persisted and witnessed by
   # existing Writer before this receive. Actual venue physical clock/fill
   # chronology not inferred: only arrival-order program counterfactual.
   prev_ref=G.q(prior['reference_close']);books_before=copy.deepcopy(s['component_books'])
   for arm,a in prior['arms'].items():
    for cid,t in a['targets'].items():
     if cid in s['held']:continue
     if cid not in prior['rule_locks']:continue
     plan=prior['rule_locks'][cid]
     need(plan['intent_id']==t['intent_id'] and I.digest({k:v for k,v in plan.items() if k!='rule_lock_id'})==plan['rule_lock_id'],'RULE_LOCK_IDENTITY')
     p=plan['product'];old=s['component_books'].get(cid,new_book(str(prev_ref)));need('funding' not in old,'NO_FUNDING_BOOK_FIELD')
     def step():
      qty=E.rational(plan['quantity']);old_qty=E.rational(old['quantity'])
      eq=G.q(units['capital_anchor'])
      check=SR.evaluate(settlement_profile,event['received_mono_ns'],equity=str(eq),old_signed_notional=str(old_qty*refp),target_ratio=str(qty*refp/eq),chosen_leverage=plan['chosen_leverage'],prior_rule_id=plan['rule_id'] if old_qty else None)
      if check['status']!='VIRTUAL_NOTIONAL_COMPONENT_FEASIBILITY_ONLY' or check['tier_index']!=plan['tier_index']:
       raise ValueError('HOLD_TIER_COVERAGE')
      QTY.check(G.A,units['order_contract'],old_qty,qty,refp)
      out=G.rebalance(copy.deepcopy(old),qty,refp,refp,event['event_ms'],event['received_mono_ns'],p,core)
      out['last_mark']=str(refp);need('funding' not in out,'NO_FUNDING_BOOK_FIELD')
      fee=E.rational(out['fees'])-E.rational(old['fees']);notional=abs(qty-old_qty)*refp
      need(fee==notional*G.q(p['fee_rate']),'REFERENCE_FEE_CONSERVATION')
      gp=gross(out,refp);prev_gp=gross(old,prev_ref)
      need(gp-prev_gp==old_qty*(refp-prev_ref),'REFERENCE_GROSS_CONSERVATION')
      return out,{'arm':arm,'prior_intent_id':t['intent_id'],'rule_lock_id':plan['rule_lock_id'],'chosen_virtual_initial_leverage':plan['chosen_leverage'],'virtual_tier_index':plan['tier_index'],'actual_executable_leverage':'UNKNOWN','older_source_index':prior['record_index'],'reference_source_index':idx,'reference_kind':'LATER_CLOSED_KLINE_ARRIVAL_REFERENCE_NOT_FILL_OR_MARK','reference_price':str(refp),'modeled_signed_qty':str(qty),'modeled_executed_delta':str(qty-old_qty),'modeled_changed_notional':str(notional),'gross_price_component_cumulative':str(gp),'gross_price_component_interval':str(gp-prev_gp),'modeled_fee_component_interval':str(fee),'modeled_fee_component_cumulative':out['fees'],'fee_rate_reference':p['fee_rate'],'fee_source':'OWNER_MANUAL_STANDARD_TAKER_NOT_API_NOT_CURRENT','funding':None,'spread':None,'slippage':None,'market_impact':None,'actual_execution_price':None,'actual_account_risk':None,'net':None,'qualification':'NOT_EVALUATED'}
     value,err=G.held(step)
     if err:s['held'][cid]={'status':'HOLD_INCOMPLETE_REFERENCE_ONLY','reason':err,'source_index':idx,'reference_book':copy.deepcopy(old),'prior_intent':copy.deepcopy(t)}
     else:s['component_books'][cid],result[cid]=value;s['component_rules'][cid]=plan
   for cid,h in s['held'].items():
    old=books_before.get(cid);new=s['component_books'].get(cid)
    if cid in result or old is None or new is None or not E.rational(old['quantity']):continue
    # No silent state change or fee assumption for retained exposure.
    need(h.get('reference_book')==old==new,'HELD_BOOK_MUTATION')
    held_diagnostics[cid]=held_price_reference(old,new,prev_ref,refp)
  if rolling:
   need(s['pending'] is not None and not s['held'],'ROLLOVER_OLD_SETTLEMENT_HOLD')
   need(set(result)==set(s['pending']['rule_locks']),'ROLLOVER_OLD_SETTLEMENT_INCOMPLETE')
   # Previous native state/receipt remain immutable; the new commit
   # records both the old settlement basis and new lock basis.
   s['policy_id']=pid
  s['intent_state']=intent['state'];s['index']=idx
  # No active economic state in post-gap segment. Original native segment
  # still has last book + pending intent, without fabricated final settlement.
  if s['status']=='REFERENCE_ACTIVE' and window_phase=='FINAL_SETTLE':
   # Previous common flat target must actually have settled; held/open paths remain unknown.
   complete=(s['pending'] is not None and not s['held'] and all(E.rational(v['quantity'])==0 and E.rational(v['reserve'])==0 for v in s['component_books'].values()))
   s['status']='WINDOW_FLAT_REFERENCE_CLOSED' if complete else 'HOLD_WINDOW_UNRESOLVED_EXPOSURE'
   s['pending']=None
  elif s['status']=='REFERENCE_ACTIVE':
   locks={};refusals={}
   for arm,a in ri['arms'].items():
    for cid,t in a['targets'].items():
     if cid in s['held']:continue
     old=s['component_books'].get(cid,new_book(str(refp)))
     selected,err=select_plan(profile,units,model,event['received_mono_ns'],old,t,s['component_rules'].get(cid),refp)
     if selected:locks[cid]=selected
     else:
      refusals[cid]={'status':'VIRTUAL_INTENT_OUTSIDE_OR_UNKNOWN','reason':err,'ratio':t['ratio'],'actual_executable_leverage':'UNKNOWN'}
      if E.rational(old['quantity'])!=0 or E.rational(old['reserve'])!=0:
       # An exposed book without a new feasible witnessed lock cannot be
       # silently carried across later reference intervals. Preserve the
       # original book and unresolved signed intent, isolate indefinitely.
       s['held'][cid]={'status':'HOLD_INCOMPLETE_REFERENCE_ONLY','reason':err,'phase':'RULE_LOCK_REFUSAL_EXPOSED','source_index':idx,'reference_book':copy.deepcopy(old),'prior_intent':copy.deepcopy(t)}
   s['pending']={'session':sid,'record_index':idx,'source_event_ms':event['event_ms'],'source_rx_ns':event['received_mono_ns'],'reference_close':str(refp),'arms':copy.deepcopy(ri['arms']),'rule_locks':locks,'rule_refusals':refusals}
  else:s['pending']=None
  rr={'scope':SCOPE,'source_mode':mode,'policy_id':pid,'session':sid,'record_index':idx,'intent_receipt':ri,'component_status':s['status'],'partial_components':result,'held_price_reference_diagnostics':held_diagnostics,'virtual_transition_model':'SAME_RULE_SAME_TIER_VIRTUAL_REVERSAL_ONLY','virtual_rule_locks':copy.deepcopy(s['pending']['rule_locks']) if s['pending'] else {},'virtual_rule_refusals':copy.deepcopy(s['pending']['rule_refusals']) if s['pending'] else {},'virtual_rule_profile_id':G.E.digest(profile),'derived_ratio_envelope':model['risk_cap'],'actual_executable_leverage':'UNKNOWN','held_reference_paths':copy.deepcopy(s['held']),'capital_anchor':'1000_HYPOTHETICAL_NOT_ACCOUNT','virtual_risk':'HYPOTHETICAL_PRICE_FEE_COMPONENT_BOOK_ONLY_EXCLUDES_UNRESOLVED_FUNDING_NOT_LIQUIDATION','funding_status':'UNKNOWN_NOT_CALCULATED_NOT_ZERO','actual_fee_status':'UNKNOWN_OWNER_MANUAL_REFERENCE_ONLY','net':None,'actual_risk':None,'actual_fill':None,'actual_authority':'HOLD','real_orders':0,'actual_fills':0,'formal_qualification':'NOT_EVALUATED'}
  if rolling:
   rr['reference_rollover']={**cert,'state_migrated':True,'old_policy_id':oldpid,'new_policy_id':pid,'old_pending_settled_under_original_rule':True}
  if window_id is not None:rr.update(window_id=window_id,window_phase=window_phase,window_end_is_common_control_not_strategy_signal=True)
  return {'state':s,'receipt':rr}
 return consume
if __name__=='__main__':raise SystemExit(78)
