import sys,json,subprocess,ast
from pathlib import Path
sys.dont_write_bytecode=True
import forward as F,consumer as C
R=Path(__file__).parent;O=R.parent/'df-fr-typed-four-forward-r1-20261229-private';n=0
def ck(x):
 global n
 assert x
 n+=1
ck(C.h(R/'lock.json')=='2381acfe3dff14e853b94712826100bdf840fc2aa75ee3f241943a4635d9d438')
ck(C.h(R/'forward.py')=='86ddf44da46b5ae4f8904f693fabcc96f4f5bc1ae5b8af07111170edab5ef2ce')
l=json.loads((R/'lock.json').read_bytes());ck(all(C.h(R/f)==v for f,v in l['public_files'].items()) and C.h(O/'lock.json')==l['prior_r1_lock_sha256'])
ck((R/'consumer.py').read_bytes()==(O/'consumer.py').read_bytes() and len(C.candidates())==4)
def fun(p):return {x.name:ast.dump(x,include_attributes=False) for x in ast.parse(p.read_text()).body if isinstance(x,ast.FunctionDef)}
a,b=fun(R/'forward.py'),fun(O/'forward.py');ck(all(a[k]==v for k,v in b.items() if k!='actual'))
ck(F.FUTURE_BARS==15 and F.DEADLINE_SECONDS==960 and F.POLL_SECONDS==2 and len(list(range(2,F.FUTURE_BARS+2)))==15 and (F.FUTURE_BARS-1)*8==112)
q=subprocess.run([sys.executable,'-B',str(R/'forward.py'),'--preflight'],capture_output=True,check=True,timeout=10);x=json.loads(q.stdout);ck(not q.stderr and x['source_reads']==x['network_requests']==x['reservations_created']==0)
try:F.guard({'epoch':'SYNTH'},100,now=iter([99,100]).__next__,observe=lambda:{'epoch':'SYNTH'},unheld=lambda:None)
except ValueError:ck(True)
else:ck(False)
ck(not any((R/f).exists() for f in ('authorization.json','attempt-reservation.json','technical.json','final-witness.json','terminal-hold.json')))
ck((O/'attempt-reservation.json').is_file() and (O/'final-witness.json').is_file())
out=dict(status='PASS_INDEPENDENT_EXTENDED_WINDOW_DELTA',checks=n,source_reads=0,network_requests=0,reservations_created=0,actual_execution=False,future_closes=15,reference_steps=112)
(R/'independent-extended-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n');print(json.dumps(out,sort_keys=True))
