import pathlib,hashlib,subprocess,sys,json,sqlite3,collections
SRC=pathlib.Path('/home/northstarlab/df-fr-c-runtime-activation-verified-20261231-private');DST=pathlib.Path('/home/northstarlab/df-fr-c-runtime-activation-cold-20261231-private')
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
 ck(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'integrity');ck(d.execute('pragma application_id').fetchone()==(0x44464356,),'app')
 rows=d.execute('select seq,source_id,payload,payload_sha256,receipt,linked_event from source_facts order by seq').fetchall();head=sha({'scope':'STAGE_C_ARTIFICIAL_RUNTIME_ACTIVATION_ONLY','journal':'EMPTY'})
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
def open_case(c,n=4):
 call(c,'init');call(c,'activate',A);i=call(c,'target',target(1,Q,n))['intent_id'];a=raw(i,1,'BUY',n,'NEW','NEW');call(c,'ingress',a,code=2)
 p=call(c,'prepare',{'intent_id':i});ck(p['dispatch_allowed'] is False and set(p['fields'])=={'symbol','side','type','timeInForce','quantity','price','newClientOrderId'},'inert descriptor')
 h=digest(c/'mock.sqlite');ck(call(c,'prepare',{'intent_id':i})==p and digest(c/'mock.sqlite')==h,'prep replay')
 call(c,'ingress',a);return i
c=DST/'case-cold';i=open_case(c,6);proof(c,1000,0,0,6,156,0,2)
x=raw(i,2,'BUY',6,'TRADE','PARTIALLY_FILLED',2,2,1,11)
before=call(c,'inspect');n=len(facts(c))
for v in (changed(x,s='OTHER'),changed(x,o='MARKET'),changed(x,n='0.001'),changed(x,l='0.0001'),changed(x,Y='0.49'),changed(x,N='SYNBASE'),changed(x,V='EXPIRE_TAKER'),changed(x,i=999),changed(x,E=199),changed(x,P='1'),changed(x, t=True),changed(x,F='0.001'),changed(x,Q='1')):
 call(c,'ingress',v,code=2);ck(len(facts(c))==n,'no trusted fact')
call(c,'ingress',x,code=72,fault='precommit');ck(call(c,'recover')==before and len(facts(c))==n,'rollback')
call(c,'ingress',x,code=71,fault='postcommit');s=proof(c,949,2,1,4,104,0,3)
ck(len(facts(c))==n+2,'trace committed')
h=digest(c/'mock.sqlite');ck(call(c,'ingress',x)==s and digest(c/'mock.sqlite')==h,'replay')
alias=changed(x,I=3);call(c,'ingress',alias);ck(len(facts(c))==n+4,'alias no effect')
call(c,'cancel_request',{'intent_id':i});call(c,'ingress',raw(i,4,'BUY',6,'CANCELED','CANCELED',cum=4),code=2)
call(c,'ingress',raw(i,5,'BUY',6,'TRADE','PARTIALLY_FILLED',2,4,2,12));proof(c,897,4,3,2,52,0,4)
call(c,'ingress',raw(i,6,'BUY',6,'CANCELED','CANCELED',cum=4));proof(c,897,4,3,0,0,0,4)
i=call(c,'target',target(2,Q2,0))['intent_id'];call(c,'prepare',{'intent_id':i});call(c,'pause')
sell=raw(i,7,'SELL',4,'TRADE','FILLED',4,4,1,13,8);call(c,'ingress',sell);s=proof(c,996,0,4,0,0,0,5);ck(s['paused'],'pause')
ck(call(c,'account_snapshot',account(996,0))['snapshot']=='MATCHED_SYNTHETIC_ONLY','account')
s=call(c,'ingress',changed(sell,n='0.00'));ck(s['status']=='HOLD_CONTRADICTORY_SOURCE','raw conflict')
# Matching uncertain facts must remain diagnostic only, preserving reservation and later valid resolution.
a=DST/'case-exact-uncertain';i=open_case(a,2);call(a,'unknown',{'intent_id':i})
b=proof(a,1000,0,0,2,52,0,2);ck(b['uncertain'] and b['order_status']=='NEW','known uncertain')
q={**query(i,'BUY',2,'NEW',0),'orderListId':-1,'origQuoteOrderQty':'0.00','icebergQty':'0.000','stopPrice':'0','selfTradePreventionMode':'NONE','isWorking':True,'workingTime':201}
n=len(facts(a));h=digest(a/'mock.sqlite');s=call(a,'order_status',q)
ck(s['status']=='HOLD_OUTSTANDING_ORDER' and s['uncertain'] and s['reserved_cash']==52 and s['order_status_evidence']=='MATCHED_KNOWN_FACTS_UNCERTAIN_NO_STATE_CHANGE' and len(facts(a))==n and digest(a/'mock.sqlite')==h,'match uncertain diagnostic')
call(a,'target',target(2,Q2,0),code=2)
s=call(a,'ingress',raw(i,2,'BUY',2,'TRADE','FILLED',2,2,1,21));ck(s['status']=='RECONCILED_SYNTHETIC_ONLY' and s['remaining']==0,'known resolution no false hold')
call(a,'target',target(2,Q2,0))
# Both matching and differing scope-invalid variants must not be admitted as diagnostic or authoritative.
a=DST/'case-unsupported-query';i=open_case(a,2)
base=query(i,'BUY',2,'NEW',0)
n=len(facts(a));h=digest(a/'mock.sqlite')
bad_fields=[{'orderListId':99},{'orderListId':-1.0},{'origQuoteOrderQty':'1.00'},{'icebergQty':'0.001'},{'stopPrice':'5.00'},{'selfTradePreventionMode':'EXPIRE_TAKER'},{'extra':True},{'isWorking':1},{'workingTime':199},{'workingTime':True},{'workingTime':203},{'price':'249.99'},{'type':'MARKET'},{'timeInForce':'IOC'}]
for v in bad_fields:
 for extra in ({},{'status':'FILLED','executedQty':'0.002','cummulativeQuoteQty':'0.50'}):
  call(a,'order_status',{**base,**extra,**v},code=2);ck(len(facts(a))==n and digest(a/'mock.sqlite')==h,'unsupported no authority')
call(a,'order_status',{**base,'status':'EXPIRED'},code=2)
# Properly scoped genuine mismatch persists, crash and duplicate checks.
q={**base,'status':'FILLED','executedQty':'0.002','cummulativeQuoteQty':'0.50','orderListId':-1,'stopPrice':'0','icebergQty':'0','origQuoteOrderQty':'0','selfTradePreventionMode':'NONE'}
call(a,'order_status',q,code=72,fault='precommit');ck(len(facts(a))==n and call(a,'recover')['status']=='HOLD_OUTSTANDING_ORDER','query rollback')
call(a,'order_status',q,code=71,fault='postcommit');s=proof(a,1000,0,0,2,52,0,2);ck(s['status']=='HOLD_CONTRADICTORY_SOURCE' and len(facts(a))==n+1,'query committed no inferred economics')
h=digest(a/'mock.sqlite');call(a,'order_status',q);ck(digest(a/'mock.sqlite')==h,'query conflict replay')
call(a,'ingress',raw(i,2,'BUY',2,'TRADE','FILLED',2,2,1,21));s=proof(a,949,2,1,0,0,0,3);ck(s['status']=='HOLD_CONTRADICTORY_SOURCE','known fill after conflict');call(a,'target',target(2,Q2,0),code=2)
# Fresh activation and revocation boundary with fault and denial evidence.
a=DST/'case-auth';s=call(a,'init');ck(not s['activated_synthetic_only'] and s['control_revision']==0,'inactive')
t=target(1,Q,3);call(a,'target',t,code=2)
h=digest(a/'mock.sqlite')
for mut in ({'mode':'REAL'},{'credential_access':True},{'external_dispatch_allowed':True},{'real_execution_authorized':True},{'revision':True},{'grant_hashes':[]},{'controller':'OTHER'},{'account':'OTHER'},{'credential':'SYNTHETIC_UNSUPPORTED'}):
 call(a,'activate',{**A,**mut},code=2);ck(digest(a/'mock.sqlite')==h,'activation deny no mutation')
call(a,'activate',A,code=72,fault='precommit');ck(call(a,'recover')==s,'activation rollback')
call(a,'activate',A,code=71,fault='postcommit');s=call(a,'recover');ck(s['activated_synthetic_only'] and not s['revoked'] and s['control_revision']==1 and not s['real_execution_authorized'],'activation recovered')
h=digest(a/'mock.sqlite');ck(call(a,'activate',A)==s and digest(a/'mock.sqlite')==h,'activation replay')
for bad in ({**t,'mode':'REAL'},{**t,'control_revision':True},{**t,'control_revision':0},{**t,'activation_sha':'OTHER'},{**t,'grant':{**t['grant'],'status':'RESEARCH_ONLY'}},{**t,'grant':{**t['grant'],'max_target_ticks':8}},{**t,'grant':{**t['grant'],'valid_until_tick':10}},{**t,'grant':{**t['grant'],'real_execution_authorized':True}},{**t,'grant':grant(Q2)},{**t,'target':{**t['target'],'version':2}},{**t,'target':{**t['target'],'source':'OTHER'}},{**t,'target':{**t['target'],'account':'OTHER'}},{**t,'target':{**t['target'],'target_ticks':7}},t['target']):
 call(a,'target',bad,code=2);ck(digest(a/'mock.sqlite')==h,'grant deny')
i=call(a,'target',t)['intent_id'];call(a,'prepare',{'intent_id':i});call(a,'ingress',raw(i,1,'BUY',3,'NEW','NEW'))
s=call(a,'recover');call(a,'revoke',revoke(0),code=2)
call(a,'revoke',revoke(),code=72,fault='precommit');ck(call(a,'recover')==s,'revoke rollback')
call(a,'revoke',revoke(),code=71,fault='postcommit');s=proof(a,1000,0,0,3,78,0,2);ck(s['revoked'] and s['control_revision']==2,'revoke recovered')
h=digest(a/'mock.sqlite');ck(call(a,'revoke',revoke())==s and digest(a/'mock.sqlite')==h,'revoke replay')
call(a,'target',target(2,Q2,0),code=2);call(a,'prepare',{'intent_id':i},code=2)
call(a,'ingress',raw(i,2,'BUY',3,'TRADE','FILLED',3,3,2,31));s=proof(a,923,3,2,0,0,0,3);ck(s['revoked'] and s['control_revision']==2,'settlement cannot undo revocation')
call(a,'target',target(2,Q2,0),code=2);call(a,'activate',A,code=2)
# Before preparation, revocation and pause prevent preparation and preserve liability.
for a,action in ((DST/'case-prep-revoked','revoke'),(DST/'case-prep-paused','pause')):
 call(a,'init');call(a,'activate',A);i=call(a,'target',target(1,Q,1))['intent_id']
 call(a,action,revoke() if action=='revoke' else None);call(a,'prepare',{'intent_id':i},code=2)
 s=proof(a,1000,0,0,1,26,0,2);ck(s['revoked'] or s['paused'],'blocked prep preserves reserve')
# logical ticks 1..8 valid with no-op, tick9 expired fail closed.
a=DST/'case-expiry';call(a,'init');call(a,'activate',A)
for k in range(1,9):ck(call(a,'target',target(k,Q,0))['delta']==0,'no-op admitted')
h=digest(a/'mock.sqlite');call(a,'target',target(9,Q,0),code=2);ck(digest(a/'mock.sqlite')==h and call(a,'recover')['decisions']==8,'expiry')
for k in ('lifecycle.py','controls.py','receipts.py','spot_offline.py','df_fr_c/ledger_mock.py','df_fr_c/mock_contract.py','df_fr_c/__init__.py','df_fr_c/ledger_oracle.py','registry_controls.py'):ck(digest(SRC/k)==digest(DST/k),'untouched')
rec={'status':'GO_RUNTIME_ACTIVATION_SYNTHETIC_ONLY','checks':N,'activation_revoke_fault72_71_replay':True,'activation_denials':9,'grant_denials':14,'blocked_prepare_retains_reserve':True,'revoked_known_fill_settles':True,'logical_tick_expiry':True,'previous_offline_shape_and_economics':True,'actual_requests':0,'credentials_read':0,'real_orders':0,'external_dispatches':0,'actual_qualification':'NOT_RUN','venue':'NOT_RUN'}
with (DST/'actual-cold-technical.json').open('x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))

