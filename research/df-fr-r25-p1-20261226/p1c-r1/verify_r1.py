import importlib.util,sys,sqlite3,subprocess,tempfile,json,hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
r=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('candidate',r/'shared_recovery.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
tmp=Path(tempfile.mkdtemp(prefix='p1c-r1-'));checks={}
def eq(n,x,y):
 checks[n]=x==y
 if x!=y:raise AssertionError((n,x,y))
def reject(n,fn,reason):
 try:fn()
 except ValueError as e:eq(n,str(e),reason)
 else:raise AssertionError(n)
def job(p,phase):return subprocess.run([sys.executable,'-I','-B','-c','import runpy,sys; m=runpy.run_path(sys.argv[1]);m["init"](sys.argv[2],sys.argv[3])',str(r/'shared_recovery.py'),str(p),phase],capture_output=True,text=True)
def init(p):
 try:a.init(p);return 'CREATED'
 except ValueError as e:return str(e)
p=tmp/'race.db'
with ThreadPoolExecutor(2) as ex:vals=list(ex.map(lambda _:init(p),range(2)))
eq('concurrent_bootstrap',sorted(vals),['CREATED','EXISTS'])
eq('concurrent_zero_state',a.inspect(p)['state'],{a.A:(1,0,0),a.B:(1,0,0)})
reject('no_overwrite',lambda:a.init(p),'EXISTS')
x=tmp/'before.db';eq('precommit_exit',job(x,'before').returncode,76);eq('interrupted_file_retained',x.exists(),True)
# Let the same ordinary local SQLite runtime recover its own journal on read; no reused state or deletion.
d=sqlite3.connect(x);eq('no_partial_tables',d.execute("select name from sqlite_master where type='table'").fetchall(),[]);d.close()
reject('no_automatic_reuse',lambda:a.init(x),'EXISTS')
y=tmp/'after.db';eq('postcommit_exit',job(y,'after').returncode,77);eq('before_ack_empty_effects',a.inspect(y)['effects'],0);eq('after_commit_zero_watermarks',a.inspect(y)['state'],{a.A:(1,0,0),a.B:(1,0,0)})
reject('after_commit_reinit_reject',lambda:a.init(y),'EXISTS')
eq('five_frozen_amounts',[a.exact_micros(s) for s in ['-.054','.054','.054','-.054','-.054']],[-54000,54000,54000,-54000,-54000])
eq('signed_limits',[a.exact_micros('-9223372036854.775808'),a.exact_micros('9223372036854.775807')],[-2**63,2**63-1])
for n,v,m in [('submicro_positive','0.0000001','AMOUNT_GRID'),('submicro_negative','-0.0000001','AMOUNT_GRID'),('infinite','Infinity','AMOUNT_NONFINITE'),('nan','NaN','AMOUNT_NONFINITE'),('positive_overflow','9223372036854.775808','AMOUNT_RANGE'),('negative_overflow','-9223372036854.775809','AMOUNT_RANGE'),('float_input',0.054,'AMOUNT_FORMAT'),('bool_input',True,'AMOUNT_FORMAT'),('bad_string','not-a-decimal','AMOUNT_FORMAT'),('huge_exponent','1e999','AMOUNT_RANGE')]:
 reject(n,lambda v=v:a.exact_micros(v),m)
rr=subprocess.run([sys.executable,'-I','-B',str(r/'verify_shared.py')],capture_output=True,check=True)
eq('prior_receipt_exact',hashlib.sha256(rr.stdout).hexdigest(),'b0193f37da3fe24a18b618b17df0fbe9f677204c3b417e0e0262bc1e33c782fb')
print(json.dumps({'status':'PASS_SCOPED_COLD_REVIEW_CORRECTIONS','checks':checks,'prior_receipt_sha256':hashlib.sha256(rr.stdout).hexdigest(),'prior_full_175_regression':'EXACT','scope':'fixed synthetic local files only, no external authorization or unknown result claim'},sort_keys=True))
