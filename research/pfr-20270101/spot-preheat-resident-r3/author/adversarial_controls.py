"""Directed independent-counterexample replay. Only synthetic fixture paths."""
from pathlib import Path
import os,json,shutil
from unittest.mock import patch
import combined as c, readiness as r, stage_gate as g
from fixture_predecessor import bind_synthetic_predecessor
ROOT=Path(__file__).resolve().parent
os.umask(0o077);bind_synthetic_predecessor(c)
seed=c.LONG_PRIOR.parent
checks=[]
def ck(name,x):
 assert x,name;checks.append(name)
def denied(fn):
 try:fn()
 except Exception:return True
 return False
def mutate(name,where,field,value):
 d=ROOT/('predecessor-counter-'+name);shutil.copytree(seed,d)
 c.LONG_PRIOR=d/'prior';c.PREVIOUS_APPROVAL=d/'previous-cold-approved.private.json';c.PREVIOUS_COLD=d/'previous-cold-readback.safe.json'
 # Rebind the approval path for synthetic copy before testing only intended mutation.
 a=c.private(c.PREVIOUS_APPROVAL);a['independent_receipt_path']=str(c.PREVIOUS_COLD);c.PREVIOUS_APPROVAL.write_text(json.dumps(a))
 c.long_predecessor()
 p={'terminal':c.LONG_PRIOR/'run-technical.json','cold':c.PREVIOUS_COLD,'approval':c.PREVIOUS_APPROVAL,'attempt':c.LONG_PRIOR/'run-attempt.json'}[where]
 if field is None:p.rename(p.with_suffix('.preserved'))
 else:
  q=c.private(p);q[field]=value
  if where=='terminal' and field=='closed_unique':q['durable_witnesses']=value
  p.write_text(json.dumps(q))
 ck(name,denied(c.long_predecessor))
for args in [('exact-r2-9999','terminal','closed_unique',9999),('terminal-missing','terminal',None,None),('cold-missing','cold',None,None),('cold-lock-count','cold','released_source_fences',29),('cold-status','cold','status','HOLD'),('approval-missing','approval',None,None),('approval-terminal-pin','approval','predecessor_terminal_sha256','0'*64),('approval-cold-pin','approval','independent_receipt_sha256','0'*64),('approval-prelock-pin','approval','predecessor_prelock_private_sha256','0'*64),('attempt-retry','attempt','retries',1)]:mutate(*args)
bind_synthetic_predecessor(c)
p,t,s,j,b,m=c.modules()
from controls import fake_row
c.CAP=30
ck('chooser rejects cohort of only two',denied(lambda:c.choose({'symbols':[fake_row(1),fake_row(2)]},s,p,set())))
fixture=ROOT/'proof-regression-r1/synthetic-proof-seed'
c.R=fixture;g.R=fixture
cfg=c.private(fixture/'batch-prelock.private.json')
c.CAP=2;ck('explicit fixture width accepts fixture proof',bool(c.directory_proof(cfg)))
c.CAP=30
ck('production exact width rejects otherwise valid two-lane proof',denied(lambda:c.directory_proof(cfg)))
conn=[];t.connect=lambda *a,**kw:conn.append(1);c.modules=lambda:(p,t,s,j,b,m)
ck('direct run rejected before reservation/connection',denied(c.run) and not conn and not (fixture/'run-attempt.json').exists())
# Only the bounded readiness diagnostic is allowed shorter lease.
c.CAP=2
with patch.object(c,'remaining',return_value=r.MIN_FUTURE_NS-1):
 ck('readiness 600s lease minus 1ns rejected',denied(lambda:c.directory_proof(cfg,r.MIN_FUTURE_NS)))
with patch.object(c,'remaining',return_value=r.MIN_FUTURE_NS):
 ck('exact minimum readiness lease admitted',bool(c.directory_proof(cfg,r.MIN_FUTURE_NS)))
 ck('same lease insufficient for a fresh source connection',denied(lambda:c.directory_proof(cfg)))
out={'status':'PASS_PREHEAT_R3_DIRECTED_COUNTEREXAMPLES_SYNTHETIC_ONLY','checks':len(checks),'names':checks,'actual_market_requests':0,'actual_socket_connections':0,'actual_authorizations':0,'deployment':False}
with (ROOT/'adversarial-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(out,sort_keys=True))
