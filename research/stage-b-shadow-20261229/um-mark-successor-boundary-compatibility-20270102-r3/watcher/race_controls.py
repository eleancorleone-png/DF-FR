import sqlite3,contextlib
from unittest.mock import patch
import watcher as W
import admission as A
q=sqlite3.connect(':memory:')
q.executescript("CREATE TABLE sessions(g INTEGER,state TEXT);INSERT INTO sessions VALUES(1,'ACTIVE');CREATE TABLE observations(seq INTEGER,event_ms INTEGER,g INTEGER,segment INTEGER,received_mono INTEGER,witness_mono INTEGER,next_funding_ms INTEGER)")
q.executemany('INSERT INTO observations VALUES(?,?,?,?,?,?,?)',[(1,1000,1,1,1,2,10000),(2,2000,1,1,3,4,10000),(3,3000,1,1,5,6,10000),(4,4000,1,2,7,8,10000)])
@contextlib.contextmanager
def read(_):yield q
def call(cut):return W.mark_status(None,None,None,cut,1,1,10000,1000)
def reject(fn,reason):
 try:fn()
 except ValueError as e:assert str(e)==reason;return
 raise AssertionError('unexpected accept')
with patch.object(W.M,'short_read',read),patch.object(W.M,'db_contract',lambda *_:None):
 assert call(5)[0] is None # a newer row committed between the cut and the read
 assert call(7)[0] is None # next committed record, not a future witness
 reject(lambda:call(8),'MARK_WITNESS_OR_SEGMENT') # newly observed segment is fail-closed
 q.execute('DELETE FROM observations WHERE seq>2');reject(lambda:call(10**11),'MARK_WITNESS_OR_SEGMENT') # stale is fail-closed
 assert W.cause_code(ValueError('MARK_WITNESS_OR_SEGMENT'))=='MARK_WITNESS_OR_SEGMENT'
 assert W.cause_code(RuntimeError('MARK_WITNESS_OR_SEGMENT'))=='UNKNOWN'
 assert W.cause_code(ValueError('sensitive hypothetical detail'))=='UNKNOWN'
cfg={'symbol':'SYNTHETICUSDT','contract_id':'fixture','boot':'fixture','kline_namespace':'old-kline'}
old={'mark_namespace':'old-mark','cfg':cfg};new={'mark_namespace':'new-mark','cfg':dict(cfg,kline_namespace='new-kline')};lineage={'predecessor_namespace':'old-mark','successor_namespace':'new-mark'}
p={'scope':'PREDECLARED_ONE_MARK_BOUNDARY','mark_scope_id':'old-mark','fact':dict(cfg,scope='UM_MARK_SCHEDULE_LOCAL_INDICATIVE_ONLY',next_funding_ms=10000)}
A.distinct_boundary(p,old,new,lineage,10001)
reject(lambda:A.distinct_boundary(p,old,new,lineage,10000),'WATCHER_ADMISSION')
reject(lambda:A.distinct_boundary(p,old,new,lineage,9999),'WATCHER_ADMISSION')
reject(lambda:A.distinct_boundary(dict(p,mark_scope_id='other'),old,new,lineage,10001),'WATCHER_ADMISSION')
reject(lambda:A.distinct_boundary(p,old,dict(new,mark_namespace='old-mark'),dict(lineage,successor_namespace='old-mark'),10001),'WATCHER_ADMISSION')
reject(lambda:A.distinct_boundary(p,old,dict(new,cfg=dict(cfg,contract_id='other')),lineage,10001),'WATCHER_ADMISSION')
print('PASS synthetic cutoff race / gap and stale HOLD / finite causes / prior distinct same-product future boundary only; requests=0')
