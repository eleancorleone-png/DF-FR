"""Synthetic strict-B custody seam controls. No actual private rows read."""
import tempfile,os,sqlite3,json,hashlib,runpy
from pathlib import Path
from types import SimpleNamespace
r=Path(__file__).resolve().parent
g=runpy.run_path(str(r/'host.py'));fn=g['strict_b_prior'];ns=fn.__globals__
def w(p,x):p.write_text(json.dumps(x));os.chmod(p,0o600)
def reject(f):
 try:f()
 except ValueError:return
 raise AssertionError('unexpected accept')
with tempfile.TemporaryDirectory(dir=r) as td:
 root=Path(td);b=root/'b';at=root/'at';b.mkdir();at.mkdir();ns['STRICT_B']=b;ns['STRICT_ATOMIC']=at;ns['prerequisite']=lambda *args:'prior-a'
 A=SimpleNamespace(pin=lambda *_:None,sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest(),read=lambda p:json.loads(p.read_text()))
 d={'namespace':'new-source','boot':'fixture'};c={'market_id':'fixture'}
 t={'scope':'B_SHARED_UM_INTRADAY_LEVERAGE_REFERENCE_ONLY_NO_NET','status':'HOLD_B_INCOMPLETE_REFERENCE','durable_consumer_locks':4,'actual_requests':0,'new_ws':0,'real_orders':0,'net_evaluations':0,'funding_status':'UNKNOWN_NOT_ZERO'}
 a={'scope':t['scope'],'entry_sha256':ns['STRICT_HOST_PIN'],'source_epoch':{'generation':1},'mark_epoch':{'generation':1},'prior_a_terminal_sha256':'prior-a'}
 aa={'orchestrator_sha256':ns['STRICT_ATOMIC_PIN'],'b_host_sha256':ns['STRICT_HOST_PIN'],'source_epoch':a['source_epoch'],'mark_epoch':a['mark_epoch'],'source_namespace':d['namespace'],'source_market_id':c['market_id'],'source_prelock_sha256':'pre','boot':d['boot'],'prior_a_carry_terminal_sha256':'prior-a'}
 ax={'scope':'B_INTRADAY_LEVERAGE_FRESH_RULE_LOCAL_CHAIN_NO_NET','status':'HOLD_B_CHAIN_NO_RETRY','stage':'B_INTRADAY_HOST','net_evaluations':0,'real_orders':0,'new_ws':0}
 w(b/'authorized.private.json',a);w(b/'consumer-terminal.json',t);w(b/'consumer-reserved.json',{'scope':t['scope'],'actual_requests':0,'retries':0});w(b/'window-plan.private.json',{'window_id':'fixture','source_scope':d['namespace'],'mode':'B_INTRADAY_LEVERAGE','anchor':{'boot':d['boot']}});w(b/'window-witness.private.json',{'window_id':'fixture','proof':a['mark_epoch'],'durable_witness_ns':1});w(at/'authorized.private.json',aa);w(at/'technical.json',ax);w(at/'reservation.private.json',{'scope':ax['scope'],'fresh_pair_reserved':True,'retries':0})
 db=b/'consumer.sqlite';q=sqlite3.connect(db);os.chmod(db,0o600);q.execute('CREATE TABLE commits(i,source_index,source_receive,source_witness,source_seq,witness,witness_done)')
 q.executemany('INSERT INTO commits VALUES(?,?,?,?,?,?,?)',[(i,i,10*i,10*i+1,i,10*i+2,10*i+3) for i in (1,2,3,4)]);q.commit()
 x=fn(A,d,c,'pre');assert x['locks']==4 and x['last_witness_done_ns']==43
 reject(lambda:fn(A,d,c,'different-prelock'))
 for field in ('status','durable_consumer_locks'):
  w(b/'consumer-terminal.json',dict(t,**{field:'other'}));reject(lambda:fn(A,d,c,'pre'));w(b/'consumer-terminal.json',t)
 q.execute('UPDATE commits SET witness_done=NULL WHERE i=4');q.commit();reject(lambda:fn(A,d,c,'pre'))
 q.execute('UPDATE commits SET witness_done=43 WHERE i=4');q.commit()
 q.execute('UPDATE commits SET source_index=9 WHERE i=3');q.commit();reject(lambda:fn(A,d,c,'pre'));q.close()
print('PASS sealed predecessor fixture + 5 targeted refusals; actual private reads=0')
