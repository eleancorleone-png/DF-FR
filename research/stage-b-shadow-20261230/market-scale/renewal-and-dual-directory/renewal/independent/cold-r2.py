import sys,json,hashlib,subprocess
from pathlib import Path
A=Path('/home/northstarlab/df-fr-market-scale-combined-spot-renewal-r1-20261230-private');R=Path(__file__).resolve().parent;sys.path.insert(0,str(A))
import renewal_r2 as x
pins={'renewal_r2.py':'6c8a077a945ba57a7712ad1cfde87d5166cdde41ca5a6535f49d2e6e895c9e38','controls_r2.py':'815be7294ed02cbe8daef2e7985100b09af955d89b89d8d9693df41418f67f97','df-fr-spot-combined-renewal-r2.service':'0e59056f18866432368629fad6cf22df0e6b593290a29c827843940b4e1ed06c'}
checks=[]
def ck(v,n):assert v,n;checks.append(n)
def bad(f,n):
 try:f()
 except (ValueError,KeyError):checks.append(n);return
 raise AssertionError(n)
for n,h in pins.items():ck(hashlib.sha256((A/n).read_bytes()).hexdigest()==h,'pin:'+n)
r=x.fixed();c=r.original();mods=c.modules();ck(mods[0].websocket.__version__=='1.9.2','actual_interpreter')
ck(subprocess.run(['systemd-analyze','--user','verify',str(A/'df-fr-spot-combined-renewal-r2.service')],capture_output=True).returncode==0,'actual_unit_verify')
st=x.source_status();ck(st['ActiveState']=='active','actual_predecessor_still_active')
bad(lambda:x.failed_meta_stop(st,[],c.boot(),(0,0,0,0,1)),'actual_active_refused')
ck(not (A/'renewal-authorized.json').exists(),'auth_absent')
boot='2'*32
# Synthetic metadata time depletion: receive=1000 ns, cutoff=1000 ns; actual invocation at 3us and log at 4us.
cl=x.metadata_clock(boot,1000,1000,boot,7000,8000,1000)
st={'ActiveState':'failed','SubState':'failed','Result':'exit-code','MainPID':'0','ExecMainStatus':'78','ExecMainStartTimestampMonotonic':'3','ExecMainExitTimestampMonotonic':'5','InvocationID':'1'*32,'ExecMainPID':'42'}
e={'_SYSTEMD_INVOCATION_ID':'1'*32,'_PID':'42','_BOOT_ID':boot,'__MONOTONIC_TIMESTAMP':'4','__REALTIME_TIMESTAMP':'4','_TRANSPORT':'stdout','PRIORITY':'6','MESSAGE':'HOLD_METADATA_FULL_EPOCH_UNAVAILABLE'}
ck(x.failed_meta_stop(st,[e],boot,cl),'exact_metadata_stop_accepts')
bad(lambda:x.failed_meta_stop(st,[e,{**e,'MESSAGE':'HOLD_SOURCE_OR_DURABILITY'}],boot,cl),'conflicting_hold_refused')
bad(lambda:x.failed_meta_stop(st,[e,{**e,'_PID':'99','MESSAGE':'HOLD_CONFLICT'}],boot,cl),'same_invocation_other_pid_conflict_refused')
bad(lambda:x.failed_meta_stop(st,[dict(e,_TRANSPORT='journal')],boot,cl),'non_stdout_refused')
bad(lambda:x.failed_meta_stop(dict(st,ExecMainStartTimestampMonotonic='2'),[e],boot,cl),'exit_start_before_depletion_refused')
bad(lambda:x.failed_meta_stop(st,[dict(e,__REALTIME_TIMESTAMP='2')],boot,cl),'wall_stop_before_depletion_refused')
bad(lambda:x.metadata_clock(boot,1000,1000,boot,999,8000,1000),'future_mono_refused')
bad(lambda:x.metadata_clock(boot,1000,9000,boot,7000,8000,1000),'future_wall_refused')
bad(lambda:x.metadata_clock(boot,1000,1000,boot,1999,8000,1000),'mono_unexpired_wall_jump_refused')
bad(lambda:x.metadata_clock(boot,1000,1000,boot,7000,1999,1000),'wall_unexpired_refused')
bad(lambda:x.metadata_clock(boot,1000,1000,'3'*32,7000,8000,1000),'other_boot_refused')
out={'status':'GO_SCOPED_R2_RENEWAL_CANDIDATE_ONLY_FUTURE_STOP_GATE','checks':checks,'count':len(checks),'actual_stop_gate':'NOT_YET_TRUE_ACTIVE_PREDECESSOR','actual_network_requests':0,'real_orders':0,'actual_authority_created':0}
with (R/'cold-r2-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
