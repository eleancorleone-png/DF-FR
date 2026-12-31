"""Exact bounded closed-cohort adapter; public code and SYNTHETIC author test only.
Economic outputs are private, not financial qualification, never stdout.
"""
from pathlib import Path
import os,sys,stat,json,sqlite3,hashlib,re,importlib.util,contextlib,types
HERE=Path(__file__).resolve().parent
OBS_SHA='515787b03b31d7ce3186843e9f9fadacb21ad28f7050d8d4966488771ca7e1e5'
WRAP_SHA='c97087a4bab038c91534cf7330030ede9abb73d16bd33ecd202e334cb4e54a7a'
PINS={'__init__.py':'4f178b8f3a45c78c93f23c29b2d50ed06087de23ec5cd8f500e1805188eac41a','_faber.py':'77a0ca5cb7907df779dc5b89fef6d849c7af969ddb0171d44a89da98b8cf72f6','_native_fixture.py':'79632dd77025c6f22d653523a5e008c126432e2eed8597fe31b134c306e42d77','_paired.py':'cd58b205b39c3901196ece2a2bbd51b3df68c2ad50258fef5eeea535243b4438','analysis.py':'bd776149bc3d2f3c6151adde254279f6e6640190788645208a423677f275eeb6','test_analysis.py':'30892ee1ff7cff8304cf3e8a0f49d005dc697e5bb46f1a78c42e53739426b628'}
def need(x):
 if not x:raise ValueError("HOLD")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def reg(p):
 s=p.lstat();need(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and not p.is_symlink())
def pins():
 for n,h in PINS.items():
  p=HERE/'df_fr_shadow_evidence'/n;reg(p);need(sha(p)==h)
def candidate_module():
 p=HERE/'candidate_summary.py';reg(p);need(p.resolve()==p)
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_size<=65536)
  with os.fdopen(os.dup(fd),'rb') as f:raw=f.read(65537)
 finally:os.close(fd)
 need(hashlib.sha256(raw).hexdigest()=='b2351ef20f565302ab5905edcdb8f9b1621a88b58a4c30a1cf1a6de4325a0274')
 m=types.ModuleType('_df_fr_fixed_candidate_summary');exec(compile(raw,str(p),'exec'),m.__dict__)
 return m
def private_bytes(p):
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  s=os.fstat(fd);need(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o600 and s.st_size<=16*1024*1024)
  with os.fdopen(os.dup(fd),'rb') as f:return f.read(16*1024*1024+1)
 finally:os.close(fd)
def unique(pairs):
 out={}
 for k,v in pairs:need(k not in out);out[k]=v
 return out
def read(p):return json.loads(private_bytes(p),object_pairs_hook=unique)
def phase_gate(man,submitted,started,returned,code,source_pins):
 # Actual preflight assemble() contract from fixed eb20e176 and exact pinned wrapper.
 expected={str(k):v for k,v in source_pins.items()}
 need(str(code) not in expected and str(Path.home()/'df-fr-resident-observer-wrapper-20261230-synthetic/wrapper.py') not in expected)
 expected[str(code)]=OBS_SHA
 need(type(man)is dict and set(man)=={'kind','unit','candidate','pins','runtime_s','fixture_mode','wrapper_sha256'})
 need(man['kind']=='ACTUAL_FUTURE' and man['unit']=='df-fr-resident-observer-base-spot-r1r2-cohort02-20270101' and man['candidate']==str(code) and man['wrapper_sha256']==WRAP_SHA and man['fixture_mode'] is None and type(man['runtime_s'])is int and man['runtime_s']==12090)
 need(type(man['pins'])is dict and man['pins']==expected)
 for x,tag in ((submitted,'SUBMITTED_ONCE'),(started,'STARTED_ONCE')):
  need(type(x)is dict and set(x)=={'status','mono_ns'} and x['status']==tag and type(x['mono_ns'])is int and x['mono_ns']>0)
 need(submitted['mono_ns']<started['mono_ns'])
 # Wrapper return receipt has no timestamp: its exact phase/tag and int zero
 # prove only the return receipt, not an invented return monotonic clock.
 need(type(returned)is dict and set(returned)=={'status','returncode'} and returned['status']=='SYSTEMD_RUN_RETURN' and type(returned['returncode'])is int and returned['returncode']==0)
def terminal_gate(terminal,tech,tech2,final,hold):
 need(not hold and tech==tech2 and final=={'status':'FINAL_GUARDED_REFERENCE_PILOT'})
 need(terminal['status']=='SYSTEMD_STOP_POST_RECEIPT' and terminal['started'] is True and terminal['service_result']=='success' and terminal['exit_code_kind']=='exited' and terminal['exit_status']=='0')
 need(terminal['child_final_present'] is True and terminal['child_technical_present'] is True and terminal['child_hold_present'] is False)
 need(tech['status']=='PASS_BASE_SPOT_LONG_AUTONOMOUS_REFERENCE_PILOT')
 for k,n in {'decision_locks':191,'settled_reference_intervals':189,'paired_all_arm_prefix':189,'pending_unscored_decisions':2,'paired_arm_count':5,'new_ws':0,'new_get':0,'real_orders':0,'actual_fills':0,'economic_values_output':0,'raw_market_values_output':0}.items():
  need(type(tech[k])is int and tech[k]==n)
 need(tech['formal_qualification']=='NOT_EVALUATED' and tech['absolute_clock']=='HOLD')
def report_gate(r,scope):
 need(r['status']=='DESCRIPTIVE_COMMON_PREFIX' and r['evidence']==scope['evidence'] and r['terminal']=='UNKNOWN')
 for k,n in {'witnessed_decisions':191,'mature_intervals':189,'paired_intervals':189,'pending_unscored':2,'unwitnessed_tail':0,'unpaired_mature_tail':0}.items():need(type(r[k])is int and r[k]==n)
 need(r['uncertainty']['status']=='UNKNOWN' and r['uncertainty']['prospective_replication']=='UNKNOWN')
 need(r['diagnosis']['identifiable_root_cause']=='UNKNOWN' and r['diagnosis']['matching']['market_context_causal_effect']=='UNKNOWN')
def evaluate(q,rows,scope,epoch,marker_bytes,arm_bytes,fee,step):
 from df_fr_shadow_evidence import analyze_window
 import df_fr_shadow_evidence.analysis as checked
 need(Path(checked.__file__).resolve()==HERE/'df_fr_shadow_evidence/analysis.py' and analyze_window is checked.analyze_window and sha(Path(checked.__file__))==PINS['analysis.py'])
 need(len(rows)==240)
 need(q.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and not q.execute('PRAGMA foreign_key_check').fetchall())
 r=analyze_window(q,rows,scope=scope,epoch=epoch,marker_bytes=marker_bytes,arm_bytes=arm_bytes,expected_fee=fee,step=step,terminal='NORMAL_VERIFIED',plan=None)
 report_gate(r,scope);
 summarize=candidate_module().summarize
 # The same read-only transaction already replayed and validated by R1.
 state=json.loads(q.execute('SELECT state FROM commits WHERE i=240').fetchone()[0])
 r['candidate_descriptive']=summarize(state,r)
 return r
# Full descriptive rows exist in memory only; never persist individual report.
def save_private(folder,r):
 p=HERE/'projection.py';reg(p);need(p.resolve()==p and sha(p)=='4d772f032d8cb953626d69ca9c3ea6ffa0e13c59da4df85dd8bf9c4b08e1c68e')
 P=types.ModuleType('_fixed_c02_projection');P.__file__=str(p);exec(compile(p.read_bytes(),str(p),'exec'),P.__dict__)
 P.save_aggregate(folder,r)
def actual():
 need(os.getuid()==1000 and HERE==Path.home()/'df-fr-c02-local-aggregate-20270101-r1')
 pins()
 R=Path.home()/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-private';D=R/'native-run-private'
 W=Path.home()/'df-fr-resident-observer-base-spot-r1r2-cohort02-20270101-private'
 for folder in (R,D,W):need(folder.is_dir() and not folder.is_symlink() and folder.stat().st_uid==os.getuid())
 code=R/'observer.py';reg(code);need(sha(code)==OBS_SHA)
 sys.path.insert(0,str(R));spec=importlib.util.spec_from_file_location('observer',code);O=importlib.util.module_from_spec(spec);spec.loader.exec_module(O)
 a=O.auth();O.verify_root(D);src=O.source_module();m=O.build_consumer(True);b=src.source_binding()
 terminal=read(W/'terminal.json');tech=read(D/'technical.json')
 terminal_gate(terminal,tech,read(D/'technical-candidate.json'),read(D/'final-witness.json'),os.path.lexists(D/'terminal-hold.json'))
 coldroot=Path.home()/'df-fr-base-spot-observer-long-r1r2-cohort02-20270101-terminal-independent-cold'
 reg(coldroot/'technical.json');reg(coldroot/'cold.py')
 need(sha(coldroot/'technical.json')=='b28ea6a637822c3d66f7cc6cf60a09f726966812e26d43f2f6e516cf6a401e25' and sha(coldroot/'cold.py')=='703a691c5bb9dd9de79ce74ae9b1a0cb6ab70f04af620064d61cf0901f910c70')
 cold=read(coldroot/'normalized-c02.private.json');need(type(cold)is dict and set(cold)=={'schema','status','prior_observer_sha256','prior_terminal_sha256','prior_technical_sha256','prior_cut','c01_nonoverlap_verified'} and cold['schema']=='PFR02_B_NORMALIZED_C02_COLD_V1' and cold['status']=='PASS_ACTUAL_C02_COLD_REFERENCE_ONLY' and cold['c01_nonoverlap_verified'] is True and cold['prior_observer_sha256']==OBS_SHA and cold['prior_terminal_sha256']==sha(W/'terminal.json') and cold['prior_technical_sha256']==sha(D/'technical.json'))

 man=read(W/'manifest.json');submitted=read(W/'submitted.json');started=read(W/'started.json');returned=read(W/'submission-return.json')
 phase_gate(man,submitted,started,returned,code,O.PINS)
 need(sha(Path.home()/'df-fr-resident-observer-wrapper-20261230-synthetic/wrapper.py')==WRAP_SHA)
 need(all(Path(k).is_file() and not Path(k).is_symlink() and Path(k).resolve()==Path(k) and sha(Path(k))==v for k,v in man['pins'].items()))
 marker_bytes=private_bytes(D/'preheat-marker.private.json');arm_bytes=private_bytes(D/'preheat-armed.private.json')
 marker=json.loads(marker_bytes,object_pairs_hook=unique);arm=json.loads(arm_bytes,object_pairs_hook=unique)
 # Different source identity from PFR30; no pooling or assertion of statistical
 # independence across simultaneous market windows. Read only local marker and
 # previous safe terminal receipt; never its market/economic results.
 pfr=Path.home()/'df-fr-pfr-spot-preheat-observer30-20270101-r3-private/native-run-private'
 pfrcold=Path.home()/'df-fr-pfr-spot-preheat-observer30-20270101-r3-actual-independent-cold/supplemental-technical.json'
 reg(pfrcold);need(sha(pfrcold)=='57fa044f9cad3463966fd794a86701dedab71bfc9be7ceaaeef7d510fe5dda12')
 need(read(pfrcold)['status']=='PASS_ACTUAL_PFR_30_COLD_REFERENCE_ONLY' and read(pfr/'preheat-marker.private.json')['source']!=marker['source'])

 need(marker['scope']=='EXPOSED_PREHEAT_ONLY_NO_DECISIONS' and len(marker['rows'])==49 and marker['source']==b['source'])
 match=re.fullmatch(r'GEN-(\d+)-SEG-(\d+)',marker['session']);need(match is not None);g,sg=map(int,match.groups())
 O.validate_authorization(a,marker['epoch'],b,g,sg,OBS_SHA,{str(k):v for k,v in O.PINS.items()})
 reg(D/'native.sqlite');reg(src.LANE/'live.sqlite')
 with contextlib.closing(O.connect(D/'native.sqlite','ro')) as q:
  need(q.execute('PRAGMA query_only').fetchone()==(1,));q.execute('BEGIN')
  rows=q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i LIMIT 192').fetchall()
  need(len(rows)==191 and [x[0] for x in rows]==list(range(50,241)) and all(x[2]<x[3]<x[7]<x[8] for x in rows))
  need(all(x[1]+1==z[1] and x[4]<z[4] and x[8]<z[2] for x,z in zip(rows,rows[1:])))
  st0=json.loads(rows[0][5]);pa=st0['preheat_authority']
  need(started['mono_ns']<pa['startup_cut']<pa['armed_mono_ns']<pa['durable_arm_completion_mono_ns']<rows[0][2])
  seqs=marker['rows']+[dict(index=x[1],seq=x[4],received=x[2],witness=x[3]) for x in rows]
  with contextlib.closing(sqlite3.connect((src.LANE/'live.sqlite').resolve().as_uri()+'?mode=ro',uri=True,timeout=3)) as db:
   db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
   need(db.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone()==(b['scope'],b['source']))
   connected=db.execute('SELECT connected_mono FROM sessions WHERE generation=?',(g,)).fetchone()
   need(connected is not None and marker['epoch']['start_mono_ns']<=connected[0]<marker['startup_cut'])
   rr=db.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,bar,envelope,receipt,witness_mono FROM observations WHERE generation=? AND segment=? AND record_index BETWEEN ? AND ? ORDER BY record_index LIMIT 241',(g,sg,seqs[0]['index'],seqs[-1]['index'])).fetchall()
   need(len(rr)==240);ev=[src.check_row(x,b,g,sg,i) for i,x in enumerate(rr,seqs[0]['index'])]
   db.rollback()
  for i,(x,z) in enumerate(zip(ev,seqs),1):need(dict(index=x['source_index'],seq=x['seq'],received=x['event']['received_mono_ns'],witness=x['witness'])==z and x['event']['record_index']==seqs[0]['index']+i-1)
  scope=st0['paired']['scope'];need(scope['evidence']=='REFERENCE_ONLY' and scope['source']==b['source'] and scope['session']==marker['session'] and scope['cadence_seconds']==60)
  need(cold['prior_cut']=={'independent_terminal':'PASS_ACTUAL_C02_COLD_REFERENCE_ONLY','started_once':True,'terminal_success':True,'active':False,'locks':191,'mature':189,'source_identity':b['source'],'last_source_open_ms':ev[-1]['event']['open_ms'],'last_generation':g,'last_source_index':rows[-1][1]})
  r=evaluate(q,ev,scope,marker['epoch'],marker_bytes,arm_bytes,m.COST,m.env['economic']['step'])
  q.rollback()
 save_private(HERE,r)
def main():
 # Suppress dependency and exception output even if an inner function writes to fd 1/2.
 # Restore ONLY a fixed technical receipt, never exception detail or report.
 fd=os.dup(1);null=os.open(os.devnull,os.O_WRONLY);os.dup2(null,1);os.dup2(null,2);os.close(null)
 result={'status':'HOLD_CLOSED_WINDOW_ADAPTER','economic_values_output':0,'raw_values_output':0,'private_hashes_output':0,'new_requests':0,'real_orders':0,'qualification':'NOT_EVALUATED'}
 rc=1
 try:
  need(sys.argv[1:]==['--actual'])
  actual();result.update(status='PASS_C02_LOCAL_AGGREGATE_ONLY',decision_records=191,paired_intervals=189,pending_unscored=2,prospective_inference='UNKNOWN');rc=0
 except BaseException:pass
 # use original duplicated fd, do not restore logs or exception details.
 with os.fdopen(fd,'w') as out:out.write(json.dumps(result,sort_keys=True)+'\n')
 return rc
if __name__=='__main__':sys.exit(main())
