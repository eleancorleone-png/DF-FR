import tempfile,pathlib,sqlite3,copy,os,json,stat,contextlib,subprocess,sys
import adapter as a
from df_fr_shadow_evidence.test_analysis import Fixture,connect,FEE,step
a.pins();checks=0
def check(v):
 global checks
 assert v;checks+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,AssertionError,FileExistsError):check(True)
 else:raise AssertionError("expected HOLD")
t=dict(status='SYSTEMD_STOP_POST_RECEIPT',started=True,service_result='success',exit_code_kind='exited',exit_status='0',child_final_present=True,child_technical_present=True,child_hold_present=False)
z=dict(status='PASS_BASE_SPOT_LONG_AUTONOMOUS_REFERENCE_PILOT',decision_locks=191,settled_reference_intervals=189,paired_all_arm_prefix=189,pending_unscored_decisions=2,paired_arm_count=5,new_ws=0,new_get=0,real_orders=0,actual_fills=0,economic_values_output=0,raw_market_values_output=0,formal_qualification='NOT_EVALUATED',absolute_clock='HOLD')
f={'status':'FINAL_GUARDED_REFERENCE_PILOT'};a.terminal_gate(t,z,z,f,False);check(True)
for k,v in [('started',False),('exit_status','143'),('child_final_present',False),('child_hold_present',True)]:
 reject(lambda:a.terminal_gate(dict(t,**{k:v}),z,z,f,False))
reject(lambda:a.terminal_gate(t,z,z,f,True));reject(lambda:a.terminal_gate(t,z,dict(z,decision_locks=190),f,False))
with tempfile.TemporaryDirectory(dir=a.HERE) as tmp:
 d=pathlib.Path(tmp);fx=Fixture(d,191);before=fx.path.read_bytes()
 def calc(source=None):
  with contextlib.closing(connect(fx.path,'ro')) as q:
   q.execute('BEGIN')
   return a.evaluate(q,fx.source if source is None else source,fx.scope,fx.epoch,fx.marker,fx.arm,FEE,step)
 r=calc();check(r['paired_intervals']==189);check(r['uncertainty']['prospective_replication']=='UNKNOWN');check(fx.path.read_bytes()==before)
 reject(lambda:calc(fx.source[:-1]))
 bad=copy.deepcopy(fx.source);bad[50]['event']['source']='OTHER';reject(lambda:calc(bad))
 bad=copy.deepcopy(fx.source);bad[51]['source_index']+=1;reject(lambda:calc(bad))
 a.save_private(d,r);p=d/'actual-economic.private.json'
 check(stat.S_IMODE(p.stat().st_mode)==0o600 and json.loads(p.read_bytes())['report']==r)
 reject(lambda:a.save_private(d,r))
 check(fx.path.read_bytes()==before)
# subprocess no arguments deliberately tests sanitized fail path, never actual() called
run=subprocess.run([sys.executable,'-B',str(a.HERE/'adapter.py')],capture_output=True,text=True)
check(run.returncode==1 and run.stderr=='' and json.loads(run.stdout)['status']=='HOLD_CLOSED_WINDOW_ADAPTER')
check(set(json.loads(run.stdout))=={'status','economic_values_output','raw_values_output','private_hashes_output','new_requests','real_orders','qualification'})
print(json.dumps({'status':'SYNTHETIC_ADAPTER_CONTROLS_PASS','checks':checks,'decisions':191,'paired_intervals':189,'pending_unscored':2,'actual_reads':0,'actual_run':False,'economic_values_output':0,'private_hashes_output':0,'real_orders':0,'qualification':'NOT_EVALUATED'},sort_keys=True))
