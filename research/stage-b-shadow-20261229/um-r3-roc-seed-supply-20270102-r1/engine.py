"""Source-only synthetic signed strategy generation + parameterized linear risk.
No live source, exchange, vault, portfolio/cross-margin or product authority.
Only pinned pure kernels; no new execution/ledger implementation.
"""
import ast,copy,hashlib,importlib.util,sys
from pathlib import Path
from fractions import Fraction as Q
H=Path.home()
BPATH=H/'df-fr-native-rule-signed-lock-20270101-synthetic-r2/bridge.py'
LPATH=H/'df-fr-signed-linear-reference-20270101-synthetic-r2/leverage.py'
PINS={BPATH:'1e38f1268d4e0b448a0c04cc01655a3b46f1b2e20c64c8489fcc9e4343127746',LPATH:'da466e7281e7e0484922b63f2403df24d5fb9018dfabfe7c9e2c7cca28e83824'}
def need(v,why):
 if not v:raise ValueError(why)
def raw(p):
 need(p.resolve()==p and p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==PINS[p],'PIN')
 return p.read_bytes()
raw(BPATH);sp=importlib.util.spec_from_file_location('existing_signed_bridge',BPATH);B=importlib.util.module_from_spec(sp);sys.modules[sp.name]=B;sp.loader.exec_module(B)
R,A,L=B.R,B.A,B.L;E=L.E
SCOPE='SYNTHETIC_GENERATED_PARAMETERIZED_SIGNED_R4_ONLY'
DIRECTIONS=L.DIRECTIONS;MODES=tuple("fixed_model_target" if mode=="fixed_1p5x_target" else mode for mode in L.MODES)
ARMS=tuple(a.replace("fixed_1p5x_target","fixed_model_target") for a in L.ARMS)
EXTRA={'position_cap','tier_leverage_caps','fixed_target_ratio'}
PARAM={'quantity_step','max_abs_qty','max_nominal_exposure_ratio','max_leverage','initial_margin_ratio','maintenance_margin_ratio','fee_rate'}
TIERKEYS={'floor','cap','rate','cum','max_leverage'}
def q(v):return R.q(v)
def tiers_ok(ts,im,lev):
 need(type(ts)is list and 1<=len(ts)<=32,'TIERS')
 prev=None
 for t in ts:
  need(type(t)is dict and set(t)==TIERKEYS,'TIER_SCHEMA')
  fl,hi,r,c,l=map(q,(t['floor'],t['cap'],t['rate'],t['cum'],t['max_leverage']))
  need(0<=fl<hi and 0<r<1 and r<=im<=1 and 0<=c and fl*r-c>=0 and 1<=l<=lev and l*im>=1,'TIER_DOMAIN')
  if prev is None:need(fl==c==0,'TIER_START')
  else:need(fl==prev[1] and r>=prev[2] and l<=prev[4] and fl*r-c==fl*prev[2]-prev[3],'TIER_CONTINUITY')
  prev=(fl,hi,r,c,l)
def check_product(p):
 t=L.product()
 need(type(p)is dict and set(p)==set(t)|{'maintenance_tiers','fixed_target_ratio'} and all(p[k]==v for k,v in t.items() if k not in PARAM),'HOLD_NON_SYNTHETIC_PRODUCT')
 step,maxq,cap,lev,im,mm,fee=map(q,(p['quantity_step'],p['max_abs_qty'],p['max_nominal_exposure_ratio'],p['max_leverage'],p['initial_margin_ratio'],p['maintenance_margin_ratio'],p['fee_rate']))
 need(0<step<=maxq and (maxq/step).denominator==1 and 0<cap<=lev and lev>=1 and 0<im<=1 and 0<=fee<1 and im*lev>=1,'MODEL_DOMAIN')
 tiers_ok(p['maintenance_tiers'],im,lev);need(q(p['maintenance_tiers'][0]['rate'])==mm and 0<q(p['fixed_target_ratio'])<=cap,'MODEL_FIXED_REFERENCE')
def tier(p,nom):
 for i,t in enumerate(p['maintenance_tiers']):
  fl,hi,r,c,lev=map(q,(t['floor'],t['cap'],t['rate'],t['cum'],t['max_leverage']))
  if fl<=nom<hi or i==len(p['maintenance_tiers'])-1 and nom==hi:return r,c,lev
 raise ValueError('HOLD_TIER_COVERAGE')
def metrics(b,mark,p,core):
 check_product(p);wallet,reserve,qty,entry=map(E.rational,(b['wallet'],b['reserve'],b['quantity'],b['entry']))
 step,maxq,cap,im=map(q,(p['quantity_step'],p['max_abs_qty'],p['max_nominal_exposure_ratio'],p['initial_margin_ratio']))
 need(mark>0 and wallet>=0 and reserve>=0 and abs(qty)<=maxq and (qty/step).denominator==1 and ((not qty and entry==reserve==0) or (qty and entry>0 and reserve==abs(qty)*entry*im)),'HOLD_BOOK_OR_MARGIN_DOMAIN')
 eq=E.equity(b,mark);nom=abs(qty)*mark;r,c,lev=tier(p,nom);maintenance=nom*r-c
 need(eq>0 and maintenance>=0 and (not nom or maintenance>0) and eq>maintenance,'HOLD_MAINTENANCE_OR_BANKRUPTCY_NO_LIQUIDATION')
 # Exact cumulative maintenance deduction in the retained C5 risk kernel:
 # effective ratio converts amount to the kernel's existing notional basis.
 eff=maintenance/nom if nom else r
 fact=core['risk_mark'](wallet,reserve,qty,entry,mark,eff)
 need(Q(fact['hypothetical_equity_quote'])==eq and Q(fact['assumed_maintenance_quote'])==maintenance,'HOLD_RISK_CORE_MISMATCH')
 need(nom<=min(cap,lev)*eq,'HOLD_MARK_EXPOSURE_OR_TIER_LIMIT')
 return {'equity':eq,'signed_nominal':qty*mark,'nominal_ratio':qty*mark/eq,'gross_nominal_ratio':nom/eq,'margin_occupancy':reserve/eq,'reserved_margin':reserve,'tier_leverage_cap':lev,'maintenance_quote':maintenance,'maintenance_deduction':c}
# Reuse exact target sizing/fee+reserve/closing/reversal/funding/conservation
# code from previous R2. Override ONLY checked parameter and risk semantics.
names={'target','rebalance','apply'}
nodes=[x for x in ast.parse(raw(LPATH).decode()).body if isinstance(x,ast.FunctionDef) and x.name in names]
need({x.name for x in nodes}==names,'KERNEL_SEAM')
exec(compile(ast.Module(body=nodes,type_ignores=[]),'pinned-signed-target-rebalance-apply','exec'),globals())
def context(history,contract,policy,mark,cut,event):
 need(type(policy)is dict and set(policy)==B.POLICY_KEYS|EXTRA,'POLICY_SCHEMA')
 B.source_boundary({k:policy[k] for k in B.POLICY_KEYS})
 need(type(history) in (list,tuple) and bool(history),'RULE_HISTORY')
 instrument=history[0].instrument;boot=history[0].boot;clock=history[0].clock
 v,m=R.asof(history,instrument,boot,clock,cut,event)
 need(m['venue']=='BINANCE' and m['kind']=='UM_PERPETUAL' and m['qty_unit']=='SIGNED_BASE' and m['face']=='1' and m['settlement_kind']=='LINEAR_QUOTE','HOLD_LINEAR_ONE_INSTRUMENT_ONLY')
 A.contract_ok(contract)
 need(contract['contract_id']==m['public_evidence']['contract_id'] and contract['directory_source_pair_digest']==m['public_evidence']['pair_digest'],'PRODUCT_CUSTODY')
 need(policy['instrument']==list(v.instrument) and policy['version_id']==v.version_id,'POLICY_VERSION')
 r,w,e=policy['received_ns'],policy['witness_ns'],policy['effective_ms']
 need(all(R.i(x) for x in (r,w,e)) and v.witness<=r<w<cut and 0<cut-w<=R.META_AGE and m['listing_ms']<=e<=event and (v.effective_ms is None or e>=v.effective_ms),'POLICY_ASOF')
 model=policy['model'];ts=model.get('maintenance_tiers',[]) if type(model)is dict else []
 need(type(ts)is list and bool(ts) and type(ts[-1])is dict,'MODEL_TIERS')
 A.hypothetical_assumptions(contract,model,ts[-1].get('cap'))
 ls=policy['tier_leverage_caps'];need(type(ls)is list and len(ls)==len(ts),'TIER_LEVERAGE')
 p=L.product();p.update(quantity_step=m['market_qty'][2],max_abs_qty=policy['position_cap'],max_nominal_exposure_ratio=policy['risk_cap'],max_leverage=model['max_leverage'],initial_margin_ratio=model['initial_margin_ratio'],maintenance_margin_ratio=ts[0]['rate'],fee_rate=model['fee_rate'],maintenance_tiers=[{**t,'max_leverage':l} for t,l in zip(ts,ls)],fixed_target_ratio=policy['fixed_target_ratio'])
 check_product(p)
 # Existing typed product/time/qty/notional checks, including explicit
 # model-only (gross maintenance) conservative feasibility, not venue rules.
 pr={'scope':R.SCOPE,'instrument':list(v.instrument),'basis':'HYPOTHETICAL_PREDECLARED_NOT_VENUE_FACT','known_at_ns':w,'margin_mode':'ISOLATED_MODEL_ONLY','equity_unit':m['settlement'],'tier_unit':m['notional_unit'],'fee_rate':p['fee_rate'],'risk_cap':p['max_nominal_exposure_ratio'],'model_leverage_cap':p['max_leverage'],'tiers':[{'floor':t['floor'],'cap':t['cap'],'im':p['initial_margin_ratio'],'mm':t['rate'],'max_leverage':t['max_leverage']} for t in p['maintenance_tiers']]}
 def admit(old,new,eq):
  z=R.feasibility(history,instrument,boot,clock,pr,mark,cut=cut,event_ms=event,existing_qty=old,target_qty=new,equity=eq,order_type='MARKET',limit_price=None)
  nom=q(z['notional_quote']);rate,cum,lev=tier(p,nom)
  return {'version_id':v.version_id,'rule_id':v.rule_id,'policy_id':E.digest(policy),'quantity':z['signed_quantity'],'model_maintenance':str(nom*rate-cum),'tier_leverage_cap':str(lev),'fee_basis':pr['basis']}
 admit('0','0','1000')
 return p,v,admit
def new_book(mark=None):
 b=E.init_book();b['last_mark']=mark;return b
def init(history,contract,policy,mark,cut,event):
 p,v,_=context(history,contract,policy,mark,cut,event)
 return {'scope':SCOPE,'product':p,'rule_version':v.version_id,'policy_id':E.digest(policy),'sequence':0,'last_processing':0,'marks':[],'arms':{a:{'route':new_book(),'pool':{},'books':{},'feedback':{},'behavior':{},'held':{},'route_hold':None,'attempts':0} for a in ARMS}}
FRACTIONS=('1/4','1/2','3/4')
LOOKBACKS=(1,2,3,4)
KNOWLEDGE_LOOKBACKS=(5,10,20)
SLOPES=('1/200','1/100','1/50')
MAX_POP=8
# Only parameters consumed by an arm are allowed in canonical semantics.
RISK_HOLDS={'REFUSED_SYNTHETIC_MARGIN_CAPACITY','HOLD_MAINTENANCE_OR_BANKRUPTCY_NO_LIQUIDATION','HOLD_MARK_EXPOSURE_OR_TIER_LIMIT','HOLD_TIER_COVERAGE','HOLD_INITIAL_MARGIN','HOLD_FUNDING_CASH_CAPACITY','HOLD_SIZE_CAP','HOLD_SIZING_EQUITY','RISK_CAP','MODEL_MARGIN','TIER_COVERAGE','ORDER_QTY_FILTER','MIN_NOTIONAL'}
def canonical_spec(arm,s):
 need(type(s)is dict and set(s)<= {'kind','n','fraction','slope'} and s.get('kind') in ('trend','reversion') and type(s.get('n')) is int and s['n'] in LOOKBACKS+KNOWLEDGE_LOOKBACKS and s.get('fraction') in FRACTIONS,'SPEC')
 out={k:s[k] for k in ('kind','n','fraction')}
 if arm.endswith('__dynamic_causal_target'):
  need(s.get('slope') in SLOPES,'SPEC_SLOPE');out['slope']=s['slope']
 return out
def generated(arm,seq,slot,parent):
 h=int(E.digest([arm,seq,slot])[:16],16)
 if parent is None:s={'kind':('trend','reversion')[h%2],'n':LOOKBACKS[h//2%4],'fraction':FRACTIONS[h//8%3],'slope':SLOPES[h//24%3]}
 else:
  s=copy.deepcopy(parent);domain={'kind':('trend','reversion'),'n':LOOKBACKS,'fraction':FRACTIONS}
  if arm.endswith('__dynamic_causal_target'):domain['slope']=SLOPES
  k=tuple(domain)[h%len(domain)];alts=[x for x in domain[k] if x!=s[k]];s[k]=alts[h//len(domain)%len(alts)]
 return canonical_spec(arm,s)
def ratio(arm,s,marks,p):
 need(s==canonical_spec(arm,s),'NONCANONICAL_SPEC')
 if arm=='cash' or len(marks)<=s['n']:return Q(0)
 direction,mode=arm.split('__');sign=E.permitted(direction,E.signal(s['kind']+'_'+str(s['n']),marks))
 fraction=q(s['fraction']);cap=q(p['max_nominal_exposure_ratio'])
 if mode=='unlevered_target':size=min(Q(1),cap)*fraction
 elif mode=='fixed_model_target':size=q(p['fixed_target_ratio'])*fraction
 else:
  need(mode=='dynamic_causal_target','MODE')
  change=abs(E.rational(marks[-1])/E.rational(marks[-1-s['n']])-1)
  size=cap*fraction*min(Q(1),change/q(s['slope']))
 return sign*size
def held(fn):
 try:return fn(),None
 except ValueError as exc:
  if str(exc) not in RISK_HOLDS:raise
  return None,str(exc)
def estimates(b,pool):
 # Compare only identical mature time supports. Deduplicate full observed
 # economic history within the common window; this is not a permanent ban.
 available=[cid for cid in pool if cid not in b['held'] and len(b['feedback'].get(cid,{}))>=3]
 common=set.intersection(*(set(b['feedback'][cid]) for cid in available)) if available else set()
 if len(common)<3:return {},{},[]
 common=sorted(common,key=int);alias={};scores={};keymap={}
 for cid in sorted(available):
  sig=E.digest([b['behavior'][cid][i] for i in common])
  rep=keymap.setdefault(sig,cid);alias[cid]=rep
  if rep==cid:scores[cid]=sum((E.rational(b['feedback'][cid][i]) for i in common),Q(0))/len(common)
 return scores,alias,common
def prove(state,history,contract,policy,mark,cut,event,dtime):
 p,v,admit=context(history,contract,policy,mark,cut,event)
 need(state['scope']==SCOPE and state['product']==p and state['rule_version']==v.version_id and state['policy_id']==E.digest(policy),'HOLD_MODEL_OR_RULE_REVISION')
 need(type(dtime)is int and dtime>=state['last_processing'],'DECISION_CLOCK')
 idx=state['sequence']+1;marks=state['marks'];known=marks[-1] if marks else None
 need(known is None or Q(known)==q(mark['price']),'MARK_BINDING')
 groups={}
 for arm,b in state['arms'].items():
  pool=copy.deepcopy(b['pool']);scores,observed_alias,common=estimates(b,pool)
  parent=max(scores,key=lambda x:(scores[x],x),default=None);attempts=[]
  if arm!='cash' and (idx-1)%3==0:
   for slot in range(2):
    spec=generated(arm,idx,slot,pool[parent]['spec'] if parent else None)
    cid=E.digest({'scope':SCOPE,'rule':v.version_id,'policy':E.digest(policy),'arm':arm,'spec':spec})
    accepted=cid not in pool and len(pool)<MAX_POP
    rec={'id':cid,'spec':spec,'parent_id':parent,'parent_support':len(common) if parent else 0,'origin':idx,'accepted':accepted,'refusal':None if accepted else 'DUPLICATE_SEMANTICS_OR_POOL_LIMIT'}
    attempts.append(rec)
    if accepted:pool[cid]=rec
  ts={};admissions={};blocked={}
  for cid,rec in pool.items():
   if cid in b['held']:continue
   old=b['books'].get(cid,new_book(known))
   def candidate():
    t=target(old,str(ratio(arm,rec['spec'],marks,p)),p,dtime,known)
    return t,admit(old['quantity'],t['quantity'],t['causal_equity'])
   result,err=held(candidate)
   if err:blocked[cid]=err
   else:ts[cid],admissions[cid]=result
  best=max((x for x in scores if x in ts and scores[x]>0 and Q(ts[x]['ratio'])),key=lambda x:(scores[x],x),default=None)
  route=None;route_err=None
  if b['route_hold'] is None:
   def route_plan():
    r=target(b['route'],ts[best]['ratio'] if best else '0',p,dtime,known)
    return r,admit(b['route']['quantity'],r['quantity'],r['causal_equity'])
   result,route_err=held(route_plan)
   if result:route,admissions['route']=result
  groups[arm]={'pool':pool,'attempts':attempts,'selected':best,'route':route,'route_blocked':route_err,'targets':ts,'admission':admissions,'blocked':blocked,'observed_alias':observed_alias,'common_mature':common}
 lock={'scope':SCOPE,'sequence':idx,'decision_time':dtime,'decision_cut':cut,'decision_event':event,'decision_mark':copy.deepcopy(mark),'policy_id':E.digest(policy),'rule_version':v.version_id,'groups':groups}
 return {**lock,'id':E.digest(lock)}
def settle(state,lock,expected_lock_id,history,contract,policy,mark,cut,event,frame):
 need(type(expected_lock_id)is str and expected_lock_id==lock['id'],'LOCK_RECEIPT')
 need(lock==prove(state,history,contract,policy,lock['decision_mark'],lock['decision_cut'],lock['decision_event'],lock['decision_time']),'LOCK_REPLAY')
 need(lock['decision_cut']<mark['received']<mark['witness']<cut and lock['decision_mark']['event_ms']<mark['event_ms']<=event and lock['decision_event']<event,'SETTLEMENT_PIT')
 p,v,admit=context(history,contract,policy,mark,cut,event)
 need(state['product']==p and v.version_id==lock['rule_version'] and E.digest(policy)==lock['policy_id'],'HOLD_MODEL_OR_RULE_REVISION')
 need(frame['sequence']==lock['sequence'] and Q(frame['end_mark'])==q(mark['price']),'SETTLEMENT_SOURCE')
 E.frame_check(frame,lock['decision_time'],state['last_processing'])
 out=copy.deepcopy(state);receipt={'scope':SCOPE,'sequence':lock['sequence'],'lock_id':lock['id'],'arms':{},'real_orders':0,'actual_fills':0,'formal_qualification':'NOT_EVALUATED','actual_authority':'HOLD'}
 core=E.pure_c5();idx=str(lock['sequence']);cache={}
 def step(old,t):
  # Same starting economic state and actual signed quantity -> same economic
  # step; lock ratio is retained for each candidate, but not an independent bet.
  key=E.digest({'old':old,'qty':t['quantity'],'frame':frame})
  if key not in cache:
   def run():
    book,net,met=apply(old,t,frame,p,core,lock['decision_time'],state['last_processing'])
    admit(book['quantity'],book['quantity'],met['equity'])
    return book,str(net),met
   cache[key]=held(run)
  return key,copy.deepcopy(cache[key])
 for arm,b in out['arms'].items():
  g=lock['groups'][arm];b['pool']=copy.deepcopy(g['pool']);b['attempts']+=len(g['attempts'])
  for cid,err in g['blocked'].items():b['held'][cid]={'status':'HOLD_INCOMPLETE','sequence':idx,'reason':err,'phase':'PROPOSE'}
  route_net=None;route_metrics=None
  if b['route_hold'] is None:
   if g['route_blocked']:b['route_hold']={'status':'HOLD_INCOMPLETE','sequence':idx,'reason':g['route_blocked'],'phase':'PROPOSE'}
   else:
    _,(res,err)=step(b['route'],g['route'])
    if err:b['route_hold']={'status':'HOLD_INCOMPLETE','sequence':idx,'reason':err,'phase':'SETTLE'}
    else:b['route'],route_net,route_metrics=res
  cs={};economic_keys=set()
  for cid,t in g['targets'].items():
   old=b['books'].get(cid,new_book(state['marks'][-1] if state['marks'] else None));key,(res,err)=step(old,t);economic_keys.add(key)
   if err:
    b['held'][cid]={'status':'HOLD_INCOMPLETE','sequence':idx,'reason':err,'phase':'SETTLE'}
   else:
    book,net,m=res;b['books'][cid]=book;b['feedback'].setdefault(cid,{})[idx]=net;b['behavior'].setdefault(cid,{})[idx]=key
    cs[cid]={'net':net,'marked_metrics':m,'target':copy.deepcopy(t),'economic_key':key}
  receipt['arms'][arm]={'route_net':route_net,'route_metrics':route_metrics,'route_target':copy.deepcopy(g['route']),'route_hold':copy.deepcopy(b['route_hold']),'candidate_net':cs,'candidate_holds':copy.deepcopy(b['held']),'unique_economic_steps':len(economic_keys),'semantic_pool':len(b['pool']),'attempts_total':b['attempts']}
 out['marks'].append(frame['end_mark']);out['sequence']=frame['sequence'];out['last_processing']=frame['processing_time']
 return out,receipt
if __name__=='__main__':print('HOLD_SOURCE_ONLY_SYNTHETIC_NO_ACTUAL_AUTHORITY');raise SystemExit(78)
