import math,statistics as ss,copy
from decimal import Decimal
from collections import Counter,defaultdict
import numpy as np
c=Counter()
def ck(ok,k):assert ok,k;c[k]+=1
def eq(x,y):return math.isclose(x,y,abs_tol=1e-12,rel_tol=1e-12)
DAY=86400000;base=20000*DAY;binding={'source_id':'artificial-online-daily','venue':'SYNTHETIC','instrument':'SYNTHETIC.DAILY','product':'SPOT','timeframe_seconds':86400,'base_unit':'base_qty','boot_id':'ARTIFICIAL_BOOT_2','clock_state':'ARTIFICIAL_SAME_BOOT','source_lock_sha256':'b'*64}
rows=[]
for i,r in enumerate(r3.fixture(3031,84)):
 end=base+(i+1)*DAY;rx=end+9+i%7;mono=(i+1)*DAY*1000000+9000+i%9*100
 rows.append({'index':i,'open_ms':end-DAY,'end_exclusive_ms':end,'received_wall_ms':rx,'commit_wall_ms':rx+3,'received_mono_ns':mono,'commit_mono_ns':mono+200,'closed':True,'ohlc':[str(r[k]) for k in ('open','high','low','close')],'base_qty':str(r['base_qty'])})
def rec(n):return {'schema':intake.SCHEMA,'binding':copy.deepcopy(binding),'rows':copy.deepcopy(rows[:n])}
z=rec(64);session=intake.build_from_receipt(j['r3'],j['core'],j['sources'],j['desc'],z,intake.dig(z),binding);owner=online.Online(arrival,r3,strategy,session,j['strategy'],j['kbraw'],mutator,j['core'])
env,pins=r3.load(j['sources']);entries=r3.catalog(pins,r3.source_descriptors(j['desc']));bank=r3.bank(r3.fixture(3031,84),env,entries);pr=env['ast']['PRIM']
pop={};prev={};locks={};history=[];states={};routeprev=False;wealth=1.;muts=[];suitability={};life=Counter()
def ext(n):
 z=rec(n);owner.extend(intake,j['r3'],j['core'],j['sources'],j['desc'],z,intake.dig(z),binding)
def settle(i,wall,mono):
 global routeprev,wealth
 l=locks[i];r=owner.settle(l,wall,mono)
 ck(r['origin_index']==i and r['mature_wall_ms']==wall and r['mature_mono_ns']==mono and wall>rows[i+2]['commit_wall_ms'] and mono>rows[i+2]['commit_mono_ns'],'later_mature')
 m=float(Decimal(rows[i+2]['ohlc'][3])/Decimal(rows[i+1]['ohlc'][3])-1)
 for x in r['candidate_results']:
  k=x['candidate_id'];t=pop[k]['values'][i];old=prev.get(k,False);turn=2*abs(int(t)-int(old));net=(1-strategy.COST*turn)*(1+int(t)*m)-1;prev[k]=t
  ck(eq(net,x['net']) and eq(turn,x['turn']),'candidate_net')
  history.append({'candidate_id':k,'target':t,'net':net,'origin':i,'wall':wall,'mono':mono,'state':states[i]})
 t=l['target'];turn=2*abs(int(t)-int(routeprev));net=(1-strategy.COST*turn)*(1+int(t)*m)-1;routeprev=t;wealth*=1+net
 ck(eq(net,r['net']) and eq(turn,r['turn']),'route_net')
for i in range(63,80):
 if i>63:ext(i+1)
 w=rows[i];wall=w['commit_wall_ms']+5;mono=w['commit_mono_ns']+50
 if i>=65:settle(i-2,wall-1,mono-1)
 ck(all(e['wall']<wall and e['mono']<mono for e in history),'actual_before_decision')
 got=owner.propose_and_lock(i,wall,mono,wall+1,mono+1);l=got['lock'];locks[i]=l
 cur=owner.route.session._records[i];states[i]=copy.deepcopy(cur)
 ck(l['snapshot_id']==cur['identity'] and owner.route.session.n==i+1 and l['commit_wall_ms']<rows[i+1]['received_wall_ms'] and l['commit_mono_ns']<rows[i+1]['received_mono_ns'],'lock_prefix')
 gen=got['generation']
 if gen:
  seen={tuple(q['values'][:i+1]) for q in pop.values()}
  expected_parent=[]
  for k in pop:
   x=[e for e in history if e['candidate_id']==k]
   if len(x)<3:continue
   cond=[]
   if cur['valid']:
    q=cur['calibration']
    for e in x:
     p=e['state']
     if p['recipe_id']!=cur['recipe_id'] or p['scope']!=cur['scope'] or not p['valid'] or not e['target']:continue
     values=np.array([p['features'][n]['value'] for n in q['columns']],dtype=float)
     if not np.isfinite(values).all():continue
     v=np.array(q['basis'])@((values-np.array(q['center']))/np.array(q['scale']))
     if np.linalg.norm(np.array(q['coords'])-v)/math.sqrt(len(v))<=2:cond.append(e['net'])
   expected_parent.append((len(cond)>=3,ss.mean(cond) if len(cond)>=3 else ss.mean(e['net'] for e in x),k,cond,x))
  best=max(expected_parent,key=lambda x:x[:3],default=None)
  for p in gen['attempts']:
   pid=None if best is None else best[2];ck(p['parent']==pid,'parent_mature_rank')
   if best:
    ck(p['mature_parent_records']==len(best[-1]) and p['parent_evaluation']['active_context_count']==len(best[-2]) and (p['parent_evaluation']['conditional_net_mean'] is None if not best[-2] else eq(p['parent_evaluation']['conditional_net_mean'],ss.mean(best[-2]))),'parent_conditioned_math')
    old=pop[pid]['ast'];ck(p['ast'][1]==old[1] or p['ast'][2]==old[2],'child_structure')
   ident=r3.identity(p['ast'],entries,pr);cid=arrival.dig({'scope':owner.route.scope,'typed_grammar_identity':ident,'expr':p['ast']})
   vals=r3.eval_series(p['ast'],bank,entries,env)
   sig=tuple(vals[:i+1]);reason='DUP_ID' if cid in pop else 'DUP_PREFIX_BEHAVIOR' if sig in seen else 'UNKNOWN_AT_DECISION' if vals[i] is None else None
   ck(cid==p['id'] and p['accepted']==(reason is None) and p['refusal']==reason and p['prefix_length']==len(sig) and p['prefix_behavior_identity']==arrival.dig({'scope':owner.route.scope,'behavior':sig}),'actual_candidate_identity')
   if p['accepted']:pop[cid]={'ast':p['ast'],'values':vals};seen.add(sig)
  if gen['state_mutation']:
   m=gen['state_mutation'];muts.append(m);uses=[e for e in history if e['state']['valid'] and e['state']['recipe_id']==cur['recipe_id']]
   group=defaultdict(list)
   for e in uses:group[e['origin']].append(e['net'])
   ck(m['feedback_count']==len(uses) and m['distinct_mature_origins']==len(group)>=8 and m['effective_index']==i+1,'settled_origin_count')
   scores={}
   for k in owner.route.session.eligible:
    if k in cur['selected_feature_ids']:continue
    pp=[(states[t]['features'][k]['value'],ss.mean(v)) for t,v in sorted(group.items()) if states[t]['features'][k]['value'] is not None]
    if len(pp)<8:continue
    x,y=np.array(pp).T
    if x.std()<=1e-12 or y.std()<=1e-12:continue
    r=float(abs(np.corrcoef(x,y)[0,1]))
    if np.isfinite(r):scores[k]=r
   ck(set(scores)==set(m['scores']) and all(eq(v,m['scores'][k]) for k,v in scores.items()),'settled_mutation_scores')
   ck(m['promoted']==sorted(scores,key=lambda k:(-scores[k],k))[0],'settled_mutation_feature')
 ck(set(l['plans'])==set(pop) and all(l['plans'][k]['signal']==q['values'][i] for k,q in pop.items()),'actual_scoped_signals')
 expected_counts=Counter();expected_changes=[]
 # Score gross from actually mature same-context/same-target candidate paths, independent current projection.
 for cid,p in l['plans'].items():
  vals=[]
  if p['signal'] is not None and cur['valid']:
   q=cur['calibration']
   for e in history:
    old=e['state']
    if e['candidate_id']!=cid or e['target']!=p['signal'] or old['recipe_id']!=cur['recipe_id'] or old['scope']!=cur['scope'] or not old['valid']:continue
    x=np.array([old['features'][k]['value'] for k in q['columns']],dtype=float)
    if not np.isfinite(x).all():continue
    v=np.array(q['basis'])@((x-np.array(q['center']))/np.array(q['scale']))
    if np.linalg.norm(np.array(q['coords'])-v)/math.sqrt(len(v))<=2:
     z=e['origin'];vals.append(float(Decimal(rows[z+2]['ohlc'][3])/Decimal(rows[z+1]['ohlc'][3])-1))
  score=None
  if len(vals)>=3:
   mean=ss.mean(vals) if p['signal'] else 0;se=ss.stdev(vals)/math.sqrt(len(vals)) if p['signal'] else 0;prior=locks[i-1]['target'] if i>63 else False
   fee=-strategy.COST*2*abs(int(prior)-int(p['signal']));score=(1+fee)*(1+mean-se)-1
  reason='INSUFFICIENT_CONTEXT_UNKNOWN' if score is None else 'NONPOSITIVE_RANK_HEURISTIC' if score<=0 else 'POSITIVE_RANK_HEURISTIC'
  ck(p['suitability']==reason and (p['score'] is None and p['mature_context_support'] is None if score is None else eq(score,p['score']) and p['mature_context_support']==len(vals)),'independent_suitability_score')
  expected_counts[reason]+=1;before=suitability.get(cid,'UNOBSERVED');suitability[cid]=reason
  if before!=reason:
   kind='revive' if before not in ('UNOBSERVED','POSITIVE_RANK_HEURISTIC') and reason=='POSITIVE_RANK_HEURISTIC' else 'dormant' if reason!='POSITIVE_RANK_HEURISTIC' and before in ('UNOBSERVED','POSITIVE_RANK_HEURISTIC') else 'suitability_change'
   expected_changes.append({'origin':i,'candidate_id':cid,'kind':kind,'prior_suitability':before,'current_suitability':reason,'mature_context_support':None if score is None else len(vals)});life[kind]+=1
 ck(all(outn==expected_counts[k] for k,outn in got['suitability_counts'].items()) and got['lifecycle']==expected_changes,'suitability_partition_lifecycle')
for i in (80,81):
 ext(i+1);w=rows[i];settle(i-2,w['commit_wall_ms']+5,w['commit_mono_ns']+50)
ck(len(history)==a['candidate_feedback']==76 and len(pop)==a['accepted_candidates']==8 and not owner.route.pending,'budget')
ck(eq(wealth,a['wealth_before_exit']),'wealth')
ck(all(locks[m['effective_index']]['recipe_id']==m['child'] and locks[m['at_index']]['recipe_id']==m['parent'] for m in muts),'mutation_effective_only_future')
print('COLD_ONLINE',sum(c.values()),dict(c),flush=True)
print('SCOPE',len(pop),'risk_locks',sum(l['target'] for l in locks.values()),'wealth',wealth,'mutations',[(m['at_index'],m['distinct_mature_origins'],m['promoted']) for m in muts],flush=True)

# Deterministic distinct typed ASTs, identical available prefix. No new economic scenario or future outcome.
z=rec(64); fresh=intake.build_from_receipt(j['r3'],j['core'],j['sources'],j['desc'],z,intake.dig(z),binding); oo=online.Online(arrival,r3,strategy,fresh,j['strategy'],j['kbraw'],mutator,j['core'])
expr0=['term','b',True];expr1=['and',['term','b',True],['term','b',True]]
ck(r3.identity(expr0,entries,pr)!=r3.identity(expr1,entries,pr),'duplicate_distinct_AST')
seq=iter([expr0,expr1]);oo.generate=lambda *args:next(seq);w=rows[63];g=oo.propose_and_lock(63,w['commit_wall_ms']+5,w['commit_mono_ns']+50,w['commit_wall_ms']+6,w['commit_mono_ns']+51)['generation']
ck(g['attempts'][0]['accepted'] and not g['attempts'][1]['accepted'] and g['attempts'][1]['refusal']=='DUP_PREFIX_BEHAVIOR' and len(oo.population)==1,'duplicate_behavior_refusal')
print('COLD_V3_FINAL',sum(c.values()),dict(c),dict(life),flush=True)
