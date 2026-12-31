import bridge,policy,math,copy,time,json
checks=0
def ck(x):
 global checks
 assert x;checks+=1
def reject(fn):
 try:fn()
 except ValueError:ck(True)
 else:raise AssertionError('expected HOLD')
m=bridge.build();base=bridge.build(control=True)
step=m.env['economic']['step']
def sample(xs):return [{'origin':50+i,'movement':x} for i,x in enumerate(xs)]
up=[.01,-.001]*6;down=[.001,-.01]*6
p=policy.forecast(step,[0.,1.],.0001,70,sample(up));q=policy.forecast(step,[0.,1.],.0001,70,sample(down))
ck(p['p_up']==q['p_up']==.5 and p['eligible'] and not q['eligible'])
ck(not policy.forecast(step,[0.,1.],.01,70,sample(up))['eligible'])
ck(policy.forecast(step,[0.,1.],0.,70,sample(up[:11])) is None)
ck(policy.forecast(step,[0.,1.],0.,70,sample([.01]*12)) is None)
ck(policy.score(p,70,.01)['direction_brier']==.25)
reject(lambda:policy.score(p,71,.01))
reject(lambda:policy.forecast(step,[0.,1.],0.,62,sample(up)))
bad=sample(up);bad[-1]['origin']=bad[-2]['origin'];reject(lambda:policy.forecast(step,[0.,1.],0.,70,bad))
# Stable seed fixtures only: exact same source, candidate identities and
# comparator decisions for original and modified rank; actual economics absent.
states=[None,None];nf=ns=0
clock=time.monotonic_ns()-10**9;last=None
for i,r in enumerate(m.r3.fixture(3031,120),1):
 # artificial closed minute; monotonic intervals only for causal order
 rx=clock+i*1000;op=60000*i
 e={'source':'SYNTHETIC-PFR','session_id':'SYNTHETIC-PFR-1','record_index':i,'received_mono_ns':rx,'open_ms':op,'event_ms':op+60000,'prior_witness':last,**{k:str(r[k]) for k in ('open','high','low','close','base_qty')}}
 outputs=[mm.advance(st,e) for mm,st in zip((m,base),states)]
 states=[o['state'] for o in outputs];a,b=[o['receipt'] for o in outputs]
 ck(states[0]['population']==states[1]['population'] and states[0]['feedback']==states[1]['feedback'])
 if i>=50:
  x,y=a['decision'],b['decision'];f=x['lock']['pfr01_forecasts'];nf+=len(f)
  ck(x['lock']['candidates']==y['lock']['candidates'] and x['proposal_attempts']==y['proposal_attempts'])
  ck(all(x['paired_draft']['targets'][k]==y['paired_draft']['targets'][k] for k in ('fixed','static','random','cash')))
  for v in f.values():ck(v['origin']==i and max(v['origins'])<=i-3 and v['uncertainty']=='UNKNOWN_NO_INDEPENDENT_VALIDATION')
  if x['lock']['target']:ck(f[x['lock']['selected']]['eligible'])
  if i>=52:
   z=a['settlement'];scores=z['pfr01_scores'];ns+=len(scores)
   ck(z['reference_start']==i-1 and z['reference_end']==i and all(v['origin']==i-2 for v in scores.values()))
 last=rx+100
ck(states[0]['paired']['closed_count']==69 and len(states[0]['pending'])==2)
# Native supply may not provide enough support; do not fabricate evidence.
print(json.dumps({'status':'PASS_SYNTHETIC_NATIVE_PFR01','checks':checks,'native_fixture_forecasts':nf,'native_fixture_scores':ns,'synthetic_records':120,'actual_reads':0,'actual_run':False,'economic_values_output':0,'formal_qualification':'NOT_EVALUATED','prospective_inference':'UNKNOWN'},sort_keys=True))
