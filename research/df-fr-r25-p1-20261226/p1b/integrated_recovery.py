"""P1-B isolated synthetic FR044 adapter. No external execution or order path."""
from pathlib import Path
import hashlib,json,os,runpy,sys
ROOT=Path(__file__).resolve().parent
def need(x,m):
    if not x: raise ValueError(m)
def sha(x):return hashlib.sha256(x).hexdigest()
SOURCE='6395bf18cb8539a8157d2256d8b92864568d349f85108897f276c26967e9412c'
BASE='8a860457681fca1bd81db8a16f6399b965cdb19a5aa12b7cbeda6f3f7b6f8a2c'
TASK='b5d7f070077584a1d44bc747fe3bba0ee50078e9b6f89717f413d085f602e08e'
LEDGER='d45ab5cdc108c2598f77c727987bc909c8e3b7c1be4519e0c6a4818c622fd3ff'
need(sha((ROOT/'recovery.py').read_bytes())==SOURCE,'SOURCE')
r=runpy.run_path(str(ROOT/'recovery.py'))
F,CONF,ROWS=r['spec'](); CASES=CONF['ordered_cases']
need(r['sha'](r['enc'](CONF))==TASK,'TASK')
raw=(ROOT/'original-baseline.json').read_bytes().rstrip(b'\n')
need(sha(raw)==BASE,'BASE')
B=json.loads(raw);need(B['task_id']==TASK and B['ledger_sha']==LEDGER and len(B['cases'])==8,'BASE')
IDS=[c['case_id'] for c in CASES];need(IDS==[c['case_id'] for c in B['cases']],'ORDER')
HASHES=[c['ledger_sha'] for c in B['cases']]
def init(path):
    d=r['connect'](Path(path),create=True)
    with d:
        d.execute('insert into run values(?,?,?)',(1,TASK,r['enc'](CONF)))
        d.execute('create table progress(id integer primary key check(id=1),epoch integer not null,revoked integer not null,w integer not null)')
        d.execute('insert into progress values(1,1,0,0)')
        d.execute('create table effects(seq integer primary key,cid text unique not null,digest text not null)')
        d.execute('create table outbox(seq integer primary key,cid text unique not null,digest text not null)')
    d.close()
def check(d):
    e=d.execute('select id,epoch,revoked,w from progress').fetchall()
    need(len(e)==1 and e[0][0]==1,'PROGRESS')
    _,epoch,revoked,w=e[0]
    need(type(epoch) is int and epoch>0 and revoked in (0,1) and type(w) is int and 0<=w<=8,'PROGRESS')
    seen=r['check_db'](d,CONF)
    need(set(seen)==set(IDS[:w]),'PREFIX')
    for i,cid in enumerate(IDS[:w]):
        need(sha(seen[cid].tobytes(order='C'))==HASHES[i],'EXPECTED_LEDGER')
    expected=[(i+1,IDS[i],HASHES[i]) for i in range(w)]
    need(d.execute('select * from effects order by seq').fetchall()==expected,'EFFECT')
    need(d.execute('select * from outbox order by seq').fetchall()==expected,'OUTBOX')
    return epoch,revoked,w,seen
def apply(path,seq,expected_epoch=1,task=TASK,cid=None,phase=''):
    need(task==TASK,'TASK')
    need(type(seq) is int and 1<=seq<=8,'SEQUENCE')
    need(type(expected_epoch) is int and expected_epoch>0,'EPOCH')
    need(cid is None or cid==IDS[seq-1],'CASE')
    d=r['connect'](Path(path))
    try:
        d.execute('begin immediate')
        ep,revoked,w,seen=check(d)
        need(ep==expected_epoch,'STALE');need(not revoked,'REVOKED')
        if seq<=w:
            d.commit();return 'REPLAY'
        need(seq==w+1,'SEQUENCE')
        a=r['run_batch'](F,[CASES[seq-1]],[ROWS[seq-1]])[0]
        need(sha(a.tobytes(order='C'))==HASHES[seq-1],'COMPUTATION_BIND')
        r['put'](d,TASK,IDS[seq-1],a)
        d.execute('insert into effects values(?,?,?)',(seq,IDS[seq-1],HASHES[seq-1]))
        d.execute('insert into outbox values(?,?,?)',(seq,IDS[seq-1],HASHES[seq-1]))
        d.execute('update progress set w=? where id=1',(seq,))
        if phase=='before':os._exit(76)
        d.commit()
        if phase=='after':os._exit(77)
        return 'APPLIED'
    finally:d.close()
def inspect(path):
    d=r['connect'](Path(path))
    try:
        d.execute('begin')
        ep,revoked,w,seen=check(d)
        value={'epoch':ep,'revoked':revoked,'watermark':w,'effects':len(seen),'outbox':d.execute('select count(*) from outbox').fetchone()[0]}
        if w==8:
            q=r['result'](CONF,seen)
            value.update(result_sha=sha(r['enc'](q)),ledger_sha=sha(b''.join(seen[c].tobytes(order='C') for c in IDS)))
            need(value['result_sha']==BASE and value['ledger_sha']==LEDGER,'COMPLETE_BIND')
        return value
    finally:d.close()
def revoke(path):
    d=r['connect'](Path(path))
    try:
        d.execute('begin immediate');check(d)
        d.execute('update progress set epoch=epoch+1,revoked=1 where id=1');d.commit()
    finally:d.close()
if __name__=='__main__':
    p,seq,phase=sys.argv[1:];print(apply(p,int(seq),phase=phase),flush=True)
