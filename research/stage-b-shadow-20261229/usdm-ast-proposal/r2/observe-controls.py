"""Synthetic next-close causal and source-state controls; no source DB."""
import os,copy,json,sqlite3
from types import SimpleNamespace
import proposal as P
import observe as O
os.umask(0o077);N=0
def ck(v):
 global N
 assert v;N+=1
def bad(fn):
 try:fn()
 except Exception:return True
 return False
def row(i,rx=None,wit=None):
 return {'label':i*60000,'index':i+1,'rx':rx or 100+i*10,'witness':wit or 102+i*10,'bar':{'o':str(i+1),'c':str(i+2),'x':True},'event':i*60000+59999}
old=[row(i) for i in range(6)]
epoch={'boot':'synthetic-boot','invocation':'synthetic-invocation','start_mono_ns':10,'scope':'KLINE'}
service={'pid':'123','epoch':epoch}
b={'generation':1,'segment':2,'connected_mono_ns':30,'last_index':6,'source':'synthetic','scope':'SYNTHETIC'}
proposal={'observed_service':service,'binding':b,'input_rows':old,'cut_mono_ns':160,'minimum_label_exclusive':old[-1]['label'],'predicates':P.propose(old,160)}
w={'observed_service':service,'binding':b,'witness_mono_ns':170,'proposal_sha256':'synthetic-not-real'}
new={**b,'last_index':7};nxt=old[1:]+[row(6,180,182)]
ck(not O.stable(proposal,w,service,b))
ck(O.stable(proposal,w,service,new))
f=O.next_fact(proposal,w,service,new,nxt,190)
ck(f['reference_direction']=='UP' and f['fixed_predicates']==proposal['predicates'] and f['risk_mapping']=='HOLD')
ck(bad(lambda:O.stable(proposal,w,service,{**new,'last_index':8})))
for k,v in [('generation',3),('segment',3),('connected_mono_ns',31),('source','other'),('scope','other')]:
 ck(bad(lambda:O.stable(proposal,w,service,{**new,k:v})))
ck(bad(lambda:O.stable(proposal,w,{**service,'pid':'456'},new)))
ck(bad(lambda:O.stable(proposal,w,{**service,'epoch':{**epoch,'boot':'other'}},new)))
ck(bad(lambda:O.stable(proposal,w,{**service,'epoch':{**epoch,'invocation':'other'}},new)))
for key,val in [('rx',170),('label',420000),('witness',191)]:
 z=copy.deepcopy(nxt);z[-1][key]=val
 ck(bad(lambda:O.next_fact(proposal,w,service,new,z,190)))
z=copy.deepcopy(nxt);z[-2]['bar']['c']='777'
ck(bad(lambda:O.next_fact(proposal,w,service,new,z,190)))
z=copy.deepcopy(nxt);z[-1]['bar']['c']='1e-2000000'
ck(bad(lambda:O.next_fact(proposal,w,service,new,z,190)))
# Independent minimal synthetic schema: no witness then late witness then timely witness.
d=sqlite3.connect(':memory:')
d.execute('PRAGMA application_id=1145459274');d.execute('PRAGMA user_version=1')
d.execute('CREATE TABLE meta(scope,source)');d.execute("INSERT INTO meta VALUES('SYNTHETIC','synthetic')")
d.execute('CREATE TABLE sessions(generation,connected_mono,state)');d.execute("INSERT INTO sessions VALUES(1,30,'ACTIVE')")
d.execute('CREATE TABLE segments(generation,segment,last_index,state)');d.execute("INSERT INTO segments VALUES(1,2,7,'ACTIVE')")
d.execute('CREATE TABLE observations(generation,segment,record_index,witness_mono)');d.execute('INSERT INTO observations VALUES(1,2,7,NULL)')
S=SimpleNamespace(SCOPE='SYNTHETIC',SOURCE='synthetic',J=SimpleNamespace(APP_ID=1145459274,VERSION=1))
ck(P.source_state(d,S,epoch,190)==new)
ck(not O.witness_ready(d,new,190))
d.execute('UPDATE observations SET witness_mono=191');ck(not O.witness_ready(d,new,190))
d.execute('UPDATE observations SET witness_mono=182');ck(O.witness_ready(d,new,190))
ck(bad(lambda:P.source_state(d,S,{**epoch,'start_mono_ns':31},190)))
d.execute("UPDATE sessions SET state='HOLD'");ck(bad(lambda:P.source_state(d,S,epoch,190)))
ck(not any((P.R/x).exists() for x in ('authorized.json','reservation.json','proposal.private.json','commit-witness.private.json','observe-authorized.json','observe-reservation.json','next-close.private.json','next-close-witness.private.json')))
out={'status':'PASS_SYNTHETIC_SINGLE_NEXT_CLOSE_CAUSAL_PAIR','checks':N,'actual_source_reads':0,'market_requests':0,'positions_proposed':0,'economic_scoring':0,'real_orders':0,'virtual_fills':0}
P.store(P.R/'observe-controls-technical.json',out);print(json.dumps(out,sort_keys=True))
