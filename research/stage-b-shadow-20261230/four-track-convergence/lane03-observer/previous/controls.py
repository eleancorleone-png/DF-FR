"""Observer synthetic disk boundary controls, no live source reads."""
import copy,json,os,time
from pathlib import Path
import observer as O
R=Path(__file__).resolve().parent;D=R/'synthetic-controls';D.mkdir(mode=0o700)
db=D/'reference.sqlite';O.init_db(db);C=O.build_consumer(False)
rows=C.r3.fixture(3031,64)
def item(i,rx,w):
 v=rows[i-1]
 return {'event':{'source':'fixture:SPOT:OBS','session_id':'GEN-1-SEG-1','record_index':i,'received_mono_ns':rx,'open_ms':(i+1000)*60000,'event_ms':(i+1001)*60000,'open':str(v['open']),'high':str(v['high']),'low':str(v['low']),'close':str(v['close']),'base_qty':str(v['base_qty'])},'source_index':i+1000,'seq':i+500,'witness':w}
def fresh(i):
 a=time.monotonic_ns();b=time.monotonic_ns()
 x=item(i+1,a,b if b>a else time.monotonic_ns());x['event']['record_index']=i;return x
base=time.monotonic_ns()-1000000
older=[item(i,base+i*1000,base+i*1000+10) for i in range(1,51)]
cut=time.monotonic_ns();snap={'rows':older,'offset':1000,'next_source_index':1051}
pre,cursor=O.prepare_preheat(snap,cut);tail=fresh(50);warm=O.fresh_bootstrap(pre,tail,cut)
checks=[]
def ck(s,o):
 if not o:raise AssertionError(s)
 checks.append(s)
def ref(s,fn):
 try:fn()
 except ValueError:checks.append(s)
 else:raise AssertionError(s)
ref('actual authorization absent',O.auth)
ck('49 prior rows rebased without changing source identity',len(pre)==49 and pre[0]['source_index']==1002 and pre[-1]['source_index']==1050 and cursor['offset']==1001)
ck('fresh first source receipt strictly after cut',tail['event']['received_mono_ns']>cut and warm[-1]['source_index']==1051)
bad=copy.deepcopy(tail);bad['event']['received_mono_ns']=cut;ref('already exposed first tail refused',lambda:O.fresh_bootstrap(pre,bad,cut))
ref('warmup requires exactly 50',lambda:O.warmup(C,warm[:-1]))
bad=copy.deepcopy(warm);bad[10]['witness']=bad[11]['event']['received_mono_ns'];ref('warmup future witness refused',lambda:O.warmup(C,bad))
v=O.warmup(C,warm);s=v['state'];ck('49 warmup no prior economic feedback',len(s['rows'])==50 and not s['feedback'] and list(s['pending'])==['50'])
ck('warmup witness identity retained',len(s['warmup_source_bind'])==50 and v['receipt']['decision']['lock']['witness'] is None)
O.persist(db,warm[-1],s,v['receipt'])
old=O.previous(db);ck('native postcommit witness readback',old[-1]>warm[-1]['witness'])
ref('duplicate source row refused',lambda:O.advance_next(C,db,warm[-1]))
ref('late decision refused',lambda:O.advance_next(C,db,{**fresh(51),'event':{**fresh(51)['event'],'received_mono_ns':old[-1]-2}}))
ref('skipped row refused',lambda:O.advance_next(C,db,fresh(52)))
# Exercise no-path resumption safely on a cloned synthetic in-memory state.
s2=copy.deepcopy(s);cid=next(iter(s2['population']));s2['pending']['50']['candidates'][cid]=None
e=fresh(51);e['event']['prior_witness']=old[-1];a=C.advance(s2,e['event']);s2=a['state'];w=time.monotonic_ns()
e=fresh(52);e['event']['prior_witness']=w;a=C.advance(s2,e['event']);s2=a['state']
ck('unknown candidate path explicitly incomplete',not s2['book'][cid]['complete'] and a['receipt']['settlement']['candidate_results'][cid]['status']=='UNKNOWN_PATH_TRUNCATED')
w=time.monotonic_ns();e=fresh(53);e['event']['prior_witness']=w;a=C.advance(s2,e['event'])
ck('unknown candidate path never resumes stale book',not a['state']['book'][cid]['complete'] and a['receipt']['settlement']['candidate_results'][cid]['status']=='UNKNOWN_PATH_TRUNCATED')
for i in range(51,63):
 e=fresh(i);v=O.advance_next(C,db,e);O.persist(db,e,v['state'],v['receipt'])
q=O.connect(db,'ro')
try:
 z=q.execute('SELECT i,source_receive,source_witness,witness,witness_done FROM commits ORDER BY i').fetchall()
 ck('13 native rows durable and ordered',len(z)==13 and all(a<b<c<d for _,a,b,c,d in z) and all(a[4]<b[1] for a,b in zip(z,z[1:])))
 ck('integrity',q.execute('PRAGMA integrity_check').fetchone()==('ok',))
finally:q.close()
st=v['state'];tech=C.paired.technical(st['paired'])
ck('11 paired settlements',tech['closed_decisions']==11 and tech['all_arm_paired_prefix']==11)
ck('proposal and real parent children',len(st['population'])>2 and any(x['parent'] is not None for x in st['population'].values()))
ck('reference control only',all(x['target'] in (True,False) for x in st['feedback']))
result={'status':'PASS_LANE03_OBSERVER_SYNTHETIC_BOUNDARY','checks':len(checks),'check_ids':checks,'decision_locks':13,'reference_intervals':11,'paired_arms':tech['arm_count'],'paired_prefix':tech['all_arm_paired_prefix'],'candidate_count':len(st['population']),'parent_derived':sum(x['parent'] is not None for x in st['population'].values()),'candidate_feedback':len(st['feedback']),'actual_source_reads':0,'new_ws':0,'new_get':0,'real_orders':0}
with (D/'technical.json').open('x') as f:json.dump(result,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(result,sort_keys=True))
