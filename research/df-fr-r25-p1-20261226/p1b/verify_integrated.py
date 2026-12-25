from pathlib import Path
import importlib.util,sys,sqlite3,subprocess,tempfile,shutil,hashlib,json
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('adapter',root/'integrated_recovery.py')
a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
R=Path(tempfile.mkdtemp(prefix='p1b-integrated-'))
c={}
def eq(n,x,y):
 c[n]=x==y
 if x!=y:raise AssertionError((n,x,y))
def rej(n,fn,m):
 try:fn()
 except ValueError as e:eq(n,str(e),m)
 else:raise AssertionError((n,'accepted'))
def start(n):
 p=R/(n+'.sqlite');a.init(p);return p
def fill(p,begin,end):
 for i in range(begin,end+1):eq('apply_'+str(i),a.apply(p,i),'APPLIED')
def crash(p,i,kind):return subprocess.run([sys.executable,'-I','-B',str(root/'integrated_recovery.py'),str(p),str(i),kind],capture_output=True,text=True).returncode
def change(p,sql):
 d=sqlite3.connect(p);d.execute(sql);d.commit();d.close()
# Original intact fixed reference and full candidate result.
b=start('base');fill(b,1,8);ref=a.inspect(b)
eq('eight_effects',ref['effects'],8);eq('eight_outbox',ref['outbox'],8);eq('full_expected_summary',ref['result_sha'],a.BASE);eq('full_expected_ledger',ref['ledger_sha'],a.LEDGER)
# Independent raw byte order oracle, no reliance on candidate result function.
d=sqlite3.connect(b); ledger=b''.join(d.execute('select ledger from cases where id=?',(cid,)).fetchone()[0] for cid in a.IDS)
eq('independent_raw_bytes',len(ledger),463232);eq('independent_raw_ledger',hashlib.sha256(ledger).hexdigest(),a.LEDGER)
d.close()
x=start('resume');fill(x,1,3)
eq('before_exit',crash(x,4,'before'),76);eq('rollback_prefix',a.inspect(x)['watermark'],3)
eq('after_exit',crash(x,4,'after'),77);eq('ack_lost_prefix',a.inspect(x)['watermark'],4)
eq('resume_after_commit',a.apply(x,4),'REPLAY')
with ThreadPoolExecutor(2) as pool:vals=list(pool.map(lambda _:a.apply(x,5),range(2)))
eq('same_key_concurrent',sorted(vals),['APPLIED','REPLAY'])
fill(x,6,8);eq('resume_full_exact',a.inspect(x),ref)
eq('repeat_eight',[a.apply(x,i) for i in range(1,9)],['REPLAY']*8);eq('repeat_no_effect',a.inspect(x),ref)
rej('bad_task',lambda:a.apply(x,1,task='bad'),'TASK')
rej('bad_case',lambda:a.apply(x,1,cid=a.IDS[1]),'CASE')
y=start('pending');rej('skipped_prefix',lambda:a.apply(y,2),'SEQUENCE');fill(y,1,2)
z=R/'old.sqlite';shutil.copyfile(y,z);a.revoke(y)
rej('stale',lambda:a.apply(y,3),'STALE');rej('revoked',lambda:a.apply(y,3,expected_epoch=2),'REVOKED')
rej('old_snapshot_with_new_epoch',lambda:a.apply(z,3,expected_epoch=2),'STALE')
eq('revoked_no_effect',a.inspect(y)['watermark'],2)
for n,sql,reason in [('bad_w','update progress set w=7','PREFIX'),('missing_effect','delete from effects where seq=1','EFFECT'),('missing_outbox','delete from outbox where seq=1','OUTBOX')]:
 p=R/(n+'.sqlite');shutil.copyfile(b,p);change(p,sql);rej(n,lambda:a.inspect(p),reason)
# Known synthetic wrong payload with internally consistent summary from another case, as in FR047.
p=R/'wrong-ledger.sqlite';shutil.copyfile(b,p)
d=sqlite3.connect(p);v=d.execute('select ledger,summary from cases where id=?',(a.IDS[1],)).fetchone();d.execute('update cases set ledger=?,summary=? where id=?',(*v,a.IDS[0]));d.commit();d.close()
rej('known_wrong_ledger',lambda:a.inspect(p),'EXPECTED_LEDGER')
eq('source_unchanged',hashlib.sha256((root/'recovery.py').read_bytes()).hexdigest(),a.SOURCE)
print(json.dumps({'status':'PASS_SCOPED_FR044_INTEGRATION','checks':{k:v for k,v in c.items() if not k.startswith('apply_')},'final':ref,'original_unchanged':True,'scope':'fixed synthetic case ledger only; no engine checkpoint mid-case, no actual market, no formal M9/G2'},sort_keys=True))
