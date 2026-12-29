import sys,json,hashlib,importlib.metadata as M
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).parent;H=R.parent;n=0
def ck(x):
 global n
 assert x
 n+=1
e=json.loads((R/'environment-technical.json').read_bytes())
folders=[H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1/dist',H/'df-fr-binance-ws-qualification-20261229-private',H/'df-fr-sd-rca-e1-20261229-private/wheels']
for name,h in e['dependency_wheels'].items():
 f=next(d/name for d in folders if (d/name).is_file())
 ck(hashlib.sha256(f.read_bytes()).hexdigest()==h)
ck(sys.prefix!=sys.base_prefix and Path(sys.prefix)==R/'venv')
ck(M.version('websocket-client')=='1.9.2' and M.version('deap')=='1.4.3' and M.version('numpy')=='2.3.5')
p=H/'df-fr-usdm-ast-proposal-r2-20261229-private';sys.path.insert(0,str(p))
import proposal as P,observe as O
a=P.load();s,t=a.adapters(R)
ck(s.J.R==R and callable(s.D.validate_frame) and callable(t.parse) and a.WINDOW==6)
ck(len(P.seeds())==12 and P.numeric_domain().fixed_context(256).prec==256)
ck((p/'reservation.json').is_file() and not (p/'proposal.private.json').exists())
from safe_failure import safe_failure
marker='SYNTHETIC_SENTINEL'
for st,err in [('DEPENDENCY_IMPORT',ModuleNotFoundError(marker)),(marker,RuntimeError(marker))]:
 q=safe_failure(st,err);ck(marker not in json.dumps(q) and q['status']=='HOLD_LOCAL_NO_RETRY')
out=dict(status='PASS_INDEPENDENT_OFFLINE_ENV_IMPORT_ONLY',checks=n,actual_source_reads=0,network_requests=0,old_reservation_preserved=True,source_preflight_called=False,actual_proposal='NOT_RUN')
(R/'independent-env-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
