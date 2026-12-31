import pathlib,hashlib,subprocess,sys,shutil,json,sqlite3,collections,os
SRC=pathlib.Path('/home/northstarlab/df-fr-c-dynamic-target-mock-20261231-private');DST=pathlib.Path('/home/northstarlab/df-fr-c-dynamic-target-cold-20261231-private');OLD=pathlib.Path('/home/northstarlab/df-fr-c-target-intent-mock-20261231-private')
pins={'dynamic_gate.py':'39be9cd854e8a3114127dea7cb679908655eea5ba8d6186e7c93add0051c0bc7','controls.py':'aa0020b5fe53463f6a0140aeb93c091044530688ceb292187451a124b8d9053d','df_fr_c/__init__.py':'7636852efef05ff990a677fc9b9bfac875082420f38e0f69377d73f697ff12ea','df_fr_c/ledger_mock.py':'bf8a4a5d3d19adbb4bda24e424f2fc267a8e61225f33c231bc574bf44bd4d97a','df_fr_c/ledger_oracle.py':'dff91a1b398769d66a5a10044ae548fdaf97b9d2bbf1cf880d85623e98b623c1','df_fr_c/mock_contract.py':'cac56959723643ef7c3e551bae9012cea920c0492c7ade342718ae47f0aa0f07'}
N=0
def ck(v,label):
 global N
 if not v:raise AssertionError(label)
 N+=1
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
DST.mkdir(mode=0o700)
for n,pin in pins.items():
 ck(digest(SRC/n)==pin,'pin');q=DST/n;q.parent.mkdir(exist_ok=True);shutil.copyfile(SRC/n,q)
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(o):return hashlib.sha256(canon(o).encode()).hexdigest()
q={'strategy':'SYNTHETIC_TEST_ALPHA','version':1,'account':'SYNTHETIC_ACCOUNT','source':'SYNTHETIC_TEST_SOURCE','scope':'SIMULATED_QUALIFICATION_ONLY','max_target_ticks':6,'real_execution_authorized':False}
q2={**q,'strategy':'SYNTHETIC_TEST_BETA','version':2,'max_target_ticks':4}
def target(n,qual,x):return {'scope':'SYNTHETIC_TARGET_ONLY','strategy':qual['strategy'],'version':qual['version'],'account':qual['account'],'source':qual['source'],'qualification_sha':sha(qual),'tick':n,'target_ticks':x}
def report(n,i,d):return {'scope':'SYNTHETIC_CONFIRMED_FIXTURE_FACT','source':'SYNTHETIC_TEST_SOURCE','report_id':f'R-{n}','intent_id':i['intent_id'],'side':'BUY' if d>0 else 'SELL','qty_ticks':abs(d),'price_paper_ticks':25,'fee_paper_ticks':1}
def call(c,a,obj=None,code=0,crash=False):
 cmd=[sys.executable,'-B',str(DST/'dynamic_gate.py'),str(c),a]
 if obj is not None:cmd+=['--json',json.dumps(obj)]
 if crash:cmd+=['--fault-after-commit']
 p=subprocess.run(cmd,cwd=DST,capture_output=True,text=True)
 ck(p.returncode==code and not p.stderr,'process '+a+str(code))
 return json.loads(p.stdout) if p.stdout else None
def state(c,cash,holding,events,decisions,fees):
 r=call(c,'inspect')
 ck(r['cash']==cash and r['holding']==holding and r['ledger_events']==events and r['decisions']==decisions and r['fees']==fees and r['real_orders']==r['external_dispatches']==0,'economic state')
 return r
c=DST/'case-normal';call(c,'init');state(c,1000,0,2,0,0)
t=target(1,q,6)
for bad in ({**t,'target_ticks':7},{**t,'tick':2},{**t,'strategy':'OTHER'},{**t,'version':True},{**t,'account':'OTHER'},{**t,'source':'OTHER'},{**t,'qualification_sha':sha({**q,'real_execution_authorized':True})},{**t,'scope':'REAL'},{**t,'target_ticks':6.0}):call(c,'target',bad,code=2)
i=call(c,'target',t);ck(i['delta']==6,'delta')
call(c,'target',target(2,q2,4),code=2)
r=report(1,i,6);call(c,'report',{**r,'side':'SELL'},code=2);call(c,'report',{**r,'qty_ticks':5},code=2);call(c,'report',r,code=71,crash=True)
call(c,'recover');state(c,849,6,3,1,1)
i=call(c,'target',target(2,q2,4));ck(i['delta']==-2,'sell');call(c,'report',report(2,i,-2));state(c,898,4,4,2,2)
i=call(c,'target',target(3,q2,4));ck(i['delta']==0,'no-op');state(c,898,4,4,3,2)
i=call(c,'target',target(4,q,0));ck(i['delta']==-4,'close');call(c,'pause');call(c,'report',report(4,i,-4));state(c,997,0,5,4,3)
call(c,'target',target(5,q,1),code=2)
d=sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True)
ck(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity')
rows=d.execute('select event_id,mock_account,unit,delta from postings order by event_id,ordinal').fetchall()
tot=collections.Counter();wallet=collections.Counter()
for e,a,u,v in rows:
 tot[e,u]+=v
 if a=='wallet':wallet[u]+=v
ck(all(v==0 for v in tot.values()) and wallet['PAPER']==997 and wallet['COUPON']==0,'literal sums')
d.close()
db=c/'mock.sqlite';before=digest(db);call(c,'report',report(4,i,-4));ck(digest(db)==before,'repeat no write')
# Separate isolated loss cases. Remove only our own synthetic evidence deliberately.
p=DST/'case-lost-pending';call(p,'init');t=target(1,q,3);i=call(p,'target',t);ck(i['delta']==3,'pending admission')
oldbytes=(p/'intent-01.json').read_bytes();(p/'intent-01.json').unlink()
after=call(p,'inspect');new=call(p,'target',target(1,q,2))
loss_pending=after['decisions']==0 and new['status']=='AWAITING_SYNTHETIC_REPORT' and new['intent_id']!=i['intent_id'];ck(loss_pending,'counterexample pending')
z=DST/'case-lost-noop';call(z,'init');i=call(z,'target',target(1,q,0));(z/'intent-01.json').unlink()
after=call(z,'inspect');new=call(z,'target',target(1,q,1))
loss_noop=after['decisions']==0 and new['status']=='AWAITING_SYNTHETIC_REPORT' and new['intent_id']!=i['intent_id'];ck(loss_noop,'counterexample no-op')
a=DST/'case-lost-pause';call(a,'init');call(a,'pause');(a/'paused.json').unlink();new=call(a,'target',target(1,q,1));loss_pause=new['status']=='AWAITING_SYNTHETIC_REPORT';ck(loss_pause,'counterexample pause')
for n,pin in pins.items():ck(digest(SRC/n)==digest(DST/n)==pin,'unchanged')
receipt={'status':'HOLD_DURABLE_CONTROL_AND_INTENT_LOSS','checks':N,'normal_synthetic_path_pass':True,'normal_final_account_cash_ticks':997,'normal_final_holding_ticks':0,'normal_fees_ticks':3,'normal_final_ledger_events':5,'lost_pending_replaced':loss_pending,'lost_noop_replaced':loss_noop,'lost_pause_bypassed':loss_pause,'real_orders':0,'external_dispatches':0,'actual_execution':'NOT_RUN','scope':'Synthetic isolated counterexamples to missing terminal-file detection; no hostile production claims.'}
with (DST/'actual-cold-technical.json').open('x') as f:json.dump(receipt,f,sort_keys=True)
print(json.dumps(receipt,sort_keys=True))

