"""Bounded observation driver, network-free candidate. Receives from an injected source.
Scope explicitly bound by caller; live entry separately prelocked.
"""
import os,sys,time,json,stat
from pathlib import Path
R=Path('/home/northstarlab/df-fr-shared-arrival-journal-20261229-private')
sys.path.insert(0,str(R))
import journal as J
MAX_CLOSED=60
MAX_SECONDS=3900
def need(x):
 if not x:raise ValueError('DRIVER_PREPARATION')
def run(path,source,advance,limit=MAX_CLOSED,seconds=MAX_SECONDS,scope="SYNTHETIC_CONTROL",started_mono=None):
 need(type(limit) is int and 1<=limit<=MAX_CLOSED and type(seconds) in (int,float) and 0<seconds<=MAX_SECONDS)
 need(scope in J.SCOPES and J.status(path)['scope']==scope)
 need(J.status(path)['sessions']==0)
 cn=time.monotonic_ns();cw=time.time_ns();deadline=(cn if started_mono is None else started_mono)+int(seconds*1e9)
 result={'status':'HOLD_DRIVER_INCOMPLETE','scope':scope,'failure_category':'NONE','max_closed':limit,'max_seconds':seconds,'received_frames':0,'committed_closed':0,'duplicate_frames':0,'unclosed_frames':0,'run_attempts':1,'connection_attempts':0,'market_requests':0,'real_orders':0,'virtual_fills':0,'raw_market_values_output':0,'economic_values_output':0,'derived_economic_hashes_output':0,'formal_qualification':'NOT_EVALUATED','absolute_cross_clock_qualification':'HOLD','source_delay_qualification':'UNKNOWN'}
 try:
  with J.Writer(path,cn,cw,cw) as writer:
   while result['committed_closed']<limit:
    remaining=(deadline-time.monotonic_ns())/1e9
    if remaining<=0:
     result.update(status='HOLD_DEADLINE_NO_RETRY',failure_category='DEADLINE');break
    try:wire=source.recv(remaining)
    except TimeoutError:
     result.update(status='HOLD_DEADLINE_NO_RETRY',failure_category='DEADLINE');break
    except EOFError:
     result.update(status='HOLD_SOURCE_END_NO_RETRY',failure_category='SOURCE_END');break
    except Exception:
     result.update(status='HOLD_SOURCE_FAILURE_NO_RETRY',failure_category='SOURCE_FAILURE');break
    rx=time.monotonic_ns();wall=time.time_ns();result['received_frames']+=1
    if rx>=deadline:
     result.update(status='HOLD_DEADLINE_NO_RETRY',failure_category='DEADLINE');break
    r=writer.observe(wire,wall,rx,advance)
    s=r['status']
    if s=='UNCLOSED_NOT_STORED':result['unclosed_frames']+=1;continue
    if s=='REPLAY_NO_RECOMPUTE':result['duplicate_frames']+=1;continue
    if s!='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER':
     need(s.startswith('HOLD_'))
     result.update(status='HOLD_JOURNAL_NO_RETRY',failure_category=s);break
    result['committed_closed']+=1
    need(r['witness_persisted'] is True)
    if r['segment_started'] and result['committed_closed']!=1:
     result.update(status='HOLD_SOURCE_GAP_NO_RETRY',failure_category='GAP');break
    if time.monotonic_ns()>=deadline:
     result.update(status='HOLD_DEADLINE_NO_RETRY',failure_category='DEADLINE');break
   else:result['status']='PASS_BOUNDED_SHARED_REFERENCE_ONLY'
 except Exception:
  result.update(status='HOLD_DRIVER_FAILURE_NO_RETRY',failure_category='LOCAL_DRIVER')
 finally:
  try:source.close()
  except Exception:result.update(status='HOLD_SOURCE_CLOSE_NO_RETRY',failure_category='SOURCE_CLOSE')
 q=J.status(path)
 result['journal']=q
 result['durable_closed_count_matches']=q['closed_unique_records']==result['committed_closed']
 result['durable_witness_count_matches']=q['persisted_commit_witnesses']==result['committed_closed']
 if not (result['durable_closed_count_matches'] and result['durable_witness_count_matches'] and q['sqlite_integrity_pass'] and q['active_sessions']==0):
  result.update(status='HOLD_DURABLE_STATE_UNCERTAIN_NO_RETRY',failure_category='DURABILITY')
 return result
def save_receipt(path,result):
 with path.open('x') as f:
  json.dump(result,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
 need(stat.S_IMODE(path.stat().st_mode)==0o600)
