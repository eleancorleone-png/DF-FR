"""Independent cold snapshot/reservation edge validation only. No live database reads or economic replay."""
import os,sys,json,hashlib,importlib.util,sqlite3,stat,ast
from pathlib import Path
os.umask(0o077);sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
BASE=R.parent
A=BASE/'mature-reference-audit-r3/mature-reference.py'
PIN='f4f9499e6f2c7cd7ee148b33fee213cb88471356fae0de401e73507bcd394a32'
assert hashlib.sha256(A.read_bytes()).hexdigest()==PIN
s=importlib.util.spec_from_file_location('mature_frozen_entry',A);M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
N=0
def ck(v):
 global N;assert v;N+=1
SRC='wss://data-stream.binance.vision:443/ws/solusdt@kline_1m';SCOPE='SYNTHETIC_CONTROL'
M.pinned();ck(M.N==2)
ck(not (A.parent/'private-results').exists())
reserve=R/'synthetic-reservation';reserve.mkdir(mode=0o700,exist_ok=False)
# All three inputs are explicitly named existing synthetic databases; no actual source access.
p0=BASE/'bounded-driver-r1/replay.sqlite'
p1=BASE/'mature-reference-audit-r3/missing-witness-synthetic.sqlite'
p2=BASE/'systemd-control-r1/long-synthetic.sqlite'
p3=BASE/'bounded-spot-r2/r2-synthetic.sqlite'
for p in (p0,p1,p2,p3):
 with sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as d:ck(d.execute('select scope from meta').fetchone()==(SCOPE,))
before={p:hashlib.sha256(p.read_bytes()).digest()for p in (p0,p1,p2,p3)}
q,reason=M.snapshot(p0,SRC,SCOPE,False,'immature',reserve);ck(q is None and reason=='WAIT_CURRENT_SEGMENT_LT60' and not list(reserve.iterdir()))
q,reason=M.snapshot(p1,SRC,SCOPE,False,'missing',reserve);ck(q is None and reason=='WAIT_PREFIX_WITNESS_INCOMPLETE' and not list(reserve.iterdir()))
q,reason=M.snapshot(p3,SRC,SCOPE,True,'inactive',reserve);ck(q is None and reason=='HOLD_NO_ACTIVE_CONTINUOUS_SEGMENT' and not list(reserve.iterdir()))
q,reason=M.snapshot(p2,SRC,SCOPE,False,'long',reserve)
ck(reason=='READY' and q['snapshot_last_index']>60 and q['terminal'] is None and len(q['rows'])==60)
ck([x[5]for x in q['rows']]==list(range(1,61)))
ck(all(type(x[10])is int and x[10]>x[6] for x in q['rows']))
files=list(reserve.iterdir());ck(len(files)==1 and stat.S_IMODE(files[0].stat().st_mode)==0o600)
ck(json.loads(files[0].read_bytes())=={'status':'ONE_PREFIX_AUDIT_RESERVED','scope':'long','segment_ordinal':q['segment'],'market_values_output':0})
old=files[0].read_bytes()
q2,reason=M.snapshot(p2,SRC,SCOPE,False,'long',reserve);ck(q2 is None and reason=='ALREADY_RESERVED_NO_REPEAT' and files[0].read_bytes()==old and len(list(reserve.iterdir()))==1)
q,reason=M.snapshot(p3,SRC,SCOPE,False,'exact60',reserve);ck(reason=='READY' and q['snapshot_last_index']==60 and q['terminal'] is not None and len(q['rows'])==60)
ck(json.loads(q['terminal'])['received']==60)
ck(all(hashlib.sha256(p.read_bytes()).digest()==h for p,h in before.items()))
# Static private-output/single-scope checks without executing any actual role.
func={x.name:x for x in ast.parse(A.read_text()).body if isinstance(x,ast.FunctionDef)}
ck(not any(isinstance(x,(ast.Import,ast.ImportFrom)) and any(a.name in ('socket','urllib','requests','websocket') for a in x.names) for x in ast.walk(func['actual'])))
ck('mode=ro' in ast.unparse(func['snapshot']) and 'PRAGMA query_only=ON' in ast.unparse(func['snapshot']))
ck('private-scorecard.json' in ast.unparse(func['actual']) and "'scores': score" in ast.unparse(func['actual']))
ck('economic_values_output' in ast.unparse(func['actual']) and "print(json.dumps(tech" in ast.unparse(func['actual']))
print(json.dumps({'status':'PASS_INDEPENDENT_MATURE_PREFIX_BOUNDARY_AND_RESERVATION_ONLY','checks':N,'immature_no_reservation':True,'missing_witness_no_reservation':True,'inactive_refused':True,'longer_segment_prefix_only':True,'exact60_terminal_available':True,'duplicate_reservation_refused':True,'synthetic_inputs_unchanged':True,'actual_source_db_reads':0,'economic_replay_this_review':0,'market_requests':0,'economic_values_output':0,'market_values_output':0,'data_hashes_output':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED'},sort_keys=True))

