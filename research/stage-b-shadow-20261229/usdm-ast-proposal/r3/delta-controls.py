"""R3 delta only: code parity, public preflight, and safe technical failure capture."""
import os,sys,json,ast,contextlib,io,hashlib
from pathlib import Path
import proposal as P
import observe as O
os.umask(0o077);R=Path(__file__).resolve().parent;old=R.parent/'df-fr-usdm-ast-proposal-r2-20261229-private';N=0
def ck(v):
 global N
 assert v;N+=1
def funcs(p):
 return {x.name:ast.dump(x,include_attributes=False) for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef)}
p=funcs(R/'proposal.py');q=funcs(old/'proposal.py')
for key in ('numeric_domain','seeds','propose','snapshot','source_state','source_unheld','store'):
 ck(p[key]==q[key])
p=funcs(R/'observe.py');q=funcs(old/'observe.py')
for key in ('stable','witness_ready','next_fact','private','alarm'):
 ck(p[key]==q[key])
# Run exact imports both endpoints, no actual source.
a,s=P.preflight();b,t=O.preflight()
ck(a.WINDOW==b.WINDOW==6 and s.J.R==t.J.R==R)
# Safe enum capture under injected synthetic failure; no private record.
f=R/'synthetic-failure';f.mkdir(mode=0o700)
saved=P.R;P.R=f
try:
 marker='SYNTHETIC_SECRET_SENTINEL_DO_NOT_OUTPUT'
 for stage,e,name in [('DEPENDENCY_IMPORT',ModuleNotFoundError(marker),'import.json'),('OBSERVATION_MATCH',ValueError(marker),'observe.json')]:
  buf=io.StringIO()
  with contextlib.redirect_stdout(buf):P.failure(stage,e,name)
  r=json.loads((f/name).read_bytes())
  ck(r['stage']==stage and r['exception_class']==type(e).__name__ and marker not in buf.getvalue() and marker not in (f/name).read_text())
finally:P.R=saved
# Static proof preflight precedes reservation in both actual entrypoints.
for name in ('proposal.py','observe.py'):
 x=ast.parse((R/name).read_text());fn=next(f for f in x.body if isinstance(f,ast.FunctionDef) and f.name=='live');src=ast.get_source_segment((R/name).read_text(),fn)
 ck(src.index('preflight()')<src.index('reservation.json'))
ck(not any((R/z).exists() for z in ('authorized.json','reservation.json','proposal.private.json','commit-witness.private.json','observe-authorized.json','observe-reservation.json','next-close.private.json','next-close-witness.private.json')))
# Prior actual attempt stays reserved; no source row touched.
ck((old/'reservation.json').is_file() and not (old/'proposal.private.json').exists())
out={'status':'PASS_R3_PRE_RESERVATION_IMPORT_AND_SAFE_STAGE_DELTA','checks':N,'public_preflight_both_entries':'PASS','old_scientific_functions_preserved':True,'old_attempt_reserved':True,'actual_source_reads':0,'new_authorizations':0,'new_reservations':0,'market_values_output':0,'economic_scoring':0,'real_orders':0,'positions_proposed':0}
P.store(R/'delta-controls-technical.json',out);print(json.dumps(out,sort_keys=True))
