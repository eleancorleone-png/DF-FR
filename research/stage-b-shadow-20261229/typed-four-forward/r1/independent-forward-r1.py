import sys,subprocess,json,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
import forward as F,consumer as C
R=Path(__file__).parent;old=R.parent/'df-fr-typed-four-forward-20261229-private';n=0
def ck(x):
 global n
 assert x
 n+=1
ck(C.h(R/'forward.py')=='5f55ca876a5f6e94be5ee388631d94015d192c81100a1677f05714c118a5ce0d')
ck(C.h(R/'lock.json')=='f0f39d3d7fbace6b80e622d7115adab393ffe3ad154e7ec9878f8584b29263d5')
l=json.loads((R/'lock.json').read_bytes());ck(all(C.h(R/f)==v for f,v in l['public_files'].items()) and C.h(old/'lock.json')==l['prior_lock_sha256'])
ck((R/'consumer.py').read_bytes()==(old/'consumer.py').read_bytes())
a=subprocess.run([sys.executable,'-B',str(R/'forward.py'),'--preflight'],capture_output=True,check=True,timeout=10)
r=json.loads(a.stdout);ck(not a.stderr and r['source_reads']==r['network_requests']==r['reservations_created']==0)
e={'epoch':'SYNTH'}
F.guard(e,100,now=iter([20,30]).__next__,observe=lambda:e,unheld=lambda:None);ck(True)
for now,obs in [(iter([20,100]).__next__,lambda:e),(iter([20,30]).__next__,lambda:{'epoch':'OTHER'})]:
 try:F.guard(e,100,now=now,observe=obs,unheld=lambda:None)
 except ValueError:ck(True)
 else:ck(False)
with tempfile.TemporaryDirectory(dir=R) as td:
 p=Path(td);(p/'permanent-hold.json').touch()
 try:F.source_unheld(p)
 except ValueError:ck(True)
 else:ck(False)
ck(not any((R/f).exists() for f in ('authorization.json','attempt-reservation.json','technical.json','final-witness.json','terminal-hold.json')))
out=dict(status='PASS_INDEPENDENT_FORWARD_R1_DELTA',checks=n,source_reads=0,network_requests=0,reservations_created=0,actual_execution=False,require_normal_exit_and_final_stdout=True)
(R/'independent-forward-r1-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
