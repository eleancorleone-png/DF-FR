import hashlib,json,gzip,sys
from pathlib import Path
from fractions import Fraction as F
from dataclasses import replace
A=Path.home()/'df-fr-pfr23-cross-flow-20261231-private'
sys.path.insert(0,str(A));import study_r1 as R1;import study_r2 as R2
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(fn,r):
 try:fn()
 except R2.Hold as e:ck(str(e)==r)
 else:raise AssertionError(r)
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
ck(h(A/'study_r2.py')=='7fb0408795786054ae81d5415b3ccbb4b6ef00107f7d7a08061a39eb2f630d9b')
ck(h(A/'run3/receipt.json')=='49ba850ae0c06b07dd66e4d3ed022427764f63b58fcd8c370b8a38544a33e6ef')
l=600000;cut=(l+61000)*1000000
def impossible(M):return [M.fact('SPOT',l,-1,offset=4000,wit_ms=400),M.fact('UM_LINEAR',l,1,offset=4050,wit_ms=500)]
ck(R1.feature(impossible(R1),l,cut)['cross_flow']==2)
reject(lambda:R2.feature(impossible(R2),l,cut),'SYNTHETIC_CLOCK_ORDER')
s=R2.fact('SPOT',l,-1,offset=300,wit_ms=400);u=R2.fact('UM_LINEAR',l,1,offset=400,wit_ms=500)
ck(s.event*1000000==s.received_ns and u.event*1000000==u.received_ns)
ck(R2.feature([s,u],l,cut)['cross_flow']==2)
reject(lambda:R2.feature([s,R2.fact('UM_LINEAR',l,1,offset=401,wit_ms=500)],l,cut),'SYNTHETIC_CLOCK_ORDER')
reject(lambda:R2.feature([s,replace(u,received_ns=u.event*1000000-1)],l,cut),'SYNTHETIC_CLOCK_ORDER')
reject(lambda:R2.feature([s,replace(u,witnessed_ns=cut)],l,cut),'INCOMPLETE_PAIR')
ck(R2.feature([s,u,replace(u,witnessed_ns=cut+1,wire='not parsed')],l,cut)==R2.feature([s,u],l,cut))
def refs(M):
 e=M.quotes(F(10000),cut+60*10**9,1);z=M.quotes(F(10001),e.event_ns+60*10**9,1);return e,z
e,z=refs(R1);ck(R1.mature_outcome(e,z,cut,-1)[2]<0)
e,z=refs(R2)
for fee in (-1,F(-1,10),True,False,'0',None,float('nan'),float('inf'),float(0)):
 reject(lambda:R2.mature_outcome(e,z,cut,fee),'HOLD_FEE_BPS')
p=R2.mature_outcome(e,z,cut,F(1,3));zero=R2.mature_outcome(e,z,cut,0)
ck(zero[2]==0 and zero[3]==zero[1])
ck(p[2]==(e.ask+z.bid)/e.mid/3 and p[3]==p[1]-p[2])
# Bound delta: compare preserved original R2 author output to independently verified R1.
for folder in ('run2','run3'):
 ck(gzip.decompress((A/folder/'synthetic_rows.json.gz').read_bytes())==(A/folder/'synthetic_rows.json').read_bytes())
a,b=[json.loads(gzip.decompress((A/folder/'synthetic_rows.json.gz').read_bytes())) for folder in ('run2','run3')]
ck(len(a)==len(b)==3600)
def content(x):return {k:v for k,v in x.items() if k not in ('plan_sha256','decision_sha256')}
for x,y in zip(a,b):
 ck(content(x)==content(y))
 ck(y['decision_sha256']==R2.digest({k:y[k] for k in ('label','cut_ns','seed','world','features','intent','plan_sha256')}))
p,q=[json.loads((A/folder/'plan.json').read_text()) for folder in ('run2','run3')]
ck({k:v for k,v in p.items() if k!='id'}=={k:v for k,v in q.items() if k!='id'})
r,s=[json.loads((A/folder/'receipt.json').read_text()) for folder in ('run2','run3')]
ck(r['worlds']==s['worlds'])
ck(s['controls']==32 and s['rows']==3600 and s['market_requests']==s['real_data_reads']==s['real_orders']==0)
print(json.dumps({'status':'GO_SYNTHETIC_R2_DELTA_COLD','checks':n,'fixed_rows_unchanged':3600,'old_counterexamples_reproduced_and_rejected':2,'author_controls':32,'actual_clock_sync':'NOT_RUN','financial_efficacy':'NOT_RUN','real_data_reads':0,'market_requests':0,'real_orders':0},sort_keys=True))
