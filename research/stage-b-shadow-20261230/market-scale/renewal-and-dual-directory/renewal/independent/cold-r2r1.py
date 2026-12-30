import sys,json,hashlib,subprocess,ast
from pathlib import Path
A=Path('/home/northstarlab/df-fr-market-scale-combined-spot-renewal-r1-20261230-private');R=Path(__file__).resolve().parent;sys.path.insert(0,str(A))
import renewal_r2r1 as x
pins={'renewal_r2r1.py':'ede8e4567c0f1663c05466a157d1d2f8269aa1e20ec68519418f1eabf30254d0','controls_r2r1.py':'3b9bd8ab3520acc18ea7d72663c5d6e9e790581281884b3deee55df7de6ad06c','df-fr-spot-combined-renewal-r2r1.service':'5c20f2a6bd5f882edb9df0aaba7b527226fbb0a465ce1957e0925b5e172c328a'}
checks=[]
def ck(v,n):assert v,n;checks.append(n)
def bad(f,n):
 try:f()
 except (ValueError,KeyError):checks.append(n);return
 raise AssertionError(n)
for n,h in pins.items():ck(hashlib.sha256((A/n).read_bytes()).hexdigest()==h,'pin:'+n)
def nodes(fn):
 return [ast.dump(n,include_attributes=False) for n in ast.parse((A/fn).read_text()).body if not (isinstance(n,ast.FunctionDef) and n.name=='failed_meta_stop') and not (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='UNIT' for t in n.targets))]
ck(nodes('renewal_r2.py')==nodes('renewal_r2r1.py'),'only_stop_delta_and_unit')
r=x.fixed();c=r.original();mods=c.modules();ck(mods[0].websocket.__version__=='1.9.2','actual_interpreter')
ck(subprocess.run(['systemd-analyze','--user','verify',str(A/'df-fr-spot-combined-renewal-r2r1.service')],capture_output=True).returncode==0,'actual_unit_verify')
st=x.source_status();ck(st['ActiveState']=='active','actual_old_active')
bad(lambda:x.failed_meta_stop(st,[],c.boot(),(0,0,0,0,1)),'actual_active_refused')
ck(not (A/'renewal-authorized.json').exists(),'auth_absent')
boot='2'*32;cl=x.metadata_clock(boot,1000,1000,boot,7000,8000,1000)
st={'ActiveState':'failed','SubState':'failed','Result':'exit-code','MainPID':'0','ExecMainStatus':'78','ExecMainStartTimestampMonotonic':'3','ExecMainExitTimestampMonotonic':'5','InvocationID':'1'*32,'ExecMainPID':'42'}
e={'_SYSTEMD_INVOCATION_ID':'1'*32,'_PID':'42','_BOOT_ID':boot,'__MONOTONIC_TIMESTAMP':'4','__REALTIME_TIMESTAMP':'4','_TRANSPORT':'stdout','PRIORITY':'6','MESSAGE':'HOLD_METADATA_FULL_EPOCH_UNAVAILABLE'}
ck(x.failed_meta_stop(st,[e],boot,cl),'valid_stop_still_passes')
bad(lambda:x.failed_meta_stop(st,[e,{**e,'__MONOTONIC_TIMESTAMP':'6','MESSAGE':'HOLD_LATE'}],boot,cl),'postexit_same_invocation_conflict_refused')
bad(lambda:x.failed_meta_stop(st,[{**e,'__MONOTONIC_TIMESTAMP':'6'}],boot,cl),'sole_postexit_record_refused')
ck(x.failed_meta_stop(st,[e,{**e,'_SYSTEMD_INVOCATION_ID':'3'*32,'__MONOTONIC_TIMESTAMP':'6','MESSAGE':'HOLD_OTHER'}],boot,cl),'unrelated_invocation_not_confused')
out={'status':'GO_SCOPED_R2R1_DELTA_FUTURE_ONLY','checks':checks,'count':len(checks),'actual_stop_gate':'HOLD_ACTIVE_PREDECESSOR','future_full_invocation_journal_independent_check_required':True,'actual_auth_created':0,'actual_network_requests':0,'real_orders':0}
with (R/'cold-r2r1-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
