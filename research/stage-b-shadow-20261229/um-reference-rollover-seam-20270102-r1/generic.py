"""Local source-only observed generic bracket reference -> virtual component callback.
No exchange request/account read, actual native permission, host launch or raw export.
"""
import copy,hashlib,importlib.util,json,os,stat,sys,time
from pathlib import Path
from fractions import Fraction as Q
H=Path.home()
S_PATH=H/'df-fr-public-generic-rule-snapshot-20270102-source-only-r1/snapshot.py'
F_PATH=H/'df-fr-freqtrade-tier-snapshot-reference-20270102-source-only-r1/adapter.py'
P_PATH=Path(__file__).resolve().parent/'partial.py'
FT_ROOT=H/'df-fr-freqtrade-bapi-crosscheck-20270102-private-r1'
PINS={S_PATH:'94913439f2ba1a81335346d1c8ff2df602d78ccd72897db543521b6c21e55588',F_PATH:'f64327be1f31f46b69a9b3e7a110d49701697b071ae68fb2ae07701f6d4d0f44',P_PATH:'b22ac338e215766e097b10c61ae91ff4f8034aa693dc7c6b9b85b5d1c04e5c76'}
def need(x,c):
 if not x:raise ValueError(c)
def load(path,name):
 need(path.resolve()==path and path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==PINS[path],'PIN')
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
S=load(S_PATH,'pinned_generic_snapshot_lookup');F=load(F_PATH,'pinned_freqtrade_reference_adapter')
SR=F.SR
BASIS='EXPLICIT_VIRTUAL_USE_OF_PUBLIC_GENERIC_OBSERVED_REFERENCE_NOT_NATIVE'
PROVENANCE='PUBLIC_GENERIC_OBSERVED_REFERENCE'
FIXTURE='SYNTHETIC_GENERIC_REFERENCE_FIXTURE_ONLY'
HOST='INDEPENDENT_HOST_PUBLIC_GENERIC_REFERENCE_ONLY'
MIN_REPORTED='REPORTED_MIN_OPEN_VIRTUAL_CONSERVATIVE'
MAX_ONLY='DOCUMENTED_MAX_ONLY_VIRTUAL_REFERENCE_SENSITIVITY'
MIN_MODES=(MIN_REPORTED,MAX_ONLY)
def d(v):return SR.G.E.digest(v)
def q(v):return SR.q(v)
def i(v):return type(v)is int and v>=0
def private(path):
 need(path.resolve()==path and path.is_file() and not path.is_symlink() and path.stat().st_uid==os.getuid() and stat.S_IMODE(path.stat().st_mode)==0o600,'PRIVATE_LOCAL_REFERENCE')
 return path.read_bytes()
def fresh_identity(cfg,prelock_digest,fresh,boot,cut):
 # The independent existing host must already verify live directory proof;
 # this checks exact binding/lease, not authenticity from caller labels.
 x=cfg['identity'];ins=['BINANCE','UM_PERPETUAL',x['symbol'],x['base_asset'],x['quote_asset'],x['settle_asset']]
 need(type(fresh)is dict and set(fresh)=={'kind','instrument','market_id','prelock_digest','boot','observed_ns','valid_until_ns'} and fresh['kind']=='HOST_VERIFIED_UM_DIRECTORY_RESEARCH_ONLY' and fresh['instrument']==ins and fresh['market_id']==cfg['market_id'] and fresh['prelock_digest']==prelock_digest and fresh['boot']==boot,'FRESH_DIRECTORY_BINDING')
 need(x['base_asset'] not in ('BTC','ETH','SOL') and x['quote_asset']==x['settle_asset']=='USDT' and all(i(fresh[k]) for k in ('observed_ns','valid_until_ns')) and i(cut) and fresh['observed_ns']<cut<=fresh['valid_until_ns']<=fresh['observed_ns']+600*10**9,'FRESH_DIRECTORY_LEASE')
 return ins
def observed_reference(snap,ft,ins,boot,cut,mode):
 z=S.lookup(snap,ins[2]);need(z['status']=='GENERIC_REFERENCE_HISTORICAL_DIRECTORY_JOIN_ONLY','HOLD_GENERIC_REFERENCE_UNCLASSIFIED')
 r=z['row']['reference'];need(r['instrument']==ins and r['actual_native_authority']=='HOLD' and r['account_authority']=='UNKNOWN' and r['boundary_convention']=='UNKNOWN_UNDOCUMENTED_BAPI','GENERIC_REFERENCE_BINDING')
 need(r['source_proof']['capture_boot']==boot and i(r['source_proof']['received_mono_ns']) and r['source_proof']['received_mono_ns']<cut and type(r['source_update_time']) is int and r['source_update_time']>0,'GENERIC_SOURCE_WITNESS')
 need(ft['instrument']==ins and ft['actual_authority']=='HOLD' and ft['reference_boundary_convention']==F.CONVENTION,'HISTORICAL_REFERENCE_SCOPE')
 need(ft['scope']==(F.KIND if mode==HOST else F.FIXTURE) and mode in (HOST,FIXTURE),'REFERENCE_MODE')
 keys=('floor','cap','max_initial_leverage','mmr','cum');ta,tb=r['tiers'],ft['tiers']
 need(len(ta)==len(tb) and all(all(x[k]==y[k] for k in keys) for x,y in zip(ta,tb)),'HOLD_GENERIC_CROSSCHECK_DIFFERENCE_OR_MISSING')
 tiers=[];mins=[]
 for t in ta:
  need(q(t['min_initial_leverage'])>=1 and q(t['min_initial_leverage'])<=q(t['max_initial_leverage']),'REFERENCE_MIN_MAX')
  mins.append(t['min_initial_leverage']);tiers.append({**{k:t[k] for k in keys},'initial_margin_ratio':None}) # IM=N/chosen L virtual formula
 return r,tiers,mins
def profile_from(snap,ft,cfg,prelock_digest,fresh,boot,cut,policy,mode,*,quantity_config):
 ins=fresh_identity(cfg,prelock_digest,fresh,boot,cut);r,tiers,mins=observed_reference(snap,ft,ins,boot,cut,mode)
 need(type(policy)is dict and set(policy)=={'basis','reference_use_budget_ns','virtual_ratio_cap','fixed_fee_reference','leverage_fractions','exposure_fractions','capital_anchor','quantity_step','max_abs_qty','fixed_comparator_fraction','min_open_model'} and policy['min_open_model'] in MIN_MODES and policy['basis']==BASIS and i(policy['reference_use_budget_ns']) and policy['reference_use_budget_ns']>0 and policy['capital_anchor']=='1000','VIRTUAL_POLICY_EXPLICIT')
 # Separate observation/use lease from external rule effective/currentness.
 origin=r['source_proof']['received_mono_ns'];until=min(origin+policy['reference_use_budget_ns'],fresh['valid_until_ns'])
 p={'scope':SR.SCOPE,'instrument':ins,'source_class':'HYPOTHETICAL_PREDECLARED','basis':'VIRTUAL_POLICY_NOT_VENUE_RULE','margin_mode':'ISOLATED_VIRTUAL_REFERENCE_ONLY','position_mode':'ONE_WAY_VIRTUAL_REFERENCE_ONLY','known_at':max(origin,fresh['observed_ns']),'valid_until':until,'tier_unit':ins[-1],'virtual_ratio_cap':policy['virtual_ratio_cap'],'fixed_fee_reference':policy['fixed_fee_reference'],'tiers':tiers,'leverage_fractions':policy['leverage_fractions'],'exposure_fractions':policy['exposure_fractions']}
 SR.contract(p,cut)
 # Deterministic fixed-comparator fraction of observed-reference virtual
 # tier/equity search envelope, never an arbitrary exchange maximum.
 grid=SR.search_flat(p,cut,equity=policy['capital_anchor'],directions=[-1,1])
 need(grid and 0<q(policy['fixed_comparator_fraction'])<=1,'COMPARATOR_POLICY')
 envelope=max(q(x['hypothetical_upper_notional']) for x in grid)/q(policy['capital_anchor'])
 P=load(P_PATH,'typed_quantity_profile_binding');oc,step,cap=P.QTY.bind(P.G.A,cfg,quantity_config,policy['capital_anchor'],envelope)
 units={'basis':'TYPED_MARKET_DELTA_VIRTUAL_AGGREGATE_NOT_VENUE_POSITION_CAP','capital_anchor':policy['capital_anchor'],'quantity_step':step,'max_abs_qty':cap,'order_contract':oc,'fixed_comparator_ratio':str(envelope*q(policy['fixed_comparator_fraction']))}
 proof={'source_class':PROVENANCE if mode==HOST else FIXTURE,'reference_status':'EXACT_COMMON_FIELDS_FT_HISTORICAL_CROSSCHECK','generic_reference_digest':d(r),'historical_reference_digest':d(ft),'fresh_directory_binding_digest':d(fresh),'quantity_config_digest':d(quantity_config),'quantity_model':'TYPED_MARKET_DELTA_VIRTUAL_AGGREGATE_NOT_VENUE_POSITION_CAP','virtual_transition_model':'SAME_RULE_SAME_TIER_VIRTUAL_REVERSAL_ONLY','profile_digest':d(p),'reference_observed_ns':origin,'local_use_until_ns':until,'source_effective_until':'UNKNOWN','account_authority':'UNKNOWN','actual_native_authority':'HOLD','native_boundary':'UNKNOWN_AVOID_EXACT_NONZERO_BRACKET_BOUNDARIES','min_open_semantics':policy['min_open_model'],'reported_min_native_meaning':'UNKNOWN_DISPLAY_INTERVAL_STRUCTURE_SUPPORTS_NOT_HARD_MIN','documented_max_only_basis':'OFFICIAL_CHANGE_INITIAL_LEVERAGE_MIN_ONE_AND_SYMBOL_TIER_MAXIMUM_NOT_ACCOUNT_PERMISSION','reported_min_initial_leverage_by_tier':mins,'mode':mode}
 return p,units,proof
def reference_guard(out,mins,boundaries,equity,old_signed_notional,target_ratio,chosen_leverage,min_open_model):
 need(min_open_model in MIN_MODES,'MIN_OPEN_MODEL_REQUIRED')
 reasons=list(out.get('reasons',[]));target=q(equity)*q(target_ratio);old_signed=q(old_signed_notional)
 n=abs(target);old=abs(old_signed)
 # Source's exact native bracket convention still unknown. Existing
 # boundary, capacity, maintenance, reversal and tier transition guards
 # are preserved even in max-only sensitivity.
 if n in boundaries or old in boundaries:reasons.append('HOLD_UNKNOWN_NATIVE_BRACKET_BOUNDARY')
 opening=n>0 and (old==0 or old_signed*target<0 or n>old)
 if opening and min_open_model==MIN_REPORTED and out.get('tier_index') is not None and q(chosen_leverage)<q(mins[out['tier_index']]):reasons.append('HOLD_REPORTED_MIN_OPEN_VIRTUAL_REFERENCE')
 out.update(min_open_model=min_open_model,modeled_new_risk_opening=opening,actual_native_min_open_meaning='UNKNOWN')
 if reasons:out.update(status='VIRTUAL_HOLD_OR_OUTSIDE',reasons=reasons)
 return out
def bind_checked(route,cfg,prelock_digest,fresh,boot,clock,cut,policy,snap,ft,manual_rule,manual_sha,*,mode,quantity_config,window_id=None,binding_observer=None):
 profile,units,proof=profile_from(snap,ft,cfg,prelock_digest,fresh,boot,cut,policy,mode,quantity_config=quantity_config)
 # Separate private module instance per lane prevents a public reference
 # rule closure leaking across symbols. Existing partial economic callback
 # remains exact except this dedicated rule evaluator guard.
 P=load(P_PATH,'pinned_generic_partial_'+cfg['market_id'])
 original=P.SR.evaluate;mins=proof['reported_min_initial_leverage_by_tier']
 boundaries={q(t['floor']) for t in profile['tiers'] if q(t['floor'])>0}|{q(t['cap']) for t in profile['tiers']}
 def guarded(p,cut,*,equity,old_signed_notional,target_ratio,chosen_leverage,prior_rule_id=None):
  out=original(p,cut,equity=equity,old_signed_notional=old_signed_notional,target_ratio=target_ratio,chosen_leverage=chosen_leverage,prior_rule_id=prior_rule_id)
  return reference_guard(out,mins,boundaries,equity,old_signed_notional,target_ratio,chosen_leverage,proof['min_open_semantics'])
 P.SR.evaluate=guarded
 seed={'profile':copy.deepcopy(profile),'units':copy.deepcopy(units),'manual_rule':copy.deepcopy(manual_rule),'manual_sha':manual_sha,'proof':copy.deepcopy(proof),'window_id':window_id}
 transition=binding_observer(P,copy.deepcopy(seed)) if binding_observer is not None else None
 cb=P.bind(route,cfg,prelock_digest,profile,units,manual_rule,manual_sha,boot,clock,mode=P.I.HOST if mode==HOST else P.I.FIXTURE,window_id=window_id,transition=transition)
 bind_id=d(proof)
 def consume(state,event,*,window_phase='NORMAL'):
  # Actual source host still owns directory/source authorization;
  # recheck both virtual local leases every received source event.
  old_ok=(transition is not None and state is not None and state.get('generic_reference_binding_id')==transition['certificate']['old_binding_id'] and P.I.digest(event)==transition['certificate']['event_digest'])
  need((state is None and transition is None) or state is not None and state.get('generic_reference_binding_id')==bind_id or old_ok,'REFERENCE_BINDING_STATE')
  need(event['received_mono_ns']<=proof['local_use_until_ns'],'REFERENCE_USE_EXPIRED')
  out=cb(state,event,window_phase=window_phase)
  if old_ok:need(out['receipt'].get('reference_rollover',{}).get('state_migrated') is True,'ROLLOVER_EXPLICIT_RECEIPT')
  out['state']['generic_reference_binding_id']=bind_id
  out['receipt']['generic_reference_binding_id']=bind_id
  out['receipt']['generic_rule_provenance']=proof['source_class'];out['receipt']['generic_reference_crosscheck']=proof['reference_status']
  out['receipt']['native_boundary_status']=proof['native_boundary'];out['receipt']['actual_executable_leverage']='UNKNOWN';out['receipt']['min_open_model']=proof['min_open_semantics'];out['receipt']['actual_native_min_open_meaning']='UNKNOWN'
  return out
 return consume,proof
def bind_host(route,cfg,prelock_digest,fresh,boot,clock,cut,policy,expected_snapshot_sha256,manual_rule,manual_sha,*,quantity_config):
 # Future reviewed local host only, no network, actual caller must verify
 # source authorization. No table or symbol values exported by this helper.
 raw=private(S.SNAP);need(hashlib.sha256(raw).hexdigest()==expected_snapshot_sha256,'SNAPSHOT_PIN')
 snap=S.load_snapshot(S.SNAP);need(S.canonical(snap)==raw,'SNAPSHOT_PIN_READBACK')
 gr=json.loads(private(FT_ROOT/'github-read-technical.json'));need(gr['status']=='PASS_FIXED_GITHUB_BLOB_ONLY','FREQTRADE_FIXED_READ')
 ft_raw=private(FT_ROOT/'freqtrade.fixed.private.json')
 read=time.monotonic_ns();after=time.monotonic_ns()
 while after<=read:after=time.monotonic_ns()
 x=cfg['identity'];pair=x['base_asset']+'/'+x['quote_asset']+':'+x['settle_asset']
 source={'kind':F.KIND,'repository':F.REPO,'path':F.PATH,'commit':F.COMMIT,'blob_sha':F.BLOB,'publication_utc':F.PUBLISHED,'exchange_effective_utc':None,'local_observed_ns':read,'reference_use_budget_ns':600*10**9}
 ft=F.normalize(ft_raw,source,pair=pair,cut=after)
 actual_cut=time.monotonic_ns();need(actual_cut>=cut,'HOST_LOCAL_CLOCK')
 return bind_checked(route,cfg,prelock_digest,fresh,boot,clock,actual_cut,policy,snap,ft,manual_rule,manual_sha,mode=HOST,quantity_config=quantity_config)
if __name__=='__main__':raise SystemExit(78)
