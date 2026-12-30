import sys,json,os,ast,hashlib
from pathlib import Path
A=Path('/home/northstarlab/df-fr-lane03-daily-source-candidate-20261230-private');R=Path(__file__).resolve().parent
sys.path.insert(0,str(A))
import source_adapter_r4r1 as s
pins={'source_adapter_r4r1.py':'e5ba7fa3fe5051dcd871d719ffd66f2978e378d6e7a6eb81fb0cf4ecee27896e','controls_r4r1.py':'de0286e2277b5319bf5a1b924e8dddbc9f01725dab2eeccbe5cbb85e16dbe17a','clock_authority_r2.py':'f4f5ebe8c26f2102b19102a05d3bb2dfceb29c12113b5b70be0ec6a8d72b32c0'}
for p,v in pins.items():assert hashlib.sha256((A/p).read_bytes()).hexdigest()==v
def nodes(p):
 return [ast.dump(n,include_attributes=False) for n in ast.parse((A/p).read_text()).body if not (isinstance(n,ast.FunctionDef) and n.name=='source_binding')]
assert nodes('source_adapter_r4.py')==nodes('source_adapter_r4r1.py')
# No actual history/WS request, prepare, or market payload: local fixed identity preflight only, do not emit private values.
try:
 i,f=s.source_binding()
 assert i==s.identity(i)
 assert f.C.h(s.FWD/'consumer.py')=='206af70c5016ab714f1dff9d85083be53d68c2f3afe9f051ad023ce41f1f9e8d'
 assert all(f.C.h(p)==v for p,v in f.C.PINS.items())
 import websocket
 wsenv=Path('/home/northstarlab/df-fr-binance-ws-qualification-20261229-private/venv')
 assert websocket.__version__=='1.9.2' and Path(websocket.__file__).is_relative_to(wsenv)
 sys.path.insert(0,str(s.P))
 assert callable(s.load(s.W,'cold_r4r1_warmup').fetch) and callable(s.load(s.T,'cold_r4r1_transport').connect) and callable(s.load(s.PARSER,'cold_r4r1_parser').safe_json)
 result='PASS_INDEPENDENT_LOCAL_BINDING_AND_IMPORT'
except Exception:
 result='HOLD_LOCAL_BINDING_OR_IMPORT'
out={'status':result,'all_other_ast_nodes_equal_r4':True,'fixed_code_pins':3,'read_only_binding_no_private_output':True,'network_requests':0,'actual_prepare_or_auth':0,'real_orders':0}
with (R/'r4r1-cold-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(out,sort_keys=True))
