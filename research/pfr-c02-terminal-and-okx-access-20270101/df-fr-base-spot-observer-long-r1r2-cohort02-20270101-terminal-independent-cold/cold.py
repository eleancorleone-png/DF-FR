"""Read-only local cold checks. No private source values or identities leave process."""
import sys,json,sqlite3,hashlib,math,random,re,time,os,stat,subprocess
from pathlib import Path
from fractions import Fraction as F
R=Path.home()/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-private'
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(R));import observer as O
D=R/'native-run-private'
checks=0
def ck(v):
 global checks
 assert v
 checks+=1
def dig(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def near(x,y):return math.isclose(float(x),float(y),abs_tol=2e-12,rel_tol=2e-10)
stage='pins'
try:
 ck(O.h(R/'observer.py')=='515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5')
 a=O.auth();O.verify_root(D);src=O.source_module();module=O.build_consumer(True);b=src.source_binding()
 stage='terminal'
 W=Path.home()/'df-fr-resident-observer-base-spot-r1r2-cohort02-20270101-private'
 terminal=src.read(W/'terminal.json');tech=src.read(D/'technical.json')
 ck(not (D/'terminal-hold.json').exists() and src.read(D/'technical-candidate.json')==tech and src.read(D/'final-witness.json')=={'status':'FINAL_GUARDED_REFERENCE_PILOT'})
 ck(terminal['status']=='SYSTEMD_STOP_POST_RECEIPT' and terminal['started'] is True and terminal['service_result']=='success' and terminal['exit_code_kind']=='exited' and terminal['exit_status']=='0')
 ck(terminal['child_final_present'] is True and terminal['child_technical_present'] is True and terminal['child_hold_present'] is False)
 ck(tech['status']=='PASS_BASE_SPOT_LONG_AUTONOMOUS_REFERENCE_PILOT' and tech['decision_locks']==191 and tech['settled_reference_intervals']==tech['paired_all_arm_prefix']==189 and tech['pending_unscored_decisions']==2 and tech['paired_arm_count']==5)
 ck(all(tech[k]==0 for k in ('new_ws','new_get','real_orders','actual_fills','economic_values_output','raw_market_values_output')) and tech['formal_qualification']=='NOT_EVALUATED' and tech['absolute_clock']=='HOLD')
 metrics=tech['witness_wait_metrics']
 ck(set(metrics)=={'after_cut_rows_resolved','after_cut_rows_seen','pending_witness_polls','pending_witness_rows_resolved','pending_witness_rows_seen'} and all(type(x)is int and x>=0 for x in metrics.values()))
 ck(metrics['after_cut_rows_resolved']<=metrics['after_cut_rows_seen'] and metrics['pending_witness_rows_resolved']<=metrics['pending_witness_rows_seen']<=metrics['pending_witness_polls'])
 man=src.read(W/'manifest.json');submitted=src.read(W/'submitted.json');started=src.read(W/'started.json');returned=src.read(W/'submission-return.json')
 ck(man['candidate']==str(R/'observer.py') and man['fixture_mode'] is None and man['unit']=='df-fr-resident-observer-base-spot-r1r2-cohort02-20270101' and man['runtime_s']==12090)
 ck(man['wrapper_sha256']=='c97087a4bab038c91534cf7330030ede9abb73d16bd33ecd202e334cb4e54a7a')
 ck(O.h(Path.home()/'df-fr-resident-observer-wrapper-20261230-synthetic/wrapper.py')==man['wrapper_sha256'])
 ck(man['pins'].get(str(R/'observer.py'))==O.h(R/'observer.py') and all(Path(k).is_file() and O.h(Path(k))==v for k,v in man['pins'].items()))
 ck(returned['returncode']==0 and submitted['mono_ns']<=started['mono_ns'])
 status=subprocess.check_output(['systemctl','--user','show',man['unit']+'.service','-p','ActiveState','-p','MainPID'],text=True,timeout=5)
 unit=dict(x.split('=',1) for x in status.splitlines());ck(unit.get('ActiveState')=='inactive' and unit.get('MainPID')=='0')
 stage='marker_db'
 marker=src.read(D/'preheat-marker.private.json');arm=src.read(D/'preheat-armed.private.json')
 ck(marker['scope']=='EXPOSED_PREHEAT_ONLY_NO_DECISIONS' and len(marker['rows'])==49 and marker['source']==b['source'])
 ck(all(x['received']<x['witness']<=marker['startup_cut'] for x in marker['rows']))
 ck(all(a['index']+1==z['index'] and a['seq']<z['seq'] and a['witness']<z['received'] for a,z in zip(marker['rows'],marker['rows'][1:])))
 ck(marker['rows'][-1]['index']+1==marker['cursor']['next_source_index'])
 q=O.connect(D/'native.sqlite','ro')
 try:
  ck(q.execute('PRAGMA integrity_check').fetchall()==[('ok',)])
  ck(not q.execute('PRAGMA foreign_key_check').fetchall())
  rows=q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i').fetchall()
 finally:q.close()
 ck(len(rows)==191 and [x[0] for x in rows]==list(range(50,241)) and all(x[2]<x[3]<x[7]<x[8] for x in rows))
 ck(all(a[1]+1==z[1] and a[4]<z[4] and a[8]<z[2] for a,z in zip(rows,rows[1:])))
 st0=json.loads(rows[0][5]);re0=json.loads(rows[0][6]);pa=st0['preheat_authority']
 ck(pa==re0['preheat_authority'] and pa['startup_cut']==marker['startup_cut'] and pa['armed_mono_ns']==arm['armed_mono_ns'] and pa['marker_sha256']==arm['marker_sha256']==O.h(D/'preheat-marker.private.json') and pa['arm_sha256']==O.h(D/'preheat-armed.private.json'))
 ck(started['mono_ns']<pa['startup_cut']<pa['armed_mono_ns']<pa['durable_arm_completion_mono_ns']<rows[0][2] and rows[0][1]==marker['cursor']['next_source_index'])
 ck(len(st0['warmup_source_bind'])==50 and st0['warmup_source_bind'][:49]==marker['rows'] and st0['warmup_source_bind'][-1]=={'index':rows[0][1],'seq':rows[0][4],'received':rows[0][2],'witness':rows[0][3]})
 ck(len(st0['rows'])==50 and not st0['feedback'] and re0['settlement'] is None)
 stage='source_receipt_match'
 match=re.fullmatch(r'GEN-(\d+)-SEG-(\d+)',marker['session']);ck(match is not None);g,sg=map(int,match.groups())
 O.validate_authorization(a,marker['epoch'],b,g,sg,O.h(R/'observer.py'),{str(k):v for k,v in O.PINS.items()});ck(True)
 seqs=marker['rows']+[{'index':x[1],'seq':x[4],'received':x[2],'witness':x[3]} for x in rows]
 # Exact original source rows, processed only inside this local program.
 with sqlite3.connect((src.LANE/'live.sqlite').resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  ck(db.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone()==(b['scope'],b['source']))
  connected=db.execute('SELECT connected_mono FROM sessions WHERE generation=?',(g,)).fetchone()
  ck(connected is not None and marker['epoch']['start_mono_ns']<=connected[0]<marker['startup_cut'])
  rr=db.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN ? AND ? ORDER BY record_index',(g,sg,seqs[0]['index'],seqs[-1]['index'])).fetchall()
  ck(len(rr)==240)
  ev=[src.check_row(x,b,g,sg,i) for i,x in enumerate(rr,seqs[0]['index'])]
  db.rollback()
 for i,(x,z) in enumerate(zip(ev,seqs),1):
  ck({'index':x['source_index'],'seq':x['seq'],'received':x['event']['received_mono_ns'],'witness':x['witness']}==z and x['event']['record_index']==seqs[0]['index']+i-1)
  if i>1:ck(ev[i-2]['event']['open_ms']+60000==x['event']['open_ms'] and ev[i-2]['witness']<x['event']['received_mono_ns'])
 stage='control_arithmetic'
 arms=('adaptive','fixed','static','random','cash');weights={a:F(0) for a in arms};wealth={a:F(1) for a in arms};turns={a:F(0) for a in arms};peaks={a:F(1) for a in arms};dd={a:F(0) for a in arms};sums={a:F(0) for a in arms}
 pop={};candidate_book={};candidate_locks={};feedback_seen={};candidate_checks=0
 scope=st0['paired']['scope'];fee=F(str(st0['paired']['fee']));locks={};fixed=None;history=0;settled=0
 ck(scope['evidence']=='REFERENCE_ONLY' and scope['source']==b['source'] and scope['session']==marker['session'] and scope['cadence_seconds']==60)
 for x in rows:
  i,idx,rx,sw,seq,state,receipt,w,w_done=x;s=json.loads(state);rec=json.loads(receipt);d=rec['decision'];lock=d['lock'];draft=d['paired_draft']
  ck(s['preheat_authority']==pa and rec['real_orders']==rec['actual_fills']==0 and rec['formal_qualification']=='NOT_EVALUATED')
  comp=rec['observer_compute'];ck(sw<comp['start']<comp['end']<w<w_done)
  ck(len(s['rows'])==i and s['source']==b['source'] and s['session']==marker['session'])
  sr=ev[i-1]['event'];last=s['rows'][-1]
  ck(last['available_ms']==rx and last['close_ms']==sr['open_ms']+60000 and all(near(last[k],F(sr[k])) for k in ('open','high','low','close','base_qty')))
  lid=lock['id'];cp={k:v for k,v in lock.items() if k!='id'}
  ck(dig(cp)==lid and lock['witness'] is None and draft['commit_mono_ns'] is None and draft['first_next_receive_mono_ns'] is None)
  ck(d['mature_feedback']==history and lock['origin']==i and lock['source_receive_mono']==rx and draft['origin']==i and draft['lock_id']==lid and draft['scope']==scope)
  for proposal in d['proposal_attempts']:
   if proposal['accepted']:
    cid=proposal['id'];ck(cid not in pop and proposal['origin']==i and proposal['refusal'] is None and (proposal['parent'] is None or proposal['parent'] in pop))
    ck(module.candidate_id({'source':s['source'],'session':s['session']},proposal['ast'])==cid)
    pop[cid]=proposal;candidate_book[cid]=[F(0),F(1),True]
  ck(s['population']==pop and set(lock['candidates'])==set(pop))
  candidate_locks[i]=lock['candidates']
  valid=sorted(k for k,v in lock['candidates'].items() if v is not None)
  if i==50 and valid:fixed=valid[0]
  choice=random.Random(dig({'seed':3032,'scope':scope,'origin':i})).choice([None]+valid)
  ck(draft['random_id']==choice and draft['fixed_id']==fixed)
  targets={'adaptive':float(lock['target']),'fixed':None if lock['candidates'].get(fixed) is None else float(lock['candidates'][fixed]),'static':1.,'random':0. if choice is None else float(lock['candidates'][choice]),'cash':0.}
  ck(draft['targets']==targets)
  locks[i]=(draft,w_done,rx)
  z=rec['settlement']
  if z:
   o=z['origin'];dl,oldw,oldrx=locks[o]
   ck(o==i-2 and z['reference_start']==i-1 and z['reference_end']==i and z['lock_id']==dl['lock_id'] and oldrx<oldw<rows[i-51][2]<rx)
   movement=F(ev[i-1]['event']['close'])/F(ev[i-2]['event']['close'])-1
   ck(near(movement,z['movement']))
   pair=z['paired'];ck(pair['all_paired'] and pair['scope']==scope and pair['origin']==o and pair['lock_id']==dl['lock_id'])
   for a in arms:
    target=F(str(dl['targets'][a]));turn=2*abs(target-weights[a]);gross=target*movement;net=(1-fee*turn)*(1+gross)-1
    weights[a]=target*(1+movement)/(1+gross);wealth[a]*=1+net;turns[a]+=turn;peaks[a]=max(peaks[a],wealth[a]);dd[a]=min(dd[a],wealth[a]/peaks[a]-1);sums[a]+=target
    rr0=pair['arms'][a];ck(near(rr0['net'],net) and near(rr0['turn'],turn) and near(rr0['wealth'],wealth[a]) and near(rr0['target'],target))
   ck(set(z['candidate_results'])==set(candidate_locks[o]))
   new_feedback={}
   for cid,t in candidate_locks[o].items():
    cw,cwealth,complete=candidate_book[cid];actual=z['candidate_results'][cid]
    if t is None or not complete:
     ck(actual=={'status':'UNKNOWN_PATH_TRUNCATED'})
     candidate_book[cid]=[cw,cwealth,False]
    else:
     target=F(int(t));turn=2*abs(target-cw);gross=target*movement;net=(1-fee*turn)*(1+gross)-1
     neww=target*(1+movement)/(1+gross);newwealth=cwealth*(1+net)
     ck(near(actual['net'],net) and near(actual['turn'],turn) and actual['target']==t)
     candidate_book[cid]=[neww,newwealth,True]
     new_feedback[cid]=(net,t,movement);candidate_checks+=1
   history+=len(new_feedback);settled+=1
   suffix=s['feedback'][-len(new_feedback):] if new_feedback else []
   ck(len(suffix)==len(new_feedback) and {x['candidate_id'] for x in suffix}==set(new_feedback))
   for x0 in suffix:
    n,t,movement0=new_feedback[x0['candidate_id']]
    ck(x0['origin']==o and near(x0['net'],n) and x0['target']==t and near(x0['movement'],movement0))
  ck(set(s['book'])==set(candidate_book))
  for cid,(cw,cwealth,complete) in candidate_book.items():
   actual=s['book'][cid]
   ck(near(actual['weights'][0],cw) and near(actual['weights'][1],1-cw) and near(actual['wealth'],cwealth) and actual['complete'] is complete)

  ck(len(s['feedback'])==history)
 s=json.loads(rows[-1][5])
 ck(settled==189 and len(locks)==191 and len(s['paired']['pending'])==2)
 ck(2<=len(s['population'])<=16 and all(x['parent'] is None or x['parent'] in s['population'] for x in s['population'].values()))
 for a in arms:
  v=s['paired']['joint'][a];ck(v['count']==189 and near(v['wealth'],wealth[a]) and near(v['max_drawdown'],dd[a]) and near(v['turnover'],turns[a]) and near(v['risk_sum'],sums[a]))
 ck(tech['candidate_count']==len(s['population']) and tech['parent_derived']==sum(x['parent'] is not None for x in s['population'].values()) and tech['candidate_feedback']==history==candidate_checks)
 stage='c01_nonoverlap'
 # C01 already independently cold-closed; use exact prior source boundary
 # only, no new data, no source row beyond either completed cohort.
 H=Path.home();old=H/'df-fr-base-spot-observer-long-r1r2-20261231-private';od=old/'native-run-private';ow=H/'df-fr-resident-observer-base-spot-r1r2-20261231-private';op=H/'df-fr-base-spot-observer-long-r1r2-20261231-terminal-independent-cold/technical.json'
 ck(O.h(old/'observer.py')==O.h(R/'observer.py') and O.h(op)=='95e6c9c736a487779b39f4fe5f0f55d140e82dd238e54c3c57315a58ed0dcdac')
 oc=src.read(op);ot=src.read(ow/'terminal.json');om=src.read(od/'preheat-marker.private.json');oa=src.read(old/'authorization.json')
 ck(oc['status']=='PASS_INDEPENDENT_FULL_BASE_SPOT_REFERENCE_CLOSE' and oc['decision_locks']==191 and oc['matched_intervals']==189 and oc['pending_unscored']==2)
 ck(ot['started'] is True and ot['service_result']=='success' and ot['exit_code_kind']=='exited' and ot['exit_status']=='0' and ot['child_hold_present'] is False and not (od/'terminal-hold.json').exists())
 ck(om['source']==marker['source']==b['source'] and om['epoch']==marker['epoch'] and (oa['generation'],oa['segment'])==(g,sg))
 with O.connect(od/'native.sqlite','ro') as q:
  ck(q.execute('SELECT count(*),count(witness_done),min(i),max(i) FROM commits').fetchone()==(191,191,50,240))
  oi,orx,owit,oseq,odone=q.execute('SELECT source_index,source_receive,source_witness,source_seq,witness_done FROM commits ORDER BY i DESC LIMIT 1').fetchone()
 ck(oi<rows[0][1] and oseq<rows[0][4] and orx<owit<odone<marker['startup_cut']<rows[0][2])
 with sqlite3.connect((src.LANE/'live.sqlite').resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  previous_open=db.execute('SELECT open_ms FROM observations WHERE generation=? AND segment=? AND record_index=? AND seq=? AND received_mono=? AND witness_mono=?',(g,sg,oi,oseq,orx,owit)).fetchone();db.rollback()
 ck(previous_open is not None and previous_open[0]<ev[49]['event']['open_ms']<ev[-1]['event']['open_ms'])
 # Private exact normalized receipt required for independent successor gate;
 # never emit source labels/identities/private file digests into stdout.
 stage='normalized_local_receipt'
 cut={'independent_terminal':'PASS_ACTUAL_C02_COLD_REFERENCE_ONLY','started_once':True,'terminal_success':True,'active':False,'locks':191,'mature':189,'source_identity':b['source'],'last_source_open_ms':ev[-1]['event']['open_ms'],'last_generation':g,'last_source_index':rows[-1][1]}
 private={'schema':'PFR02_B_NORMALIZED_C02_COLD_V1','status':'PASS_ACTUAL_C02_COLD_REFERENCE_ONLY','prior_observer_sha256':O.h(R/'observer.py'),'prior_terminal_sha256':O.h(W/'terminal.json'),'prior_technical_sha256':O.h(D/'technical.json'),'prior_cut':cut,'c01_nonoverlap_verified':True}
 O.verify_root(OUT);p=OUT/'normalized-c02.private.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(O.canon(private)+b'\n');f.flush();os.fsync(f.fileno())
 O.sync_dir(OUT);ck(src.read(p)==private)
 print(json.dumps({'status':'PASS_ACTUAL_C02_COLD_REFERENCE_ONLY','checks':checks,'warmup_rows':49,'source_rows_matched':len(ev),'decision_locks':len(locks),'matched_intervals':settled,'all_arm_paired_prefix':s['paired']['joint']['adaptive']['count'],'paired_arms':5,'pending_unscored':2,'candidate_count':len(s['population']),'parent_derived':sum(x['parent'] is not None for x in s['population'].values()),'candidate_feedback':history,'terminal_stage':'RESIDENT_STOP_POST','terminal_category':'SERVICE_AND_CHILD_NORMAL_EXIT_VERIFIED','pending_wait_metrics':metrics,'candidate_arithmetic_checks':candidate_checks,'diagnosis':'FULL_BOUNDED_REFERENCE_WINDOW_NOT_TRADABILITY','c01_nonoverlap_verified':True,'normalized_private_receipt_saved':True,'partial_prefix_only':False,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'new_requests':0,'qualification':'NOT_EVALUATED'},sort_keys=True))

except Exception as e:
 print('HOLD_COLD_STAGE',stage,'TYPE',type(e).__name__,'CHECKS_COMPLETED',checks);sys.exit(1)

