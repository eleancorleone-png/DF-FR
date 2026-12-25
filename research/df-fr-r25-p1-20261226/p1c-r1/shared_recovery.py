"""Shared case-result transaction candidate for fixed synthetic DF-FR evidence only."""
import base64,gzip,hashlib,json,os,sqlite3,sys,runpy
from pathlib import Path
from decimal import Decimal, InvalidOperation
ROOT=Path(__file__).resolve().parent
def need(x,m):
    if not x: raise ValueError(m)
def enc(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(x): return hashlib.sha256(x).hexdigest()
def exact_micros(value):
    need(type(value) is str and 0<len(value)<=128,'AMOUNT_FORMAT')
    try:d=Decimal(value)
    except InvalidOperation:raise ValueError('AMOUNT_FORMAT')
    need(d.is_finite(),'AMOUNT_NONFINITE')
    need(abs(d.as_tuple().exponent)<=128,'AMOUNT_RANGE')
    numerator,denominator=d.as_integer_ratio()
    q,r=divmod(numerator*1000000,denominator)
    need(r==0,'AMOUNT_GRID');need(-(2**63)<=q<2**63,'AMOUNT_RANGE')
    return q
def fixed():
    m=gzip.decompress(base64.b64decode(json.loads((ROOT/'metrics.json').read_bytes())['derived']['base64'],validate=True))
    z=(ROOT/'funding.jsonl').read_bytes()
    need(sha(m)=='348068b33e70fff83dc31330c0a9f386502722dda57769043324f1a29f622984','METRICS')
    need(sha(z)=='85e78cc4f5c81107a730c28a91e75a1348b0ab4a61b363f2c5a89de0a71aeef5','FUNDING')
    a=[]
    for c in json.loads(m)['cases']:a.append(('metric:'+c['case_id'],enc(c),'OBSERVED',None))
    for i,c in enumerate(map(json.loads,z.splitlines()[:-1])):
        f=c['actual']['funding_events'];o=c['actual']['hold']
        need(len(f)==(0 if o else 1),'FUND_SHAPE')
        a.append((f'funding:{i}',enc(c),'REFUSED' if o else 'POSTED',None if o else exact_micros(f[0]['value'])))
    need(len(a)==167 and len({x[0] for x in a})==167,'COUNT')
    a_task=sha(enc([(cid,sha(payload),n,o) for cid,payload,o,n in a]))
    need(sha((ROOT/'recovery.py').read_bytes())=='6395bf18cb8539a8157d2256d8b92864568d349f85108897f276c26967e9412c','ENGINE_SOURCE')
    r=runpy.run_path(str(ROOT/'recovery.py'));F,conf,rows=r['spec']()
    b_task=r['sha'](r['enc'](conf));need(b_task=='b5d7f070077584a1d44bc747fe3bba0ee50078e9b6f89717f413d085f602e08e','ENGINE_TASK')
    raw=(ROOT/'original-baseline.json').read_bytes().rstrip(b'\n')
    need(sha(raw)=='8a860457681fca1bd81db8a16f6399b965cdb19a5aa12b7cbeda6f3f7b6f8a2c','ENGINE_BASELINE')
    refs=json.loads(raw)['cases'];cs=conf['ordered_cases']
    actual=r['run_batch'](F,cs,rows); b=[]
    for c,result,ref in zip(cs,actual,refs):
        payload=result.tobytes(order='C');need(c['case_id']==ref['case_id'] and sha(payload)==ref['ledger_sha'],'ENGINE_RESULT')
        b.append((c['case_id'],payload,'ENGINE_RESULT',None))
    need(len(b)==8 and sha(b''.join(x[1] for x in b))=='d45ab5cdc108c2598f77c727987bc909c8e3b7c1be4519e0c6a4818c622fd3ff','ENGINE_LEDGER')
    return a_task,b_task,{a_task:a,b_task:b}
A,B,PLANS=fixed()
def connect(p):
 d=sqlite3.connect(p,timeout=20,isolation_level=None);d.execute('pragma journal_mode=DELETE');d.execute('pragma synchronous=FULL');d.execute('pragma foreign_keys=ON');return d
def init(p,phase=''):
 need(phase in ('','before','after'),'PHASE')
 try:fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600)
 except FileExistsError:raise ValueError('EXISTS')
 os.close(fd)
 d=connect(p)
 try:
    d.executescript("""
 BEGIN IMMEDIATE;
 CREATE TABLE state(task TEXT PRIMARY KEY,epoch INTEGER NOT NULL,revoked INTEGER NOT NULL,w INTEGER NOT NULL);
 CREATE TABLE effects(task TEXT NOT NULL,seq INTEGER NOT NULL,cid TEXT NOT NULL,digest TEXT NOT NULL,outcome TEXT NOT NULL,payload BLOB NOT NULL,PRIMARY KEY(task,seq),UNIQUE(task,cid),FOREIGN KEY(task) REFERENCES state(task));
 CREATE TABLE funding(task TEXT NOT NULL,seq INTEGER NOT NULL,micros INTEGER NOT NULL,PRIMARY KEY(task,seq),FOREIGN KEY(task,seq) REFERENCES effects(task,seq));
 CREATE TABLE outbox(task TEXT NOT NULL,seq INTEGER NOT NULL,digest TEXT NOT NULL,PRIMARY KEY(task,seq),FOREIGN KEY(task,seq) REFERENCES effects(task,seq));
 """)
    for t in PLANS:d.execute('insert into state values(?,1,0,0)',(t,))
    if phase=='before':os._exit(76)
    d.commit()
    if phase=='after':os._exit(77)
 finally:d.close()
def check(d,t):
 need(t in PLANS,'TASK')
 row=d.execute('select epoch,revoked,w from state where task=?',(t,)).fetchall()
 need(len(row)==1,'STATE')
 e,r,w=row[0];need(type(e) is int and e>0 and r in (0,1) and type(w) is int and 0<=w<=len(PLANS[t]),'STATE')
 expected=[(i,c,sha(p),o,p) for i,(c,p,o,n) in enumerate(PLANS[t][:w],1)]
 need(d.execute('select seq,cid,digest,outcome,payload from effects where task=? order by seq',(t,)).fetchall()==expected,'EFFECT')
 need(d.execute('select seq,micros from funding where task=? order by seq',(t,)).fetchall()==[(i,n) for i,(c,p,o,n) in enumerate(PLANS[t][:w],1) if n is not None],'FUNDING')
 need(d.execute('select seq,digest from outbox where task=? order by seq',(t,)).fetchall()==[(i,h) for i,c,h,o,p in expected],'OUTBOX')
 return e,r,w
def apply(p,t,seq,epoch=1,row=None,phase=''):
 need(t in PLANS,'TASK');need(type(seq) is int and 1<=seq<=len(PLANS[t]),'SEQ');need(type(epoch) is int and epoch>0,'EPOCH')
 c,payload,o,n=PLANS[t][seq-1]
 if row is not None: need(type(row) is tuple and row==(c,payload,o,n) and type(row[3]) is type(n),'BIND')
 d=connect(p)
 try:
    d.execute('begin immediate');e,r,w=check(d,t)
    need(e==epoch,'STALE');need(not r,'REVOKED')
    if seq<=w:d.commit();return 'REPLAY'
    need(seq==w+1,'SEQ')
    h=sha(payload);d.execute('insert into effects values(?,?,?,?,?,?)',(t,seq,c,h,o,payload))
    if n is not None:d.execute('insert into funding values(?,?,?)',(t,seq,n))
    d.execute('insert into outbox values(?,?,?)',(t,seq,h));d.execute('update state set w=? where task=?',(seq,t))
    if phase=='before':os._exit(76)
    d.commit()
    if phase=='after':os._exit(77)
    return 'APPLIED'
 finally:d.close()
def revoke(p,t):
 d=connect(p)
 try:
    d.execute('begin immediate');check(d,t);d.execute('update state set epoch=epoch+1,revoked=1 where task=?',(t,));d.commit()
 finally:d.close()
def inspect(p):
 d=connect(p)
 try:
    d.execute('begin');need(d.execute('pragma quick_check').fetchall()==[('ok',)],'INTEGRITY');need(not d.execute('pragma foreign_key_check').fetchall(),'FK')
    need({x[0] for x in d.execute('select task from state')}==set(PLANS),'TASK_SET')
    state={t:check(d,t) for t in PLANS}
    vals=d.execute('select task,seq,cid,digest,outcome,payload from effects order by task,seq').fetchall()
    funds=d.execute('select task,seq,micros from funding order by task,seq').fetchall()
    out=d.execute('select task,seq,digest from outbox order by task,seq').fetchall()
    return {'state':state,'effects':len(vals),'funding':funds,'outbox':len(out),'effects_digest':sha(enc([x[:-1] for x in vals]))}
 finally:d.close()
if __name__=='__main__':
 p,t,seq,phase=sys.argv[1:];print(apply(p,t,int(seq),phase=phase),flush=True)
