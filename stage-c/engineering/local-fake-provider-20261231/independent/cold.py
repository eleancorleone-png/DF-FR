import pathlib,hashlib,subprocess,sys,json,sqlite3,collections
SRC=pathlib.Path('/home/northstarlab/df-fr-c-local-provider-20261231-private');DST=pathlib.Path('/home/northstarlab/df-fr-c-local-provider-cold-20261231-private')
N=0
def ck(v,k):
 global N
 if not v:raise AssertionError(k)
 N+=1
def sha(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fmt(n,k):return f'{n//10**k}.{n%10**k:0{k}d}'
Q={'strategy':'SYNTHETIC_TEST_ALPHA','version':1,'account':'SYNTHETIC_ACCOUNT','source':'SYNTHETIC_TEST_SOURCE','scope':'SIMULATED_QUALIFICATION_ONLY','max_target_ticks':6,'real_execution_authorized':False}
Q2={**Q,'strategy':'SYNTHETIC_TEST_BETA','version':2,'max_target_ticks':4}
def grant(q):return {'schema':'synthetic-esa-test-grant/v1','qualification_sha':sha(q),'status':'SIMULATED_QUALIFICATION_ONLY','strategy':q['strategy'],'version':q['version'],'account':q['account'],'source':q['source'],'max_target_ticks':q['max_target_ticks'],'first_tick':1,'valid_until_tick':9,'actual_qualification':'NOT_RUN','real_execution_authorized':False}
A={'schema':'synthetic-owner-control/v1','mode':'OFFLINE_MOCK_ONLY','controller':'SIMULATED_OWNER_FIXTURE','account':'SYNTHETIC_ACCOUNT','revision':1,'grant_hashes':sorted(sha(grant(x)) for x in (Q,Q2)),'real_execution_authorized':False,'credential_access':False,'external_dispatch_allowed':False}
def revoke(r=1):return {'schema':'synthetic-owner-control-revoke/v1','mode':'OFFLINE_MOCK_ONLY','controller':'SIMULATED_OWNER_FIXTURE','account':'SYNTHETIC_ACCOUNT','activation_sha':sha(A),'expected_revision':r,'real_execution_authorized':False}
def target(n,q,x):
 t={'scope':'SYNTHETIC_TARGET_ONLY','strategy':q['strategy'],'version':q['version'],'account':q['account'],'source':q['source'],'qualification_sha':sha(q),'tick':n,'target_ticks':x}
 return {'schema':'synthetic-strategy-target-boundary/v1','mode':'OFFLINE_MOCK_ONLY','target':t,'grant':grant(q),'control_revision':1,'activation_sha':sha(A)}
def call(c,a,obj=None,code=0,fault='none'):
 cmd=[sys.executable,'-B',str(DST/'lifecycle.py'),str(c),a,'--fault',fault]
 if obj is not None:cmd+=['--json',json.dumps(obj)]
 p=subprocess.run(cmd,cwd=DST,capture_output=True,text=True)
 ck(p.returncode==code and not p.stderr,'process '+a+str(code))
 return json.loads(p.stdout) if p.stdout else None
def raw(i,n,side,qty,execution,status,last=0,cum=0,fee=0,trade=-1,order=7):
 cid='SYN'+i[:32];cancel=execution=='CANCELED'
 return {'subscriptionId':17,'event':{'e':'executionReport','E':202,'s':'SYNBASESYNQUOTE','c':'CXL'+i[:32] if cancel else cid,'S':side,'o':'LIMIT','f':'GTC','q':fmt(qty,3),'p':'250.00','P':'0','F':'0','g':-1,'C':cid if cancel else '', 'x':execution,'X':status,'r':'NONE','i':order,'l':fmt(last,3),'z':fmt(cum,3),'L':'250.00' if last else '0','n':fmt(fee,2),'N':'SYNQUOTE' if execution=='TRADE' else None,'T':201,'t':trade,'I':n,'w':False,'m':False,'M':False,'O':200,'Z':fmt(cum*25,2),'Y':fmt(last*25,2),'Q':'0','V':'NONE'}}
def changed(r,**kw):return {**r,'event':{**r['event'],**kw}}
def query(i,side,qty,status,cum,order=7):
 return {'symbol':'SYNBASESYNQUOTE','clientOrderId':'SYN'+i[:32],'side':side,'orderId':order,'status':status,'executedQty':fmt(cum,3),'cummulativeQuoteQty':fmt(cum*25,2),'origQty':fmt(qty,3),'time':200,'updateTime':202,'type':'LIMIT','timeInForce':'GTC','price':'250.00'}
def account(cash,holding,rcash=0,runits=0):
 return {'uid':777,'accountType':'SPOT','permissions':['SPOT'],'canTrade':False,'canDeposit':False,'canWithdraw':False,'updateTime':202,'balances':[{'asset':'SYNBASE','free':fmt(holding-runits,3),'locked':fmt(runits,3)},{'asset':'SYNQUOTE','free':fmt(cash-rcash,2),'locked':fmt(rcash,2)}]}
def facts(c):
 with sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True) as d:
  return [json.loads(x[0]) for x in d.execute('select payload from source_facts order by seq')]
def proof(c,cash,holding,fees,rem,rc,ru,events):
 s=call(c,'recover');ck(tuple(s[k] for k in ('cash','holding','fees','remaining','reserved_cash','reserved_units','ledger_events'))==(cash,holding,fees,rem,rc,ru,events),'state')
 d=sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True)
 ck(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');ck(d.execute('pragma application_id').fetchone()==(0x44464357,),'app')
 rows=d.execute('select seq,source_id,payload,payload_sha256,receipt,linked_event from source_facts order by seq').fetchall();head=sha({'scope':'STAGE_C_ARTIFICIAL_LOCAL_PROVIDER_ONLY','journal':'EMPTY'})
 for j,row in enumerate(rows,1):
  ck(row[0]==j and hashlib.sha256(row[2].encode()).hexdigest()==row[3],'source')
  head=sha([head,list(row)])
 ck(d.execute('select id,event_count,head from authority_checkpoint').fetchall()==[(1,len(rows),head)],'authority')
 f=facts(c)
 for j,x in enumerate(f):
  if x['kind'] in ('report','trade_alias','report_identity_conflict','terminal_conflict'):
   ck(j+1<len(f) and f[j+1]['kind']=='raw_trace' and f[j+1]['data']['normalized']==(x['data']['report'] if x['kind']=='report_identity_conflict' else x['data']),'pair')
 tot=collections.Counter();wallet=collections.Counter()
 for e,a,u,v in d.execute('select event_id,mock_account,unit,delta from postings order by event_id,ordinal'):
  tot[e,u]+=v
  if a=='wallet':wallet[u]+=v
 ck(all(v==0 for v in tot.values()) and wallet['PAPER']==cash and wallet['COUPON']==holding,'literal balance');d.close();return s
def start(name,n=4):
 c=DST/('case-'+name);call(c,'init');call(c,'activate',A);i=call(c,'target',target(1,Q,n))['intent_id'];return c,i,{'intent_id':i}
def effect(c,i):return c/('provider-'+i+'.json')
c,i,o=start('cold',6)
ack=raw(i,9001,'BUY',6,'NEW','NEW',order=101)
call(c,'send',o,code=2);call(c,'ingress',ack,code=2)
d=call(c,'prepare',o);ck(not d['dispatch_allowed'],'inert');call(c,'ingress',ack,code=2)
before=call(c,'inspect');n=len(facts(c))
call(c,'send',o,code=72,fault='precommit');ck(call(c,'recover')==before and len(facts(c))==n and not effect(c,i).exists(),'attempt rollback')
call(c,'send',o,code=73,fault='post_effect');s=proof(c,1000,0,0,6,156,0,2)
ck(s['pending_send_attempted'] and s['uncertain'] and effect(c,i).is_file() and len(facts(c))==n+1,'attempt durable before effect')
receipt=json.loads(effect(c,i).read_text());h=digest(effect(c,i));a=facts(c)[-1]['data'];ck(receipt['attempt_sha']==sha(a) and a['intent_id']==i and a['control_revision']==1 and a['descriptor_sha']==sha(d) and not a['external_dispatch_allowed'] and receipt['raw']['event']['i']==101,'attempt receipt binding')
ck(call(c,'send',o)['provider_status']=='HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and digest(effect(c,i))==h and len(facts(c))==n+1,'no resend')
call(c,'recover_provider',o,code=72,fault='precommit');ck(call(c,'recover')==s and len(facts(c))==n+1,'recover rollback')
call(c,'recover_provider',o,code=71,fault='postcommit');s=proof(c,1000,0,0,6,156,0,2);ck(s['order_status']=='NEW' and not s['uncertain'] and len(facts(c))==n+3,'ack recovery')
hdb=digest(c/'mock.sqlite');ck(call(c,'recover_provider',o)==s and digest(c/'mock.sqlite')==hdb,'ack replay')
x=raw(i,2,'BUY',6,'TRADE','PARTIALLY_FILLED',2,2,1,11,101);call(c,'ingress',x);s=proof(c,949,2,1,4,104,0,3)
hdb=digest(c/'mock.sqlite');ck(call(c,'ingress',x)==s and digest(c/'mock.sqlite')==hdb,'trade replay')
call(c,'cancel_request',o);call(c,'ingress',raw(i,3,'BUY',6,'CANCELED','CANCELED',cum=4,order=101),code=2)
call(c,'ingress',raw(i,4,'BUY',6,'TRADE','PARTIALLY_FILLED',2,4,2,12,101));proof(c,897,4,3,2,52,0,4)
call(c,'ingress',raw(i,5,'BUY',6,'CANCELED','CANCELED',cum=4,order=101));proof(c,897,4,3,0,0,0,4)
i2=call(c,'target',target(2,Q2,0))['intent_id'];o2={'intent_id':i2};call(c,'prepare',o2);call(c,'send',o2);call(c,'revoke',revoke());call(c,'recover_provider',o2)
s=call(c,'ingress',raw(i2,7,'SELL',4,'TRADE','FILLED',4,4,1,13,102));s=proof(c,996,0,4,0,0,0,5);ck(s['revoked'] and s['local_send_attempt_count']==2,'revoked outstanding settle')
call(c,'target',target(3,Q,1),code=2)
# Irrecoverable missing receipt after committed send attempt (before effect).
a,i,o=start('before-effect',2);call(a,'prepare',o);call(a,'send',o,code=71,fault='postcommit')
s=proof(a,1000,0,0,2,52,0,2);n=len(facts(a))
ck(not effect(a,i).exists() and s['pending_send_attempted'],'lost before effect')
ck(call(a,'recover_provider',o)['provider_status']=='HOLD_NO_LOCAL_PROVIDER_RECEIPT_NO_RESEND','missing receipt')
ck(call(a,'send',o)['provider_status']=='HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and len(facts(a))==n and not effect(a,i).exists(),'no second attempt')
call(a,'ingress',raw(i,2,'BUY',2,'TRADE','FILLED',2,2,1,5,101),code=2);call(a,'abandon_unsent',o,code=2)
# existing receipt tamper, removal, symlink ambiguity all fail before new fact/effect.
a,i,o=start('receipt',3);call(a,'prepare',o);call(a,'send',o);p=effect(a,i);orig=p.read_bytes();n=len(facts(a));q=json.loads(orig)
for k,v in (('attempt_sha','x'),('real_orders',1),('raw',{**q['raw'],'event':{**q['raw']['event'],'i':999}})):
 p.write_text(json.dumps({**q,k:v}))
 call(a,'recover_provider',o,code=2);call(a,'ingress',q['raw'],code=2);ck(len(facts(a))==n,'tampering no fact')
 ck(call(a,'send',o)['provider_status']=='HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND','tamper no resend')
p.unlink();ck(call(a,'recover_provider',o)['provider_status']=='HOLD_NO_LOCAL_PROVIDER_RECEIPT_NO_RESEND','deleted receipt')
saved=a/'preserved-original.json';saved.write_bytes(orig);p.symlink_to(saved);call(a,'recover_provider',o,code=2);ck(len(facts(a))==n,'symlink no fact')
p.unlink();p.write_bytes(orig);s=call(a,'recover_provider',o);ck(s['order_status']=='NEW','restore original receipt')
# Safe abandon unsent, distinct prepared/no-attempt HOLD.
a,i,o=start('unsent',1);s=call(a,'inspect')
call(a,'abandon_unsent',o,code=72,fault='precommit');ck(call(a,'recover')==s,'abandon rollback')
call(a,'abandon_unsent',o,code=71,fault='postcommit');s=proof(a,1000,0,0,0,0,0,2)
ck(s['local_abandoned_count']==1 and s['local_send_attempt_count']==0 and not effect(a,i).exists(),'abandon no provider effect')
call(a,'target',target(2,Q,0))
for mode in ('pause','revoke'):
 a,i,o=start(mode,2);call(a,'prepare',o);call(a,mode,revoke() if mode=='revoke' else None);call(a,'send',o,code=2);call(a,'abandon_unsent',o,code=2);s=proof(a,1000,0,0,2,52,0,2);ck(s['pending_prepared'] and not s['pending_send_attempted'] and not effect(a,i).exists(),'prepared conservative')
# preexisting local effect evidence inconsistent with unprepared authority: reject send; do not infer actual provenance.
a,i,o=start('orphan',1);p=effect(a,i);p.write_text('{}');call(a,'prepare',o);call(a,'send',o,code=2);ck(not call(a,'recover')['pending_send_attempted'] and p.read_text()=='{}','preexisting evidence no effect')
for k in ('lifecycle.py','controls.py','receipts.py','spot_offline.py','provider_port.py','df_fr_c/ledger_mock.py','df_fr_c/mock_contract.py','df_fr_c/__init__.py','df_fr_c/ledger_oracle.py'):ck(digest(SRC/k)==digest(DST/k),'untouched')
rec={'status':'GO_LOCAL_FAKE_PROVIDER_APP57_ONLY','checks':N,'actual_precommit72_postcommit71_posteffect73':True,'receipt_tamper_delete_symlink_denied':True,'exact_receipt_restored_recovery':True,'no_resend_after_attempt':True,'inert_ack_no_economics':True,'unprepared_abandon_rollback_reopen':True,'prepared_never_attempted_hold':True,'pause_revoke_block_send_known_settlement':True,'partial_cancel_late_sell':True,'actual_requests':0,'credentials_read':0,'real_orders':0,'external_dispatches':0,'actual_provider_authority':'NOT_RUN'}
with (DST/'actual-cold-technical.json').open('x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))

