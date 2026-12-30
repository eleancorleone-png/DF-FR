"""Long observer synthetic native resource check, no actual source or network."""
import copy,json,os,resource,statistics,time
from pathlib import Path
import observer as O
os.umask(0o077)
R=Path(__file__).resolve().parent;D=R/'long-controls';D.mkdir(mode=0o700)
C=O.build_consumer(False);F=O.source_module();N=O.MAX_REFERENCE_BARS
fixture=C.r3.fixture(3031,N+2)
base=time.monotonic_ns()-1000000
def item(k,rx,w,local=None):
 v=fixture[k-1];i=k if local is None else local
 return {'event':{'source':'fixture:SPOT:LONG','session_id':'GEN-1-SEG-1','record_index':i,'received_mono_ns':rx,'open_ms':(k+1000)*60000,'event_ms':(k+1001)*60000,'open':str(v['open']),'high':str(v['high']),'low':str(v['low']),'close':str(v['close']),'base_qty':str(v['base_qty'])},'source_index':k+1000,'seq':k+500,'witness':w}
def fresh(i):
 a=time.monotonic_ns();b=time.monotonic_ns();return item(i+1,a,b if b>a else time.monotonic_ns(),i)
prior=[item(i,base+i*1000,base+i*1000+10) for i in range(1,51)]
cut=time.monotonic_ns();pre,cursor=O.prepare_preheat({'rows':prior,'offset':1000,'next_source_index':1051},cut)
a=O.durable_preheat(D,pre,cursor,cut,{'boot':'ARTIFICIAL','pid':1,'invocation':'ARTIFICIAL','start_mono_ns':base-1,'fragment':'fixture'},F.store,lambda:None)
tail=fresh(50);warm=O.fresh_bootstrap(pre,tail,a['durable_arm_completion_mono_ns'])
db=D/'synthetic-long.sqlite';O.init_db(db);ticks=[];peak=0;proposals=0;accepted=0;pop_full=None
def measured(v,e,start):
 global peak,proposals,accepted,pop_full
 s=v['state'];r=v['receipt'];d=r['decision']
 if d:
  proposals+=len(d['proposal_attempts']);accepted+=sum(x['accepted'] for x in d['proposal_attempts'])
  if len(s['population'])==O.MAX_POPULATION and pop_full is None:pop_full=e['event']['record_index']
 peak=max(peak,len(O.canon(s)));O.persist(db,e,s,r);ticks.append(time.perf_counter()-start)
t=time.perf_counter();v=O.warmup(C,warm);v['state']['preheat_authority']=copy.deepcopy(a);v['receipt']['preheat_authority']=copy.deepcopy(a);measured(v,tail,t)
for i in range(51,N+1):
 e=fresh(i);t=time.perf_counter();v=O.advance_next(C,db,e);measured(v,e,t)
s=v['state'];paired=C.paired.technical(s['paired'])
q=O.connect(db,'ro')
try:
 z=q.execute('SELECT i,source_receive,source_witness,witness,witness_done FROM commits ORDER BY i').fetchall()
 assert len(z)==O.MAX_FRESH and all(rx<sw<w<wd for _,rx,sw,w,wd in z) and all(x[4]<y[1] for x,y in zip(z,z[1:]))
 assert q.execute('PRAGMA integrity_check').fetchone()==('ok',)
finally:q.close()
assert paired['closed_decisions']==O.MAX_LATER-1
assert paired['pending']==2
assert len(s['rows'])==N and len(s['population'])<=O.MAX_POPULATION
assert len(s['feedback'])>0 and any(p['parent'] for p in s['population'].values())
try:O.advance_next(C,db,fresh(N+1))
except ValueError as e:assert str(e)=='SEGMENT_OR_BOUND'
else:raise AssertionError('MAX_BAR_CAP')
before=O.previous(db)
try:O.advance_next(C,db,fresh(N+2))
except ValueError as e:assert str(e)=='SOURCE_NEXT_OR_LATE_DECISION'
else:raise AssertionError('GAP')
assert O.previous(db)==before
result={'status':'PASS_LONG_MINUTE_OBSERVER_SYNTHETIC_RESOURCE_LIMIT','preheat_rows':49,'fresh_decisions':len(z),'closed_reference_intervals':paired['closed_decisions'],'all_arm_paired_prefix':paired['all_arm_paired_prefix'],'paired_arms':paired['arm_count'],'pending_unscored':paired['pending'],'accepted_candidates':len(s['population']),'parent_derived':sum(x['parent'] is not None for x in s['population'].values()),'candidate_feedback':len(s['feedback']),'proposal_attempts':proposals,'accepted_proposals':accepted,'population_full_at_local_row':pop_full,'max_state_bytes':peak,'native_db_bytes':db.stat().st_size,'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'wall_sec':round(sum(ticks),3),'max_step_ms':round(max(ticks)*1000,3),'median_step_ms':round(statistics.median(ticks)*1000,3),'p95_step_ms':round(statistics.quantiles(ticks,n=20)[-1]*1000,3),'cap_and_gap_reject_without_recompute':True,'actual_source_reads':0,'real_orders':0,'new_get':0,'new_ws':0}
F.store(D,'technical.json',result)
print(json.dumps(result,sort_keys=True))
