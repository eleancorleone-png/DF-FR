"""Synthetic native persistence plus independent cost and paired clock checks."""
import copy,json,time,math,tempfile,sqlite3
from pathlib import Path
import adapter as A
import diagnostics as D
n=0
def ck(x):
 global n
 if not x:raise AssertionError('CHECK')
 n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
def near(x,y):return math.isclose(x,y,rel_tol=2e-10,abs_tol=2e-12)
def event(r,i,rx):
 return {'source':'PFR02-E01-B-SYNTHETIC','session_id':'PFR02-B-SYNTHETIC-1','record_index':i,'received_mono_ns':rx,'open_ms':60000*i,'event_ms':60000*i+60000,'prior_witness':None,**{k:str(r[k]) for k in ('open','high','low','close','base_qty')}}
def strip(x):
 q=copy.deepcopy(x);q.pop('warmup_source_bind',None);return q
def run(max_bars,rows_count,conservative,equal=False):
 model,O=A.build(conservative,max_bars=max_bars,synthetic_equal_control=equal)
 original=O.build_consumer(False);clock=time.monotonic_ns()-10**9
 rates=model.cfg['fee_multiplier'];arms=A.RATES
 ck(rates[arms[0]]==.0025 and rates[arms[1]]==(.0025 if equal else .0005))
 if not equal:
  w=[0.,1.];moves=[.003]*3
  vals=[model.modules[a].strategy.estimate(model.modules[a].env['economic']['step'],w,True,moves)[0] for a in arms]
  ck(vals[0]<0<vals[1])
 for a,m in model.modules.items():
  net,turn,_=m.env['economic']['step']([1.,0.],[0.,1.],[0.,0.],rates[a],first=False)
  ck(near(net,-2*rates[a]) and turn==2)
 rs=model.r3.fixture(3031,max_bars)
 items=[{'event':event(r,i,clock+i*1000),'source_index':i+10,'seq':i+20,'witness':clock+i*1000+100} for i,r in enumerate(rs[:49],1)]
 cut=items[-1]['witness']+1
 counts={a:0 for a in arms};accepted={a:0 for a in arms};wealth={a:1. for a in arms};last_target={a:0. for a in arms};previous_feedback={a:0 for a in arms};locked={};prior=None;bstate=None
 with tempfile.TemporaryDirectory(dir=Path(__file__).parent,prefix='synthetic-native-') as tp:
  db=Path(tp)/'native.sqlite';O.init_db(db)
  for i,r in enumerate(rs[49:rows_count],50):
   rx=time.monotonic_ns();w=rx+1;item={'event':event(r,i,rx),'source_index':i+10,'seq':i+20,'witness':w}
   while time.monotonic_ns()<=w:pass
   if i==50:
    boot=O.fresh_bootstrap(items,item,cut);out=O.warmup(model,boot);bout=O.warmup(original,boot);bstate=O.obj(O.canon(bout['state']))
   else:
    out=O.advance_next(model,db,item);e=dict(item['event']);e['prior_witness']=prior;bout=original.advance(bstate,e);bstate=O.obj(O.canon(bout['state']))
   state=out['state'];rec=out['receipt']
   ck(O.canon(strip(state['states'][arms[0]]))==O.canon(strip(bstate)))
   ck(rec['decision'][arms[0]]==bout['receipt']['decision'])
   ck((rec['settlement'] is None)==(bout['receipt']['settlement'] is None))
   if i>=52:ck(rec['settlement'][arms[0]]==bout['receipt']['settlement'])
   ck(rec['config']==model.cfg and state['config']==model.cfg)
   locked[i]=copy.deepcopy(rec['decision'])
   for a in arms:
    dec=rec['decision'][a];q=state['states'][a]
    ck(dec['mature_feedback']==previous_feedback[a] and q['paired']['fee']==rates[a])
    ck(dec['lock']['source_receive_mono']==rx and dec['lock']['source']==item['event']['source'] and dec['lock']['origin']==i and dec['lock']['cost']==rates[a])
    prev=counts[a];counts[a]+=len(dec['proposal_attempts']);ck(counts[a]-prev==(2 if (i-50)%5==0 else 0));accepted[a]+=sum(x['accepted'] for x in dec['proposal_attempts'])
    if i>=52:
     s=rec['settlement'][a];old=locked[i-2][a]['lock'];pa=s['paired']['arms']['adaptive'];movement=float(r['close'])/float(rs[i-2]['close'])-1
     turn=2*abs(float(old['target'])-last_target[a]);net=(1-rates[a]*turn)*(1+float(old['target'])*movement)-1;wealth[a]*=1+net;last_target[a]=float(old['target'])
     ck(s['lock_id']==old['id'] and s['origin']==i-2 and near(s['movement'],movement))
     ck(near(pa['net'],net) and near(pa['turn'],turn) and near(pa['wealth'],wealth[a]))
     ck(pa['target']==float(old['target']))
    previous_feedback[a]=len(q['feedback'])
   ck(len(set(counts.values()))==1)
   if equal:
    ck(all(state['states'][a]==state['states'][arms[0]] for a in arms))
    ck(all(rec['decision'][a]==rec['decision'][arms[0]] for a in arms))
   prior=O.persist(db,item,state,rec);row=O.previous(db);ck(row[-2]<row[-1]==prior and row[3]<row[-2])
   ck(O.obj(row[5])==O.obj(O.canon(state)) and O.obj(row[6])==O.obj(O.canon(rec)))
   if i==50:
    bad=copy.deepcopy(state);bad['config']['fee_multiplier'][arms[0]]=0.;e=dict(item['event']);e['record_index']=51;e['prior_witness']=prior
    reject(lambda:model.advance(bad,e))
    m=model.modules[arms[0]];old=m.strategy.COST;m.strategy.COST=0.
    reject(lambda:model.advance(state,e));m.strategy.COST=old
  data=O.previous(db);final=O.obj(data[5]);rep=model.report(final)
  ck(rep['common_adaptive_mature']==rows_count-51 and rep['pending']==2)
  ck(all(near(rep['adaptive_reports'][a]['net_compounded'],wealth[a]-1) for a in arms))
  ck(rep['formal_qualification']=='NOT_EVALUATED' and rep['inference']=='UNKNOWN')
  ck(len(set(counts.values()))==1)
  with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as q:
   allrows=q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i').fetchall()
  parsed=[(*x[:5],O.obj(x[5]),O.obj(x[6]),*x[7:]) for x in allrows]
  diag=D.analyze(parsed);ck(diag['locks']==rows_count-49 and diag['mature_common']==rows_count-51 and diag['pending']==2)
  for a,t in diag['treatments'].items():
   ck(sum(t['proposal_reason_counts'].values())==counts[a])
   ck(t['actual_candidate_participation']['mature_feedback']==len(final['states'][a]['feedback']))
   z=t['actual_candidate_participation']['path_status_partition'];ck(z['complete_mature_count']+z['truncated_mature_prefix_count']+z['no_mature_feedback_count']==t['actual_candidate_participation']['accepted'])
   ck(sum(z['complete_mature_net_status_counts'].values())==z['complete_mature_count'] and sum(z['truncated_mature_prefix_net_status_counts'].values())==z['truncated_mature_prefix_count'])
   ck(near(t['adaptive_path']['net_compounded'],wealth[a]-1))
   ck(t['process_cpu_ns']>0 and t['distinct_horizon_support'].startswith('UNKNOWN'))
   ck(t['exante_selected_realized']['exante_selected_risky_both_positive_and_beats_cash']<=t['exante_selected_realized']['exante_risky_selected'])
  bad=copy.deepcopy(parsed);bad[-1][6]['decision'][arms[0]]['lock']['cost']=0.;reject(lambda:D.analyze(bad))
  bad=copy.deepcopy(parsed);bad[-1][5]['process_cpu_ns'][arms[0]]=-1;reject(lambda:D.analyze(bad))
  bad=copy.deepcopy(parsed);bad[-1][5]['process_cpu_ns'][arms[0]]=0;reject(lambda:D.analyze(bad))
  return {'decision_locks':rows_count-49,'common_mature':rep['common_adaptive_mature'],'pending':rep['pending'],'attempts_per_cost':next(iter(counts.values())),'distinct_cost_feedback_histories':len({O.canon(final['states'][a]['feedback']) for a in arms}),'equal_cost_identity_control':equal}
if __name__=='__main__':
 reject(lambda:A.build(None));reject(lambda:A.build(True));reject(lambda:A.build(5));reject(lambda:A.build(30,max_bars=241))
 # Directed mechanism counterexamples: no forced trades/no invented zero feedback.
 ck(D.describe_path([],pending=2)['status']=='IMMATURE_NO_MATURE_FEEDBACK')
 ck(D.describe_path([],truncated=True)['status']=='TRUNCATED_WITHOUT_MATURE')
 ck(D.describe_path([(1,False,0.,0.)])['zero_mechanism']=='CASH_NO_KNOWN_RISK_SIGNAL')
 ck(D.describe_path([(1,False,0.,0.)],known_risk_signals=1)['zero_mechanism']=='CASH_DESPITE_KNOWN_RISK_SIGNAL')
 ck(D.describe_path([(1,True,0.,2.)])['zero_mechanism']=='ALL_INTERVAL_NET_EXACT_ZERO_RISK_PATH')
 ck(D.describe_path([(1,True,1.,2.),(2,True,-.5,0.)])['zero_mechanism']=='OFFSET_NONZERO_INTERVAL_RETURNS')
 ck(D.describe_path([(1,True,-.01,2.)])['net_status']=='NEGATIVE')
 ck(D.describe_path([(1,True,1e-13,2.)])['net_status']=='NUMERICAL_BOUNDARY_NOT_EXACT_ZERO')
 h=D.describe_path([(1,True,.1,2.),(2,True,.1,0.),(3,False,0.,2.),(4,True,.1,2.)])
 ck(h['holding_runs']==[{'intervals':2,'right_censored':False},{'intervals':1,'right_censored':True}] and h['switches']==3 and h['traded_risk_notional']==3.)
 v=D.diversity({'a':{'ast':['a']},'b':{'ast':['b']},'c':{'ast':['c']}},{'a':{1:True},'b':{1:True},'c':{2:False}})
 ck(v['unique_expression_structures']==3 and v['known_behavior_pair_equal']==1 and v['behavior_pair_no_known_overlap']==2)
 reject(lambda:D.describe_path([(1,True,.01,0.)]))
 ck(D.risk_availability({}, {})==([],False,False,True,False))
 ck(D.risk_availability({'c':True},{'c':{'complete':False}})==([],False,False,False,True))
 ck(D.risk_availability({'c':False},{})==([],False,True,False,False))
 ck(D.risk_availability({'c':None},{})==([],True,False,False,False))
 z=D.path_status_partition([D.describe_path([(1,True,.1,2.)]),D.describe_path([(1,True,-.1,2.)],truncated=True),D.describe_path([],pending=2),D.describe_path([],truncated=True),D.describe_path([(1,False,0.,0.)]),D.describe_path([(1,True,1e-13,2.)])])
 ck(z['complete_mature_count']==3 and z['complete_mature_net_status_counts']['POSITIVE']==1 and z['complete_mature_net_status_counts']['EXACT_ZERO']==1 and z['complete_mature_net_status_counts']['NUMERICAL_BOUNDARY_NOT_EXACT_ZERO']==1 and z['complete_mature_net_status_counts']['NEGATIVE']==0)
 ck(z['truncated_mature_prefix_count']==1 and z['truncated_mature_prefix_net_status_counts']['NEGATIVE']==1 and z['no_mature_feedback_count']==2 and z['no_mature_truncated_count']==1 and z['no_mature_immature_count']==1)
 result={'partial_5':run(240,54,30),'full_191':run(240,240,30),'equal_cost_30':run(240,79,50,True)}
 print(json.dumps({'status':'PASS_PFR02_E01_B_SYNTHETIC_NATIVE_ONLY','checks':n,'cases':result,'actual_requests':0,'actual_reads':0,'economic_values_output':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED'},sort_keys=True))
