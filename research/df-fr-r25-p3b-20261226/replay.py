"""Synthetic logical-time evidence replay; not an authoritative registry."""
import hashlib, importlib.util, json, re
from pathlib import Path
P=Path(__file__).resolve().parent
QPATH=P.parent/'df-fr-r25-p3a-20261226'/'queue.py'
if hashlib.sha256(QPATH.read_bytes()).hexdigest()!='32fc4e44b93aa3358e8c1223770de653aff447fe1ad2522df875f707c614c998':raise ValueError('P3A_SOURCE_PIN')
spec=importlib.util.spec_from_file_location('p3a_queue',QPATH)
Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
FIXTURE_PIN='697d9a7c2a08150859a18656b5f47df54e45b7bf1ca0a80f1aa8eee34e090d26'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def require(v,m):
 if not v:raise ValueError(m)
def epoch(v):return type(v) is int and v>=0
def hex64(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def ledger(raw,pin):
 require(type(raw) is bytes and hex64(pin) and sha(raw)==pin,'LEDGER_PIN')
 def unique(pairs):
  d={}
  for k,v in pairs:
   require(k not in d,'DUPLICATE_JSON_KEY');d[k]=v
  return d
 obj=json.loads(raw,object_pairs_hook=unique)
 require(type(obj) is dict and set(obj)=={'schema','events'} and obj['schema']=='P3B_SYNTHETIC_REVOCATIONS_V1' and type(obj['events']) is list,'LEDGER_SCHEMA')
 seen=set();ids=set();prior=None
 for e in obj['events']:
  require(type(e) is dict and set(e)=={'event_id','source','source_sha256','known_epoch','effective_epoch'},'EVENT_SCHEMA')
  k=e['source'];i=e['event_id']
  require(type(k) is str and k in Q.FILES and type(i) is str and re.fullmatch('[a-z0-9_-]{1,32}',i) is not None,'EVENT_ID')
  require(k not in seen and i not in ids,'DUPLICATE_REVOCATION')
  require(e['source_sha256']==Q.FILES[k][1],'SOURCE_BINDING')
  require(epoch(e['known_epoch']) and epoch(e['effective_epoch']) and e['known_epoch']>=Q.EPOCH[k] and e['effective_epoch']>=Q.EPOCH[k],'EVENT_EPOCH')
  order=(e['known_epoch'],i);require(prior is None or order>prior,'EVENT_ORDER')
  prior=order;seen.add(k);ids.add(i)
 return tuple(obj['events'])
def decide(f,events,request):
 rejected={'action':'REJECT_INVALID_REQUEST','research_only':True,'real_execution_authorized':False}
 if type(request) is not dict or set(request)!={'candidate','grammar','context','epoch','revalidate'}:return rejected
 if not hex64(request['candidate']) or not hex64(request['context']) or type(request['grammar']) is not str or not request['grammar'] or len(request['grammar'])>80 or not epoch(request['epoch']) or type(request['revalidate']) is not bool:return rejected
 at=request['epoch'];known=tuple(e for e in events if e['known_epoch']<=at)
 revoked=tuple(e['source'] for e in known if e['effective_epoch']<=at)
 out=Q.decide(f,**request,revoked=revoked)
 return {'decision':out,'epoch':at,'known_prefix_sha256':sha(canon(known)),'effective_revocations_at_epoch':list(revoked),'research_only':True,'real_execution_authorized':False}
def main():
 import copy
 facts=Q.compile_facts(*[Q.read_verified(k) for k in Q.FILES])
 raw=(P/'synthetic-revocations.json').read_bytes(); events=ledger(raw,FIXTURE_PIN)
 chosen=sorted(facts['dynamic'])[0]; unknown='0'*64;checks=[]
 def check(name,ok):require(ok,name);checks.append(name)
 def req(at=3,context=facts['pack'],candidate=chosen,grammar=facts['grammar'],revalidate=False):return dict(candidate=candidate,grammar=grammar,context=context,epoch=at,revalidate=revalidate)
 def r(**kw):return decide(facts,events,req(**kw))
 def action(out):return out['decision']['action'] if 'decision' in out else out['action']
 # Original P3-A 93 choices at epoch 3; unknown context changed from textual sentinel to valid unrecognized digest.
 baseline=[(i,c,Q.decide(facts,candidate=i,context=c,epoch=3,grammar=facts['grammar'])) for i in sorted(facts['ids']) for c in (facts['fixture'],facts['pack'],unknown)]
 queue=[r(at=3,context=c,candidate=i) for i,c,_ in baseline]
 check('93-baseline-exact',len(queue)==93 and all(y['decision']==x[2] for x,y in zip(baseline,queue)))
 check('no-future-revocation',all(x['effective_revocations_at_epoch']==[] for x in queue))
 cases=[('early',r(at=3),'CONTINUE_RESEARCH_ONLY'),('retroactive-not-known',r(at=4),'CONTINUE_RESEARCH_ONLY'),('retroactive-known',r(at=5),'NEED_REVALIDATION'),('prospective-not-effective',r(at=6,context=facts['fixture']),'REUSE_SCOPED_NEGATIVE'),('prospective-effective',r(at=7,context=facts['fixture']),'NEED_REVALIDATION'),('parent-revoked',r(at=7),'NEED_REVALIDATION'),('unknown-candidate',r(candidate=unknown),'NEED_REVALIDATION'),('unknown-context',r(context=unknown),'NEED_REVALIDATION'),('unknown-grammar',r(grammar='other'),'NEED_REVALIDATION'),('revocation-overrides-explicit-revalidation',r(at=5,revalidate=True),'NEED_REVALIDATION')]
 for name,out,expected in cases:check(name,action(out)==expected and not out['real_execution_authorized'])
 # Removing a not-yet-known future event cannot affect the early result, including visible prefix digest.
 check('no-future-leak',decide(facts,events,req(at=4))==decide(facts,events[:1],req(at=4)))
 malformed=[None,{},dict(req(),candidate=[]),dict(req(),context={}),dict(req(),grammar=None),dict(req(),epoch=True),dict(req(),epoch=-1),dict(req(),revalidate=1),dict(req(),extra='x')]
 for index,x in enumerate(malformed):check(f'malformed-{index}',action(decide(facts,events,x))=='REJECT_INVALID_REQUEST')
 def refuse(name,raw,pin):
  try:ledger(raw,pin)
  except (ValueError,TypeError) as e:check(name,True)
  else:raise AssertionError(name)
 refuse('tamper',raw+b' ',FIXTURE_PIN)
 refuse('duplicate-key',b'{"schema":"x","schema":"y","events":[]}',sha(b'{"schema":"x","schema":"y","events":[]}'))
 base=json.loads(raw)
 for name,change in [('duplicate',lambda x:x['events'].append(copy.deepcopy(x['events'][0]))),('wrong-source-sha',lambda x:x['events'][0].update(source_sha256=unknown)),('unknown-source',lambda x:x['events'][0].update(source='OTHER')),('invalid-epoch',lambda x:x['events'][0].update(known_epoch=True)),('before-qualification',lambda x:x['events'][0].update(effective_epoch=0)),('unordered',lambda x:x['events'].reverse()),('extra-field',lambda x:x['events'][0].update(extra=1))]:
  mutant=copy.deepcopy(base);change(mutant); b=canon(mutant);refuse(name,b,sha(b))
 check('research-only',all(x['research_only'] and not x['real_execution_authorized'] for x in queue))
 print(canon({'status':'PASS_SCOPED_SYNTHETIC_TEMPORAL_REPLAY','checks':checks,'frozen_fixture_sha256':FIXTURE_PIN,'baseline_size':len(queue),'cases':[{'name':n,'actual':out} for n,out,_ in cases],'baseline':queue,'real_execution_authorized':False,'formal_P3':'HOLD','live_registry':'NOT_IMPLEMENTED','time_domain':'SYNTHETIC_LOGICAL_EPOCHS'}).decode())
if __name__=='__main__':main()
