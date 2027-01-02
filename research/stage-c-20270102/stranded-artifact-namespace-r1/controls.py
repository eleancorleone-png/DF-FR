import json,subprocess,sys,sqlite3
from pathlib import Path
from lifecycle import Q,Q2,sha,GRANTS,ACTIVATION,revoke_payload
import spot_offline as S
import instrument_preflight as PF
import copy
R=Path(__file__).resolve().parent
def call(c,a,o=None,code=0,fault='none'):
    cmd=[sys.executable,'-B',str(R/'lifecycle.py'),str(c),a,'--fault',fault]
    if o is not None:cmd+=['--json',json.dumps(o)]
    p=subprocess.run(cmd,capture_output=True,text=True,cwd=R);assert p.returncode==code,(p.returncode,p.stdout,p.stderr)
    return json.loads(p.stdout) if p.stdout else None
def t(n,q,v):
    target={'scope':'SYNTHETIC_TARGET_ONLY','strategy':q['strategy'],'version':q['version'],'account':q['account'],'source':q['source'],'qualification_sha':sha(q),'tick':n,'target_ticks':v}
    return {'schema':'synthetic-strategy-target-boundary/v1','mode':'OFFLINE_MOCK_ONLY','target':target,'grant':GRANTS[q['strategy']],'control_revision':1,'activation_sha':sha(ACTIVATION)}
def raw(i,n,side,qty,execution,status,last=0,cum=0,fee=0,trade=-1,order=101):
    c='SYN'+i[:32];cx=execution=='CANCELED';dec=S.decimal
    return {'subscriptionId':S.SUB,'event':{'e':'executionReport','E':102,'s':S.SYMBOL,'c':'CXL'+i[:32] if cx else c,'S':side,'o':'LIMIT','f':'GTC','q':dec(qty,3),'p':'250.00','P':'0','F':'0','g':-1,'C':c if cx else '', 'x':execution,'X':status,'r':'NONE','i':order,'l':dec(last,3),'z':dec(cum,3),'L':'250.00' if last else '0','n':dec(fee,2),'N':S.QUOTE if execution=='TRADE' else None,'T':101,'t':trade,'I':n,'w':False,'m':False,'M':False,'O':100,'Z':dec(cum*25,2),'Y':dec(last*25,2),'Q':'0','V':'NONE'}}
def count(c):
    with sqlite3.connect((c/'mock.sqlite').as_uri()+'?mode=ro',uri=True) as db:return db.execute('SELECT COUNT(*) FROM source_facts').fetchone()[0]
def start(name,v=3):
    c=R/('case-'+name);call(c,'init');call(c,'activate',ACTIVATION);i=call(c,'target',t(1,Q,v))['intent_id'];return c,i,{'intent_id':i}
def request(c,o):
    s=call(c,'inspect');tick=s['decisions']
    row={'symbol':S.SYMBOL,'status':'TRADING','baseAsset':S.BASE,'quoteAsset':S.QUOTE,'baseAssetPrecision':3,'quoteAssetPrecision':2,'baseCommissionPrecision':3,'quoteCommissionPrecision':2,'orderTypes':['LIMIT'],'isSpotTradingAllowed':True,'isMarginTradingAllowed':False,'permissions':['SPOT'],'defaultSelfTradePreventionMode':'NONE','allowedSelfTradePreventionModes':['NONE'],'filters':[{'filterType':'PRICE_FILTER','minPrice':'0.01','maxPrice':'1000.00','tickSize':'0.01'},{'filterType':'LOT_SIZE','minQty':'0.001','maxQty':'1.000','stepSize':'0.001'},{'filterType':'MIN_NOTIONAL','minNotional':'0.25','applyToMarket':True,'avgPriceMins':0}]}
    e={'timezone':'UTC','serverTime':100+tick,'rateLimits':[],'exchangeFilters':[],'symbols':[row]}
    a={'uid':S.UID,'accountType':'SPOT','permissions':['SPOT'],'canTrade':True,'canDeposit':False,'canWithdraw':False,'updateTime':100+tick,'balances':[{'asset':S.BASE,'free':S.decimal(s['holding'],3),'locked':'0'},{'asset':S.QUOTE,'free':S.decimal(s['cash'],2),'locked':'0'}]}
    f=copy.deepcopy(PF.FEE)
    return {'intent_id':o['intent_id'],'window':{'scope':'SYNTHETIC_PREFLIGHT_LOGICAL_ONLY','source':'SYNTHETIC_TEST_SOURCE','known_tick':tick,'valid_until_tick':9},'exchange_info':e,'account':a,'fee_policy':f,'source_hashes':{'exchange_info':sha(e),'account':sha(a),'fee_policy':sha(f)}}
def rehash(r):
    r['source_hashes']={k:sha(r[k]) for k in ('exchange_info','account','fee_policy')}
    return r
def prepare(c,o):
    call(c,'instrument_preflight',request(c,o));return call(c,'prepare',o)
def effect(c,i):return c/('provider-'+i+'.json')



nchecks=0
def ck(v):
 global nchecks
 assert v;nchecks+=1
for a,kind in (('send','provider-'),('inspect','cancel-provider-'),('abandon_unsent','provider-')):
 c,i,o=start('before-'+a);prepare(c,o);initial=call(c,'inspect');n=count(c)
 f=c/(kind+i+'.json');f.write_text('SYNTHETIC_FIXTURE_DO_NOT_PARSE')
 arg=o if a!='inspect' else None
 ck(call(c,a,arg,code=72,fault='precommit') is None and count(c)==n)
 ck(call(c,a,arg,code=71,fault='postcommit') is None)
 j=call(c,'recover')
 ck(j['status']=='HOLD_CONTRADICTORY_SOURCE' and count(c)==n+1)
 ck(j['reserved_cash']==initial['reserved_cash']>0 and j['ledger_events']==2 and j['cash']==1000)
 ck(j['local_send_attempt_count']==j['local_cancel_attempt_count']==j['real_orders']==j['external_dispatches']==0)
 # Remove only this named artificial fixture; contradictory observation remains.
 f.unlink()
 ck(call(c,'recover')==j and count(c)==n+1)
 call(c,'send',o,code=2);call(c,'abandon_unsent',o,code=2);ck(count(c)==n+1)
# Valid send is retained. A cancel artifact without recorded cancel attempt
# does not allow reserve release/cancel retry after disappearance.
c,i,o=start('cancel-unmatched');prepare(c,o);call(c,'send',o);call(c,'recover_provider',o);call(c,'cancel_request',o)
initial=call(c,'inspect');n=count(c);f=c/('cancel-provider-'+i+'.json');f.write_text('SYNTHETIC_FIXTURE')
j=call(c,'cancel_send',o);ck(j['status']=='HOLD_CONTRADICTORY_SOURCE' and count(c)==n+1)
ck(j['local_send_attempt_count']==1 and j['local_cancel_attempt_count']==0 and j['reserved_cash']==initial['reserved_cash'] and j['ledger_events']==2)
f.unlink();call(c,'cancel_send',o,code=2);ck(call(c,'recover')==j and count(c)==n+1)
# A legitimate provider receipt corresponding to durable send does not HOLD.
c,i,o=start('clean');prepare(c,o);call(c,'send',o);n=count(c)
ck(call(c,'inspect')['status']=='HOLD_OUTSTANDING_ORDER' and count(c)==n)
print('PASS_DURABLE_UNMATCHED_PROVIDER_SYNTHETIC',nchecks,'ACTUAL_NETWORK=0 ACTUAL_ORDERS=0')

# Unknown intent artifacts, malformed artifact namespace, and dangling symlinks
# must stop on the first detecting action before any activation/new intent.
for n,kind,name,action in (
    ('unknown-recover','ORDER','provider-'+'f'*64+'.json','recover'),
    ('unknown-cancel','CANCEL','cancel-provider-'+'a'*64+'.json','activate'),
    ('malformed','ORDER','provider-missing-id.json','inspect'),
    ('dangling','CANCEL','cancel-provider-'+'b'*64+'.json','activate'),
    ('directory','ORDER','provider-'+'c'*64+'.json','recover'),
):
    c=R/('case-stranded-'+n);call(c,'init');f=c/name
    if n=='dangling':f.symlink_to(c/'nonexistent-synthetic-target')
    elif n=='directory':f.mkdir()
    else:f.write_text('SYNTHETIC_FIXTURE_DO_NOT_READ')
    args=ACTIVATION if action=='activate' else None
    before=count(c)
    ck(call(c,action,args,code=72,fault='precommit') is None and count(c)==before) if action!='activate' else ck(call(c,action,args,code=72,fault='precommit') is None and count(c)==before)
    ck(call(c,action,args,code=71,fault='postcommit') is None)
    st=call(c,'recover')
    ck(st['status']=='HOLD_CONTRADICTORY_SOURCE' and count(c)==before+1)
    ck(st['activated_synthetic_only'] is False and st['local_send_attempt_count']==st['local_cancel_attempt_count']==st['real_orders']==st['external_dispatches']==0)
    ck(st['cash']==1000 and st['ledger_events']==2 and st['reserved_cash']==0)
    if n=='directory': f.rmdir()
    else:f.unlink()
    ck(call(c,'recover')==st and count(c)==before+1)
    call(c,'activate',ACTIVATION,code=2);ck(count(c)==before+1)
# Artifact for zero-change target has no matching order and must hold.
c=R/'case-stranded-no-change';call(c,'init');call(c,'activate',ACTIVATION)
z=call(c,'target',t(1,Q,0));ck(z['delta']==0)
f=c/('provider-'+z['intent_id']+'.json');f.write_text('SYNTHETIC_FIXTURE')
st=call(c,'recover');ck(st['status']=='HOLD_CONTRADICTORY_SOURCE' and st['ledger_events']==2 and st['local_send_attempt_count']==0)
call(c,'target',t(2,Q2,2),code=2)
# Unrelated files are not inspected or held.
c=R/'case-stranded-unrelated';call(c,'init');(c/'unrelated-fixture.txt').write_text('SYNTHETIC_FIXTURE')
ck(call(c,'activate',ACTIVATION)['activated_synthetic_only'])
print('PASS_STRANDED_NAMESPACE_AND_REGRESSION',nchecks,'ACTUAL_NETWORK=0 ACTUAL_ORDERS=0')
