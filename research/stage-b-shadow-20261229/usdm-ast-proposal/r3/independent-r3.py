import sys,subprocess,json,ast
from pathlib import Path
sys.dont_write_bytecode=True
import proposal as P,observe as O
R=P.R;old=R.parent/'df-fr-usdm-ast-proposal-r2-20261229-private';n=0
def ck(x):
 global n
 assert x
 n+=1
ck(P.sha(R/'proposal.py')=='4613a0c470c9904fbfadc0cbbfe69b5067b287288c3e52bd6960d16a502e83e6')
ck(P.sha(R/'observe.py')=='ff55492aca1d872ae0574d561c51ee825661d420d7d1fe551cd6421f39f94e04')
for name,funcs in [('proposal.py',('propose','seeds','source_state','numeric_domain')),('observe.py',('stable','witness_ready','next_fact'))]:
 def get(p):return {x.name:ast.dump(x,include_attributes=False) for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef)}
 a,b=get(R/name),get(old/name);ck(all(a[f]==b[f] for f in funcs))
for name in ('proposal.py','observe.py'):
 q=subprocess.run([sys.executable,'-B',str(R/name),'--preflight'],capture_output=True,timeout=10,check=True)
 r=json.loads(q.stdout);ck(not q.stderr and r['source_reads']==r['network_requests']==r['reservations_created']==0)
ck((old/'reservation.json').is_file() and not (old/'proposal.private.json').exists())
ck(not any((R/f).exists() for f in ('authorized.json','reservation.json','proposal.private.json','observe-authorized.json','observe-reservation.json','next-close.private.json')))
r=P.safe_module().safe_failure('SOURCE_STATE',RuntimeError('SYNTHETIC_SENTINEL'));ck('SYNTHETIC_SENTINEL' not in json.dumps(r) and r['exception_class']=='OTHER')
out=dict(status='PASS_INDEPENDENT_R3_PUBLIC_IMPORT_DELTA',checks=n,source_reads=0,network_requests=0,reservations_created=0,actual_proposal='NOT_RUN',old_reservation_preserved=True)
(R/'independent-r3-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n');print(json.dumps(out,sort_keys=True))
