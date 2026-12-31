"""PFR30 closed-cohort local-only projection; no rolling window or C02 access."""
from pathlib import Path
import hashlib,types,os,sys,stat,json,re,contextlib,sqlite3
HERE=Path(__file__).resolve().parent;H=Path.home()
A=H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-private';D=A/'native-run-private'
W=H/'df-fr-resident-observer-pfr-spot-preheat30-20270101-private'
S=H/'df-fr-pfr-spot-preheat-resident-20270101-private-r3'
OLD=H/'df-fr-candidate-descriptive-20270101-r2'
RENDER=H/'df-fr-owner-local-economic-report-20270101-r4/renderer.py'
PROJECT=H/'df-fr-c01-local-aggregate-20270101-r2/projection.py'
SUPP=H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-actual-independent-cold/supplemental-technical.json'
PINS={
 A/'observer.py':'52bfe9681709c30d62301b892ba9af160fb5cd278ee8f27060fc0b9b774dd128',
 A/'source_adapter.py':'3c5d7b739d35b05aa202b16990c26a2906f4ac2dcc53ef6e8e665f41b8b4b4f8',
 A/'cold.py':'d58abc98106e9159176886db25433cebd7be86e3ce2655023c659d3c94d0b1d7',
 S/'combined.py':'14f733f33f3ea3ad72ed3a31833bcc6388a351e7a6fa854a1b3332f712d84ed8',
 OLD/'adapter.py':'e034d7ef582713843667f2c399897317cc5f62976fd190941c3d52697aa41faf',
 OLD/'candidate_summary.py':'b2351ef20f565302ab5905edcdb8f9b1621a88b58a4c30a1cf1a6de4325a0274',
 RENDER:'2d70d75e2ad95cc78bead38a2f44c3d3806447f973b4a1c206a085abafad86cc',
 PROJECT:'a7a6e30de0e4442ff2638c62e7ee05561b9684683cecbe7336f2181111c13be7',
 H/'df-fr-pfr-spot-preheat-observer30-20270101-r3-actual-independent-cold-source/supplemental.py':'a45b05f7452c6cf19ba83171e9af52d405f18236c420099abedafbf832096108'}
def need(v):
 if not v:raise ValueError('HOLD')
def pinned(p):
 need(p.resolve()==p and p.is_file() and not p.is_symlink())
 x=p.read_bytes();need(hashlib.sha256(x).hexdigest()==PINS[p]);return x.decode()
def mod(p,raw=None):
 m=types.ModuleType('pinned_'+p.stem);m.__file__=str(p);exec(compile(pinned(p) if raw is None else raw,str(p),'exec'),m.__dict__);return m
def bounds(raw):
 # Exact immutable old source, only window literals. FIRST remains 50.
 return re.sub(r'\b(191|189|240|239|238|241)\b',lambda m:{'191':'30','189':'28','240':'79','239':'78','238':'77','241':'80'}[m.group()],raw)
def modules():
 for p in PINS:pinned(p)
 need("WS='wss://data-stream.binance.vision:443/stream?streams='" in pinned(S/'combined.py'))
 a=mod(OLD/'adapter.py');a.pins()
 sys.path.insert(0,str(OLD))
 import df_fr_shadow_evidence.analysis as an
 need(Path(an.__file__).resolve()==OLD/'df_fr_shadow_evidence/analysis.py' and an.MAX_DECISIONS==191)
 an.MAX_DECISIONS=30
 c=mod(OLD/'candidate_summary.py',bounds(pinned(OLD/'candidate_summary.py')))
 R=mod(RENDER,bounds(pinned(RENDER)))
 raw=bounds(pinned(PROJECT))
 need(raw.count('disclosed=[] if short else eligible')==1)
 raw=raw.replace('disclosed=[] if short else eligible','disclosed=[]').replace("'WITHHELD_FOR_COHORT_SIGN_PROTECTION' if short else 'ANONYMOUS_LONG_COMPLETE_ONLY'","'WITHHELD_COHORT_ONLY'")
 raw=raw.replace("0<=n<=28","0<=n<=28").replace("'FEW_1_19' if n<20 else 'SOME_20_94' if n<95 else 'MANY_95-28'","'FEW_1_7' if n<8 else 'SOME_8_19' if n<20 else 'MANY_20_28'")
 # Control label bounds are explicit and do not imply 189-period data.
 raw=raw.replace("'FEW_1_19' if n<20 else 'SOME_20_94' if n<95 else 'MANY_95_189'","'FEW_1_7' if n<8 else 'SOME_8_19' if n<20 else 'MANY_20_28'")
 raw=raw.replace('<=378+1e-9','<=56+1e-9')
 P=mod(PROJECT,raw)
 return an,c,R,P
def package(report,state,C,R,P,evidence):
 need(report['status']=='DESCRIPTIVE_COMMON_PREFIX' and report['evidence']==evidence and report['terminal']=='UNKNOWN')
 for k,n in {'witnessed_decisions':30,'mature_intervals':28,'paired_intervals':28,'pending_unscored':2,'unwitnessed_tail':0,'unpaired_mature_tail':0}.items():need(type(report[k])is int and report[k]==n)
 report['candidate_descriptive']=C.summarize(state,report)
 doc={'scope':'DESCRIPTIVE_REFERENCE_ONLY_NO_FINANCIAL_QUALIFICATION','terminal_local_check':'NORMAL_SERVICE_AND_CHILD','prospective_inference':'UNKNOWN','report':report}
 out=P.project(doc,evidence,R)
 need(out['anonymous_long_lifetimes']==[] and out['common_mature_intervals']==28)
 out['scope']='DISTINCT_PFR30_CLOSED_COHORT_REFERENCE_AGGREGATE_ONLY';out['separate_cohorts']='C01_NOT_COMBINED_C02_NOT_EVALUATED'
 return out
def actual():
 need(os.getuid()==1000 and HERE==H/'df-fr-pfr30-local-aggregate-20270101')
 an,C,R,P=modules();O=mod(A/'observer.py');src=O.source_module();module=O.build_consumer(True)
 # Historical auth from immutable source metadata only. No active service
 # witness, no request, no catalog refresh, no actual run or source mutation.
 ad=O.load_adapter();combined,_=ad.modules();b,_=ad.historical_binding(combined)
 O.verify_root(D);O.verify_root(W)
 supp=R.private_input(SUPP)
 need(supp['status']=='PASS_ACTUAL_PFR_30_COLD_REFERENCE_ONLY' and supp['supplemental_checks']==569 and supp['source_rows_matched']==79 and supp['fresh_decision_locks']==30 and supp['fully_paired_intervals']==28 and supp['pending_unscored']==2 and supp['wrapper_normal_exit_verified'] is True)
 terminal=R.private_input(W/'terminal.json');tech=R.private_input(D/'technical.json')
 need(not os.path.lexists(D/'terminal-hold.json') and tech==R.private_input(D/'technical-candidate.json') and R.private_input(D/'final-witness.json')=={'status':'FINAL_GUARDED_REFERENCE_PILOT'})
 need(terminal['status']=='SYSTEMD_STOP_POST_RECEIPT' and terminal['started'] is True and terminal['service_result']=='success' and terminal['exit_code_kind']=='exited' and terminal['exit_status']=='0' and terminal['child_final_present'] is True and terminal['child_technical_present'] is True and terminal['child_hold_present'] is False)
 need(tech['status']=='PASS_PFR_SPOT_LANE00_30_FRESH_REFERENCE_ONLY')
 for k,n in {'decision_locks':30,'settled_reference_intervals':28,'paired_all_arm_prefix':28,'pending_unscored_decisions':2,'paired_arm_count':5,'new_ws':0,'new_get':0,'real_orders':0,'actual_fills':0,'economic_values_output':0,'raw_market_values_output':0}.items():need(type(tech[k])is int and tech[k]==n)
 need(tech['formal_qualification']=='NOT_EVALUATED' and tech['absolute_clock']=='HOLD')
 man=R.private_input(W/'manifest.json');su=R.private_input(W/'submitted.json');st=R.private_input(W/'started.json');ret=R.private_input(W/'submission-return.json')
 need(man['kind']=='ACTUAL_FUTURE' and man['unit']=='df-fr-resident-observer-pfr-spot-preheat30-20270101' and man['candidate']==str(A/'observer.py') and man['runtime_s']==12090 and man['fixture_mode'] is None and man['wrapper_sha256']==O.h(O.WRAPPER))
 need(man['pins']=={**{str(k):v for k,v in O.PINS.items()},str(A/'observer.py'):PINS[A/'observer.py']} and all(Path(k).resolve()==Path(k) and O.h(Path(k))==v for k,v in man['pins'].items()))
 need(su['status']=='SUBMITTED_ONCE' and st['status']=='STARTED_ONCE' and type(su['mono_ns'])is int and type(st['mono_ns'])is int and 0<su['mono_ns']<st['mono_ns'] and ret=={'status':'SYSTEMD_RUN_RETURN','returncode':0})
 marker=R.private_input(D/'preheat-marker.private.json');arm=R.private_input(D/'preheat-armed.private.json')
 marker_bytes=(D/'preheat-marker.private.json').read_bytes();arm_bytes=(D/'preheat-armed.private.json').read_bytes()
 need(marker['scope']=='EXPOSED_PREHEAT_ONLY_NO_DECISIONS' and len(marker['rows'])==49 and marker['source']==b['source'])
 g,sg=map(int,re.fullmatch(r'GEN-(\d+)-SEG-(\d+)',marker['session']).groups())
 O.validate_authorization(O.auth(),marker['epoch'],b,g,sg,PINS[A/'observer.py'],{str(k):v for k,v in O.PINS.items()})
 with contextlib.closing(O.connect(D/'native.sqlite','ro')) as q:
  need(q.execute('PRAGMA query_only').fetchone()==(1,) and q.execute('PRAGMA integrity_check').fetchall()==[('ok',)])
  q.execute('BEGIN')
  rows=q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i LIMIT 31').fetchall()
  need(len(rows)==30 and [x[0] for x in rows]==list(range(50,80)) and all(x[2]<x[3]<x[7]<x[8] for x in rows))
  need(all(x[1]+1==z[1] and x[4]<z[4] and x[8]<z[2] for x,z in zip(rows,rows[1:])))
  state=json.loads(rows[0][5]);pa=state['preheat_authority'];need(st['mono_ns']<pa['startup_cut']<pa['armed_mono_ns']<pa['durable_arm_completion_mono_ns']<rows[0][2])
  seqs=marker['rows']+[dict(index=x[1],seq=x[4],received=x[2],witness=x[3]) for x in rows]
  # Bounded read-only source join for this completed cohort exclusively.
  with contextlib.closing(sqlite3.connect((src.LANE/'live.sqlite').resolve().as_uri()+'?mode=ro',uri=True,timeout=3)) as db:
   db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
   need(db.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone()==(b['scope'],b['source']))
   connected=db.execute('SELECT connected_mono FROM sessions WHERE generation=?',(g,)).fetchone()
   need(connected is not None and marker['epoch']['start_mono_ns']<=connected[0]<marker['startup_cut'])
   rr=db.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN ? AND ? ORDER BY record_index LIMIT 80',(g,sg,seqs[0]['index'],seqs[-1]['index'])).fetchall()
   need(len(rr)==79);ev=[src.check_row(x,b,g,sg,i) for i,x in enumerate(rr,1)];db.rollback()
  for i,(x,z) in enumerate(zip(ev,seqs),1):need(dict(index=x['source_index'],seq=x['seq'],received=x['event']['received_mono_ns'],witness=x['witness'])==z and x['event']['record_index']==i)
  scope=state['paired']['scope'];need(scope['evidence']=='REFERENCE_ONLY' and scope['source']==b['source'] and scope['session']==marker['session'] and scope['cadence_seconds']==60)
  r=an.analyze_window(q,ev,scope=scope,epoch=marker['epoch'],marker_bytes=marker_bytes,arm_bytes=arm_bytes,expected_fee=module.COST,step=module.env['economic']['step'],terminal='NORMAL_VERIFIED',plan=None)
  out=package(r,json.loads(rows[-1][5]),C,R,P,'REFERENCE_ONLY');q.rollback()
 R.save(HERE/'aggregate.private.json',json.dumps(out,allow_nan=False,sort_keys=True)+'\n');need(R.private_input(HERE/'aggregate.private.json')==out)
def main():
 fd=os.dup(1);null=os.open(os.devnull,os.O_WRONLY);os.dup2(null,1);os.dup2(null,2);os.close(null)
 status='HOLD_PFR30_LOCAL_AGGREGATE';rc=1
 try:need(sys.argv[1:]==['--actual']);actual();status='PASS_PFR30_LOCAL_AGGREGATE_ONLY';rc=0
 except BaseException:pass
 with os.fdopen(fd,'w') as f:f.write(json.dumps({'status':status,'economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'new_requests':0,'real_orders':0,'qualification':'NOT_EVALUATED'},sort_keys=True)+'\n')
 return rc
if __name__=='__main__':sys.exit(main())
