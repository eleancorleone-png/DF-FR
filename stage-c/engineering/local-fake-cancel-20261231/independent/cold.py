import pathlib,hashlib,subprocess,sys,json,sqlite3,collections
SRC=pathlib.Path('/home/northstarlab/df-fr-c-local-cancel-20261231-private');DST=pathlib.Path('/home/northstarlab/df-fr-c-local-cancel-cold-20261231-private')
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
A={'schema':'synthetic-owner-control/v1','mode':'OFFLINE_MOCK_ONLY','controller':'SIMULATED_OWNER_FIXTURE','account':'SYNTHETIC_ACCOUNT','revision':1,'grant_hashes':sorted(sha(grant(x)) for x in (Q,Q2)),'real_execution_authorized':False,'credential_access':False,'external_dispatch_allowed':False,'cancel_existing_risk_only':True}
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
 ck(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');ck(d.execute('pragma application_id').fetchone()==(0x44464358,),'app')
 rows=d.execute('select seq,source_id,payload,payload_sha256,receipt,linked_event from source_facts order by seq').fetchall();head=sha({'scope':'STAGE_C_ARTIFICIAL_LOCAL_CANCEL_ONLY','journal':'EMPTY'})
 for j,row in enumerate(rows,1):
  ck(row[0]==j and hashlib.sha256(row[2].encode()).hexdigest()==row[3],'source')
  head=sha([head,list(row)])
 ck(d.execute('select id,event_count,head from authority_checkpoint').fetchall()==[(1,len(rows),head)],'authority')
 f=facts(c)
 for j,x in enumerate(f):
  if x['kind'] in ('report','report_alias','report_identity_conflict','terminal_conflict'):
   ck(j+1<len(f) and f[j+1]['kind']=='raw_trace' and f[j+1]['data']['normalized']==(x['data']['report'] if x['kind']=='report_identity_conflict' else x['data']),'pair')
 tot=collections.Counter();wallet=collections.Counter()
 for e,a,u,v in d.execute('select event_id,mock_account,unit,delta from postings order by event_id,ordinal'):
  tot[e,u]+=v
  if a=='wallet':wallet[u]+=v
 ck(all(v==0 for v in tot.values()) and wallet['PAPER']==cash and wallet['COUPON']==holding,'literal balance');d.close();return s
def start(name,n=4):
 c=DST/('case-'+name);call(c,'init');call(c,'activate',A);i=call(c,'target',target(1,Q,n))['intent_id'];return c,i,{'intent_id':i}
def effect(c,i):return c/('provider-'+i+'.json')
def ready(name,n=4):
 c,i,o=start(name,n);call(c,'prepare',o);call(c,'send',o);call(c,'recover_provider',o);return c,i,o
def cancel_effect(c,i):return c/('cancel-provider-'+i+'.json')
c,i,o=ready('cold',6)
call(c,'cancel_send',o,code=2)
x=raw(i,2,'BUY',6,'TRADE','PARTIALLY_FILLED',2,2,1,11,101);call(c,'ingress',x)
s=proof(c,949,2,1,4,104,0,3);call(c,'cancel_request',o)
s=proof(c,949,2,1,4,104,0,3);ck(s['cancel_pending'] and s['uncertain'],'local request')
n=len(facts(c));cancel=raw(i,4,'BUY',6,'CANCELED','CANCELED',cum=2,order=101)
call(c,'ingress',cancel,code=2);call(c,'cancel_send',o,code=72,fault='precommit');ck(call(c,'recover')==s and len(facts(c))==n and not cancel_effect(c,i).exists(),'cancel attempt rollback')
call(c,'cancel_send',o,code=73,fault='post_effect');s=proof(c,949,2,1,4,104,0,3)
ck(s['pending_cancel_attempted'] and s['local_cancel_attempt_count']==1 and s['cancel_pending'] and s['uncertain'] and len(facts(c))==n+1,'durable attempt')
p=cancel_effect(c,i);z=json.loads(p.read_text());at=facts(c)[-1]['data'];d=at['descriptor']
ck(z['attempt_sha']==sha(at) and z['descriptor_sha']==sha(d) and z['cancel_attempt_id']==at['cancel_attempt_id'] and z['economic_effect']=='NONE' and z['definitive_order_status']=='NOT_OBSERVED','receipt identity')
ck(at['control_revision']==1 and at['intent_id']==i and d['fields']=={'symbol':'SYNBASESYNQUOTE','orderId':101,'origClientOrderId':'SYN'+i[:32],'newClientOrderId':'CXL'+i[:32]} and not d['dispatch_allowed'],'descriptor')
h=digest(p);ck(call(c,'cancel_send',o)['cancel_provider_status']=='HOLD_CANCEL_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and digest(p)==h and len(facts(c))==n+1,'no resend')
out=call(c,'recover_cancel',o);ck(out.pop('cancel_provider_status')=='LOCAL_FAKE_CANCEL_COMMAND_RECEIPT_MATCHED_NO_ORDER_STATUS_CHANGE' and out==s,'receipt no status')
# Partial late fill, gap rejects, wrong command identity rejects.
call(c,'ingress',raw(i,3,'BUY',6,'TRADE','PARTIALLY_FILLED',2,4,2,12,101));s=proof(c,897,4,3,2,52,0,4)
for bad in (raw(i,4,'BUY',6,'CANCELED','CANCELED',cum=5,order=101),changed(raw(i,4,'BUY',6,'CANCELED','CANCELED',cum=4,order=101),c='SYN'+i[:32]),changed(raw(i,4,'BUY',6,'CANCELED','CANCELED',cum=4,order=101),C='OTHER'),raw(i,4,'BUY',6,'CANCELED','CANCELED',cum=4,order=102)):
 n=len(facts(c));call(c,'ingress',bad,code=2);ck(len(facts(c))==n,'bad report no fact')
x=raw(i,4,'BUY',6,'CANCELED','CANCELED',cum=4,order=101)
call(c,'ingress',x,code=72,fault='precommit');ck(call(c,'recover')==s,'definitive cancel rollback')
call(c,'ingress',x,code=71,fault='postcommit');s=proof(c,897,4,3,0,0,0,4)
h=digest(c/'mock.sqlite');ck(call(c,'ingress',x)==s and digest(c/'mock.sqlite')==h,'definitive replay')
n=len(facts(c));alias=changed(x,I=6);ck(call(c,'ingress',alias)==s and len(facts(c))==n+2,'alias no economic effect')
# ordinary next sell allowed after actual definitive cancel
i2=call(c,'target',target(2,Q2,0))['intent_id'];o2={'intent_id':i2};call(c,'prepare',o2);call(c,'send',o2);call(c,'recover_provider',o2)
call(c,'ingress',raw(i2,8,'SELL',4,'TRADE','FILLED',4,4,1,13,102));proof(c,996,0,4,0,0,0,5)
# contradiction of original cancel report, valid known prior prefix but changed cumulative.
s=call(c,'ingress',raw(i,4,'BUY',6,'CANCELED','CANCELED',cum=2,order=101));ck(s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['cash']==996 and s['ledger_events']==5,'contradictory cancel')
call(c,'target',target(3,Q,1),code=2)
# lost response before cancel effect; no retry, cancel evidence blocked, full fill independently recognized.
a,i,o=ready('lost-before',3);call(a,'cancel_request',o);call(a,'cancel_send',o,code=71,fault='postcommit')
s=proof(a,1000,0,0,3,78,0,2);n=len(facts(a));ck(not cancel_effect(a,i).exists() and s['pending_cancel_attempted'],'committed no effect')
ck(call(a,'recover_cancel',o)['cancel_provider_status']=='HOLD_NO_LOCAL_CANCEL_RECEIPT_NO_RESEND','no receipt')
ck(call(a,'cancel_send',o)['cancel_provider_status']=='HOLD_CANCEL_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and not cancel_effect(a,i).exists() and len(facts(a))==n,'no resend')
call(a,'ingress',raw(i,4,'BUY',3,'CANCELED','CANCELED',order=101),code=2)
call(a,'ingress',raw(i,5,'BUY',3,'TRADE','FILLED',3,3,1,15,101));proof(a,924,3,1,0,0,0,3)
# tamper/missing/symlink fake cancel command receipt cannot fabricate definitive state.
a,i,o=ready('tamper',2);call(a,'cancel_request',o);call(a,'cancel_send',o);p=cancel_effect(a,i);orig=p.read_bytes();z=json.loads(orig);n=len(facts(a));x=raw(i,4,'BUY',2,'CANCELED','CANCELED',order=101)
for k,v in (('attempt_sha','BAD'),('definitive_order_status','CANCELED'),('economic_effect','FILLED')):
 p.write_text(json.dumps({**z,k:v}));call(a,'recover_cancel',o,code=2);call(a,'ingress',x,code=2);ck(len(facts(a))==n,'tamper denied')
p.unlink();call(a,'ingress',x,code=2);ck(call(a,'recover_cancel',o)['cancel_provider_status']=='HOLD_NO_LOCAL_CANCEL_RECEIPT_NO_RESEND','missing')
q=a/'receipt-original.json';q.write_bytes(orig);p.symlink_to(q);call(a,'recover_cancel',o,code=2);call(a,'ingress',x,code=2)
p.unlink();p.write_bytes(orig);call(a,'recover_cancel',o);call(a,'ingress',x);proof(a,1000,0,0,0,0,0,2)
# paused/revoked existing-risk only.
for mode in ('pause','revoke'):
 a,i,o=ready(mode,2);call(a,mode,revoke() if mode=='revoke' else None);call(a,'cancel_request',o);out=call(a,'cancel_send',o)
 ck(out['control_revision']==2 and out['reserved_cash']==52,'revision and reserve')
 call(a,'recover_cancel',o);call(a,'target',target(2,Q,1),code=2);call(a,'ingress',raw(i,4,'BUY',2,'CANCELED','CANCELED',order=101));s=proof(a,1000,0,0,0,0,0,2)
 ck(s['paused'] or s['revoked'],'mode preserved');call(a,'target',target(2,Q,1),code=2)
for k in ('lifecycle.py','controls.py','receipts.py','spot_offline.py','provider_port.py','df_fr_c/ledger_mock.py','df_fr_c/mock_contract.py','df_fr_c/__init__.py','df_fr_c/ledger_oracle.py'):ck(digest(SRC/k)==digest(DST/k),'untouched')
rec={'status':'GO_APP58_LOCAL_CANCEL_SYNTHETIC_ONLY','checks':N,'attempt_before_effect':True,'command_receipt_not_definitive':True,'cancel_attempt72_71_73_recovery':True,'raw_cancel72_71_replay_alias_conflict':True,'late_partial_full_and_missing_receipt':True,'wrong_command_identity_and_tampered_receipt_denied':True,'paused_revoked_existing_only':True,'real_orders':0,'external_dispatches':0,'actual_provider_authority':'NOT_RUN'}
with (DST/'actual-cold-technical.json').open('x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))

