import pathlib,hashlib,subprocess,sys,shutil,json,sqlite3,collections
SRC=pathlib.Path('/home/northstarlab/df-fr-c-order-lifecycle-r1r1-20261231-private');DST=pathlib.Path('/home/northstarlab/df-fr-c-order-lifecycle-r1r1-cold-20261231-private')
pins={'lifecycle.py':'bd6a12a0efc9c48e8b109d3ebfe172677e6e390f98e0779b5fa01b11d098371b','controls.py':'c6ee72032d09e94a5bc140559d1d0fa1c1aff69b07ed73eb67309bde9a8246a0','df_fr_c/__init__.py':'7636852efef05ff990a677fc9b9bfac875082420f38e0f69377d73f697ff12ea','df_fr_c/ledger_mock.py':'bf8a4a5d3d19adbb4bda24e424f2fc267a8e61225f33c231bc574bf44bd4d97a','df_fr_c/ledger_oracle.py':'dff91a1b398769d66a5a10044ae548fdaf97b9d2bbf1cf880d85623e98b623c1','df_fr_c/mock_contract.py':'2ec1cc0220d5586feaf4e4849d2478efabfc87808aaf5e6cda93b74b89ecd49d'}
N=0
def ck(v,label):
 global N
 if not v:raise AssertionError(label)
 N+=1
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
DST.mkdir(mode=0o700)
for n,pin in pins.items():
 ck(digest(SRC/n)==pin,'pin');p=DST/n;p.parent.mkdir(exist_ok=True);shutil.copyfile(SRC/n,p)
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(o):return hashlib.sha256(canon(o).encode()).hexdigest()
Q={'strategy':'SYNTHETIC_TEST_ALPHA','version':1,'account':'SYNTHETIC_ACCOUNT','source':'SYNTHETIC_TEST_SOURCE','scope':'SIMULATED_QUALIFICATION_ONLY','max_target_ticks':6,'real_execution_authorized':False}
Q2={**Q,'strategy':'SYNTHETIC_TEST_BETA','version':2,'max_target_ticks':4}
def target(n,q,x):return {'scope':'SYNTHETIC_TARGET_ONLY','strategy':q['strategy'],'version':q['version'],'account':q['account'],'source':q['source'],'qualification_sha':sha(q),'tick':n,'target_ticks':x}
def rpt(i,rid,oid,side,kind,status,last=0,cum=0,fee=0,cf=0,tid=None):
 return {'scope':'SYNTHETIC_ORDER_REPORT_ONLY','source':'SYNTHETIC_TEST_SOURCE','report_id':rid,'intent_id':i,'order_id':oid,'side':side,'execution':kind,'status':status,'last_qty':last,'cumulative_qty':cum,'last_price':25 if last else 0,'last_quote':25*last,'cumulative_quote':25*cum,'fee_asset':'PAPER' if kind=='TRADE' else None,'last_fee':fee,'cumulative_fee':cf,'trade_id':tid}
def call(c,a,obj=None,code=0,fault='none'):
 cmd=[sys.executable,'-B',str(DST/'lifecycle.py'),str(c),a,'--fault',fault]
 if obj is not None:cmd+=['--json',json.dumps(obj)]
 p=subprocess.run(cmd,cwd=DST,capture_output=True,text=True)
 ck(p.returncode==code and not p.stderr,'process '+a+str(code))
 return json.loads(p.stdout) if p.stdout else None
def proof(c,cash,holding,fee,remain,rc,ru,events):
 s=call(c,'recover')
 ck(tuple(s[k] for k in ('cash','holding','fees','remaining','reserved_cash','reserved_units','ledger_events'))==(cash,holding,fee,remain,rc,ru,events),'state')
 ck(s['real_orders']==s['external_dispatches']==0,'scope')
 db=sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True);db.execute('pragma query_only=ON')
 ck(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'integrity')
 ck(db.execute('pragma application_id').fetchone()==(0x44464351,),'app')
 rows=db.execute('select seq,source_id,payload,payload_sha256,receipt,linked_event from source_facts order by seq').fetchall();head=sha({'scope':'STAGE_C_ARTIFICIAL_ORDER_LIFECYCLE_R1R1_ONLY','journal':'EMPTY'})
 for j,row in enumerate(rows,1):
  ck(row[0]==j and hashlib.sha256(row[2].encode()).hexdigest()==row[3],'source identity')
  head=sha([head,list(row)])
 ck(db.execute('select id,event_count,head from authority_checkpoint').fetchall()==[(1,len(rows),head)],'checkpoint')
 postings=db.execute('select event_id,mock_account,unit,delta from postings order by event_id,ordinal').fetchall()
 total=collections.Counter();wallet=collections.Counter();fees=0
 for e,a,u,v in postings:
  total[e,u]+=v
  if a=='wallet':wallet[u]+=v
  if a=='fee-sink' and u=='PAPER':fees+=v
 ck(all(v==0 for v in total.values()) and wallet['PAPER']==cash and wallet['COUPON']==holding and fees==fee,'literal ledger balance')
 db.close();return s
c=DST/'case-normal';call(c,'init');proof(c,1000,0,0,0,0,0,2)
i=call(c,'target',target(1,Q,6))['intent_id'];s=proof(c,1000,0,0,6,156,0,2);ck(s['uncertain'],'pending unknown')
snap={'scope':'SYNTHETIC_ACCOUNT_SNAPSHOT_ONLY','source':'SYNTHETIC_TEST_SOURCE',**{k:s[k] for k in ('cash','holding','remaining','reserved_cash','reserved_units')}}
ck(call(c,'snapshot',snap)['uncertain'],'snapshot cannot resolve unknown')
call(c,'report',rpt(i,'ack','o1','BUY','ACK','NEW'));proof(c,1000,0,0,6,156,0,2)
r=rpt(i,'buy1','o1','BUY','TRADE','PARTIALLY_FILLED',2,2,2,2,'t1')
s=call(c,'inspect');call(c,'report',r,code=72,fault='precommit');ck(call(c,'recover')==s,'precommit')
call(c,'report',r,code=71,fault='postcommit');s=proof(c,948,2,2,4,104,0,3)
h=digest(c/'mock.sqlite');ck(call(c,'report',r)==s and digest(c/'mock.sqlite')==h,'exact duplicate')
call(c,'unknown',{'intent_id':i});call(c,'cancel_request',{'intent_id':i})
gap=rpt(i,'badcancel','o1','BUY','CANCEL','CANCELED',cum=4,cf=3);call(c,'report',gap,code=2);proof(c,948,2,2,4,104,0,3)
r=rpt(i,'buy2','o1','BUY','TRADE','PARTIALLY_FILLED',2,4,1,3,'t2');call(c,'report',r);s=proof(c,897,4,3,2,52,0,4);ck(s['cancel_pending'] and s['uncertain'],'late fill')
call(c,'report',rpt(i,'cancel','o1','BUY','CANCEL','CANCELED',cum=4,cf=3));proof(c,897,4,3,0,0,0,4)
i=call(c,'target',target(2,Q2,0))['intent_id'];proof(c,897,4,3,4,0,4,4)
call(c,'report',rpt(i,'sell1','o2','SELL','TRADE','PARTIALLY_FILLED',1,1,0,0,'t3'));proof(c,922,3,3,3,0,3,5)
call(c,'pause');call(c,'target',target(3,Q,1),code=2)
call(c,'report',rpt(i,'sell2','o2','SELL','TRADE','FILLED',3,4,2,2,'t4'));s=proof(c,995,0,5,0,0,0,6);ck(s['paused'],'pause preserved')
bad={**snap,'cash':999};ck(call(c,'snapshot',bad)['status']=='HOLD_CONTRADICTORY_SOURCE','snapshot contradiction')
ck(call(c,'recover')['status']=='HOLD_CONTRADICTORY_SOURCE','snapshot durable')
def filled(c):
 call(c,'init');iid=call(c,'target',target(1,Q,2))['intent_id']
 r=rpt(iid,'rep1','order1','BUY','TRADE','FILLED',2,2,1,1,'tr1');s=call(c,'report',r)
 ck(s['remaining']==0 and s['holding']==2 and s['status']=='RECONCILED_SYNTHETIC_ONLY','terminal')
 return iid,r
a=DST/'case-terminal-unseen';iid,r=filled(a)
z=rpt(iid,'rep2','order1','BUY','TRADE','PARTIALLY_FILLED',1,1,1,1,'tr2')
s=call(a,'report',z);ck(s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['ledger_events']==3 and s['holding']==2,'unseen terminal hold')
call(a,'target',target(2,Q2,3),code=2)
# Actual conflict transition after terminal, both original counterexamples.
def fact_count(c):
 with sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True) as d:return d.execute('select count(*) from source_facts').fetchone()[0]
for name,newrid in [('report_id_conflict',False),('trade_id_conflict',True)]:
 a=DST/('case-'+name);iid,r=filled(a);z={**r,'last_fee':2,'cumulative_fee':2}
 if newrid:z['report_id']='rep2'
 n=fact_count(a);call(a,'report',z,code=72,fault='precommit')
 ck(fact_count(a)==n and call(a,'recover')['status']=='RECONCILED_SYNTHETIC_ONLY','conflict rollback')
 call(a,'report',z,code=71,fault='postcommit')
 s=proof(a,949,2,1,0,0,0,3)
 ck(s['status']=='HOLD_CONTRADICTORY_SOURCE' and fact_count(a)==n+1,'conflict durable')
 h=digest(a/'mock.sqlite');ck(call(a,'report',z)==s and digest(a/'mock.sqlite')==h,'conflict replay')
 call(a,'target',target(2,Q2,3),code=2)
# Equivalent retransmission with new report identity reserves alias and creates no posting.
a=DST/'case-alias';iid,r=filled(a);n=fact_count(a)
alias={**r,'report_id':'alias1'}
s=call(a,'report',alias);ck(s['status']=='RECONCILED_SYNTHETIC_ONLY' and s['ledger_events']==3 and fact_count(a)==n+1,'durable alias')
h=digest(a/'mock.sqlite');call(a,'report',alias);ck(digest(a/'mock.sqlite')==h,'alias replay')
for z in ({**alias,'source':'OTHER'},{**alias,'order_id':'WRONG'},{**alias,'last_qty':3},{**alias,'scope':'REAL'},{**alias,'last_price':50}):
 call(a,'report',z,code=2);ck(fact_count(a)==n+1 and digest(a/'mock.sqlite')==h,'untrusted conflict no authority')
s=call(a,'report',{**alias,'last_fee':2,'cumulative_fee':2})
ck(s['status']=='HOLD_CONTRADICTORY_SOURCE' and fact_count(a)==n+2 and s['ledger_events']==3,'changed alias held')
call(a,'target',target(2,Q2,3),code=2)
# Pending same trade conflict; legitimate remaining fill resolves exposure, not contradiction.
a=DST/'case-pending';call(a,'init');iid=call(a,'target',target(1,Q,4))['intent_id']
r=rpt(iid,'p1','oP','BUY','TRADE','PARTIALLY_FILLED',2,2,1,1,'pt')
call(a,'report',r);s=call(a,'report',{**r,'last_fee':2,'cumulative_fee':2});ck(s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['reserved_cash']==52,'pending conflict reservation')
call(a,'target',target(2,Q,1),code=2)
s=call(a,'report',rpt(iid,'p2','oP','BUY','TRADE','FILLED',2,4,1,2,'pt2'))
s=proof(a,898,4,2,0,0,0,4);ck(s['status']=='HOLD_CONTRADICTORY_SOURCE','known settlement no hold clear')
call(a,'target',target(2,Q2,3),code=2)
for n,pin in pins.items():ck(digest(SRC/n)==digest(DST/n)==pin,'unchanged')
rec={'status':'GO_R1R1_LIMITED_SYNTHETIC_TRADE_CONTRADICTION','checks':N,'original_counterexamples_fixed':2,'equivalent_trade_alias_durable':True,'changed_alias_durable_hold':True,'untrusted_cases_denied':5,'pending_conflict_reserve_and_known_settlement':True,'conflict_precommit_rollback_and_postcommit_recovery':True,'normal_partial_both_sides_and_reserves_pass':True,'unseen_postterminal_trade_holds':True,'snapshot_match_unknown_and_mismatch_durable_pass':True,'real_orders':0,'external_dispatches':0,'actual_execution':'NOT_RUN','limits':'Same-scope plausible synthetic trade conflicts only; nontrade conflicts, external provenance and matcher/venue are unsupported.'}
with (DST/'actual-cold-technical.json').open('x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))

