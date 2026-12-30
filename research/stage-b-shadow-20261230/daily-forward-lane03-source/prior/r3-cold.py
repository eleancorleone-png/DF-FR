import sys,os,fcntl,json,hashlib,contextlib,io,stat
from pathlib import Path
A=Path('/home/northstarlab/df-fr-lane03-daily-source-candidate-20261230-private')
R=Path(__file__).resolve().parent
sys.path.insert(0,str(A))
import source_adapter_r3 as s,clock_authority as c
pins={'source_adapter_r3.py':'8312288c2a8eb8666dcbcded2b2950804cb1ff1d86ba63f031dce8b6744110a6','controls_r3.py':'428e44093be7d6eeeab95a53b8fe48484c7b4dba962cfcdd91cf5d7253b12fa5','clock_authority.py':'a45f8770d1fc8cb4990b5d7eb6f4d88af80a20c0f7e5a17ad8a1b6e661646e63','clock-controls.py':'10d161de227e605a75a1c956e8ef52a6c6f4b8dd3ba753ffc6fde3aced1de616'}
for fn,h in pins.items():assert hashlib.sha256((A/fn).read_bytes()).hexdigest()==h
import websocket
assert websocket.__version__=='1.9.2'
sys.path.insert(0,str(s.P));w=s.load(s.W,'cold_fixed_history_import')
assert callable(w.fetch) and callable(w.parse) and callable(w.NoRedirect)
assert callable(s.load(s.T,'cold_fixed_ws_transport').connect)
assert callable(s.load(s.PARSER,'cold_fixed_parser').safe_json)
# Isolated fake root/reservation; competing process lock acquired through a different open file descriptor.
fake=R/'fake-root';fake.mkdir(mode=0o700);cohort=fake/'cohort-private';cohort.mkdir(mode=0o700)
s.save(cohort/'history-reservation.json',{'scope':'history','max_requests':1})
fd=os.open(fake/'daily-cohort-process.lock',os.O_CREAT|os.O_RDWR,0o600);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
s.R=fake
sys.argv=['synthetic','history']
with contextlib.redirect_stdout(io.StringIO()):
 try:s.main()
 except SystemExit as e:assert e.code==1
 else:raise AssertionError('competing main entered')
assert (cohort/'terminal-hold.json').exists()
os.close(fd)
out={'status':'HOLD_R3_COMPETING_NON_OWNER_CAN_WRITE_TERMINAL','pins':4,'actual_interpreter':str(sys.executable),'websocket_version':websocket.__version__,'pinned_import_chain':'PASS','isolated_lock_conflict_terminal_mutation':True,'historical_request_pin_added':True,'retrospective_authority_recomputation':'HOLD_NOT_IMPLEMENTED','final_witness_window_guard':'HOLD_NOT_IMPLEMENTED','network_requests':0,'real_orders':0}
with (R/'r3-cold-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(out,sort_keys=True))
