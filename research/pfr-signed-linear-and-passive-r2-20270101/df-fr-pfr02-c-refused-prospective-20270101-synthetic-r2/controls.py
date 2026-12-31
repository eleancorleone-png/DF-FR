import sys,types,json,math,copy,hashlib
from pathlib import Path
import passive as P
H=Path.home();sys.path.insert(0,str(H/'df-fr-pfr02-e01-c-attribution-20270101-synthetic-r1'))
import diagnostic as D
n=0
def ck(x):
 global n
 assert x;n+=1
def reject(fn):
 try:fn()
 except (ValueError,TypeError,KeyError,IndexError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
def run(fee,locks):
 native=D.mod(D.PFROBS if locks==30 else D.BASEOBS).build_consumer(False);native.COST=fee;native.strategy.COST=fee
 spec=P.scope(cohort='SYNTHETIC-FUTURE',source='SYN-LOCAL',session='SYN-LOCAL',boot='SYNBOOT',first_preheat_open_ms=60000,prior_last_open_ms=0,locks=locks,fee=fee)
 s=None;passive=None;records=[];errors=None;history={}
 for i in range(1,50+locks):
  rx=10000000+i*100000;closing=100+.07*i+2*math.sin(i*.4)+1.3*math.cos(i*.13)
  val=f'{closing:.10f}';op=60000*i
  e={'session_id':'SYN-LOCAL','record_index':i,'received_mono_ns':rx,'open_ms':op,'event_ms':op+59999,'open':val,'high':f'{closing+.5:.10f}','low':f'{closing-.5:.10f}','close':val,'base_qty':str(30+i%17),'source':'SYN-LOCAL','prior_witness':None if i==1 else rx-100000+10}
  native.time=types.SimpleNamespace(monotonic_ns=lambda:rx+5)
  prior=s;o=native.advance(s,e);s=json.loads(json.dumps(o['state'],allow_nan=False));r=json.loads(json.dumps(o['receipt'],allow_nan=False))
  if i>=50:
   before=P.dig([prior,s,r,e]);old=passive
   history[i]={'prior':copy.deepcopy(prior),'current':copy.deepcopy(s),'receipt':copy.deepcopy(r),'event':copy.deepcopy(e)}
   context=history.get(i-2)
   passive,x=P.advance(passive,spec,prior,s,r,e,native,historical_context=context)
   ck(P.dig([prior,s,r,e])==before)
   ck(x['plan']['native_lock_id']==r['decision']['lock']['id'] and x['plan']['native_target'] is r['decision']['lock']['target'])
   ck(x['plan']['history_cut_origin']==i-3)
   ck(x['plan']['targets']['original'] is r['decision']['lock']['target'] and x['plan']['targets']['cash'] is False)
   if i>=52:
    z=x['settlement'];ck(z['origin']==i-2)
    ck(P.near(z['separate_calendar_books']['original']['net'],r['settlement']['paired']['arms']['adaptive']['net']))
    ck(z['separate_calendar_books']['cash']['net']==0)
    if z['same_book_action'] is not None:
     ck(z['same_book_action']['risk_action_id'] and z['eligible_reasons'])
   records.append(x)
   if i==54:errors=(copy.deepcopy(old),copy.deepcopy(prior),copy.deepcopy(s),copy.deepcopy(r),copy.deepcopy(e),copy.deepcopy(context))
 out=P.summary(passive);ck(out['status']=='COMPLETE_BOUNDED_REFERENCE_ONLY' and out['common_calendar_mature_origins']==locks-2 and out['pending_unscored']==2)
 ck(out['effective_independent_sample_size'].startswith('UNKNOWN') and out['p_values']=='NOT_EVALUATED')
 ck(out['unique_origin_refused_risk_actions']==sum(x['settlement'] is not None and x['settlement']['same_book_action'] is not None for x in records))
 ck(out['unique_origin_refused_risk_actions']<=locks-2 and out['candidate_plan_references_not_samples']>=out['unique_origin_refused_risk_actions'])
 for reason in P.POLICIES:
  ck(out['overlapping_reason_origin_counts'][reason]==sum(x['settlement'] is not None and reason in x['settlement']['eligible_reasons'] for x in records))
 ck(P.near(out['calendar_net_by_policy']['original'],s['paired']['arms']['adaptive']['wealth']-1) and out['calendar_net_by_policy']['cash']==0)
 if errors:
  old,prior,s,r,e,context=errors
  b=copy.deepcopy(old);b['pending'][str(e['record_index']-2)]['targets']['original']=not b['pending'][str(e['record_index']-2)]['targets']['original'];reject(lambda:P.advance(b,spec,prior,s,r,e,native,historical_context=context))
  b=copy.deepcopy(prior);b['pending'][str(e['record_index']-2)]['witness']=e['received_mono_ns'];reject(lambda:P.advance(old,spec,b,s,r,e,native,historical_context=context))
  b=copy.deepcopy(r);b['settlement']['movement']+=.1;reject(lambda:P.advance(old,spec,prior,s,b,e,native,historical_context=context))
  b=copy.deepcopy(e);b['session_id']='OTHER';reject(lambda:P.advance(old,spec,prior,s,r,b,native,historical_context=context))
  b=copy.deepcopy(prior);b['feedback'][-1]['origin']=e['record_index']-2;reject(lambda:P.advance(old,spec,b,s,r,e,native,historical_context=context))
  b=copy.deepcopy(spec);b['prior_last_open_ms']=b['first_preheat_open_ms'];reject(lambda:P.advance(old,b,prior,s,r,e,native,historical_context=context))
  reject(lambda:P.advance(old,spec,prior,s,r,{**e,'record_index':e['record_index']+1},native,historical_context=context))
  reject(lambda:P.advance(old,spec,prior,s,r,e,native))
  o=str(e['record_index']-2)
  # Native candidate membership cannot be changed even with rehashed local plan.
  if old['pending'][o]['details']:
   b=copy.deepcopy(old);p=b['pending'][o];p['details'].append(copy.deepcopy(p['details'][0]));p['plan_id']=P.dig({k:v for k,v in p.items() if k!='plan_id'})
   reject(lambda:P.advance(b,spec,prior,s,r,e,native,historical_context=context))
   b=copy.deepcopy(old);p=b['pending'][o];p['details'][0]['candidate']='FICTIONAL';p['plan_id']=P.dig({k:v for k,v in p.items() if k!='plan_id'})
   reject(lambda:P.advance(b,spec,prior,s,r,e,native,historical_context=context))
   # Same exact valid candidate and signal, structurally valid support mutation
   # with checksum recomputed. Semantic replay must reject it independently.
   b=copy.deepcopy(old);p=b['pending'][o]
   for item in p['details']:
    if item['reason']=='SUPPORT_LT3':
     item['matched_support']=(item['matched_support']+1)%3;break
   else:raise AssertionError('expected support case')
   p['plan_id']=P.dig({k:v for k,v in p.items() if k!='plan_id'});reject(lambda:P.advance(b,spec,prior,s,r,e,native,historical_context=context))
  alien=copy.deepcopy(context);alien['event']['record_index']+=1;reject(lambda:P.advance(old,spec,prior,s,r,e,native,historical_context=alien))

 return out
# Actual native engine synthetic fixture on two cost models and bounds.
r1=run(.0025,30);r2=run(.0005,30)
ck(P.classify((1-.005)*(1+.003)-1,.003,0,-.005)=='COST_VETO')
ck(P.classify((1-.005)*(1+.03-.04)-1,.03,.04,-.005)=='MEAN_SE_VETO')
ck(P.classify(-.01,-.01,0,0)=='NONPOSITIVE_RAW_MEAN')
ck(P.classify(0,1e-18,0,0)=='NUMERICAL_BOUNDARY')
reject(lambda:P.scope(cohort='X',source='S',session='S',boot='B',first_preheat_open_ms=60000,prior_last_open_ms=60000,locks=30,fee=.0025))
# Independent fee arithmetic using actual native economic step only in synthetic.
native=D.mod(D.PFROBS).build_consumer(False);step=native.env['economic']['step']
for previous in (0.,1.):
 for target in (False,True):
  for m in (-.05,.08):
   net,turn,w=P.economic(step,target,previous,m,.0025)
   ck(P.near(net,(1-.005*abs(float(target)-previous))*(1+int(target)*m)-1))
# Direct adversarial identical risk plans at one origin: verification refuses
# a forged policy, even if attacker recomputes its digest.
spec=P.scope(cohort='SYN',source='S',session='SS',boot='B',first_preheat_open_ms=60000,prior_last_open_ms=0,locks=30,fee=.0025)
plan={'schema':P.VERSION,'scope_id':spec['scope_id'],'origin':50,'source_open_ms':3000000,'history_cut_origin':47,'fee_multiplier':.0025,'native_target':False,'asof_risk_weight':0.,'targets':{'original':False,'cash':False,**{a:a=='SUPPORT_LT3' for a in P.POLICIES}},'details':[{'candidate':'A','reason':'SUPPORT_LT3','signal':True,'complete_before_lock':True,'matched_support':0},{'candidate':'B','reason':'SUPPORT_LT3','signal':True,'complete_before_lock':True,'matched_support':1},{'candidate':'C','reason':'TRUNCATED_PATH_UNKNOWN','signal':True,'complete_before_lock':False,'matched_support':None},{'candidate':'D','reason':'SIGNAL_UNKNOWN','signal':None,'complete_before_lock':True,'matched_support':None}],'eligible_reasons':['SUPPORT_LT3'],'risk_action_id':P.dig({'scope':spec['scope_id'],'origin':50,'action':True,'same_book':0.})}
plan['plan_id']=P.dig(plan);P.verify_plan(plan,spec);ck(True)
bad=copy.deepcopy(plan);bad['eligible_reasons'].append('CONTEXT_UNKNOWN');bad['plan_id']=P.dig({k:v for k,v in bad.items() if k!='plan_id'});reject(lambda:P.verify_plan(bad,spec))
print(json.dumps({'status':'PASS_SYNTHETIC_PASSIVE_REFUSED_ONLY','checks':n,'actual_runs':0,'actual_reads':0,'new_requests':0,'economic_values_output':0,'real_orders':0,'native_cost_arms':2,'synthetic_lock_windows':2,'actual_gate_changes':False},sort_keys=True))
