"""Synthetic long observer cold checks; actual source metadata only."""
import sys,json,hashlib,math,statistics,random,sqlite3,time,shutil
from pathlib import Path
from fractions import Fraction as F
R=Path.home()/'df-fr-autonomous-lane03-observer-long-20261230-private';sys.path.insert(0,str(R));import observer as O
D=R/'long-controls'
N=0
def ck(x):
 global N
 assert x;N+=1
def dig(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def near(a,b):return math.isclose(float(a),float(b),abs_tol=3e-12,rel_tol=2e-10)
stage='pins'
try:
 for p,h in [(R/'observer.py','39a60c42daccf4606331cea277ec0356a46481da141df4ebae6075da2540b61d'),(R/'controls.py','058b9bb38ecb45cc88a7c7b0a899edaa038cc894bd904d32b7b4aa39a63b2560'),(R/'controls-readback.py','263c369f7fa6c60159a4ecbcab4c5df35001899312dbd1feb3e98ea557471638'),(D/'technical-readback.json','1b994d7ddcd68344dbc4ed98aca67d933843e3b71fa9ab54c15cbf9cc2fbfcc9')]:ck(O.h(p)==h)
 ck(not (R/'authorization.json').exists() and not (R/'native-run-private').exists())
 C=O.build_consumer(True);src=O.source_module()
 ck(O.MAX_REFERENCE_BARS==240 and O.MAX_FRESH==191 and O.MAX_LATER==190 and O.MAX_POPULATION==16 and O.MAX_OBSERVATION_SECONDS==12060)
 stage='marker'
 mark=src.read(D/'preheat-marker.private.json');arm=src.read(D/'preheat-armed.private.json')
 ck(len(mark['rows'])==49 and mark['scope']=='EXPOSED_PREHEAT_ONLY_NO_DECISIONS')
 ck(all(a['received']<a['witness']<=mark['startup_cut'] for a in mark['rows']))
 ck(all(a['index']+1==z['index'] and a['seq']<z['seq'] and a['witness']<z['received'] for a,z in zip(mark['rows'],mark['rows'][1:])))
 dbpath=D/'synthetic-long.sqlite'
 q=O.connect(dbpath,'ro')
 try:
  ck(q.execute('PRAGMA integrity_check').fetchall()==[('ok',)])
  ck(not q.execute('PRAGMA foreign_key_check').fetchall())
  rows=q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done,length(state) FROM commits ORDER BY i').fetchall()
 finally:q.close()
 ck(len(rows)==191 and [r[0] for r in rows]==list(range(50,241)))
 ck(all(r[2]<r[3]<r[7]<r[8] for r in rows))
 ck(all(a[1]+1==z[1] and a[4]<z[4] and a[8]<z[2] for a,z in zip(rows,rows[1:])))
 first=json.loads(rows[0][5]);rec=json.loads(rows[0][6]);pa=first['preheat_authority']
 ck(pa==rec['preheat_authority'] and pa['marker_sha256']==arm['marker_sha256']==O.h(D/'preheat-marker.private.json') and pa['arm_sha256']==O.h(D/'preheat-armed.private.json'))
 ck(mark['startup_cut']==pa['startup_cut']<arm['armed_mono_ns']==pa['armed_mono_ns']<pa['durable_arm_completion_mono_ns']<rows[0][2])
 ck(len(first['rows'])==50 and not first['feedback'] and rec['settlement'] is None and first['warmup_source_bind'][:49]==mark['rows'])
 stage='paired_paths'
 arms=('adaptive','fixed','static','random','cash');weights={a:F(0) for a in arms};wealth={a:F(1) for a in arms};turns={a:F(0) for a in arms};peaks={a:F(1) for a in arms};dd={a:F(0) for a in arms};sums={a:F(0) for a in arms}
 scope=first['paired']['scope'];fee=F(str(first['paired']['fee']));locks={};fixed=None;history=0;settled=0;proposals=[];first_full=None
 ck(scope['evidence']=='SYNTHETIC_ONLY')
 for i,idx,rx,sw,seq,state,receipt,w,w_done,sz in rows:
  s=json.loads(state);rec=json.loads(receipt);d=rec['decision'];lock=d['lock'];draft=d['paired_draft']
  ck(s['preheat_authority']==pa and rec['real_orders']==rec['actual_fills']==0)
  ck(len(s['rows'])==i and len(s['population'])<=16)
  if len(s['population'])==16 and first_full is None:first_full=i
  props=d['proposal_attempts'];proposals+=props
  lid=lock['id'];ck(dig({k:v for k,v in lock.items() if k!='id'})==lid and lock['witness'] is None and draft['commit_mono_ns'] is None and draft['first_next_receive_mono_ns'] is None)
  ck(d['mature_feedback']==history and lock['origin']==i and lock['source_receive_mono']==rx and draft['origin']==i and draft['lock_id']==lid and draft['scope']==scope)
  valid=sorted(k for k,v in lock['candidates'].items() if v is not None)
  if i==50 and valid:fixed=valid[0]
  choice=random.Random(dig({'seed':3032,'scope':scope,'origin':i})).choice([None]+valid)
  ck(draft['random_id']==choice and draft['fixed_id']==fixed)
  targets={'adaptive':float(lock['target']),'fixed':None if lock['candidates'].get(fixed) is None else float(lock['candidates'][fixed]),'static':1.,'random':0. if choice is None else float(lock['candidates'][choice]),'cash':0.}
  ck(draft['targets']==targets);locks[i]=(draft,w_done,rx)
  z=rec['settlement']
  if z:
   o=z['origin'];dl,oldw,oldrx=locks[o]
   ck(o==i-2 and z['reference_start']==i-1 and z['reference_end']==i and z['lock_id']==dl['lock_id'] and oldrx<oldw<rows[i-51][2]<rx)
   movement=F(str(s['rows'][-1]['close']))/F(str(s['rows'][-2]['close']))-1
   ck(near(movement,z['movement']))
   pair=z['paired'];ck(pair['all_paired'] and pair['scope']==scope and pair['origin']==o and pair['lock_id']==dl['lock_id'])
   for a in arms:
    target=F(str(dl['targets'][a]));turn=2*abs(target-weights[a]);gross=target*movement;net=(1-fee*turn)*(1+gross)-1
    weights[a]=target*(1+movement)/(1+gross);wealth[a]*=1+net;turns[a]+=turn;peaks[a]=max(peaks[a],wealth[a]);dd[a]=min(dd[a],wealth[a]/peaks[a]-1);sums[a]+=target
    rr0=pair['arms'][a];ck(near(rr0['net'],net) and near(rr0['turn'],turn) and near(rr0['wealth'],wealth[a]) and near(rr0['target'],target))
   history+=sum('net'in z0 for z0 in z['candidate_results'].values());settled+=1
  ck(len(s['feedback'])==history)
 s=json.loads(rows[-1][5]);ck(settled==189 and history==2664 and len(locks)==191 and len(s['paired']['pending'])==2)
 for a in arms:
  v=s['paired']['joint'][a];ck(v['count']==189 and near(v['wealth'],wealth[a]) and near(v['max_drawdown'],dd[a]) and near(v['turnover'],turns[a]) and near(v['risk_sum'],sums[a]))
 stage='resource'
 tech=src.read(D/'technical-readback.json');elapsed=[(x[8]-x[2])/1e6 for x in rows]
 ck(tech['initial_controls_terminal']=='INDEX_ERROR_IN_TEST_GAP_FIXTURE_AFTER_ALL_191_COMMITS')
 ck(tech['fresh_decisions']==191 and tech['closed_reference_intervals']==189 and tech['accepted_candidates']==16 and tech['parent_derived']==14 and tech['candidate_feedback']==history and tech['proposal_attempts']==len(proposals)==78 and tech['population_full_at_local_row']==first_full==100)
 ck(tech['max_state_bytes']==max(x[9] for x in rows)==739217 and tech['native_db_bytes']==dbpath.stat().st_size==71217152)
 ck(near(tech['p95_receive_to_fsync_ms'],round(statistics.quantiles(elapsed,n=20)[-1],3)) and near(tech['max_receive_to_fsync_ms'],round(max(elapsed),3)) and near(tech['median_receive_to_fsync_ms'],round(statistics.median(elapsed),3)))
 ck(shutil.disk_usage('/mnt/d').free>dbpath.stat().st_size*10)
 stage='prior_and_actual_source_metadata_only'
 P=R.parent/'df-fr-autonomous-lane03-observer-r2r1-20261230-private'/'native-run-private'
 oldtech=src.read(P/'technical.json');ck(oldtech['status']=='PASS_LANE03_AUTONOMOUS_REFERENCE_PILOT' and not (P/'terminal-hold.json').exists() and src.read(P/'final-witness.json')=={'status':'FINAL_GUARDED_REFERENCE_PILOT'})
 prior=O.previous(P/'native.sqlite');ck(prior[0]==62 and prior[-1]<time.monotonic_ns())
 oldmark=src.read(P/'preheat-marker.private.json')
 b=src.source_binding();ep=src.service_witness();src.guard(ep,time.monotonic_ns()+5*10**9)
 with sqlite3.connect((src.LANE/'live.sqlite').resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  ck(db.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone()==(b['scope'],b['source']))
  ck(db.execute("SELECT count(*) FROM sessions WHERE state='ACTIVE'").fetchone()==(1,))
  g,sg,last=db.execute("SELECT generation,segment,last_index FROM segments WHERE state='ACTIVE'").fetchone();ck(last>=50)
  ck(not db.execute("SELECT 1 FROM sessions WHERE state='HOLD' LIMIT 1").fetchone() and not db.execute("SELECT 1 FROM segments WHERE state='HOLD' LIMIT 1").fetchone())
  ck(db.execute('SELECT count(*) FROM observations WHERE generation=? AND witness_mono IS NULL',(g,)).fetchone()==(0,))
  # If still same session, latest current source index not behind prior pilot's final source index.
  ck(oldmark['session']!=f'GEN-{g}-SEG-{sg}' or last>=prior[1])
 src.guard(ep,time.monotonic_ns()+5*10**9)
 print(json.dumps({'status':'GO_LONG_OBSERVER_LOCAL_CANDIDATE_ONLY','checks':N,'synthetic_fresh_locks':191,'synthetic_matched_intervals':settled,'paired_arms':5,'pending_unscored':2,'population_limit':16,'population_full_row':first_full,'parent_derived':14,'feedback':history,'db_bytes':dbpath.stat().st_size,'max_state_bytes':max(x[9] for x in rows),'p95_ms_synthetic':tech['p95_receive_to_fsync_ms'],'source_current_segment_ready':True,'prior_pilot_terminal_complete':True,'actual_source_values_read':0,'new_requests':0,'no_auth':True,'actual_efficacy':'NOT_EVALUATED'},sort_keys=True))
except Exception as e:print('HOLD_STAGE',stage,'TYPE',type(e).__name__,'CHECKS',N);sys.exit(1)

