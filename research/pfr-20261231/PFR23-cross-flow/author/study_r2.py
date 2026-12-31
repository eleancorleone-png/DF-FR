#!/usr/bin/env python3
"""PFR02/03 R2. Pure synthetic, no market/data endpoints, no real orders."""
import hashlib,json,random,sys
from dataclasses import dataclass, asdict, replace
from fractions import Fraction as F
from pathlib import Path
import native_parser as native
MINUTE=60_000
BOOT='SYNTHETIC_COMMON_MONOTONIC_EPOCH'
COHORT='SYNTHETIC_SPOT_UM_SAME_BASE_QUOTE'
SYMBOL='SYNTHQ'
RULE='SYNTHETIC_ONLY'
N=400
SEEDS=[2026123101,2026123102,2026123103]
PLAN={
 'id':'PFR23_R2_PREDECLARED_SYNTHETIC','scope':RULE,'minute_ms':MINUTE,
 'source_event_skew_ms':2000,'local_witness_pair_skew_ns':2_000_000_000,
 'max_age_from_witness_to_decision_ns':2_000_000_000,
 'conservative_decision_cutoff_after_boundary_ms':1000,
 'windows_per_world':N,'seeds':SEEDS,
 'fixed_one_parameter_each':{'spot_flow':'2*spot_taker_quote/spot_total_quote-1 > 1/2',
    'um_flow':'2*um_taker_quote/um_total_quote-1 > 1/2',
    'cross_flow':'um_flow - spot_flow > 1/2'},
 'comparators':['cash','spot_flow','um_flow','cross_flow'],
 'worlds':{'predictive':'future 8*own_flow + 24*(um_flow-own_flow) + noise bps',
           'null':'future noise only','wide_cost':'same predictive DGP, wider synthetic quote/fee cost'},
 'fee_bps':{'predictive':1,'null':1,'wide_cost':20},
 'halfspread_bps':{'predictive':1,'null':1,'wide_cost':10},
 'one_unit':True,'decision_cadence_minutes':3,'minimum_reference_hold_minutes':1,
 'no_fit_no_search':True}
class Hold(ValueError):pass
def need(ok,k):
 if not ok:raise Hold(k)
def pairs(items):
 result={}
 for k,v in items:
  need(k not in result,'DUPLICATE_JSON_KEY');result[k]=v
 return result
def safe_json(s):
 try:return json.loads(s,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(Hold('NONFINITE_JSON')))
 except json.JSONDecodeError as e:raise Hold('JSON') from e
native.need=need
native.ContractError=Hold
native.safe_json=safe_json
def digest(obj):
 return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def filewrite(path,obj):
 with open(path,'x',encoding='utf8') as f:json.dump(obj,f,sort_keys=True,indent=2);f.write('\n')
def q(x):
 need(type(x) is str and 0<len(x)<=64,'RATIONAL_TEXT')
 try:v=F(x)
 except (ValueError,ZeroDivisionError):raise Hold('RATIONAL_TEXT')
 need(abs(v)<=10**14,'RATIONAL_BOUND')
 return v
@dataclass(frozen=True)
class Fact:
 product:str; symbol:str; base:str; quote:str; volume_unit:str
 boot:str; cohort:str; segment:str; continuous:bool
 label:int; event:int; received_ns:int; witnessed_ns:int; wire:str
def wire(label,flow,offset=100):
 total=100
 buy=(flow+1)*50
 return json.dumps({'e':'kline','E':label+MINUTE+offset,'s':SYMBOL,'k':{
  't':label,'T':label+MINUTE-1,'s':SYMBOL,'i':'1m','x':True,'o':'100','h':'100','l':'100','c':'100','v':'1','q':str(total),'Q':str(buy),'V':{0:'0',50:'0.5',100:'1'}[buy],'n':1}},sort_keys=True)
def fact(product,label,flow,offset=100,wit_ms=400):
 s=wire(label,flow,offset)
 return Fact(product,SYMBOL,'SYNTH','PAPER','QUOTE_NATIVE',BOOT,COHORT,'SEG_'+product,True,label,
  label+MINUTE+offset,(label+MINUTE+wit_ms-100)*1_000_000,(label+MINUTE+wit_ms)*1_000_000,s)
def vfact(f,product,label):
 need(type(f)==Fact and f.product==product and f.symbol==SYMBOL,'IDENTITY')
 need(f.base=='SYNTH' and f.quote=='PAPER' and f.volume_unit=='QUOTE_NATIVE','CURRENCY_UNIT')
 need(f.boot==BOOT and f.cohort==COHORT and f.segment=='SEG_'+product and f.continuous is True,'CONTINUITY')
 # Native pure parser is used at pinned actual signature. Wall and monotonic clocks are
 # mapped identically in this artificial world only; no real clock-offset qualification.
 need(all(type(x) is int for x in (f.label,f.event,f.received_ns,f.witnessed_ns)) and f.label==label,
      'TIME_TYPE_OR_LABEL')
 need(0<f.received_ns<f.witnessed_ns,'NOT_WITNESSED')
 # Here only, source event ms and local ns share one artificial epoch. Do not
 # apply this cross-domain conversion to real venue time or local monotonic time.
 need(0<=f.event*1_000_000<=f.received_ns,'SYNTHETIC_CLOCK_ORDER')
 obj=safe_json(f.wire)
 r,_=native.validate(SYMBOL,f.wire,f.received_ns,f.received_ns,0,0,1,0)
 need(r is not None and r['open_ms']==label and r['event_ms']==f.event,'CLOSED_LABEL_EVENT')
 k=obj['k']; tot=q(k['q']); buy=q(k.get('Q')); need(tot>0 and 0<=buy<=tot,'UNAVAILABLE_OR_INCONSISTENT_FLOW')
 return 2*buy/tot-1,q(k['c'])
def feature(facts,label,cut):
 # caller supplies only already witnessed records. Filter by availability and expected label, 
 # never inspect not-yet-known payload or substitute another minute.
 need(type(cut) is int and type(label) is int and cut>(label+MINUTE)*1_000_000,'DECISION_CLOCK')
 need(cut==(label+MINUTE+PLAN['conservative_decision_cutoff_after_boundary_ms'])*1_000_000,'DECISION_PLAN')
 rows={}
 for f in facts:
  need(type(f)==Fact,'FACT_TYPE')
  if type(f.witnessed_ns) is not int:raise Hold('UNKNOWN_WITNESS_CLOCK')
  if f.witnessed_ns>=cut:continue
  if f.label!=label:continue
  need(f.product in ('SPOT','UM_LINEAR'),'PRODUCT_SCOPE')
  vf=vfact(f,f.product,label)
  need(cut-f.witnessed_ns<=PLAN['max_age_from_witness_to_decision_ns'],'STALE')
  if f.product in rows:
   # exactly same source fact replay: idempotent when full original fact equal.
   need(f==rows[f.product][0],'CONFLICTING_DUPLICATE')
   continue
  rows[f.product]=(f,vf)
 need(set(rows)=={'SPOT','UM_LINEAR'},'INCOMPLETE_PAIR')
 s,u=rows['SPOT'],rows['UM_LINEAR']
 need(abs(s[0].event-u[0].event)<=PLAN['source_event_skew_ms'],'EVENT_SKEW')
 need(abs(s[0].witnessed_ns-u[0].witnessed_ns)<=PLAN['local_witness_pair_skew_ns'],'WITNESS_SKEW')
 sf,uf=s[1][0],u[1][0]
 return {'spot_flow':sf,'um_flow':uf,'cross_flow':uf-sf,
         'reference_basis':u[1][1]/s[1][1]-1}
@dataclass(frozen=True)
class Quote:
 product:str; boot:str; cohort:str; event_ns:int; witnessed_ns:int
 mid:F; bid:F; ask:F; depth_bid:F; depth_ask:F
def quotes(mid,event_ns,halfspread_bps):
 d=mid*F(halfspread_bps,10000)
 return Quote('SPOT',BOOT,COHORT,event_ns,event_ns+100_000_000,mid,mid-d,mid+d,F(1),F(1))
def mature_outcome(q1,q2,cut,fee_bps):
 # Exact, finite nonnegative artificial basis points; bool/float/str rejected.
 need(type(fee_bps) in (int,F) and fee_bps>=0,'HOLD_FEE_BPS')
 need(all(type(q)==Quote and q.product=='SPOT' and q.boot==BOOT and q.cohort==COHORT 
          and q.witnessed_ns>q.event_ns and 0<q.bid<=q.mid<=q.ask and q.depth_bid>=1 and q.depth_ask>=1
          for q in (q1,q2)),'HOLD_EXECUTION_FEASIBILITY')
 need(cut<q1.event_ns<q1.witnessed_ns<q2.event_ns<q2.witnessed_ns
      and q2.event_ns-q1.event_ns>=MINUTE*1_000_000,'OUTCOME_CLOCK')
 # Independent synthetic market orders on displayed quotes with stated capacity, one unit, no fill claim.
 # Reference return uses midpoint. Bid/ask already incorporates spread; only per-side fees added.
 gross=(q2.mid-q1.mid)/q1.mid*10000
 priced=(q2.bid-q1.ask)/q1.mid*10000
 fee=(q1.ask+q2.bid)/q1.mid*fee_bps
 return gross,priced,fee,priced-fee
def intent(x):return {a:int(x[a]>F(1,2)) for a in ('spot_flow','um_flow','cross_flow')}|{'cash':0}
def compact(x):
 return str(x) if isinstance(x,F) else x
def experiment(outdir,plan_sha):
 allrows=[];stats={}
 for world in PLAN['worlds']:
  sums={a:{'trades':0,'gross_bp':F(0),'priced_bp':F(0),'fee_bp':F(0),'net_bp':F(0)}
        for a in PLAN['comparators']}
  for seed in SEEDS:
   # same drawn latent features/noise for each world's paired counterfactual. No fit or selection.
   rng=random.Random(seed)
   for i in range(N):
    label=(i*3+10)*MINUTE
    sf,uf=rng.choice([-1,0,1]),rng.choice([-1,0,1])
    noise=rng.choice([-12,12]);f1=fact('SPOT',label,sf);f2=fact('UM_LINEAR',label,uf,150,500)
    cut=(label+MINUTE+PLAN['conservative_decision_cutoff_after_boundary_ms'])*1_000_000
    x=feature([f1,f2],label,cut); z=intent(x)
    # binding before the label is generated. Data generated deterministically, not a trusted prospective trial.
    dp={'label':label,'cut_ns':cut,'seed':seed,'world':world,'features':{k:compact(v) for k,v in x.items()},'intent':z,'plan_sha256':plan_sha}
    decision_hash=digest(dp)
    y=noise if world=='null' else 8*sf+24*(uf-sf)+noise
    q1=quotes(F(10000),cut+MINUTE*1_000_000,PLAN['halfspread_bps'][world]);q2=quotes(F(10000+y),q1.event_ns+MINUTE*1_000_000,PLAN['halfspread_bps'][world])
    gross,priced,fee,net=mature_outcome(q1,q2,cut,PLAN['fee_bps'][world])
    for a in sums:
     s=sums[a]; n=z[a]; s['trades']+=n
     for k,v in zip(('gross_bp','priced_bp','fee_bp','net_bp'),(gross,priced,fee,net)):s[k]+=n*v
    allrows.append(dp|{'decision_sha256':decision_hash,'outcome_bps':y,'gross_bp':str(gross),'priced_bp':str(priced),'fee_bp':str(fee),'net_bp':str(net)})
  stats[world]={a:{'trades':s['trades'],'mean_gross_bp_per_window':float(s['gross_bp']/(N*len(SEEDS))),
   'mean_net_bp_per_window':float(s['net_bp']/(N*len(SEEDS))),
   'mean_fee_bp_per_window':float(s['fee_bp']/(N*len(SEEDS))),
   'mean_spread_bp_per_window':float((s['gross_bp']-s['priced_bp'])/(N*len(SEEDS)))} for a,s in sums.items()}
 filewrite(outdir/'synthetic_rows.json',allrows);return stats
def controls():
 n=0
 def chk(b):
  nonlocal n
  assert b;n+=1
 def hold(fn,w):
  nonlocal n
  try:fn()
  except Hold as e:assert str(e)==w,(str(e),w);n+=1
  else:raise AssertionError(w)
 l=600_000;s=fact('SPOT',l,-1);u=fact('UM_LINEAR',l,1,150,500);t=(l+MINUTE+1000)*1_000_000
 x=feature([s,u],l,t);chk(x['cross_flow']==2 and x['reference_basis']==0)
 chk(feature([s,s,u],l,t)==x)
 chk(feature([s,u,replace(u,witnessed_ns=t+1,wire='future unreadable')],l,t)==x)
 hold(lambda:feature([s],l,t),'INCOMPLETE_PAIR')
 hold(lambda:feature([s,replace(u,witnessed_ns=t)],l,t),'INCOMPLETE_PAIR')
 hold(lambda:feature([s,replace(u,boot='other')],l,t),'CONTINUITY')
 hold(lambda:feature([s,replace(u,continuous=False)],l,t),'CONTINUITY')
 hold(lambda:feature([s,replace(u,quote='USD')],l,t),'CURRENCY_UNIT')
 hold(lambda:feature([s,replace(u,volume_unit='CONTRACTS')],l,t),'CURRENCY_UNIT')
 hold(lambda:feature([s,replace(u,product='CM_INVERSE')],l,t),'PRODUCT_SCOPE')
 hold(lambda:feature([s,replace(u,label=l-MINUTE)],l,t),'INCOMPLETE_PAIR')
 hold(lambda:feature([s,u,replace(u,witnessed_ns=u.witnessed_ns+1)],l,t),'CONFLICTING_DUPLICATE')
 hold(lambda:feature([s,replace(u,wire=u.wire.replace('"Q": "100"','"Q": "101"'))],l,t),'UNAVAILABLE_OR_INCONSISTENT_FLOW')
 hold(lambda:feature([s,replace(u,wire=u.wire.replace('"q": "100"','"q": "0"'))],l,t),'UNAVAILABLE_OR_INCONSISTENT_FLOW')
 hold(lambda:feature([s,replace(u,wire=u.wire.replace('"x": true','"x": false'))],l,t),'CLOSED_LABEL_EVENT')
 # Under the fixed one-second post-close cutoff event skew >2s is unreachable
 # for valid common synthetic chronology. Old R1 fixtures are preserved.
 bad=fact('UM_LINEAR',l,1,offset=4001,wit_ms=500)
 hold(lambda:feature([s,bad],l,t),'SYNTHETIC_CLOCK_ORDER')
 old=replace(u,witnessed_ns=t-3_000_000_000,received_ns=t-3_100_000_000)
 hold(lambda:feature([s,old],l,t),'SYNTHETIC_CLOCK_ORDER')
 # Exact cold counterexample: both source events after cutoff with small skew.
 late_s=fact('SPOT',l,-1,offset=4000,wit_ms=400)
 late_u=fact('UM_LINEAR',l,1,offset=4050,wit_ms=500)
 hold(lambda:feature([late_s,late_u],l,t),'SYNTHETIC_CLOCK_ORDER')
 e=quotes(F(10000),t+MINUTE*1_000_000,1);z=quotes(F(10030),e.event_ns+MINUTE*1_000_000,1)
 g,p,f,v=mature_outcome(e,z,t,1);chk(g==30 and v==p-f and v<g)
 # independently literal full price and commission calculation.
 chk(v==(F('10028.997')-F('10001'))-(F('10028.997')+F('10001'))/10000)
 hold(lambda:mature_outcome(e,replace(z,depth_bid=F(1,2)),t,1),'HOLD_EXECUTION_FEASIBILITY')
 hold(lambda:mature_outcome(e,replace(z,event_ns=e.event_ns+1),t,1),'OUTCOME_CLOCK')
 for fee in (-1,F(-1,10),float('nan'),float('inf'),True,'1'):
  hold(lambda:mature_outcome(e,z,t,fee),'HOLD_FEE_BPS')
 chk(mature_outcome(e,z,t,0)[2]==0)
 chk(mature_outcome(e,z,t,F(1,2))[2]==f/2)
 # Separate economic carry identity for artificial linear q_base=+1 and -1; 
 # no indicative mark snapshot is a realized funding rate. Exact example mirrors R03 contract.
 # Long spot + short linear perp (1 base), spot 100->100, perp trade price 102->101,
 # regular actual boundary mark 103, actual rate +.001, round-trip total four fee ticks .01
 # on each leg side and one extra tick spread/latency 1.2; not a zero-risk trade.
 gross=F(0)+F(-1)*(101-102)-F(-1)*103*F(1,1000)
 chk(gross==F(1103,1000))
 chk(gross-F(4,100)-F(6,5)<0)
 return n
if __name__=='__main__':
 need(len(sys.argv)==2,'OUTPUT_DIR')
 p=Path(sys.argv[1]);p.mkdir(mode=0o700)
 # This is a deterministic synthetic plan, written before generation and exclusive creation.
 filewrite(p/'plan.json',PLAN); plan_sha=hashlib.sha256((p/'plan.json').read_bytes()).hexdigest()
 n=controls();r=experiment(p,plan_sha)
 filewrite(p/'receipt.json',{'status':'SYNTHETIC_ONLY','controls':n,'plan_sha256':plan_sha,'worlds':r,
   'rows':len(SEEDS)*N*len(PLAN['worlds']),'market_requests':0,'real_data_reads':0,'real_orders':0,
   'native_parser_source_git_blob':'5086b49c0b57a11dff3c2c711b5b12252d92ba9c','financial_efficacy':'NOT_RUN'})
 print(json.dumps({'controls':n,'results':r,'scope':'SYNTHETIC_ONLY'},sort_keys=True))
