import sys,json,hashlib,subprocess,types
from pathlib import Path
A=Path('/home/northstarlab/df-fr-market-scale-combined-spot-renewal-r1-20261230-private');R=Path(__file__).resolve().parent;sys.path.insert(0,str(A))
import renewal as x
pins={'renewal.py':'a925021166322585a864a44ab4947949e521740cbc6766abbe2cf84ef3b9abaa','controls.py':'f75baf96fffc774720704768d0b9c0a69b6791f1380e944aa3243f844df64e0c','df-fr-spot-combined-renewal-r1.service':'fb24538d397ba36c4e14f21d690a85dca4d7adf93362b0f7ab43f79ddcf34e22'}
checks=[]
def ck(v,n):assert v,n;checks.append(n)
def bad(f,n):
 try:f()
 except (ValueError,KeyError):checks.append(n);return
 raise AssertionError(n)
for n,h in pins.items():ck(hashlib.sha256((A/n).read_bytes()).hexdigest()==h,'pin:'+n)
r=x.fixed();c=r.original();mods=c.modules();ck(mods[0].websocket.__version__=='1.9.2','fixed_actual_interpreter_imports')
ck(subprocess.run(['systemd-analyze','--user','verify',str(A/'df-fr-spot-combined-renewal-r1.service')],capture_output=True).returncode==0,'actual_unit_verify')
st=x.source_status();ck(st['ActiveState']=='active','predecessor_still_active')
bad(lambda:x.failed_meta_stop(st,[],c.boot()),'actual_active_preflight_refused')
ck(not (A/'renewal-authorized.json').exists(),'renewal_auth_absent')
# Artificial service journal only; no actual private reads.
st={'ActiveState':'failed','SubState':'failed','Result':'exit-code','MainPID':'0','ExecMainStatus':'78','ExecMainStartTimestampMonotonic':'1','ExecMainExitTimestampMonotonic':'5','InvocationID':'1'*32,'ExecMainPID':'42'}
e={'_SYSTEMD_INVOCATION_ID':'1'*32,'_PID':'42','_BOOT_ID':'2'*32,'__MONOTONIC_TIMESTAMP':'3','MESSAGE':'HOLD_METADATA_FULL_EPOCH_UNAVAILABLE'}
ck(x.failed_meta_stop(st,[e,{**e,'MESSAGE':'HOLD_SOURCE_OR_DURABILITY'}],'2'*32),'conflicting_hold_accepted_counterexample')
# -1 is R2's invalid clock/boot sentinel; test early guard with only pure stubs.
x.stopped=lambda c:True
x.old_complete=lambda *a:{'mock_only':True}
f=types.SimpleNamespace(remaining=lambda *a:-1,LIMIT=480,EPOCH_MARGIN=20)
ck(x.old_guard(f,None,None,{})=={'mock_only':True},'invalid_clock_sentinel_accepted_counterexample')
out={'status':'HOLD_RENEWAL_R1_CONFLICT_AND_INVALID_CLOCK_GUARD','checks':checks,'count':len(checks),'actual_predecessor_active_refused':True,'actual_auth_absent':True,'actual_network_requests':0,'real_orders':0}
with (R/'cold-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
