"""Read-only local cold checks. No private source values or identities leave process."""
import sys,json,sqlite3,hashlib,math,random,re,time
from pathlib import Path
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));import observer as O
MODE=sys.argv[1:]
assert MODE in (['actual'],['synthetic-full'],['synthetic-partial'])
SYNTHETIC=MODE[0].startswith('synthetic-')
R=ROOT/MODE[0] if SYNTHETIC else ROOT;O.R=R;D=R/'native-run-private'
checks=0
def ck(v):
 global checks
 assert v
 checks+=1
def dig(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def near(x,y):return math.isclose(float(x),float(y),abs_tol=2e-12,rel_tol=2e-10)
stage='pins'
try:
 ck(O.h(ROOT/'observer.py')=='52bfe9681709c30d62301b892ba9af160fb5cd278ee8f27060fc0b9b774dd128')
 a=O.auth();O.verify_root(D);src=O.source_module();module=O.build_consumer(not SYNTHETIC)
 if SYNTHETIC:
  src.LANE=R/'lane-000';b={'scope':'ARRIVAL_REFERENCE_LOCAL_SOURCE_ONLY','source':'wss://data-stream.binance.vision:443/stream?streams=pfrpilotfixusdt@kline_1m#lane=PFRPILOTFIXUSDT','identity':{'symbol':'PFRPILOTFIXUSDT'},'lane_index':0}
  src.service_witness=lambda:None;started=None
 else:
  adapter=O.load_adapter();c,_=adapter.modules();b,_=adapter.historical_binding(c);src.service_witness=adapter.service_witness
  W=Path.home()/'df-fr-resident-observer-pfr-spot-preheat30-20270101-private'
  terminal=src.read(W/'terminal.json') if (W/'terminal.json').exists() else None
  man=src.read(W/'manifest.json');submitted=src.read(W/'submitted.json');started=src.read(W/'started.json');returned=src.read(W/'submission-return.json')
  ck(man['candidate']==str(ROOT/'observer.py') and man['fixture_mode'] is None and man['unit']=='df-fr-resident-observer-pfr-spot-preheat30-20270101' and man['runtime_s']==12090)
  ck(man['wrapper_sha256']=='c97087a4bab038c91534cf7330030ede9abb73d16bd33ecd202e334cb4e54a7a' and O.h(O.WRAPPER)==man['wrapper_sha256'])
  ck(man['kind']=='ACTUAL_FUTURE' and man['pins']=={**{str(k):v for k,v in O.PINS.items()},str(ROOT/'observer.py'):O.h(ROOT/'observer.py')} and all(Path(k).is_file() and O.h(Path(k))==v for k,v in man['pins'].items()))
  ck(returned['returncode']==0 and submitted['mono_ns']<=started['mono_ns'])
 stage='terminal'
 tech=src.read(D/'technical.json') if (D/'technical.json').exists() else None
 hold=src.read(D/'terminal-hold.json') if (D/'terminal-hold.json').exists() else None
 child=bool(tech is not None and hold is None and (D/'final-witness.json').exists() and (D/'technical-candidate.json').exists() and src.read(D/'technical-candidate.json')==tech and src.read(D/'final-witness.json')=={'status':'FINAL_GUARDED_REFERENCE_PILOT'})
 wrapper=SYNTHETIC or (terminal is not None and terminal.get('status')=='SYSTEMD_STOP_POST_RECEIPT' and terminal.get('started') is True and terminal.get('service_result')=='success' and terminal.get('exit_code_kind')=='exited' and terminal.get('exit_status')=='0' and terminal.get('child_final_present') is True and terminal.get('child_technical_present') is True and terminal.get('child_hold_present') is False)
 full_verified=bool(child and wrapper)
 if full_verified:
  ck(tech['status']=='PASS_PFR_SPOT_LANE00_30_FRESH_REFERENCE_ONLY' and tech['decision_locks']==30 and tech['settled_reference_intervals']==tech['paired_all_arm_prefix']==28 and tech['pending_unscored_decisions']==2 and tech['paired_arm_count']==5)
  ck(all(tech[k]==0 for k in ('new_ws','new_get','real_orders','actual_fills','economic_values_output','raw_market_values_output')) and tech['formal_qualification']=='NOT_EVALUATED' and tech['absolute_clock']=='HOLD')
 if SYNTHETIC:ck(full_verified==(MODE==['synthetic-full']))
 metrics=(tech or hold or {}).get('witness_wait_metrics','UNKNOWN_NOT_PERSISTED')
 if isinstance(metrics,dict):
  ck(all(type(v)is int and v>=0 for v in metrics.values()))
  ck(metrics.get('pending_witness_rows_resolved',0)<=metrics.get('pending_witness_rows_seen',0)<=metrics.get('pending_witness_polls',0) and metrics.get('after_cut_rows_resolved',0)<=metrics.get('after_cut_rows_seen',0)<=metrics.get('pending_witness_rows_seen',0))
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
 raw_count=len(rows);prefix=[]
 for x in rows:
  if x[7] is None or x[8] is None:break
  prefix.append(x)
 rows=prefix;N=len(rows)
 ck(raw_count-N<=1 and 0<=N<=30 and (not full_verified or raw_count==N==30))
 if not rows:
  print(json.dumps({'status':'HOLD_COLD_NO_COMPLETE_DECISION_PREFIX','durable_locks':0,'committed_tail_unwitnessed':raw_count,'qualification':'NOT_EVALUATED'}));sys.exit(0)
 ck([x[0] for x in rows]==list(range(50,50+N)) and all(x[2]<x[3]<x[7]<x[8] for x in rows))
 ck(all(a[1]+1==z[1] and a[4]<z[4] and a[8]<z[2] for a,z in zip(rows,rows[1:])))
 st0=json.loads(rows[0][5]);re0=json.loads(rows[0][6]);pa=st0['preheat_authority']
 ck(pa==re0['preheat_authority'] and pa['startup_cut']==marker['startup_cut'] and pa['armed_mono_ns']==arm['armed_mono_ns'] and pa['marker_sha256']==arm['marker_sha256']==O.h(D/'preheat-marker.private.json') and pa['arm_sha256']==O.h(D/'preheat-armed.private.json'))
 ck((started is None or started['mono_ns']<pa['startup_cut']) and pa['startup_cut']<pa['armed_mono_ns']<pa['durable_arm_completion_mono_ns']<rows[0][2] and rows[0][1]==marker['cursor']['next_source_index'])
 ck(len(st0['warmup_source_bind'])==50 and st0['warmup_source_bind'][:49]==marker['rows'] and st0['warmup_source_bind'][-1]=={'index':rows[0][1],'seq':rows[0][4],'received':rows[0][2],'witness':rows[0][3]})
 ck(len(st0['rows'])==50 and not st0['feedback'] and re0['settlement'] is None)
 stage='source_receipt_match'
 match=re.fullmatch(r'GEN-(\d+)-SEG-(\d+)',marker['session']);ck(match is not None);g,sg=map(int,match.groups())
 O.validate_authorization(a,marker['epoch'],b,g,sg,O.h(ROOT/'observer.py'),{str(k):v for k,v in O.PINS.items()});ck(True)
 seqs=marker['rows']+[{'index':x[1],'seq':x[4],'received':x[2],'witness':x[3]} for x in rows]
 # Exact original source rows, processed only inside this local program.
 with sqlite3.connect((src.LANE/'live.sqlite').resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  ck(db.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone()==(b['scope'],b['source']))
  connected=db.execute('SELECT connected_mono FROM sessions WHERE generation=?',(g,)).fetchone()
  ck(connected is not None and marker['epoch']['start_mono_ns']<=connected[0]<marker['startup_cut'])
  rr=db.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN ? AND ? ORDER BY record_index',(g,sg,seqs[0]['index'],seqs[-1]['index'])).fetchall()
  ck(len(rr)==49+N)
  ev=[src.check_row(x,b,g,sg,i) for i,x in enumerate(rr,1)]
  db.rollback()
 for i,(x,z) in enumerate(zip(ev,seqs),1):
  ck({'index':x['source_index'],'seq':x['seq'],'received':x['event']['received_mono_ns'],'witness':x['witness']}==z and x['event']['record_index']==i)
  if i>1:ck(ev[i-2]['event']['open_ms']+60000==x['event']['open_ms'] and ev[i-2]['witness']<x['event']['received_mono_ns'])
 stage='control_arithmetic'
 arms=('adaptive','fixed','static','random','cash');weights={a:F(0) for a in arms};wealth={a:F(1) for a in arms};turns={a:F(0) for a in arms};peaks={a:F(1) for a in arms};dd={a:F(0) for a in arms};sums={a:F(0) for a in arms}
 pop={};candidate_book={};candidate_locks={};feedback_seen={};candidate_checks=0
 scope=st0['paired']['scope'];fee=F(str(st0['paired']['fee']));locks={};fixed=None;history=0;settled=0
 ck(scope['evidence']==('SYNTHETIC_ONLY' if SYNTHETIC else 'REFERENCE_ONLY') and scope['source']==b['source'] and scope['session']==marker['session'] and scope['cadence_seconds']==60)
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
 expected=max(0,N-2);pending=min(2,N)
 ck(settled==expected and len(locks)==N and len(s['paired']['pending'])==pending)
 ck(2<=len(s['population'])<=16 and all(x['parent'] is None or x['parent'] in s['population'] for x in s['population'].values()))
 for a in arms:
  v=s['paired']['joint'][a];ck(v['count']==expected and near(v['wealth'],wealth[a]) and near(v['max_drawdown'],dd[a]) and near(v['turnover'],turns[a]) and near(v['risk_sum'],sums[a]))
 ck(history==candidate_checks)
 if full_verified:ck(tech['candidate_count']==len(s['population']) and tech['parent_derived']==sum(x['parent'] is not None for x in s['population'].values()) and tech['candidate_feedback']==history)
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
 print(json.dumps({'status':('PASS_SYNTHETIC_COLD_FULL' if SYNTHETIC and full_verified else 'PASS_SYNTHETIC_COLD_PARTIAL' if SYNTHETIC else 'PASS_INDEPENDENT_PFR_30_FULL_REFERENCE_CLOSE' if full_verified else 'PASS_INDEPENDENT_PFR_PARTIAL_PREFIX_NOT_COMPLETE'),'checks':checks,'warmup_rows':49,'source_rows_matched':len(ev),'decision_locks':len(locks),'matched_intervals':settled,'all_arm_paired_prefix':s['paired']['joint']['adaptive']['count'],'paired_arms':5,'pending_unscored':pending,'committed_tail_unwitnessed':raw_count-N,'candidate_count':len(s['population']),'parent_derived':sum(x['parent'] is not None for x in s['population'].values()),'candidate_feedback':history,'terminal_stage':'RESIDENT_STOP_POST','terminal_category':('SYNTHETIC_NO_WRAPPER' if SYNTHETIC else 'SERVICE_AND_CHILD_NORMAL_EXIT_VERIFIED' if full_verified else 'PARTIAL_OR_UNVERIFIED_TERMINAL'),'pending_wait_metrics':metrics,'candidate_arithmetic_checks':candidate_checks,'diagnosis':'FULL_BOUNDED_REFERENCE_WINDOW_NOT_TRADABILITY' if full_verified else 'PARTIAL_PREFIX_ONLY_NOT_COMPLETED_NOT_TRADABILITY','next_source_evidence':next_evidence,'partial_prefix_only':not full_verified,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'new_requests':0,'qualification':'NOT_EVALUATED'},sort_keys=True))

except Exception as e:
 print('HOLD_COLD_STAGE',stage,'TYPE',type(e).__name__,'CHECKS_COMPLETED',checks);sys.exit(1)

