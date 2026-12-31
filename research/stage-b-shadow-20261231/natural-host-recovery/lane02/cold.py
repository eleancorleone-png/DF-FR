"""Read-only local cold checks. No private source values or identities leave process."""
import sys,json,sqlite3,hashlib,math,random,re,time,os
from pathlib import Path
from fractions import Fraction as F
R=Path.home()/'df-fr-shadow-lane02-adapter-fresh-cut-20261230-private'
sys.path.insert(0,str(R));import observer as W;O=W.load()
D=R/'native-run-private'
checks=0
def ck(v):
 global checks
 assert v
 checks+=1
def dig(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def near(x,y):return math.isclose(float(x),float(y),abs_tol=2e-12,rel_tol=2e-10)
def live_observers():
 exact=str(R/'observer.py').encode(); matches=[]
 for p in Path('/proc').iterdir():
  if not p.name.isdigit():continue
  try:
   if p.stat().st_uid!=os.getuid():continue
   args=(p/'cmdline').read_bytes().split(b'\0')
   if exact in args and b'actual' in args:matches.append(p.name)
  except (FileNotFoundError,ProcessLookupError,PermissionError):continue
 return len(matches)
stage='pins'
try:
 ck(O.h(R/'observer.py')=='bd8af13f3f9701e7c94842281367d30b948584e0927f36171557814aff30e574')
 ck(O.h(R/'lane02.py')=='1cfc21dbf8d14c99ed757585447da16c029d49b845391b44a09996efaa84d24d')
 O.auth();O.verify_root(D);src=O.source_module();module=O.build_consumer(True);b=src.source_binding()
 stage='incomplete_terminal_evidence'
 root=Path.home()/'df-fr-resident-observer-r1r2-lane02-20261230-private'
 terminal=json.loads((root/'terminal.json').read_text())
 ck((root/'submitted.json').is_file() and (root/'started.json').is_file())
 ck(terminal['status']=='SYSTEMD_STOP_POST_RECEIPT' and terminal['service_result']=='success' and terminal['exit_code_kind']=='killed' and terminal['exit_status']=='TERM' and terminal['started'] is True)
 ck(not terminal['child_final_present'] and not terminal['child_hold_present'] and not terminal['child_technical_present'])
 ck(live_observers()==0)
 ck(not any((D/f).exists() for f in ('technical.json','technical-candidate.json','final-witness.json','terminal-hold.json')))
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
 ck(len(rows)==47 and [x[0] for x in rows]==list(range(50,97)) and all(x[2]<x[3]<x[7]<x[8] for x in rows))
 ck(all(a[1]+1==z[1] and a[4]<z[4] and a[8]<z[2] for a,z in zip(rows,rows[1:])))
 st0=json.loads(rows[0][5]);re0=json.loads(rows[0][6]);pa=st0['preheat_authority']
 ck(pa==re0['preheat_authority'] and pa['startup_cut']==marker['startup_cut'] and pa['armed_mono_ns']==arm['armed_mono_ns'] and pa['marker_sha256']==arm['marker_sha256']==O.h(D/'preheat-marker.private.json') and pa['arm_sha256']==O.h(D/'preheat-armed.private.json'))
 ck(pa['startup_cut']<pa['armed_mono_ns']<pa['durable_arm_completion_mono_ns']<rows[0][2] and rows[0][1]==marker['cursor']['next_source_index'])
 ck(len(st0['warmup_source_bind'])==50 and st0['warmup_source_bind'][:49]==marker['rows'] and st0['warmup_source_bind'][-1]=={'index':rows[0][1],'seq':rows[0][4],'received':rows[0][2],'witness':rows[0][3]})
 ck(len(st0['rows'])==50 and not st0['feedback'] and re0['settlement'] is None)
 stage='source_receipt_match'
 match=re.fullmatch(r'GEN-(\d+)-SEG-(\d+)',marker['session']);ck(match is not None);g,sg=map(int,match.groups())
 seqs=marker['rows']+[{'index':x[1],'seq':x[4],'received':x[2],'witness':x[3]} for x in rows]
 # Exact original source rows, processed only inside this local program.
 with sqlite3.connect((src.LANE/'live.sqlite').resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  ck(db.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone()==(b['scope'],b['source']))
  connected=db.execute('SELECT connected_mono FROM sessions WHERE generation=?',(g,)).fetchone()
  ck(connected is not None and marker['epoch']['start_mono_ns']<=connected[0]<marker['startup_cut'])
  rr=db.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN ? AND ? ORDER BY record_index',(g,sg,seqs[0]['index'],seqs[-1]['index'])).fetchall()
  ck(len(rr)==96)
  ev=[src.check_row(x,b,g,sg,i) for i,x in enumerate(rr,1)]
  db.rollback()
 for i,(x,z) in enumerate(zip(ev,seqs),1):
  ck({'index':x['source_index'],'seq':x['seq'],'received':x['event']['received_mono_ns'],'witness':x['witness']}==z and x['event']['record_index']==i)
  if i>1:ck(ev[i-2]['event']['open_ms']+60000==x['event']['open_ms'] and ev[i-2]['witness']<x['event']['received_mono_ns'])
 stage='control_arithmetic'
 arms=('adaptive','fixed','static','random','cash');weights={a:F(0) for a in arms};wealth={a:F(1) for a in arms};turns={a:F(0) for a in arms};peaks={a:F(1) for a in arms};dd={a:F(0) for a in arms};sums={a:F(0) for a in arms}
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
   history+=sum('net' in z0 for z0 in z['candidate_results'].values());settled+=1
  ck(len(s['feedback'])==history)
 s=json.loads(rows[-1][5])
 ck(settled==45 and len(locks)==47 and len(s['paired']['pending'])==2)
 ck(2<=len(s['population'])<=16 and all(x['parent'] is None or x['parent'] in s['population'] for x in s['population'].values()))
 for a in arms:
  v=s['paired']['joint'][a];ck(v['count']==45 and near(v['wealth'],wealth[a]) and near(v['max_drawdown'],dd[a]) and near(v['turnover'],turns[a]) and near(v['risk_sum'],sums[a]))
 stage='current_source_state_and_next_row_metadata'
 try:same=src.service_witness()==marker['epoch']
 except Exception:same=False
 with sqlite3.connect((src.LANE/'live.sqlite').resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  oldsession=db.execute('SELECT state FROM sessions WHERE generation=?',(g,)).fetchone()
  oldsegment=db.execute('SELECT state,last_index FROM segments WHERE generation=? AND segment=?',(g,sg)).fetchone()
  active=db.execute("SELECT generation,segment FROM segments WHERE state='ACTIVE'").fetchall()
  nxt=db.execute('SELECT open_ms,received_mono,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index=?',(g,sg,rows[-1][1]+1)).fetchone()
  db.rollback()
 known_states={'ACTIVE','CLOSED','HOLD','GAP','INTERRUPTED'};old_session_state=oldsession[0] if oldsession and oldsession[0] in known_states else 'UNKNOWN'
 old_segment_state=oldsegment[0] if oldsegment and oldsegment[0] in known_states else 'UNKNOWN'
 next_evidence={'same_source_invocation_now':same,'same_active_segment_now':active==[(g,sg)],'prior_session_state_now':old_session_state,'prior_segment_state_now':old_segment_state,'next_exact_source_row_exists_now':nxt is not None,'next_exact_source_contiguous_now':nxt is not None and nxt[0]==ev[-1]['event']['open_ms']+60000,'next_source_rx_after_last_observer_done':nxt is not None and nxt[1]>rows[-1][8],'next_source_witness_present_now':nxt is not None and type(nxt[2])is int and nxt[2]>nxt[1]}
 ck(live_observers()==0)
 ck(not any((D/f).exists() for f in ('technical.json','technical-candidate.json','final-witness.json','terminal-hold.json')))
 print(json.dumps({'status':'PASS_PARTIAL_PREFIX_COLD_INCOMPLETE_TERM','checks':checks,'warmup_rows':49,'source_rows_matched':len(ev),'decision_locks':len(locks),'matched_intervals':settled,'all_arm_paired_prefix':s['paired']['joint']['adaptive']['count'],'paired_arms':5,'pending_unscored':2,'candidate_count':len(s['population']),'parent_derived':sum(x['parent'] is not None for x in s['population'].values()),'candidate_feedback':history,'terminal_stage':'SIGNAL_TERM_NO_CHILD_TERMINAL','exact_failure_cause':'UNKNOWN_TERM_SENDER','process_exit_code':'KILLED_TERM','matching_actual_process_count':0,'terminal_hold_present':False,'final_witness_present':False,'next_source_evidence':next_evidence,'partial_incomplete':True,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'new_requests':0,'qualification':'NOT_EVALUATED'},sort_keys=True))

except Exception as e:
 print('HOLD_COLD_STAGE',stage,'TYPE',type(e).__name__,'CHECKS_COMPLETED',checks);sys.exit(1)

