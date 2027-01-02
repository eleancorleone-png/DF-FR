"""Rule-bound hypothetical exposure feasibility / search contract, source-only.
No actual venue or account admission. No orders/network/source adapter.
"""
import hashlib,types,copy
from pathlib import Path
from fractions import Fraction as Q
H=Path.home()
P=H/'df-fr-generated-parameterized-signed-20270101-source-only-r4r1/engine.py'
PIN='a3786b42ef6338d7ef8e0ac31056a024e3e6e307e45c210cf6097b6bfec1e4a3'
def need(x,c):
 if not x:raise ValueError(c)
need(P.resolve()==P and hashlib.sha256(P.read_bytes()).hexdigest()==PIN,'PIN')
G=types.ModuleType('pinned_signed_rule_search');G.__file__=str(P);exec(compile(P.read_bytes(),str(P),'exec'),G.__dict__)
SCOPE='VIRTUAL_NOTIONAL_RULE_SEARCH_ONLY_NO_ACTUAL_AUTHORITY'
def q(v):return G.q(v)
def seqint(v):return type(v)is int and v>=0
def actual_status():
 # No trusted account/product rule adapter exists in this source-only module.
 # A manual or public table, hash or caller boolean cannot confer it.
 return {'executable_max_leverage':'UNKNOWN','product_account_rule_ceiling':'UNKNOWN','account_margin_mode':'UNKNOWN','account_position_mode':'UNKNOWN','current_tier_im_mm_cum':'UNKNOWN','liquidation_mechanism':'UNKNOWN','transition_authority':'HOLD','actual_execution_feasibility':'HOLD','missing':['TRUSTED_CURRENT_PRODUCT_ACCOUNT_BRACKETS','ACCOUNT_POSITION_MARGIN_MODE_AND_RESTRICTIONS','SOURCE_CUSTODY_CURRENTNESS','EXECUTION_AND_FUNDING_RULES']}
def contract(p,cut):
 keys={'scope','instrument','source_class','basis','margin_mode','position_mode','known_at','valid_until','tier_unit','virtual_ratio_cap','fixed_fee_reference','tiers','leverage_fractions','exposure_fractions'}
 need(type(p)is dict and set(p)==keys and p['scope']==SCOPE and p['source_class']=='HYPOTHETICAL_PREDECLARED' and p['basis']=='VIRTUAL_POLICY_NOT_VENUE_RULE','RULE_SOURCE')
 inst=p['instrument'];need(type(inst)is list and len(inst)==6 and inst[:2]==['BINANCE','UM_PERPETUAL'] and all(type(x)is str and bool(x) for x in inst) and inst[4]==inst[5],'PRODUCT_IDENTITY')
 need(p['margin_mode']=='ISOLATED_VIRTUAL_REFERENCE_ONLY' and p['position_mode']=='ONE_WAY_VIRTUAL_REFERENCE_ONLY' and p['tier_unit']==inst[4],'MODEL_MARGIN_MODE')
 need(all(seqint(p[k]) for k in ('known_at','valid_until')) and seqint(cut) and p['known_at']<cut<=p['valid_until'],'RULE_ASOF')
 cap=None if p['virtual_ratio_cap'] is None else q(p['virtual_ratio_cap']);fee=q(p['fixed_fee_reference'])
 need((cap is None or cap>0) and 0<=fee<1,'VIRTUAL_POLICY')
 ts=p['tiers'];need(type(ts)is list and bool(ts),'TIER_SCHEMA');prev=None
 for t in ts:
  need(type(t)is dict and set(t)=={'floor','cap','max_initial_leverage','initial_margin_ratio','mmr','cum'},'TIER_SCHEMA')
  fl,hi,lev,mm,cu=map(q,(t['floor'],t['cap'],t['max_initial_leverage'],t['mmr'],t['cum']))
  im=None if t['initial_margin_ratio'] is None else q(t['initial_margin_ratio'])
  need(0<=fl<hi and lev>=1 and 0<mm<1 and 0<=cu and fl*mm-cu>=0 and (im is None or mm<=im<=1),'TIER_DOMAIN')
  if prev is None:need(fl==cu==0,'TIER_START')
  else:need(fl==prev[1] and lev<=prev[2] and mm>=prev[3] and fl*mm-cu==fl*prev[3]-prev[4],'TIER_CONTINUITY')
  prev=(fl,hi,lev,mm,cu)
 for k in ('leverage_fractions','exposure_fractions'):
  x=p[k];need(type(x)is list and bool(x) and len(set(x))==len(x) and all(0<q(v)<=1 for v in x),'SEARCH_FRACTIONS')
 return cap,fee
def selected_tier(p,n):
 # R4 exact tier floor/cap convention (last upper inclusive); no universal ceiling.
 ts=[{'floor':t['floor'],'cap':t['cap'],'rate':t['mmr'],'cum':t['cum'],'max_leverage':t['max_initial_leverage']} for t in p['tiers']]
 rate,cum,lev=G.tier({'maintenance_tiers':ts},n)
 for j,t in enumerate(p['tiers']):
  if q(t['floor'])<=n<q(t['cap']) or j==len(ts)-1 and n==q(t['cap']):
   need((q(t['mmr']),q(t['cum']),q(t['max_initial_leverage']))==(rate,cum,lev),'TIER_CORE_PARITY');return j,t
 raise ValueError('TIER_COVERAGE')
def evaluate(p,cut,*,equity,old_signed_notional,target_ratio,chosen_leverage,prior_rule_id=None):
 cap,fee=contract(p,cut);eq=q(equity);old=q(old_signed_notional);ratio=q(target_ratio);L=q(chosen_leverage)
 need(eq>0 and L>=1,'CANDIDATE_DOMAIN');target=ratio*eq;n=abs(target)
 r={'scope':SCOPE,'rule_id':G.E.digest(p),'instrument':p['instrument'],'virtual_policy_ratio_cap':p['virtual_ratio_cap'],'requested_ratio':str(ratio),'chosen_initial_leverage':str(L),'target_modeled_notional':str(target),'actual':actual_status(),'net':None,'actual_funding':None,'actual_liquidation':None,'status':'VIRTUAL_NOTIONAL_COMPONENT_FEASIBILITY_ONLY'}
 try:j,t=selected_tier(p,n)
 except ValueError as e:
  if str(e)!='HOLD_TIER_COVERAGE':raise
  return {**r,'status':'VIRTUAL_OUTSIDE_DECLARED_TIER_COVERAGE'}
 lev=q(t['max_initial_leverage']);mm=q(t['mmr']);cu=q(t['cum'])
 # Chosen initial leverage is distinct from target notional/equity. An
 # explicitly independent model IM ratio, if supplied, is a conservative floor.
 im=max(Q(1)/L,q(t['initial_margin_ratio']) if t['initial_margin_ratio'] is not None else Q(0))
 reserve=n*im;maintenance=n*mm-cu;cost=abs(target-old)*fee
 r.update(tier_index=j,tier_max_initial_leverage=str(lev),modeled_initial_margin=str(reserve),modeled_maintenance_margin=str(maintenance),modeled_fee_reference=str(cost))
 reasons=[]
 if cap is not None and abs(ratio)>cap:reasons.append('VIRTUAL_POLICY_CAP')
 if L>lev:reasons.append('VIRTUAL_TIER_MAX_INITIAL_LEVERAGE')
 if reserve+cost>eq:reasons.append('VIRTUAL_INITIAL_CAPACITY')
 if maintenance>=eq-cost:reasons.append('VIRTUAL_MAINTENANCE_OR_FEE_CAPACITY')
 # Only same-profile/same-tier virtual reversal is supported by the
 # caller's existing checked signed rebalance (full delta fee, old close,
 # new reserve, actual model wallet); rule/tier changes still HOLD. The
 # original C5 risk parity below applies to allowed reversals too.
 if old:
  try:k,_=selected_tier(p,abs(old))
  except ValueError:k=None
  if k!=j or prior_rule_id!=r['rule_id']:reasons.append('HOLD_OPEN_POSITION_TRANSITION_RECONCILIATION')
 if not reasons:
  # Existing C5 exact maintenance risk check: mark 1 is a unit-normalized
  # notional representation, not actual price or liquidation level.
  eff=maintenance/n if n else mm
  core=G.E.pure_c5();fact=core['risk_mark'](eq-cost,Q(0),target,Q(1) if n else Q(0),Q(1),eff)
  need(Q(fact['assumed_maintenance_quote'])==maintenance,'C5_MAINTENANCE_PARITY')
 return {**r,'status':'VIRTUAL_HOLD_OR_OUTSIDE' if reasons else r['status'],'reasons':reasons}
def search_flat(p,cut,*,equity,directions):
 cap,fee=contract(p,cut);eq=q(equity);need(eq>0 and type(directions)is list and bool(directions) and all(type(x)is int and x in (-1,1) for x in directions),'SEARCH_DOMAIN')
 out=[]
 # No global leverage default. Derive each candidate ceiling from its
 # declared tier, chosen initial leverage, virtual equity and fee budget.
 for j,t in enumerate(p['tiers']):
  lo,hi,Lmax,mm,cu=map(q,(t['floor'],t['cap'],t['max_initial_leverage'],t['mmr'],t['cum']))
  for f in p['leverage_fractions']:
   L=max(Q(1),Lmax*q(f));im=max(Q(1)/L,q(t['initial_margin_ratio']) if t['initial_margin_ratio'] is not None else Q(0))
   bounds=[(hi,j!=len(p['tiers'])-1,'TIER_CAP'),(eq/(im+fee),False,'IM_PLUS_FEE_CAPACITY'),((eq+cu)/(mm+fee),True,'MAINTENANCE_PLUS_FEE_STRICT')]
   if cap is not None:bounds.append((cap*eq,False,'VIRTUAL_POLICY_CAP'))
   upper=min(x[0] for x in bounds);strict=any(x[1] for x in bounds if x[0]==upper)
   if upper<lo or upper==lo and strict:continue
   for e in p['exposure_fractions']:
    n=lo+(upper-lo)*q(e)
    for sign in directions:
     z=evaluate(p,cut,equity=str(eq),old_signed_notional='0',target_ratio=str(sign*n/eq),chosen_leverage=str(L))
     # Exact strict-tier boundary cannot be passed as feasible tier j.
     z.update(explored_tier=j,hypothetical_upper_notional=str(upper),upper_excluded=strict)
     if n==upper and strict:z['status']='VIRTUAL_BOUNDARY_EXCLUDED'
     out.append(z)
 return out
if __name__=='__main__':raise SystemExit(78)
