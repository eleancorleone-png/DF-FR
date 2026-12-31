import json,subprocess,sys,sqlite3
from pathlib import Path
from lifecycle import Q,Q2,sha
import spot_offline as S
R=Path(__file__).resolve().parent
def call(c,a,o=None,code=0,fault='none'):
    cmd=[sys.executable,'-B',str(R/'lifecycle.py'),str(c),a,'--fault',fault]
    if o is not None:cmd+=['--json',json.dumps(o)]
    p=subprocess.run(cmd,capture_output=True,text=True,cwd=R);assert p.returncode==code,(p.returncode,p.stdout,p.stderr)
    return json.loads(p.stdout) if p.stdout else None
def t(n,q,v):return {'scope':'SYNTHETIC_TARGET_ONLY','strategy':q['strategy'],'version':q['version'],'account':q['account'],'source':q['source'],'qualification_sha':sha(q),'tick':n,'target_ticks':v}
def dec(n,k):return S.decimal(n,k)
def raw(i,n,side,qty,execution,status,last=0,cum=0,fee=0,trade=-1,order=101):
    cid='SYN'+i[:32];cancel=execution=='CANCELED'
    return {'subscriptionId':S.SUB,'event':{'e':'executionReport','E':102,'s':S.SYMBOL,'c':'CXL'+i[:32] if cancel else cid,'S':side,'o':'LIMIT','f':'GTC','q':dec(qty,3),'p':'250.00','P':'0','F':'0','g':-1,'C':cid if cancel else '', 'x':execution,'X':status,'r':'NONE','i':order,'l':dec(last,3),'z':dec(cum,3),'L':'250.00' if last else '0','n':dec(fee,2),'N':S.QUOTE if execution=='TRADE' else None,'T':101,'t':trade,'I':n,'w':False,'m':False,'M':False,'O':100,'Z':dec(cum*25,2),'Y':dec(last*25,2),'Q':'0','V':'NONE'}}
def changed(r,**kw):return {**r,'event':{**r['event'],**kw}}
def query(i,side,qty,status,cum,order=101):
    return {'symbol':S.SYMBOL,'clientOrderId':'SYN'+i[:32],'side':side,'orderId':order,'status':status,'executedQty':dec(cum,3),'cummulativeQuoteQty':dec(cum*25,2),'origQty':dec(qty,3),'time':100,'updateTime':102,'type':'LIMIT','timeInForce':'GTC','price':'250.00'}
def account(cash,holding,rcash=0,runits=0):
    return {'uid':S.UID,'accountType':'SPOT','permissions':['SPOT'],'canTrade':False,'canDeposit':False,'canWithdraw':False,'updateTime':102,'balances':[{'asset':S.BASE,'free':dec(holding-runits,3),'locked':dec(runits,3)},{'asset':S.QUOTE,'free':dec(cash-rcash,2),'locked':dec(rcash,2)}]}
def count(c):
    with sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True) as db:return db.execute('SELECT COUNT(*) FROM source_facts').fetchone()[0]
c=R/'case-author';call(c,'init');x=call(c,'target',t(1,Q,4));i=x['intent_id'];ack=raw(i,1,'BUY',4,'NEW','NEW')
call(c,'ingress',ack,code=2)
p=call(c,'prepare',{'intent_id':i});assert p['dispatch_allowed'] is False and p['fields']['quantity']=='0.004' and p['fields']['price']=='250.00'
n=count(c);assert call(c,'prepare',{'intent_id':i})==p and count(c)==n
s=call(c,'ingress',ack);assert s['order_status']=='NEW' and s['reserved_cash']==104
call(c,'prepare',{'intent_id':i},code=2)
x=raw(i,2,'BUY',4,'TRADE','PARTIALLY_FILLED',1,1,1,11)
bad=[changed(x,s='REALSYMBOL'),changed(x,S='SELL'),changed(x,o='MARKET'),changed(x,f='IOC'),changed(x,N='SYNBASE'),changed(x,n='0.001'),changed(x,l='0.0001'),changed(x,Y='0.24'),changed(x,x='EXPIRED'),changed(x,V='EXPIRE_TAKER'),changed(x,C='WRONG'),changed(x,g=1),changed(x,Q='1'),changed(x,i=999),changed(x,t=-1)]
before=call(c,'inspect');n=count(c)
for v in bad:call(c,'ingress',v,code=2);assert count(c)==n and call(c,'inspect')==before
assert call(c,'ingress',x,code=72,fault='precommit') is None and call(c,'recover')==before and count(c)==n
assert call(c,'ingress',x,code=71,fault='postcommit') is None
s=call(c,'recover');assert s['cash']==974 and s['holding']==1 and s['reserved_cash']==78 and count(c)==n+2
assert call(c,'ingress',x)==s and count(c)==n+2
alias=changed(x,I=3);assert call(c,'ingress',alias)==s and count(c)==n+4
assert call(c,'ingress',alias)==s and count(c)==n+4
assert call(c,'account_snapshot',account(974,1,78))['snapshot']=='MATCHED_SYNTHETIC_ONLY'
assert call(c,'order_status',query(i,'BUY',4,'PARTIALLY_FILLED',1))['order_status_evidence']=='MATCHED_SYNTHETIC_ONLY'
call(c,'cancel_request',{'intent_id':i})
cancelgap=raw(i,4,'BUY',4,'CANCELED','CANCELED',cum=3);call(c,'ingress',cancelgap,code=2)
late=raw(i,5,'BUY',4,'TRADE','PARTIALLY_FILLED',2,3,1,12)
s=call(c,'ingress',late);assert s['cash']==923 and s['reserved_cash']==26 and s['cancel_pending'] and s['uncertain']
cancel=raw(i,6,'BUY',4,'CANCELED','CANCELED',cum=3)
s=call(c,'ingress',cancel);assert s['holding']==3 and s['reserved_cash']==0
assert call(c,'order_status',query(i,'BUY',4,'CANCELED',3))['order_status_evidence']=='MATCHED_SYNTHETIC_ONLY'
x=call(c,'target',t(2,Q2,0));i2=x['intent_id'];call(c,'prepare',{'intent_id':i2})
sell=raw(i2,7,'SELL',3,'TRADE','FILLED',3,3,1,13,102)
s=call(c,'ingress',sell);assert s['cash']==997 and s['holding']==0 and s['fees']==3
assert call(c,'account_snapshot',account(997,0))['snapshot']=='MATCHED_SYNTHETIC_ONLY'
# Same raw execution ID changed valid quote fee persists HOLD and never posts.
base=s;n=count(c);s=call(c,'ingress',changed(sell,n='0.00'))
assert s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['cash']==base['cash'] and count(c)==n+2
call(c,'target',t(3,Q,1),code=2)
# Independent account snapshot mismatch with exact source binds HOLD.
cs=R/'case-account';call(cs,'init');n=count(cs);s=call(cs,'account_snapshot',account(999,0));assert s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['cash']==1000 and count(cs)==n+1
call(cs,'account_snapshot',{**account(1000,0),'uid':999},code=2);call(cs,'target',t(1,Q,1),code=2)
# Query only cannot manufacture fill or fees; contradictory known bound status durably blocks risk.
cq=R/'case-query';call(cq,'init');x=call(cq,'target',t(1,Q,1));i=x['intent_id'];call(cq,'prepare',{'intent_id':i});call(cq,'ingress',raw(i,1,'BUY',1,'NEW','NEW'))
s=call(cq,'order_status',query(i,'BUY',1,'FILLED',1));assert s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['holding']==0 and s['ledger_events']==2 and s['reserved_cash']==26
# independently validated report still resolves existing order, hold stays.
s=call(cq,'ingress',raw(i,2,'BUY',1,'TRADE','FILLED',1,1,1,1));assert s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['holding']==1 and s['reserved_cash']==0
# Actual cold counterexamples: an exact query during known transport uncertainty must not imply contradiction.
cu=R/'case-query-uncertain';call(cu,'init');i=call(cu,'target',t(1,Q,3))['intent_id'];call(cu,'prepare',{'intent_id':i});call(cu,'ingress',raw(i,1,'BUY',3,'NEW','NEW'))
call(cu,'unknown',{'intent_id':i});before=call(cu,'inspect');n=count(cu);assert before['uncertain'] and before['reserved_cash']==78
q=query(i,'BUY',3,'NEW',0)
out=call(cu,'order_status',q)
assert out.pop('order_status_evidence')=='MATCHED_KNOWN_FACTS_UNCERTAIN_NO_STATE_CHANGE' and out==before and count(cu)==n
assert call(cu,'recover')==before
# Both matched and contradictory unsupported documented field values fail before authority.
badopt=[{'orderListId':99},{'origQuoteOrderQty':'1.00'},{'icebergQty':'0.001'},{'selfTradePreventionMode':'EXPIRE_TAKER'},{'stopPrice':'1.0'},{'orderListId':False},{'origQuoteOrderQty':0},{'icebergQty':'-0'},{'isWorking':'true'},{'workingTime':103},{'trailingDelta':1},{'status':'EXPIRED'}]
for st,cum in [('NEW',0),('FILLED',3)]:
 for extra in badopt:
    # EXPIRED with full quantity is also unsupported; no trusted event.
    call(cu,'order_status',{**query(i,'BUY',3,st,cum),**extra},code=2)
    assert call(cu,'inspect')==before and count(cu)==n
neutral={'orderListId':-1,'origQuoteOrderQty':'0.000','icebergQty':'0.000','stopPrice':'0','selfTradePreventionMode':'NONE','isWorking':True,'workingTime':101}
assert call(cu,'order_status',{**q,**neutral})['order_status_evidence']=='MATCHED_KNOWN_FACTS_UNCERTAIN_NO_STATE_CHANGE'
assert count(cu)==n and call(cu,'recover')==before
call(cu,'target',t(2,Q,1),code=2)
# Known normal late execution report alone settles remaining, query never provides that authority.
s=call(cu,'ingress',raw(i,2,'BUY',3,'TRADE','FILLED',3,3,1,12))
assert s['status']=='RECONCILED_SYNTHETIC_ONLY' and s['holding']==3 and s['cash']==924 and s['reserved_cash']==0 and not s['uncertain']
assert call(cu,'order_status',{**query(i,'BUY',3,'FILLED',3),**neutral})['order_status_evidence']=='MATCHED_SYNTHETIC_ONLY'
# Genuine supported contradiction and crash boundaries; no hypothetical fill.
cc=R/'case-query-crash';call(cc,'init');i=call(cc,'target',t(1,Q,2))['intent_id'];call(cc,'prepare',{'intent_id':i});call(cc,'ingress',raw(i,1,'BUY',2,'NEW','NEW'));call(cc,'unknown',{'intent_id':i})
before=call(cc,'inspect');n=count(cc);q=query(i,'BUY',2,'FILLED',2)
assert call(cc,'order_status',q,code=72,fault='precommit') is None and call(cc,'recover')==before and count(cc)==n
assert call(cc,'order_status',q,code=71,fault='postcommit') is None
s=call(cc,'recover');assert s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['cash']==1000 and s['holding']==0 and s['reserved_cash']==52 and s['uncertain'] and count(cc)==n+1
out=call(cc,'order_status',q);assert out.pop('order_status_evidence')=='MISMATCH_HOLD_NO_POSTING' and out==s and count(cc)==n+1
s=call(cc,'ingress',raw(i,2,'BUY',2,'TRADE','FILLED',2,2,1,13));assert s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['holding']==2 and s['cash']==949 and s['reserved_cash']==0
call(cc,'target',t(2,Q,0),code=2)
rec={'status':'PASS_OFFLINE_SPOT_SHAPE_R1_AUTHOR','query_uncertain_exact_is_diagnostic_only':True,'strict_query_unsupported_matched_and_mismatched_controls':2*len(badopt),'query_neutral_optional_supported':True,'query_conflict_rollback_reopen_replay':True,'query_late_report_settles_without_clearing_conflict':True,'malformed_incompatible_controls':len(bad),'preparation_replay_idempotent':True,'raw_trace_atomic_with_normalized_effect':True,'precommit_atomic_rollback':True,'postcommit_exact_reopen':True,'raw_alias_no_duplicate_posting':True,'partial_cancel_late_fill':True,'buy_sell':True,'raw_fee_identity_conflict_durable_hold':True,'order_query_no_fill_inference':True,'account_shape_and_mismatch_hold':True,'actual_requests':0,'credentials_read':0,'real_orders':0,'external_dispatches':0,'actual_qualification':'NOT_RUN','real_report_authenticity':'NOT_RUN'}
with (R/'technical.json').open('x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))

