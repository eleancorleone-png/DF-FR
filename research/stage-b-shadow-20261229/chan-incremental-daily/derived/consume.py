"""One derived Chan observation from a prior actually committed daily source.
No GET, no source service changes, no economic scoring; separate later decision.
"""
import sys,json,time,os,hashlib,importlib.util,datetime as D
from pathlib import Path
from fractions import Fraction as F
R=Path(__file__).resolve().parent;P=R.parent
CROOT=Path.home()/'df-fr-daily-arrival-consumer-20261229-private'
T=CROOT/'timer-candidate-r1'
sys.path.insert(0,str(CROOT));import consumer as C
sys.path.insert(0,str(P));import incremental as I
spec=importlib.util.spec_from_file_location('locked_first_day',T/'daily-once.py');src=importlib.util.module_from_spec(spec);spec.loader.exec_module(src)
START=src.END+360000;STOP=src.END+600000
def need(x,m):
 if not x:raise ValueError(m)
def derive(chan,initial,record,commit,row,boot,wall,now,prior_exists):
 # Original acquisition committed a first target-only observation; we make our own later target.
 need(not prior_exists,'DUPLICATE_DERIVED_OBSERVATION')
 need(type(wall)is int and START<=wall<STOP,'DERIVATION_WINDOW_EXPIRED')
 need(boot==initial['session'],'BOOT_CHANGED_HOLD')
 need(chan['scope']=='EXPOSED_PREHEAT_ONLY' and chan['observation_count']==0 and chan['state']['count']==60,'CHAN_PREHEAT')
 b=chan['source_binding'];need(initial['index']==0 and initial['decision'] is None and initial['state']['warmup_count']==60,'ORIGINAL_PREHEAT')
 need(all(initial['state']['binding'][k]==b[k]==row[k] for k in ('source_id','symbol','timeframe_seconds')),'SOURCE_MISMATCH')
 need(row['open_ms']==chan['last_open_ms']+C.DAY==src.OPEN and row['end_exclusive_ms']==src.END and row['closed'] is True,'EXPECTED_CONTIGUOUS_DAY')
 rx=row['received_mono_ns'];need(type(rx)is int and initial['start_mono_ns']<rx==record['received_mono_ns']<commit['post_fsync_mono_ns']<now,'DERIVED_RECEIPT_ORDER')
 need(commit['index']==1 and record['new']['index']==1 and record['reference_account_intervals']==0 and record['real_orders']==0 and record['virtual_fills'] is False,'FIRST_TARGET_ONLY')
 expected,n=C.step(initial,row,boot,rx,initial['start_mono_ns'])
 need(n==0 and expected==record['new'],'ORIGINAL_STATE_AND_RAW_PARITY')
 st,event=I.step(chan['state'],list(map(float,row['ohlc'])))
 need(st['count']==61,'NEW_STATE_COUNT')
 ids=chan['candidate_ids'];need(len(ids)==2 and len(set(ids))==2,'CANDIDATE_IDENTITY')
 return {'scope':'LATER_DERIVED_ARRIVAL_TARGET_ONLY','state':st,'observation_count':1,'source_index':1,'source_receive_mono_ns':rx,'source_commit_mono_ns':commit['post_fsync_mono_ns'],'decision_mono_ns':now,'decision_wall_ms':wall,'targets':[{'candidate_id':ids[0],'target':str(F(st['raw_pivot'],4))},{'candidate_id':ids[1],'target':str(F(st['sealed'],4))}],'sealed_event':event,'economic_scoring':False,'reference_intervals':0,'real_orders':0,'virtual_fills':False,'absolute_clock':'HOLD'}
def actual():
 os.umask(0o077)
 lock=C.read(R/'lock.json');need(C.read(R/'authorization.json')=={'scope':'ONE_DERIVED_FIRST_DAILY_OBSERVATION_ONLY','lock_sha256':C.sha(R/'lock.json')},'AUTH')
 for f,h in lock['public_files'].items():need(C.sha(R/f)==h,'LOCK')
 need(C.sha(T/'lock.json')=='29f41229ad3e2e9b55c75827692ce6c9d58b7419478a4cd6f334fc306625f346','SOURCE_TIMER_LOCK')
 need(C.sha(T/'daily-once.py')=='a85d5174fa936931a01c3b2d41190967ef86886b498b621ad730f353af0a81c9','SOURCE_CODE')
 tl=C.read(T/'technical.json');need(tl['status']=='PASS_FIRST_DAILY_OBSERVATION_TARGET_ONLY' and tl['requests']==1 and tl['observations']==1 and tl['reference_intervals']==0 and tl['real_orders']==0,'SOURCE_ACTUAL_FIRST_REQUIRED')
 need(C.read(T/'authorization.json')=={'scope':'ONE_FIXED_FUTURE_DAILY_OBSERVATION_ONLY','lock_sha256':C.sha(T/'lock.json')} and (T/'attempt-reservation.json').is_file(),'SOURCE_AUTH')
 need(C.sha(P/'incremental.py')=='a0b53ca5ea1639bf680d13b7e7a84a17223a7c021fc92f454c62e48eb897ee48','CHAN_CODE')
 need(C.sha(P/'warmup-technical.json')=='018e5ec691f35a5605e2deef2ce75e55dbaebde26637799ad789a98703d0899b','CHAN_PREHEAT_TECH')
 private_lock=C.read(R/'private-lock.json');need(C.sha(P/'chan-state.private.json')==private_lock['chan_state_sha256'] and C.sha(CROOT/'initial.private.json')==private_lock['source_initial_sha256'],'PRIVATE_BINDING_CHANGED')
 chan=C.read(P/'chan-state.private.json');initial=C.read(CROOT/'initial.private.json')
 need(C.sha(src.P/'daily-klines.private.json')==chan['origin_preheat_sha256'] and C.sha(src.P/'warmup-state.private.json')==chan['origin_state_sha256'],'CHAN_ORIGIN_CHANGED')
 need(len(list(CROOT.glob('record-*.private.json')))==len(list(CROOT.glob('commit-*.private.json')))==1,'SOURCE_ALREADY_ADVANCED_OR_INCOMPLETE')
 record=C.read(CROOT/'record-000001.private.json');commit=C.read(CROOT/'commit-000001.private.json')
 rawp=T/'day.private.json';need(rawp.is_file() and not rawp.is_symlink() and (rawp.stat().st_mode&0o777)==0o600,'SOURCE_PRIVATE_IO')
 row=src.parse_row(rawp.read_bytes(),chan['source_binding'],record['received_mono_ns'])
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 prior=any((R/name).exists() for name in ('attempt-reservation.json','decision.private.json','decision-commit.private.json','technical.json'))
 # Reserve only after validation. A subsequent failure cannot retry.
 wall=time.time_ns()//1000000;now=time.monotonic_ns()
 result=derive(chan,initial,record,commit,row,boot,wall,now,prior)
 C.store(R/'attempt-reservation.json',{'scope':'ONE_DERIVED_FIRST_DAILY_OBSERVATION_ONLY','new_get':0})
 # Actual decision timestamp is sampled after derivation, before fsync; it must not be backdated.
 wall2=time.time_ns()//1000000;mono2=time.monotonic_ns()
 need(START<=wall2<STOP and wall2>=wall and mono2>=now,'DERIVATION_WINDOW_EXPIRED')
 result['decision_mono_ns']=mono2;result['decision_wall_ms']=wall2
 C.store(R/'decision.private.json',result)
 after=time.monotonic_ns();need(after>mono2 and START<=time.time_ns()//1000000<STOP,'POST_FSYNC_WITNESS')
 C.store(R/'decision-commit.private.json',{'decision_committed_mono_ns':after,'source_index':1})
 out={'status':'PASS_LATER_DERIVED_TWO_TARGETS_ONLY','derived_observations':1,'candidate_count':2,'source_observation_reused':True,'decision_after_original_commit':True,'decision_fsync_witness':True,'reference_intervals':0,'economic_scoring':False,'new_get':0,'real_orders':0,'virtual_fills':False,'absolute_clock':'HOLD','source_values_output':0,'signal_values_output':0,'data_hashes_output':0}
 C.store(R/'technical.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:need(sys.argv[1]=='actual','MODE');actual()
 except Exception:print(json.dumps({'status':'HOLD_DERIVED_CONTRACT_NO_RETRY','new_get':0,'real_orders':0}));raise SystemExit(1) from None
