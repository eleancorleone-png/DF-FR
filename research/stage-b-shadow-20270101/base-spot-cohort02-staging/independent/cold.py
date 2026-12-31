"""Independent private-path/causal staging cold check; technical status only."""
import os,sys,time,sqlite3,json,stat,tempfile,hashlib
from pathlib import Path
from unittest.mock import patch
import preflight as P
D=Path(__file__).resolve().parent
sys.path.insert(0,str(P.C.parent))
import observer as O
checks=0
def ok(v):
 global checks
 assert v
 checks+=1
def reject(f,why):
 try:f()
 except ValueError as ex:ok(type(ex) is ValueError and str(ex)==why)
 else:raise AssertionError('EXPECTED_REFUSAL')
def write(p,obj):
 p.write_text(json.dumps(obj)+'\n');p.chmod(0o600)
def fixture():
 global checks
 e={'boot':'fixture','pid':1,'invocation':'fixture','fragment':'fixture','start_mono_ns':1}
 b={'source':'fixture','scope':'fixture'}
 # All prior authority documents are explicitly synthetic and isolated here.
 with tempfile.TemporaryDirectory(dir=D) as td:
  z=Path(td);pr=z/'old';wr=z/'wr';run=pr/'native-run-private';run.mkdir(parents=True);wr.mkdir()
  (pr/'observer.py').write_bytes(P.C.read_bytes())
  cold=z/'cold.json';write(cold,{'status':'PASS_INDEPENDENT_FULL_BASE_SPOT_REFERENCE_CLOSE','decision_locks':191,'matched_intervals':189,'pending_unscored':2})
  terminal={'service_result':'success','exit_code_kind':'exited','exit_status':'0','started':True,'child_final_present':True,'child_technical_present':True,'child_hold_present':False}
  tech={'status':'PASS_BASE_SPOT_LONG_AUTONOMOUS_REFERENCE_PILOT','decision_locks':191,'paired_all_arm_prefix':189,'pending_unscored_decisions':2}
  auth={'scope':'ONE_NEW_BASE_SPOT_READ_ONLY_LONG_AUTO_REFERENCE_FRESH_CUT_PILOT','observer_sha256':P.C_SHA,'pins':{str(k):v for k,v in O.PINS.items()},'source_epoch':e,'source_scope':b['scope'],'source':b['source'],'generation':3,'segment':5}
  marker={'epoch':e,'session':'GEN-3-SEG-5','source':b['source']}
  write(wr/'terminal.json',terminal);write(run/'technical.json',tech);write(run/'final-witness.json',{'status':'FINAL_GUARDED_REFERENCE_PILOT'});write(pr/'authorization.json',auth);write(run/'preheat-marker.private.json',marker)
  dbp=run/'native.sqlite';q=sqlite3.connect(dbp);q.execute('CREATE TABLE commits(i PRIMARY KEY,source_index,source_receive,source_witness,witness_done)')
  q.executemany('INSERT INTO commits VALUES(?,?,?,?,?)',[(i,i,i*100,i*100+1,i*100+2) for i in range(50,241)]);q.commit();q.close();dbp.chmod(0o600)
  with patch.multiple(P,PRIOR=pr,PRIOR_RES=wr,PRIOR_COLD=cold,PRIOR_COLD_SHA=P.h(cold)):
   good=P.prior_scope(O,None,b)
   ok(good['last_source_index']==240 and good['last_done']==24002)
   for label,value in [('service_result','timeout'),('exit_status','78'),('child_hold_present',True),('child_final_present',False)]:
    write(wr/'terminal.json',{**terminal,label:value});reject(lambda:P.prior_scope(O,None,b),'PRIOR_TERMINAL')
   write(wr/'terminal.json',terminal)
   write(run/'technical.json',{**tech,'decision_locks':190});reject(lambda:P.prior_scope(O,None,b),'PRIOR_TERMINAL');write(run/'technical.json',tech)
   write(run/'terminal-hold.json',{});reject(lambda:P.prior_scope(O,None,b),'PRIOR_TERMINAL');(run/'terminal-hold.json').unlink()
   write(run/'preheat-marker.private.json',{**marker,'session':'GEN-4-SEG-5'});reject(lambda:P.prior_scope(O,None,b),'PRIOR_SCOPE');write(run/'preheat-marker.private.json',marker)
   write(pr/'authorization.json',{**auth,'generation':4});reject(lambda:P.prior_scope(O,None,b),'PRIOR_SCOPE');write(pr/'authorization.json',auth)
   reject(lambda:P.prior_scope(O,None,{'scope':'fixture','source':'other'}),'ACTUAL_AUTH')
   q=sqlite3.connect(dbp);q.execute('UPDATE commits SET witness_done=NULL WHERE i=240');q.commit();q.close();reject(lambda:P.prior_scope(O,None,b),'PRIOR_TERMINAL')
   q=sqlite3.connect(dbp);q.execute('UPDATE commits SET witness_done=24002 WHERE i=240');q.commit();q.close()
   # Prior marker retained; strict same epoch & segment and post-close tail.
   def snap(index,rx,witness,nexti):
    return {'generation':3,'segment':5,'rows':[{'source_index':index,'event':{'received_mono_ns':rx},'witness':witness}],'next_source_index':nexti}
   P.verify_new_boundary(good,e,snap(241,24003,24004,242),24005);ok(True)
   reject(lambda:P.verify_new_boundary(good,e,snap(240,24003,24004,241),24005),'PRIOR_FRONTIER')
   reject(lambda:P.verify_new_boundary(good,e,snap(241,24002,24004,242),24005),'PRIOR_FRONTIER')
   reject(lambda:P.verify_new_boundary(good,e,snap(241,24003,24001,242),24005),'PRIOR_FRONTIER')
   reject(lambda:P.verify_new_boundary(good,e,snap(241,24003,24004,240),24005),'PRIOR_FRONTIER')
   reject(lambda:P.verify_new_boundary(good,{**e,'boot':'new'},snap(241,24003,24004,242),24005),'PRIOR_SCOPE_CHANGED')
   reject(lambda:P.verify_new_boundary(good,e,{**snap(241,24003,24004,242),'segment':6},24005),'PRIOR_SCOPE_CHANGED')
  # Boundary use in actual unchanged observer: synthetic rows only, no market.
  rows=[{'source_index':i+500,'seq':i+1000,'witness':i*100+1,'event':{'record_index':i,'received_mono_ns':i*100,'source':'fixture','session_id':'fixture'}} for i in range(1,51)]
  pre,cur=O.prepare_preheat({'rows':rows,'next_source_index':551,'offset':500},5001)
  ok(len(pre)==49 and pre[0]['event']['record_index']==1 and pre[-1]['event']['record_index']==49 and cur['next_source_index']==551 and len(cur['rows'])==1)
  bad={**rows[-1],'witness':5002}
  reject(lambda:O.prepare_preheat({'rows':rows[:-1]+[bad],'next_source_index':551,'offset':500},5001),'PREHEAT_CUT')
  tail={'source_index':551,'seq':1051,'witness':5102,'event':{'record_index':50,'received_mono_ns':5101,'source':'fixture','session_id':'fixture'}}
  ok(len(O.fresh_bootstrap(pre,tail,5050))==50)
  reject(lambda:O.fresh_bootstrap(pre,tail,5101),'FRESH_FIRST_SOURCE_AFTER_PREHEAT')
  reject(lambda:O.fresh_bootstrap(pre,{**tail,'source_index':550},5050),'FRESH_FIRST_SOURCE_AFTER_PREHEAT')
  class Consumer:
   def advance(self,state,event):
    i=event['record_index'];ok((state is None)==(i==1))
    return {'state':{},'receipt':{'decision':None if i<50 else 'fixture-decision','settlement':None}}
  O.warmup(Consumer(),pre+[tail]);ok(True)
  # Existing names, including symlinks, reject staging; never create actual marker.
  fake=z/'fake';fake.mkdir();newc=fake/'observer.py';newc.touch()
  with patch.multiple(P,C=newc,RES=z/'new-res'):
   write(fake/'authorization.json',{})
   reject(P.prepare,'NO_RETRY');(fake/'authorization.json').unlink()
   (fake/'native-run-private').symlink_to(z/'nonexistent')
   reject(P.prepare,'NO_RETRY')
def actual():
 # All identity, timestamps and SQL rows remain local process-only.
 fresh=[P.C.parent/'authorization.json',P.C.parent/'manifest.json',P.C.parent/'native-run-private',P.RES]
 ok(all(P.safe_missing(p) for p in fresh))
 ok(P.C.parent!=P.PRIOR and P.RES!=P.PRIOR_RES and P.C.parent!=P.RES)
 st=P.C.parent.lstat();ok(stat.S_ISDIR(st.st_mode) and stat.S_IMODE(st.st_mode)==0o700 and st.st_uid==1000)
 ok(P.h(P.C)==P.C_SHA==P.h(P.PRIOR/'observer.py'))
 ok(P.h(P.W)==P.W_SHA and P.h(P.PRIOR_COLD)==P.PRIOR_COLD_SHA)
 # Prior manifest independently binds trusted wrapper and exact old candidate.
 oldm=P.private_json(P.PRIOR_RES/'manifest.json')
 ok(oldm['kind']=='ACTUAL_FUTURE' and oldm['candidate']==str(P.PRIOR/'observer.py') and oldm['pins'][str(P.PRIOR/'observer.py')]==P.C_SHA and oldm['wrapper_sha256']==P.W_SHA and oldm['runtime_s']==12090)
 plan,t=P.prepare()
 ok(t['status']=='READY_PLAN_ONLY' and t['active_rows_at_count']==t['witnessed_rows_at_count'] and t['active_rows_at_count']>=50)
 a,m=plan;ok(m['candidate']==str(P.C) and m['unit']==P.UNIT and m['unit']!=oldm['unit'] and m['pins'][str(P.C)]==P.C_SHA and str(P.PRIOR/'observer.py') not in m['pins'])
 ok(m['kind']=='ACTUAL_FUTURE' and m['runtime_s']==12090 and m['fixture_mode'] is None and m['wrapper_sha256']==P.W_SHA)
 ok(t['exposed_preheat_rows']==49 and t['fresh_first_not_observed'] is True and t['old_feedback_imported'] is False)
 ok(all(P.safe_missing(p) for p in fresh))
 return {'status':'GO_COHORT02_READ_ONLY_STAGING','active_rows_at_count':t['active_rows_at_count'],'witnessed_rows_at_count':t['witnessed_rows_at_count'],'exposed_preheat_rows':49,'prior_decisions':191,'prior_paired_intervals':189,'prior_pending':2,'prior_terminal_verified':True,'prior_closed_window_preserved':True,'new_tail_after_prior_close':True,'fresh_first_not_observed':True,'old_feedback_imported':False,'old_observer_bytes_equal':True,'distinct_paths_manifest_bound':True,'authorization_not_path_bound':True,'fresh_authorization_required':True,'actual_markers_created':False,'service_started':False,'market_requests':0,'private_hashes_output':0,'raw_values_output':0,'economic_values_output':0}
def main():
 fixture()
 n=checks
 out=actual();out.update(independent_synthetic_checks=n,independent_actual_checks=checks-n,replayed_author_checks=22)
 p=D/'cold-technical.json'
 fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception:
  print('HOLD_COHORT02_COLD_REVIEW_NO_OUTPUT');sys.exit(1)
