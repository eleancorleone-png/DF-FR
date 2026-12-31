import pathlib,shutil,hashlib,json,subprocess,sys,sqlite3,fcntl,os
SRC=pathlib.Path('/home/northstarlab/df-fr-c-target-intent-mock-20261231-private')
DST=pathlib.Path('/home/northstarlab/df-fr-c-target-intent-mock-cold-20261231-private')
pins={'target_gate.py':'d54bfe5d51ee7f65e466743f40cd54500c7469a1e7936a825847b0f71781f91a','controls.py':'f357e5bb394ff8fd246c1d02d8bf7b71050e95fe087de2069073a56539d67828','df_fr_c/__init__.py':'7636852efef05ff990a677fc9b9bfac875082420f38e0f69377d73f697ff12ea','df_fr_c/ledger_mock.py':'6d8b5b3eb0d5c8f815df2f7fe91b2b5c06c3ec83c9921dc3717584f1c134a749','df_fr_c/ledger_oracle.py':'dff91a1b398769d66a5a10044ae548fdaf97b9d2bbf1cf880d85623e98b623c1','df_fr_c/mock_contract.py':'7dc0c286717269d087608aff2980124660f60c8a88107f7035311969fdeab2f3','df_fr_c/unknown_effect.py':'b6acf5d14f9db8e0c4cefdbaed9651df9aab8ff76e5a8d91a93782981d272edd','df_fr_c/unknown_effect_oracle.py':'97768c224a9ff2a59c31fef999fb48a2176b3e2721acb406f1dcdc0324cd23eb'}
N=0
def ck(x,label):
 global N
 if not x:raise AssertionError(label)
 N+=1
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
DST.mkdir(mode=0o700)
for k,s in pins.items():
 p=SRC/k;q=DST/k
 ck(digest(p)==s,'source pin')
 q.parent.mkdir(exist_ok=True)
 shutil.copyfile(p,q);ck(digest(q)==s,'copied pin')
T={'schema':'synthetic-target-v1','strategy':'FIXTURE_ONLY','version':'1','account':'PAPER_ONLY','target_ticks':3}
C={'schema':'synthetic-control-v1','mode':'MOCK','strategy':'FIXTURE_ONLY','version':'1','account':'PAPER_ONLY','allow':True,'paused':False,'max_target_ticks':3}
def run(case,op,*args):
 p=subprocess.run([sys.executable,'-B',str(DST/'target_gate.py'),str(case),op,*args],cwd=DST,capture_output=True,text=True)
 ck(not p.stderr,'stderr')
 return p.returncode,json.loads(p.stdout)
def opt(t,v):return ('--'+t+'-json',json.dumps(v))
case=DST/'case-cold';ck(run(case,'init')==(0,{'status':'CREATED_MOCK_ONLY'}),'init')
db=case/'mock.sqlite';h=digest(db);ip=case/'intent.json'
for typ,val in [('target',None),('target',[]),('target',{**T,'strategy':'OTHER'}),('target',{**T,'target_ticks':3.0}),('target',{**T,'target_ticks':True}),('control',{**C,'allow':1}),('control',{**C,'max_target_ticks':4}),('control',{**C,'paused':True}),('control',{**C,'mode':'REAL'})]:
 ck(run(case,'run',*opt(typ,val))[0]==2,'invalid input');ck(digest(db)==h and not ip.exists(),'no mutation')
lock=os.open(case/'writer.lock',os.O_RDWR|os.O_CREAT,0o600)
try:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 ck(run(case,'run')[0]==2,'contention');ck(digest(db)==h and not ip.exists(),'contended state')
finally:os.close(lock)
rc,j=run(case,'fault');ck(rc==0 and j=={'status':'HOLD_LOCAL_RESPONSE_LOST','source_facts':5,'reserve':26,'real_orders':0},'fault result')
def audit(case,expected):
 db=sqlite3.connect((case/'mock.sqlite').as_uri()+'?mode=ro',uri=True)
 ck(db.execute('pragma integrity_check').fetchall()==[('ok',)],'integrity')
 ck(not db.execute('pragma foreign_key_check').fetchall(),'FK')
 ck(db.execute('pragma application_id').fetchone()==(0x44464355,),'app id')
 ck(db.execute('select count(*) from postings').fetchone()==(9,),'postings count')
 tab=[r[0] for r in db.execute("select name from sqlite_master where type='table'")]
 db.close()
 p=subprocess.run([sys.executable,'-B','-m','df_fr_c.unknown_effect','reconcile',str(case/'mock.sqlite')],cwd=DST,capture_output=True,text=True)
 ck(p.returncode==0,'reconcile')
 x=json.loads(p.stdout)
 for k,v in expected.items():ck(x[k]==v,'literal '+k)
audit(case,{'source_facts':5,'ledger_events':2,'posting_rows':9,'cash':949,'holding':2,'remaining':1,'reserve':26,'fees':1,'unknown':True,'phase':'PARTIAL_UNKNOWN_REMAINDER'})
h=digest(db);orig=ip.read_bytes()
ck(run(case,'run',*opt('control',{**C,'paused':True}))[0]==2 and digest(db)==h,'paused denial')
ip.unlink()
ck(run(case,'run')[0]==2 and digest(db)==h and not ip.exists(),'missing intent denied')
ip.write_bytes(orig)
ip.write_text('{}')
ck(run(case,'run')[0]==2 and digest(db)==h,'tamper denied')
ip.write_bytes(orig)
rc,j=run(case,'run');ck(rc==0 and j['status']=='PASS_FIXED_MOCK_TARGET_INTENT_FEEDBACK' and j['real_orders']==j['external_dispatches']==0,'resume')
audit(case,{'source_facts':7,'ledger_events':2,'posting_rows':9,'cash':949,'holding':2,'remaining':0,'reserve':0,'fees':1,'unknown':False,'phase':'CONFIRMED_CANCELLED_REMAINDER'})
h=digest(db)
ck(run(case,'run')==(0,j) and digest(db)==h,'repeat immutable')
ck(ip.read_bytes()==orig,'durable intent immutable')
for k,s in pins.items():ck(digest(SRC/k)==s and digest(DST/k)==s,'unchanged originals')
receipt={'status':'GO_FIXED_ARTIFICIAL_TARGET_INTENT_ONLY','checks':N,'baseline_commit':'f4e1efaf27e4eb6a099b357bc56e8f19e52d2b27','bundle_modules_exact':6,'independent_fresh_case':True,'negative_inputs':9,'contention_denied':True,'lost_response_prefix_facts':5,'missing_intent_denied':True,'tamper_denied':True,'paused_denied':True,'final_source_facts':7,'final_ledger_events':2,'final_postings':9,'duplicate_unchanged':True,'external_dispatches':0,'real_orders':0,'actual_execution':'NOT_RUN','limitations':'Synthetic fixed fixture only; no live account, independent venue acknowledgment, genuine authorization, dynamic strategy admission, or production authority.'}
with (DST/'actual-cold-technical.json').open('x') as f:json.dump(receipt,f,sort_keys=True)
print(json.dumps(receipt,sort_keys=True))

