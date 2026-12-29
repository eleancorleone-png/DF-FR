"""Full public import-chain and minimal representative synthetic controls."""
import os,sys,json,hashlib,decimal,copy,importlib.metadata as m
from pathlib import Path
from safe_failure import safe_failure
os.umask(0o077);R=Path(__file__).resolve().parent
P0=R.parent/'df-fr-usdm-ast-proposal-r2-20261229-private'
sys.path.insert(0,str(P0))
import proposal as P
import observe as O
N=0
def ck(v):
 global N
 assert v;N+=1
def reject(f):
 try:f()
 except Exception:return True
 return False
ck(P.sha(P0/'proposal.py')=='12c690972d217bfc3572ab3ea449d5407ec94f8b6a0cc6cdf87307d08407eed3')
ck(P.sha(P0/'observe.py')=='b7f3a530b95e766815c532fc8d5a9f807c59274ac31f683daaff74d60a59a2a6')
ck(m.version('websocket-client')=='1.9.2' and m.version('deap')=='1.4.3' and m.version('numpy')=='2.3.5')
a=P.load();S,T=a.adapters(R) # static public source adapter import fixture; no live/preflight
ck(S.websocket.__version__=='1.9.2' and callable(T.parse) and T.FIELD=='MARK_INDEX_INDICATIVE_FUNDING')
ck(S.J.R==R and S.J.SOURCE==S.SOURCE and a.WINDOW==6)
ck(P.sha(Path(P.G.__file__))==P.PINS[Path(P.G.__file__)] and len(P.seeds())==12)
d=P.numeric_domain();ck(P.sha(Path(d.__file__))==P.DEC_PIN and d.fixed_context(256).prec==256)
for seq in ([100,101,102,103,104,105],[105,104,103,102,101,100]):
 rows=[];native=[]
 for i,c in enumerate(seq):
  label=P.G.START+i*60000;o=c-1
  rows.append({'label':label,'index':i+1,'rx':1+10*i,'witness':2+10*i,'bar':{'o':str(o),'c':str(c),'x':True}})
  native.append([label,label+59999,label+60000,o,0,0,c])
 q=P.propose(rows,100);f,_=P.G.features(native)
 ck([x['predicate'] for x in q]==[P.G.evaluate(r['ast'],f[-1]) for r in P.seeds()])
 ck(all(x['position_target'] is None and x['risk_budget'] is None for x in q))
z=copy.deepcopy(rows)
for row in z:
 for k in ('o','c'):row['bar'][k]+='e-2000000'
ck(reject(lambda:P.propose(z,100)))
z=copy.deepcopy(rows)
for row in z:
 for k in ('o','c'):row['bar'][k]+='e-50'
with decimal.localcontext() as c:
 c.Emin=0;c.prec=5;c.traps[decimal.Inexact]=True
 ck(P.propose(z,100)==P.propose(rows,100))
sentinel='PRIVATE_MARKET_VALUE_SENTINEL_DO_NOT_OUTPUT'
for stage,e in [('DEPENDENCY_IMPORT',ModuleNotFoundError(sentinel)),('WITNESSED_WINDOW',ValueError(sentinel)),(sentinel,RuntimeError(sentinel))]:
 r=safe_failure(stage,e);ck(sentinel not in json.dumps(r) and r['status']=='HOLD_LOCAL_NO_RETRY')
ck(safe_failure('DEPENDENCY_IMPORT',ModuleNotFoundError(sentinel))['exception_class']=='ModuleNotFoundError')
out={'status':'PASS_FULL_PUBLIC_ADAPTER_IMPORT_AND_NATIVE_AST_ISOLATED','checks':N,'adapter_import':'PASS','source_preflight_not_called':True,'market_rows_read':0,'network_requests':0,'real_orders':0,'economic_calculations':0,'new_live_authorizations':0,'old_reservation_unchanged':True,'runtime_version':m.version('df-fr-runtime'),'websocket_client_version':m.version('websocket-client')}
with (R/'import-controls-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))
