"""Isolated minute Spot-style zero-LLM consumer; no network, no fills.
R3 bar-relative arithmetic is reused, not a claim daily mechanisms transfer.
"""
import ast,copy,hashlib,json,math,random,statistics as st,sys,time
from pathlib import Path
from decimal import Decimal
OLD=Path('/home/northstarlab/df-fr-online-durable-20261230-private')
sys.path.insert(0,str(OLD))
import checkpoint as cp
sys.path.insert(0,'/home/northstarlab/df-fr-paired-shadow-measurement-20261230-synthetic')
import paired
B=cp.bundle()
r3,core,intake,strategy,arrival,online,mutator,controls,sources,desc,kbraw,r3raw,coreraw,straw=B
env,pins,original=core.sourceset(r3,sources,desc)
def need(ok,msg):
 if not ok:raise ValueError(msg)
def dig(x): return cp.dig(x)
COST=strategy.COST
MAX_BARS=88
MAX_POP=8
START=50
SCOPE='MINUTE_SPOT_STYLE_FULL_RISK_OR_CASH_REFERENCE_ONLY'
entries={}
for key,d in original.items():
 v=copy.deepcopy(d);v.update(timeframe_seconds=60,product='SPOT',version='minute_bar_math_candidate.1',scope=SCOPE,original_descriptor=d['identity'])
 v.pop('identity');v['identity']=dig(v);entries[key]=v
eligible={k for k,d in entries.items() if d['kind']=='indicator'}
groups={}
for k,d in entries.items():groups.setdefault(d['unit'],[]).append(k)
kb={v['id']:v for v in json.loads(kbraw)['components']}
need(all(kb[k]['status']=='executable' for k in ('rsi2','supertrend_tv_10_3','conditional_net_mean')),'KNOWLEDGE_PIN')
def seed_generator(rng):
 outer=next(n for n in ast.parse(straw).body if isinstance(n,ast.FunctionDef) and n.name=='run')
 nodes=[n for n in outer.body if isinstance(n,ast.FunctionDef) and n.name in ('term','gate','generate')]
 need(len(nodes)==3,'EXACT_PROPOSAL_SEAM')
 ctx={'r3':r3,'rng':{'adaptive':rng},'eligible':eligible,'entries':entries,'groups':groups,'json':json}
 exec(compile(ast.Module(body=nodes,type_ignores=[]),'pinned-v4-proposal','exec'),ctx)
 return ctx['generate']
def init(event):
 return {'schema':'MINUTE_AUTO_V1','scope':SCOPE,'source':event['source'],'session':event['session_id'],'rows':[],'population':{},'feedback':[],'snapshots':{},'pending':{},'rng':random.Random(3032).getstate(),'book':{},'route':{'weights':[0.,1.],'wealth':1.},'paired':paired.new({'source':event['source'],'session':event['session_id'],'cadence_seconds':60,'product':'SPOT','evidence':'SYNTHETIC_ONLY'},COST,1.,3032),'priority':[],'recipe':0,'suitability':{}}
def event_check(e):
 need(set(e)=={'session_id','record_index','received_mono_ns','open_ms','event_ms','open','high','low','close','base_qty','source','prior_witness'},'EVENT_FIELDS')
 need(type(e['source'])is str and 0<len(e['source'])<=1024 and type(e['session_id'])is str,'SOURCE')
 need(all(type(e[k])is int for k in ('record_index','received_mono_ns','open_ms','event_ms')),'CLOCK_TYPE')
 need(e['open_ms']%60000==0 and e['event_ms']>=e['open_ms']+59999 and e['received_mono_ns']>0,'EVENT_CLOCK')
 v=[]
 for f in ('open','high','low','close','base_qty'):
  need(type(e[f])is str and 0<len(e[f])<=64,'DECIMAL_STRING');x=Decimal(e[f]);need(x.is_finite() and 0<=x<=Decimal('1e15'),'VALUE');v.append(float(x))
 o,h,l,c,q=v;need(0<l<=min(o,c)<=max(o,c)<=h and q>=0,'OHLCV')
 return dict(zip(('open','high','low','close','base_qty'),v))
def tuples(x):return tuple(tuples(y) for y in x) if isinstance(x,(tuple,list)) else x
def bank_features(rows):
 # Exact pinned R3 bank function with externally validated contiguous minute bars.
 return intake.extract_bank(r3raw,r3,rows,env,entries)
def feature_snapshot(rows,bank,priority,recipe):
 # Core exact PCA and correlation selection via minimal in-memory view. Availability
 # uses strictly local monotonic ns; no exchange-vs-local absolute clock inference.
 class View:pass
 x=View();x._eligible=tuple(sorted(eligible));x._features={}
 for i in range(len(rows)):
  x._features[i]={k:{'value':bank[k][i],'available_ms':rows[i]['available_ms']} for k in x._eligible}
 i=len(rows)-1;cur=rows[-1]['available_ms']+1
 cal,status,miss=core.StateSession._select(x,i,cur,{'priority':priority})
 vals={k:bank[k][-1] for k in sorted(eligible)}
 return {'status':status,'recipe':recipe,'raw':vals,'selected':[] if cal is None else cal['columns'],'calibration':cal}
def distance(a,b):
 if a['status']!='VALID' or b['status']!='VALID' or a['recipe']!=b['recipe']:return None
 import numpy as np
 z=[];c=a['calibration']
 for k,mu,sd in zip(c['columns'],c['center'],c['scale']):
  val=b['raw'][k]
  if val is None:return None
  z.append((val-mu)/sd)
 return float(np.linalg.norm(np.array(c['coords'])-np.array(c['basis'])@np.array(z))/math.sqrt(len(c['coords'])))
def candidate_id(scope,expr):
 t,u,n,keys=r3.validate_expression(expr,entries,env['ast']['PRIM']);need(t=='b','BOOL')
 return dig({'scope':scope,'cadence':60,'grammar':'MINUTE_TYPED_R3_V1','ast':expr,'descriptors':[entries[k]['identity'] for k in sorted(keys)]})
def step(book,target,movement):
 # Same native Faber economic step, same exact target/cost convention across arms.
 net,turn,w=env['economic']['step']([float(target),float(not target)],book['weights'],[movement,0.],COST,first=False)
 need(math.isfinite(net) and net>-1 and math.isfinite(book['wealth']*(1+net)),'ECONOMIC_DOMAIN')
 return {'weights':w,'wealth':book['wealth']*(1+net)},{'net':net,'turn':turn,'target':target}
def advance(state,e):
 vals=event_check(e);s=init(e) if state is None else copy.deepcopy(state)
 i=e['record_index'];need(s['schema']=='MINUTE_AUTO_V1' and s['source']==e['source'] and s['session']==e['session_id'] and i==len(s['rows'])+1 and i<=MAX_BARS,'SEGMENT_OR_BOUND')
 rows=s['rows'];prev=rows[-1] if rows else None
 if prev:
  w=e['prior_witness'];need(type(w)is int and prev['available_ms']<w<e['received_mono_ns'] and e['open_ms']==prev['close_ms'] and e['event_ms']>prev['event_ms'],'PREVIOUS_DURABLE_WITNESS_OR_GAP')
  if str(i-1) in s['pending']:
   p=s['pending'][str(i-1)];p['witness']=w
   s['paired'],_=paired.witness_lock(s['paired'],i-1,p['id'],w,e['received_mono_ns'])
 else:need(e['prior_witness'] is None,'FIRST_SEGMENT_WITNESS')
 # local monotonic receipt is only an availability axis; no synthetic wall/event time.
 row={'index':i-1,'close_ms':e['open_ms']+60000,'available_ms':e['received_mono_ns'],'event_ms':e['event_ms'],**vals}
 rows.append(row)
 receipt={'scope':SCOPE,'record_index':i,'session_id':s['session'],'decision':None,'settlement':None,'real_orders':0,'actual_fills':0,'formal_qualification':'NOT_EVALUATED'}
 pop=s['population'];history=s['feedback']
 # Only history from a prior durable writer transaction can drive this decision.
 if i>=START:
  # Strip event metadata: re-use only the already validated computation fields.
  rs=[{k:v for k,v in r.items() if k!='event_ms'} for r in rows]
  bank=bank_features(rs);snap=feature_snapshot(rs,bank,s['priority'],s['recipe'])
  s['snapshots'][str(i)]={'status':snap['status'],'recipe':snap['recipe'],'raw':snap['raw']}
  rng=random.Random();rng.setstate(tuples(s['rng']));generate=seed_generator(rng)
  attempts=[]
  if (i-START)%5==0:
   stats={}
   for cid in pop:
    past=[x for x in history if x['candidate_id']==cid]
    if len(past)>=3:
     local=[x['net'] for x in past if x['target'] and (d:=distance(snap,s['snapshots'][str(x['origin'])])) is not None and d<=2]
     stats[cid]=(len(local)>=3,st.mean(local) if len(local)>=3 else st.mean(x['net'] for x in past))
   parent=max(stats,key=lambda c:(stats[c],c),default=None)
   known={tuple(r3.eval_series(p['ast'],bank,entries,env)) for p in pop.values()}
   anchors=[k for k,f in [('rsi2','momentum'),('tv_supertrend10_3','trend')] if not snap['selected'] or any(entries[x]['family']==f for x in snap['selected'])]
   for slot in range(2):
    expr=generate('adaptive',snap['selected'],pop[parent]['ast'] if parent else None,anchors if slot==0 else [])
    cid=candidate_id({'source':s['source'],'session':s['session']},expr)
    behavior=tuple(r3.eval_series(expr,bank,entries,env));used=r3.validate_expression(expr,entries,env['ast']['PRIM'])[3]
    why='DUPLICATE_OR_UNKNOWN' if cid in pop or behavior in known or behavior[-1] is None else 'BOUNDED_POPULATION' if len(pop)>=MAX_POP else None
    p={'id':cid,'ast':expr,'parent':parent,'origin':i,'knowledge':[k for f,k in [('rsi2','rsi2'),('tv_supertrend10_3','supertrend_tv_10_3')] if f in used],'accepted':why is None,'refusal':why}
    attempts.append(p)
    if why is None:pop[cid]=p;s['book'][cid]={'weights':[0.,1.],'wealth':1.};known.add(behavior)
  signals={cid:r3.eval_series(p['ast'],bank,entries,env)[-1] for cid,p in pop.items()}
  ranks={};changes=[]
  for cid,target in signals.items():
   if target is None:
    v=None
   else:
    past=[x['movement'] for x in history if x['candidate_id']==cid and x['target']==target and (d:=distance(snap,s['snapshots'][str(x['origin'])])) is not None and d<=2]
    v=strategy.estimate(env['economic']['step'],s['route']['weights'],target,past)
   if v is not None and v[0]>0:ranks[cid]=v[0]
   why='UNKNOWN_INSUFFICIENT' if v is None else 'POSITIVE_RANK_HEURISTIC' if v[0]>0 else 'NONPOSITIVE_RANK_HEURISTIC'
   prior=s['suitability'].get(cid,'UNOBSERVED');s['suitability'][cid]=why
   if why!=prior:changes.append({'candidate_id':cid,'from':prior,'to':why,'kind':'REVIVE' if prior not in ('UNOBSERVED','POSITIVE_RANK_HEURISTIC') and why=='POSITIVE_RANK_HEURISTIC' else 'DORMANT' if why!='POSITIVE_RANK_HEURISTIC' and prior in ('UNOBSERVED','POSITIVE_RANK_HEURISTIC') else 'CHANGE'})
  chosen=max(ranks,key=lambda cid:(ranks[cid],cid),default=None)
  target=signals[chosen] if chosen else False
  lock={'origin':i,'source':s['source'],'session':s['session'],'source_receive_mono':e['received_mono_ns'],'selected':chosen,'target':target,'candidates':signals,'cost':COST,'risk':'BINARY_FULL_RISK_OR_CASH_REFERENCE_ONLY','witness':None}
  lock['id']=dig(lock);s['pending'][str(i)]=lock
  s['paired'],draft=paired.prepare_lock(s['paired'],{'scope':s['paired']['scope'],'origin':i,'lock_id':lock['id'],'target':target,'plans':signals,'fee':COST,'cap':1.})
  receipt['decision']={'lock':copy.deepcopy(lock),'paired_draft':draft,'proposal_attempts':attempts,'features_used':len(snap['selected']),'state_status':snap['status'],'mature_feedback':len(history),'suitability_changes':changes}
  s['rng']=rng.getstate()
  # Exact mature-context path only: modest bounded feature promotion based on
  # distinct prior origins, not a forecast or fit to the upcoming interval.
  if (i-START)%12==11 and s['recipe']<2 and snap['status']=='VALID':
   grouped={}
   for x in history:grouped.setdefault(x['origin'],[]).append(x['net'])
   xs=[]
   for k in sorted(eligible-set(snap['selected'])):
    pairs=[(s['snapshots'][str(j)]['raw'][k],st.mean(v)) for j,v in grouped.items() if s['snapshots'][str(j)]['recipe']==s['recipe'] and s['snapshots'][str(j)]['raw'][k] is not None]
    if len(pairs)>=8:
     a,b=zip(*pairs)
     if st.pstdev(a)>1e-12 and st.pstdev(b)>1e-12:xs.append((abs(st.correlation(a,b)),k))
   if xs:
    k=max(xs)[1];s['priority']=[k]+[x for x in s['priority'] if x!=k];s['recipe']+=1;receipt['decision']['state_mutation']={'promoted':k,'effective_next':i+1}
 # Earlier candidate decision only, witnessed before start receipt. Current row
 # is the second future close; use close-to-close research reference, never fill.
 p=s['pending'].pop(str(i-2),None)
 if p:
  start=rows[-2];need(p['witness'] is not None and p['source_receive_mono']<p['witness']<start['available_ms']<e['received_mono_ns'],'LOCK_BEFORE_REFERENCE_START')
  movement=vals['close']/start['close']-1;need(math.isfinite(movement) and movement>-1,'REFERENCE_MOVEMENT')
  results={}
  for cid,t in p['candidates'].items():
   if t is None:continue
   s['book'][cid],q=step(s['book'][cid],t,movement);results[cid]=q
   history.append({'candidate_id':cid,'origin':i-2,'net':q['net'],'target':t,'movement':movement})
  s['route'],ad=step(s['route'],p['target'],movement)
  s['paired'],pair=paired.settle(s['paired'],{'scope':s['paired']['scope'],'origin':i-2,'lock_id':p['id'],'start':i-1,'end':i,'start_receive_mono_ns':start['available_ms'],'end_receive_mono_ns':e['received_mono_ns'],'mature_mono_ns':time.monotonic_ns(),'movement':movement,'adaptive_net':ad['net'],'adaptive_turn':ad['turn'],'fee':COST,'cap':1.},env['economic']['step'])
  receipt['settlement']={'lock_id':p['id'],'origin':i-2,'reference_start':i-1,'reference_end':i,'movement':movement,'candidate_results':results,'paired':pair,'cost':COST,'source':s['source'],'session':s['session'],'durability':'AWAIT_WRITER_POSTCOMMIT_WITNESS'}
 return {'state':s,'receipt':receipt}
