"""Independent short passive R2 custody counterexamples; synthetic only."""
import sys,types,json,math,copy,hashlib
from pathlib import Path
H=Path.home();R=H/'df-fr-pfr02-c-refused-prospective-20270101-synthetic-r2'
pins={'passive.py':'3b2faae53b9a4e1052a116a2af2d72e23bb03855f6aa4c5f3d47f5184cccb00f','controls.py':'6a1ede937b84f679ea56fd1303ca4c347ce422388a30a9fa4e5803d595cafc9c','long_controls.py':'d8994ad69413029b5db9820f4f34c133bd75a68ac7253dc39b979c4cb7542a4c','README.md':'fb1bf75f4d1d1cfd47aa6c1e66cdb4ac7493d1e6d16603d85429be19daf1164a','safe-technical.jsonl':'4b4c8dcf4b2506cc836cb678a590ace4e3e1f12469c897d71562e0054648f7f3'}
n=0
def ck(v):
 global n
 if not v:raise AssertionError('INDEPENDENT_CHECK')
 n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError,IndexError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
for p,h in pins.items():ck(hashlib.sha256((R/p).read_bytes()).hexdigest()==h)
sys.path.insert(0,str(R));sys.path.insert(0,str(H/'df-fr-pfr02-e01-c-attribution-20270101-synthetic-r1'));import passive as P,diagnostic as D
native=D.mod(D.PFROBS).build_consumer(False);fee=.0025;native.COST=native.strategy.COST=fee
spec=P.scope(cohort='COLD-SYNTHETIC',source='COLD-SYNTHETIC',session='COLD-SYNTHETIC',boot='COLD-BOOT',first_preheat_open_ms=60000,prior_last_open_ms=0,locks=30,fee=fee)
state=None;passive=None;history={};captures=[];risk_action=0;references=0;books={a:[0.,1.] for a in P.ARMS}
for i in range(1,80):
 rx=10000000+i*100000;close=100+.07*i+2*math.sin(i*.4)+1.3*math.cos(i*.13);v=f'{close:.10f}'
 e={'session_id':'COLD-SYNTHETIC','record_index':i,'received_mono_ns':rx,'open_ms':60000*i,'event_ms':60000*i+59999,'open':v,'high':f'{close+.5:.10f}','low':f'{close-.5:.10f}','close':v,'base_qty':str(30+i%17),'source':'COLD-SYNTHETIC','prior_witness':None if i==1 else rx-100000+10}
 native.time=types.SimpleNamespace(monotonic_ns=lambda:rx+5)
 prior=state;out=native.advance(state,e);state=json.loads(json.dumps(out['state']));r=json.loads(json.dumps(out['receipt']))
 if i<50:continue
 h={'prior':copy.deepcopy(prior),'current':copy.deepcopy(state),'receipt':copy.deepcopy(r),'event':copy.deepcopy(e)};history[i]=h
 context=history.get(i-2);old=passive;before=P.dig([old,spec,prior,state,r,e,context])
 passive,p=P.advance(old,spec,prior,state,r,e,native,historical_context=context)
 ck(P.dig([old,spec,prior,state,r,e,context])==before)
 plan=p['plan'];ck(plan['history_cut_origin']==i-3 and plan['native_target'] is r['decision']['lock']['target'] and plan['native_lock_id']==r['decision']['lock']['id'])
 if i<52:continue
 past=old['pending'][str(i-2)];z=p['settlement'];movement=r['settlement']['movement'];ck(z['origin']==i-2 and z['native_lock_id']==past['native_lock_id'])
 for a in P.ARMS:
  previous,wealth=books[a];target=past['targets'][a];turn=2*abs(float(target)-previous);net=(1-fee*turn)*(1+float(target)*movement)-1;wealth*=1+net;books[a]=[float(target),wealth]
  rr=z['separate_calendar_books'][a];ck(P.near(rr['net'],net) and P.near(rr['turn'],turn) and P.near(rr['wealth'],wealth))
 if z['same_book_action'] is not None:
  risk_action+=1;references+=sum(x['signal'] is True and x['complete_before_lock'] and x['reason'] in past['eligible_reasons'] for x in past['details'])
  w=past['asof_risk_weight'];risk=(1-fee*2*(1-w))*(1+movement)-1;cash=-fee*2*w
  ck(P.near(z['same_book_action']['risk_minus_cash'],risk-cash))
 if past['details'] and any(x['reason']=='SUPPORT_LT3' for x in past['details']) and past['eligible_reasons'] and i>=54:
  captures.append((copy.deepcopy(old),copy.deepcopy(prior),copy.deepcopy(state),copy.deepcopy(r),copy.deepcopy(e),copy.deepcopy(context)))
summary=P.summary(passive);ck(summary['common_calendar_mature_origins']==28 and summary['pending_unscored']==2 and summary['unique_origin_refused_risk_actions']==risk_action and summary['candidate_plan_references_not_samples']==references)
ck(all(P.near(summary['calendar_net_by_policy'][a],books[a][1]-1) for a in P.ARMS) and summary['p_values']=='NOT_EVALUATED')
ck(bool(captures))
old,prior,current,r,e,h=captures[0];index=str(e['record_index']-2)
def rehash(p):
 p['plan_id']=P.dig({k:v for k,v in p.items() if k!='plan_id'})
def check(old=old,prior=prior,h=h):
 return P.advance(old,spec,prior,current,r,e,native,historical_context=h)
# Distinguish structural verifier from the mandatory native semantic replay.
for mutation in ('duplicate','fake','support','asof'):
 b=copy.deepcopy(old);p=b['pending'][index]
 if mutation=='duplicate':p['details'].append(copy.deepcopy(p['details'][0]))
 if mutation=='fake':p['details'][0]['candidate']='FICTIONAL'
 if mutation=='support':
  d=next(x for x in p['details'] if x['reason']=='SUPPORT_LT3');d['matched_support']=(d['matched_support']+1)%3
 if mutation=='asof':
  p['asof_risk_weight']=1.-p['asof_risk_weight'];p['risk_action_id']=P.dig({'scope':spec['scope_id'],'origin':p['origin'],'action':True,'same_book':p['asof_risk_weight']})
 rehash(p)
 if mutation in ('fake','support','asof'):P.verify_plan(p,spec);ck(True)
 reject(lambda b=b:check(old=b))
reject(lambda:check(h=None))
bad=copy.deepcopy(h);bad['event']['record_index']+=1;reject(lambda:check(h=bad))
bad=copy.deepcopy(h);bad['current']['rows'][-1]['close']+=.01;reject(lambda:check(h=bad))
bad=copy.deepcopy(h);bad['current']['feedback'].append({'fake':True});reject(lambda:check(h=bad))
bad=copy.deepcopy(h);bad['prior']['priority']=['NOT_A_FEATURE'];reject(lambda:check(h=bad))
# Directed prefix-history mutation in genuine historical context if nonempty.
for cap in captures:
 oo,pp,cc,rr,ee,hh=cap
 if hh['prior']['feedback']:
  bad=copy.deepcopy(hh);bad['prior']['feedback'][0]['movement']+=.05
  reject(lambda:P.advance(oo,spec,pp,cc,rr,ee,native,historical_context=bad));break
else:raise AssertionError('NO_HISTORY_CASE')
# Explicitly demonstrate boundary of trust: forged historical route weights
# plus recomputed passive plan can be self-consistent under unchanged native
# lock if no rank changes. This is NOT a bypass of genuine supplied context;
# actual adapter MUST bind historical context to immutable witnessed row.
forgery_accepted=False
for oo,pp,cc,rr,ee,hh in captures:
 bad=copy.deepcopy(hh);bad['prior']['route']['weights']=list(reversed(bad['prior']['route']['weights']))
 try:changed=P.prepare(spec,bad['prior'],bad['current'],bad['receipt'],bad['event'],native)
 except (ValueError,KeyError,TypeError):continue
 x=copy.deepcopy(oo);idx=str(ee['record_index']-2);x['pending'][idx]=changed
 try:P.advance(x,spec,pp,cc,rr,ee,native,historical_context=bad)
 except (ValueError,KeyError,TypeError):continue
 forgery_accepted=True;break
ck(forgery_accepted)
print(json.dumps({'status':'GO_PASSIVE_R2_SYNTHETIC_ONLY_CUSTODY_REQUIRED','checks':n,'native_locks':30,'mature':28,'directed_genuine_context_tamper_rejected':True,'forged_context_and_rehashed_plan_accepted':'KNOWN_TRUST_BOUNDARY_ACTUAL_CUSTODY_REQUIRED','actual_reads':0,'actual_requests':0,'actual_launch':False,'economic_values_output':0}))
