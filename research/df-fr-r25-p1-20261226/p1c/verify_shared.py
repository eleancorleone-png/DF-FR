import importlib.util,sys,sqlite3,subprocess,tempfile,json,gzip,base64,hashlib
from decimal import Decimal
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('shared',root/'shared_recovery.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
R=Path(tempfile.mkdtemp(prefix='p1c-'));checks={}
def eq(n,x,y):
 checks[n]=x==y
 if x!=y:raise AssertionError((n,x,y))
def rej(n,fn,reason):
 try:fn()
 except ValueError as e:eq(n,str(e),reason)
 else:raise AssertionError((n,'accepted'))
def start(n):p=R/(n+'.sqlite');a.init(p);return p
def apply(p,t,i):eq('apply_'+t+str(i),a.apply(p,t,i),'APPLIED')
def fill(p,t,s,e):
 for i in range(s,e+1):apply(p,t,i)
def crash(p,t,i,k):return subprocess.run([sys.executable,'-I','-B',str(root/'shared_recovery.py'),str(p),t,str(i),k],capture_output=True,text=True).returncode
baseline=start('baseline');fill(baseline,a.A,1,167);fill(baseline,a.B,1,8);ref=a.inspect(baseline)
eq('count_175',ref['effects'],175);eq('outbox_175',ref['outbox'],175)
eq('five_postings',[n for t,i,n in ref['funding']],[-54000,54000,54000,-54000,-54000])
eq('watermarks',ref['state'],{a.A:(1,0,167),a.B:(1,0,8)})
# independent readback using original source, not adapter's plan or summaries
d=sqlite3.connect(baseline)
m=json.loads(gzip.decompress(base64.b64decode(json.loads((root/'metrics.json').read_bytes())['derived']['base64'])))['cases']
fr=[json.loads(s) for s in (root/'funding.jsonl').read_bytes().splitlines()[:-1]]
for i,orig in enumerate(m+fr,1):
 row=d.execute('select payload from effects where task=? and seq=?',(a.A,i)).fetchone()
 eq('source_record_'+str(i),json.loads(row[0]),orig)
engine=b''.join(x[0] for x in d.execute('select payload from effects where task=? order by seq',(a.B,)))
eq('raw_engine_bytes',len(engine),463232);eq('raw_engine_sha',hashlib.sha256(engine).hexdigest(),'d45ab5cdc108c2598f77c727987bc909c8e3b7c1be4519e0c6a4818c622fd3ff')
fund=[]
for r in fr:
 c=r['case'];s=r['actual']
 if s['hold']:continue
 f=s['fills'];fund.append(int(-Decimal(c['sign'])*(Decimal(f[0]['qty'])-Decimal(f[1]['qty']))*900*Decimal(c['rate'])*1000000))
eq('independent_funding',fund,[n for t,i,n in ref['funding']])
eq('six_refused',d.execute("select count(*) from effects where task=? and outcome='REFUSED'",(a.A,)).fetchone()[0],6)
d.close()
x=start('mixed');fill(x,a.A,1,156);fill(x,a.B,1,3)
eq('before_funding_exit',crash(x,a.A,157,'before'),76);eq('before_isolated',a.inspect(x)['state'],{a.A:(1,0,156),a.B:(1,0,3)})
eq('after_engine_exit',crash(x,a.B,4,'after'),77);eq('after_engine_replay',a.apply(x,a.B,4),'REPLAY')
with ThreadPoolExecutor(2) as pool:
 futs=[pool.submit(a.apply,x,a.A,157),pool.submit(a.apply,x,a.B,5)]
 eq('independent_writers',[f.result() for f in futs],['APPLIED','APPLIED'])
eq('mixed_watermarks',a.inspect(x)['state'],{a.A:(1,0,157),a.B:(1,0,5)})
fill(x,a.A,158,167);fill(x,a.B,6,8);eq('mixed_exact',a.inspect(x),ref)
eq('repeat_175',sum(a.apply(x,t,i)=='REPLAY' for t,n in [(a.A,167),(a.B,8)] for i in range(1,n+1)),175);eq('replay_unchanged',a.inspect(x),ref)
y=start('revoke');apply(y,a.A,1);apply(y,a.B,1)
rej('cross_task_payload',lambda:a.apply(y,a.A,2,row=a.PLANS[a.B][1]),'BIND')
rej('unknown_task',lambda:a.apply(y,'bad',1),'TASK')
rej('wrong_sequence',lambda:a.apply(y,a.B,3),'SEQ')
a.revoke(y,a.A);rej('stale',lambda:a.apply(y,a.A,2),'STALE');rej('revoked',lambda:a.apply(y,a.A,2,epoch=2),'REVOKED')
eq('other_task_continues',a.apply(y,a.B,2),'APPLIED')
eq('partition_revocation',a.inspect(y)['state'],{a.A:(2,1,1),a.B:(1,0,2)})
print(json.dumps({'status':'PASS_SCOPED_MIXED_SYNTHETIC_PARTITIONS','checks':{k:v for k,v in checks.items() if not k.startswith(('apply_','source_record_'))},'source_records_exact':167,'final':ref,'both_tasks_fixed':True,'limits':'known synthetic results, local single DB; no live data, external delivery or formal M9'},sort_keys=True))
