# Only fresh temporary synthetic database; never actual source inputs.
import sqlite3,tempfile,time,threading
from pathlib import Path
from snapshot import snapshot_rows,active_metadata
N=0
def need(x):
    global N
    if not x:raise AssertionError('CONTROL_FAILED')
    N+=1
with tempfile.TemporaryDirectory(prefix='isolated-custody-') as d:
    path=Path(d)/'fixture.sqlite'
    with sqlite3.connect(path,isolation_level=None) as w:
        need(w.execute('pragma journal_mode=DELETE').fetchone()[0]=='delete')
        w.execute('pragma synchronous=FULL')
        w.execute('create table observations(seq integer, open_ms integer,event_ms integer,generation integer,segment integer,record_index integer,received_mono integer,bar blob,envelope blob,receipt blob,witness_mono integer)')
        w.execute('create table sessions(generation integer,state text)');w.execute('create table segments(generation integer,segment integer,state text)');w.execute("insert into sessions values(1,'ACTIVE')");w.execute("insert into segments values(1,1,'ACTIVE')")
        w.executemany('insert into observations values(?,?,?,?,?,?,?,?,?,?,?)',[(i,i*10,i*10+1,1,1,i,i*100,b'synthetic',b'fixture',b'proof',i*100+1) for i in range(1,241)])
    need(active_metadata(path)==((1,1),))
    before=snapshot_rows(path,1,1,1,240,240)
    need(type(before) is tuple and all(type(x) is tuple for x in before))
    errors=[];latency=[]
    def writer():
        t=time.monotonic()
        try:
            with sqlite3.connect(path,timeout=5,isolation_level=None) as w:
                w.execute('pragma synchronous=FULL');w.execute('begin immediate')
                w.execute('insert into observations values(?,?,?,?,?,?,?,?,?,?,?)',(241,2410,2411,1,1,241,24100,b'new',b'fixture',b'proof',24101));w.commit()
            latency.append(time.monotonic()-t)
        except sqlite3.Error as e:errors.append(type(e).__name__)
    t=threading.Thread(target=writer);t.start();time.sleep(6);t.join(timeout=1)
    need(not t.is_alive() and not errors and len(latency)==1 and latency[0]<5)
    need(snapshot_rows(path,1,1,1,240,240)==before)
    need(snapshot_rows(path,1,1,241,241,1)[0][7]==b'new')
    with sqlite3.connect(path) as w:w.execute("update sessions set state='CLOSED'")
    need(active_metadata(path)==())
    # Detect altered exposed row in final comparison, without mutating snapshots.
    with sqlite3.connect(path) as w:w.execute('update observations set bar=? where seq=1',(b'changed',))
    need(snapshot_rows(path,1,1,1,240,240)!=before and before[0][7]==b'synthetic')
    for args in [(1,1,1,242,242),(1,1,1,1,2),(1,2,1,1,1)]:
        try:snapshot_rows(path,*args);raise AssertionError('Expected refusal')
        except ValueError:need(True)
print('PASS',N,'writer_committed_during_replay_delay',True,'synthetic_only',True)
