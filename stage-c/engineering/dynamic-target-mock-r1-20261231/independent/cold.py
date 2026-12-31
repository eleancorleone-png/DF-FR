import pathlib,hashlib,subprocess,sys,shutil,json,sqlite3,collections,os
SRC=pathlib.Path('/home/northstarlab/df-fr-c-dynamic-target-r1-20261231-private');DST=pathlib.Path('/home/northstarlab/df-fr-c-dynamic-target-r1-cold-20261231-private')
pins={'dynamic_gate.py':'da6cb8e36551a129333f02dbf823c92f631f025410b08864ab9b30b5710d194c','controls.py':'c7b23ab8b040f6cb59cc1c16cf45e4c343d75622cdf28cb6791a94ad18c51b37','df_fr_c/__init__.py':'7636852efef05ff990a677fc9b9bfac875082420f38e0f69377d73f697ff12ea','df_fr_c/ledger_mock.py':'bf8a4a5d3d19adbb4bda24e424f2fc267a8e61225f33c231bc574bf44bd4d97a','df_fr_c/ledger_oracle.py':'dff91a1b398769d66a5a10044ae548fdaf97b9d2bbf1cf880d85623e98b623c1','df_fr_c/mock_contract.py':'675936b0b19760e49d8d30e8463299395b6a4791221834b36db84a869599ddac'}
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
def call(c,a,obj=None,code=0,fault='none'):
 cmd=[sys.executable,'-B',str(DST/'dynamic_gate.py'),str(c),a,'--fault',fault]
 if obj is not None:cmd+=['--json',json.dumps(obj)]
 p=subprocess.run(cmd,cwd=DST,capture_output=True,text=True)
 ck(p.returncode==code and not p.stderr,'process '+a+str(code))
 return json.loads(p.stdout) if p.stdout else None
def proof(c,cash,holding,events,decisions,fees,nfacts,paused):
 r=call(c,'recover')
 ck(r['cash']==cash and r['holding']==holding and r['ledger_events']==events and r['decisions']==decisions and r['fees']==fees and r['real_orders']==r['external_dispatches']==0 and r['paused']==paused,'economic state')
 d=sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True);d.execute('pragma query_only=ON')
 ck(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity')
 ck(d.execute('pragma application_id').fetchone()==(0x44464352,),'scope')
 rows=d.execute('select seq,source_id,payload,payload_sha256,receipt,linked_event from source_facts order by seq').fetchall()
 ck(len(rows)==nfacts and [x[0] for x in rows]==list(range(1,nfacts+1)),'facts')
 head=sha({'scope':'STAGE_C_DYNAMIC_ARTIFICIAL_TARGET_R1_ONLY','journal':'EMPTY'})
 for row in rows:
  ck(hashlib.sha256(row[2].encode()).hexdigest()==row[3],'payload identity');head=sha([head,list(row)])
 ck(d.execute('select id,event_count,head from authority_checkpoint').fetchall()==[(1,nfacts,head)],'chain')
 rows=d.execute('select event_id,mock_account,unit,delta from postings order by event_id,ordinal').fetchall()
 tot=collections.Counter();wallet=collections.Counter()
 for e,a,u,v in rows:
  tot[e,u]+=v
  if a=='wallet':wallet[u]+=v
 ck(all(v==0 for v in tot.values()) and wallet['PAPER']==cash and wallet['COUPON']==holding,'literal sums')
 d.close();return r
c=DST/'case-normal';call(c,'init');initial=proof(c,1000,0,2,0,0,0,False)
t=target(1,q,6)
for bad in ({**t,'target_ticks':7},{**t,'tick':2},{**t,'strategy':'OTHER'},{**t,'version':True},{**t,'account':'OTHER'},{**t,'source':'OTHER'},{**t,'qualification_sha':sha({**q,'real_execution_authorized':True})},{**t,'scope':'REAL'},{**t,'target_ticks':6.0}):call(c,'target',bad,code=2)
call(c,'target',t,code=72,fault='precommit');ck(proof(c,1000,0,2,0,0,0,False)==initial,'rollback target')
call(c,'target',t,code=71,fault='postcommit')
i=call(c,'target',t);ck(i['status']=='REPLAY_IDENTICAL_NO_NEW_EFFECT','target committed')
call(c,'export');(c/'intent-01.json').unlink()
call(c,'target',target(1,q,2),code=2);call(c,'target',target(2,q2,4),code=2)
before=proof(c,1000,0,2,1,0,1,False);r=report(1,i,6)
call(c,'report',{**r,'side':'SELL'},code=2);call(c,'report',{**r,'qty_ticks':5},code=2)
call(c,'report',r,code=72,fault='precommit');ck(proof(c,1000,0,2,1,0,1,False)==before,'rollback report')
call(c,'report',r,code=71,fault='postcommit');after=proof(c,849,6,3,1,1,2,False)
before_bytes=digest(c/'mock.sqlite');ck(call(c,'report',r)==after and digest(c/'mock.sqlite')==before_bytes,'report no replay')
i=call(c,'target',target(2,q2,4));call(c,'report',report(2,i,-2));proof(c,898,4,4,2,2,4,False)
i=call(c,'target',target(3,q2,4));ck(i['delta']==0,'no-op')
call(c,'export');(c/'intent-03.json').unlink();call(c,'target',target(3,q2,2),code=2);proof(c,898,4,4,3,2,5,False)
i=call(c,'target',target(4,q,0));call(c,'pause',code=72,fault='precommit')
proof(c,898,4,4,4,2,6,False)
call(c,'pause',code=71,fault='postcommit');call(c,'export');(c/'paused.json').unlink()
call(c,'target',target(5,q,1),code=2);call(c,'report',report(4,i,-4));proof(c,997,0,5,4,3,8,True)
# Actual isolated single-evidence corruption, independent of diagnostic export tests.
for name,op in [('pending','DELETE FROM source_facts WHERE seq=(SELECT MAX(seq) FROM source_facts)'),('noop','DELETE FROM source_facts WHERE seq=(SELECT MAX(seq) FROM source_facts)'),('pause','DELETE FROM source_facts WHERE seq=(SELECT MAX(seq) FROM source_facts)'),('checkpoint','UPDATE authority_checkpoint SET head=\'bad\''),('report','UPDATE source_facts SET linked_event=NULL WHERE seq=2'),('economic','DELETE FROM postings WHERE event_id=\'L03\' AND ordinal=0')]:
 a=DST/('case-corrupt-'+name);call(a,'init')
 if name=='pause':call(a,'pause')
 else:
  x=call(a,'target',target(1,q,0 if name=='noop' else 3))
  if name in ('report','economic'):call(a,'report',report(1,x,3))
 with sqlite3.connect(a/'mock.sqlite') as db:db.execute(op)
 h=digest(a/'mock.sqlite')
 for method,obj in [('recover',None),('inspect',None),('target',target(2,q,4))]:call(a,method,obj,code=2);ck(digest(a/'mock.sqlite')==h,'corruption fail closed')
for n,pin in pins.items():ck(digest(SRC/n)==digest(DST/n)==pin,'unchanged')
receipt={'status':'GO_R1_LIMITED_SYNTHETIC_DURABLE_AUTHORITY','checks':N,'original_projection_loss_cases_fixed':3,'single_authoritative_evidence_corruption_cases':6,'precommit_faults_rolled_back':3,'postcommit_lost_responses_reconciled':3,'target_count':4,'final_ledger_events':5,'final_source_facts':8,'final_cash_ticks':997,'final_holding_ticks':0,'final_fee_ticks':3,'real_orders':0,'external_dispatches':0,'actual_execution':'NOT_RUN','scope':'Fixed-price injected fully synthetic reports, two fixture identities only; no venue, matching, real credentials, authority, production, coordinated DB corruption/rollback or host loss guarantee.'}
with (DST/'actual-cold-technical.json').open('x') as f:json.dump(receipt,f,sort_keys=True)
print(json.dumps(receipt,sort_keys=True))

