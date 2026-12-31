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
c,i,o=start('author',4)
call(c,'send',o,code=2);call(c,'ingress',raw(i,1,'BUY',4,'NEW','NEW'),code=2);assert not effect(c,i).exists()
d=prepare(c,o);assert d['dispatch_allowed'] is False and d['external_dispatches']==0
before=call(c,'inspect');n=count(c)
call(c,'ingress',raw(i,1,'BUY',4,'NEW','NEW'),code=2)
assert call(c,'send',o,code=72,fault='precommit') is None and call(c,'recover')==before and count(c)==n and not effect(c,i).exists()
assert call(c,'send',o,code=73,fault='post_effect') is None
s=call(c,'recover');assert s['uncertain'] and s['pending_send_attempted'] and s['local_send_attempt_count']==1 and count(c)==n+1 and effect(c,i).is_file()
h=effect(c,i).read_bytes()
s2=call(c,'send',o);assert s2['provider_status']=='HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and effect(c,i).read_bytes()==h and count(c)==n+1
call(c,'target',t(2,Q,0),code=2);call(c,'abandon_unsent',o,code=2)
assert call(c,'recover_provider',o,code=72,fault='precommit') is None and call(c,'recover')==s and count(c)==n+1
assert call(c,'recover_provider',o,code=71,fault='postcommit') is None
s=call(c,'recover');assert s['order_status']=='NEW' and not s['uncertain'] and s['reserved_cash']==104 and count(c)==n+3
assert call(c,'recover_provider',o)==s and count(c)==n+3
p=raw(i,2,'BUY',4,'TRADE','PARTIALLY_FILLED',1,1,1,11)
s=call(c,'ingress',p);assert s['holding']==1 and s['cash']==974 and s['reserved_cash']==78
n=count(c);assert call(c,'ingress',p)==s and count(c)==n
# Wrong provider order identity cannot create a trusted report.
call(c,'ingress',raw(i,3,'BUY',4,'TRADE','PARTIALLY_FILLED',1,2,1,12,999),code=2);assert count(c)==n
call(c,'cancel_request',o);call(c,'cancel_send',o);call(c,'recover_cancel',o)
s=call(c,'ingress',raw(i,3,'BUY',4,'TRADE','PARTIALLY_FILLED',2,3,1,12))
assert s['uncertain'] and s['cancel_pending'] and s['holding']==3 and s['cash']==923 and s['reserved_cash']==26
s=call(c,'ingress',raw(i,4,'BUY',4,'CANCELED','CANCELED',cum=3))
assert s['holding']==3 and s['reserved_cash']==0 and s['remaining']==0 and s['local_send_attempt_count']==1
assert call(c,'recover_provider',o)==s
i2=call(c,'target',t(2,Q2,0))['intent_id'];o2={'intent_id':i2};prepare(c,o2);call(c,'send',o2);call(c,'recover_provider',o2)
s=call(c,'ingress',raw(i2,5,'SELL',3,'TRADE','FILLED',3,3,1,13,102));assert s['holding']==0 and s['cash']==997 and s['fees']==3 and s['local_send_attempt_count']==2
# Lost response before provider effect: irreversible uncertainty, no evidence absence inference.
cl,il,ol=start('lost-before');prepare(cl,ol)
assert call(cl,'send',ol,code=71,fault='postcommit') is None and not effect(cl,il).exists()
s=call(cl,'recover');n=count(cl);assert s['uncertain'] and s['reserved_cash']==78 and s['pending_send_attempted']
r=call(cl,'recover_provider',ol);assert r['provider_status']=='HOLD_NO_LOCAL_PROVIDER_RECEIPT_NO_RESEND'
assert call(cl,'send',ol)['provider_status']=='HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and count(cl)==n and not effect(cl,il).exists()
call(cl,'abandon_unsent',ol,code=2);call(cl,'target',t(2,Q,0),code=2)
call(cl,'ingress',raw(il,1,'BUY',3,'TRADE','FILLED',3,3,1,11),code=2);assert call(cl,'recover')==s
# Only never-prepared local intent, under intact durable source authority, can release reserve without any provider claim.
ca,ia,oa=start('abandon');before=call(ca,'inspect');n=count(ca)
assert call(ca,'abandon_unsent',oa,code=72,fault='precommit') is None and call(ca,'recover')==before and count(ca)==n
assert call(ca,'abandon_unsent',oa,code=71,fault='postcommit') is None
s=call(ca,'recover');assert s['status']=='RECONCILED_SYNTHETIC_ONLY' and s['local_abandoned_count']==1 and s['reserved_cash']==0 and s['ledger_events']==2 and s['cash']==1000 and s['local_send_attempt_count']==0
assert call(ca,'abandon_unsent',oa)==s and count(ca)==n+1
call(ca,'send',oa,code=2);call(ca,'prepare',oa,code=2)
assert call(ca,'target',t(2,Q,0))['delta']==0
# Prepared but never attempted stays conservative HOLD; pause/revoke prohibit provider effect.
for mode in ('pause','revoke'):
    cp,ip,op=start(mode);prepare(cp,op)
    if mode=='pause':call(cp,'pause')
    else:call(cp,'revoke',revoke_payload(1))
    n=count(cp);call(cp,'send',op,code=2);call(cp,'abandon_unsent',op,code=2)
    assert not effect(cp,ip).exists() and count(cp)==n and call(cp,'recover')['remaining']==3
# Already attempted before revocation; exact recovery remains possible without new effect.
cr,ir,orr=start('revoke-outstanding');prepare(cr,orr);call(cr,'send',orr);call(cr,'revoke',revoke_payload(1))
s=call(cr,'recover_provider',orr);assert s['revoked'] and s['order_status']=='NEW' and s['reserved_cash']==78
s=call(cr,'ingress',raw(ir,1,'BUY',3,'TRADE','FILLED',3,3,1,1));assert s['revoked'] and s['remaining']==0 and s['holding']==3
call(cr,'target',t(2,Q,0),code=2)
# Missing receipt after an attempt is not permission to create another local effect.
cm,im,om=start('lost-file');prepare(cm,om);call(cm,'send',om)
effect(cm,im).rename(cm/'preserved-lost-receipt.json')
n=count(cm);assert call(cm,'recover_provider',om)['provider_status']=='HOLD_NO_LOCAL_PROVIDER_RECEIPT_NO_RESEND'
assert call(cm,'send',om)['provider_status']=='HOLD_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and not effect(cm,im).exists() and count(cm)==n
# An unqualified caller cannot enter the boundary or generate a receipt.
cu=R/'case-unqualified';call(cu,'init');call(cu,'activate',ACTIVATION)
bad=t(1,Q,1);bad['grant']={**bad['grant'],'status':'RESEARCH_ONLY'}
call(cu,'target',bad,code=2);call(cu,'send',{'intent_id':'0'*64},code=2)
assert not list(cu.glob('provider-*')) and call(cu,'recover')['local_send_attempt_count']==0
# New bound command: no definitive venue state from command ACK, explicit late reports only.
def cancel_effect(c,i):return c/('cancel-provider-'+i+'.json')
def ready(name,q=4):
    c,i,o=start(name,q);prepare(c,o);call(c,'send',o);call(c,'recover_provider',o);return c,i,o
cx,ix,ox=ready('cancel-crash')
before=call(cx,'inspect');n=count(cx);call(cx,'cancel_send',ox,code=2);assert count(cx)==n
call(cx,'cancel_request',ox);before=call(cx,'inspect');n=count(cx)
cancel=raw(ix,8,'BUY',4,'CANCELED','CANCELED',cum=0)
call(cx,'ingress',cancel,code=2);assert call(cx,'inspect')==before
assert call(cx,'cancel_send',ox,code=72,fault='precommit') is None and call(cx,'recover')==before and count(cx)==n and not cancel_effect(cx,ix).exists()
assert call(cx,'cancel_send',ox,code=73,fault='post_effect') is None
s=call(cx,'recover');assert s['cancel_pending'] and s['uncertain'] and s['reserved_cash']==104 and s['local_cancel_attempt_count']==1 and count(cx)==n+1
h=cancel_effect(cx,ix).read_bytes();assert call(cx,'cancel_send',ox)['cancel_provider_status']=='HOLD_CANCEL_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and cancel_effect(cx,ix).read_bytes()==h and count(cx)==n+1
r=call(cx,'recover_cancel',ox);assert r.pop('cancel_provider_status')=='LOCAL_FAKE_CANCEL_COMMAND_RECEIPT_MATCHED_NO_ORDER_STATUS_CHANGE' and r==s and count(cx)==n+1
p=raw(ix,2,'BUY',4,'TRADE','PARTIALLY_FILLED',1,1,1,11);s=call(cx,'ingress',p)
assert s['cancel_pending'] and s['reserved_cash']==78 and s['holding']==1
# Wrong cancel-client identity rejected despite known order and receipt.
n=count(cx);bad=raw(ix,8,'BUY',4,'CANCELED','CANCELED',cum=1);bad['event']['c']='SYN'+ix[:32]
call(cx,'ingress',bad,code=2);assert count(cx)==n
good=raw(ix,8,'BUY',4,'CANCELED','CANCELED',cum=1)
assert call(cx,'ingress',good,code=72,fault='precommit') is None and call(cx,'recover')==s and count(cx)==n
assert call(cx,'ingress',good,code=71,fault='postcommit') is None
s=call(cx,'recover');assert s['holding']==1 and s['reserved_cash']==0 and s['cash']==974 and s['remaining']==0 and count(cx)==n+2
assert call(cx,'ingress',good)==s and count(cx)==n+2
alias=raw(ix,9,'BUY',4,'CANCELED','CANCELED',cum=1);assert call(cx,'ingress',alias)==s and count(cx)==n+4
contradiction=raw(ix,8,'BUY',4,'CANCELED','CANCELED',cum=0)
s=call(cx,'ingress',contradiction);assert s['status']=='HOLD_CONTRADICTORY_SOURCE' and s['holding']==1 and s['cash']==974 and count(cx)==n+6
call(cx,'target',t(2,Q,0),code=2)
# Lost response before any fake cancel receipt; reserve preserved, no retry, but late full fill is valid.
cy,iy,oy=ready('cancel-lost-before',3);call(cy,'cancel_request',oy)
assert call(cy,'cancel_send',oy,code=71,fault='postcommit') is None and not cancel_effect(cy,iy).exists()
s=call(cy,'recover');n=count(cy);assert s['uncertain'] and s['reserved_cash']==78 and s['pending_cancel_attempted']
assert call(cy,'recover_cancel',oy)['cancel_provider_status']=='HOLD_NO_LOCAL_CANCEL_RECEIPT_NO_RESEND'
assert call(cy,'cancel_send',oy)['cancel_provider_status']=='HOLD_CANCEL_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and count(cy)==n
call(cy,'ingress',raw(iy,9,'BUY',3,'CANCELED','CANCELED'),code=2)
s=call(cy,'ingress',raw(iy,2,'BUY',3,'TRADE','FILLED',3,3,1,12));assert s['holding']==3 and s['remaining']==0 and s['cash']==924
# Explicit risk-reduction permission supports pause/revoke; no new order on either.
for mode in ('pause','revoke'):
    cp,ip,op=ready('cancel-'+mode,2)
    if mode=='pause':call(cp,'pause')
    else:call(cp,'revoke',revoke_payload(1))
    call(cp,'cancel_request',op);result=call(cp,'cancel_send',op)
    assert result['cancel_descriptor']['dispatch_allowed'] is False and result['cancel_descriptor']['fields']['orderId']==101 and result['reserved_cash']==52
    s=call(cp,'recover_cancel',op);assert s['remaining']==2
    s=call(cp,'ingress',raw(ip,8,'BUY',2,'CANCELED','CANCELED'));assert s['remaining']==0 and s['holding']==0 and s['ledger_events']==2
    call(cp,'target',t(2,Q,1),code=2)
# Missing receipt after fake cancel effect is not a definitive cancellation.
cz,iz,oz=ready('cancel-lost-file',2);call(cz,'cancel_request',oz);call(cz,'cancel_send',oz)
cancel_effect(cz,iz).rename(cz/'preserved-cancel-receipt.json')
s=call(cz,'recover');n=count(cz);assert call(cz,'recover_cancel',oz)['cancel_provider_status']=='HOLD_NO_LOCAL_CANCEL_RECEIPT_NO_RESEND'
assert call(cz,'cancel_send',oz)['cancel_provider_status']=='HOLD_CANCEL_ATTEMPT_ALREADY_RECORDED_NO_RESEND' and count(cz)==n and not cancel_effect(cz,iz).exists()
call(cz,'ingress',raw(iz,8,'BUY',2,'CANCELED','CANCELED'),code=2);assert call(cz,'recover')==s and s['reserved_cash']==52
# Actual preflight is a required durable fact, validates fixed grid and policy without silent rounding.
cf,ifx,of=start('instrument-preflight',3);base=call(cf,'inspect');n=count(cf);q=request(cf,of)
call(cf,'prepare',of,code=2);call(cf,'send',of,code=2)
def changed(fn):
    r=copy.deepcopy(q);fn(r);return rehash(r)
def row(r):return r['exchange_info']['symbols'][0]
def fil(r,i):return row(r)['filters'][i]
bad=[
changed(lambda r:row(r).update(status='HALT')),changed(lambda r:row(r).update(isSpotTradingAllowed=False)),
changed(lambda r:row(r).update(symbol='REALSYMBOL')),changed(lambda r:row(r).update(baseAsset='OTHER')),
changed(lambda r:row(r).update(quoteAsset='OTHER')),changed(lambda r:row(r).update(baseAssetPrecision=4)),
changed(lambda r:row(r).update(quoteCommissionPrecision=3)),changed(lambda r:row(r).update(orderTypes=['MARKET'])),
changed(lambda r:row(r).update(defaultSelfTradePreventionMode='EXPIRE_TAKER')),
changed(lambda r:fil(r,0).update(tickSize='0.1')),changed(lambda r:fil(r,0).update(minPrice='300.00')),
changed(lambda r:fil(r,0).update(maxPrice='249.99')),changed(lambda r:fil(r,1).update(stepSize='0.002')),
changed(lambda r:fil(r,1).update(minQty='0.004')),changed(lambda r:fil(r,1).update(maxQty='0.002')),
changed(lambda r:fil(r,1).update(stepSize='0.0001')),changed(lambda r:fil(r,2).update(minNotional='0.76')),
changed(lambda r:row(r)['filters'].append({'filterType':'PERCENT_PRICE','multiplierUp':'2'})),
changed(lambda r:r['exchange_info'].update(exchangeFilters=[{'filterType':'EXCHANGE_MAX_NUM_ORDERS'}])),
changed(lambda r:row(r)['filters'].pop()),changed(lambda r:row(r)['filters'].append(copy.deepcopy(fil(r,0)))),
changed(lambda r:r['window'].update(valid_until_tick=1)),changed(lambda r:r['window'].update(known_tick=2)),
changed(lambda r:r['window'].update(source='UNTRUSTED')),changed(lambda r:r['account'].update(uid=778)),
changed(lambda r:r['account'].update(canTrade=False)),changed(lambda r:r['account']['balances'][1].update(free='9.99')),
changed(lambda r:r['account']['balances'][1].update(free='9.99',locked='0.01')),
changed(lambda r:r['fee_policy'].update(fee_asset=S.BASE)),changed(lambda r:r['fee_policy'].update(max_quote_fee_per_base_step='0.02')),
changed(lambda r:r['fee_policy'].update(real_fee_verified=True)),
changed(lambda r:row(r).pop('quoteAssetPrecision')),changed(lambda r:r.update(intent_id='0'*64)),
{**q,'source_hashes':{**q['source_hashes'],'account':'0'*64}}]
for r in bad:call(cf,'instrument_preflight',r,code=2);assert count(cf)==n and call(cf,'recover')==base
assert call(cf,'instrument_preflight',q,code=72,fault='precommit') is None and count(cf)==n and call(cf,'recover')==base
assert call(cf,'instrument_preflight',q,code=71,fault='postcommit') is None
st=call(cf,'recover');assert st['pending_preflight'] and st['local_preflight_count']==1 and st['reserved_cash']==78 and count(cf)==n+1
proof=call(cf,'instrument_preflight',q);assert proof['scope']=='SYNTHETIC_FIXED_SPOT_PREFLIGHT_ONLY' and proof['quote_ticks']==75 and proof['actual_fee_verified'] is False and count(cf)==n+1
different=changed(lambda r:fil(r,2).update(minNotional='0.50'))
call(cf,'instrument_preflight',different,code=2);assert count(cf)==n+1
desc=call(cf,'prepare',of);assert proof['descriptor_sha']==sha(desc) and desc['dispatch_allowed'] is False
call(cf,'send',of);call(cf,'recover_provider',of)
st=call(cf,'ingress',raw(ifx,1,'BUY',3,'TRADE','FILLED',3,3,1,99));assert st['holding']==3 and st['cash']==924
# Other documented fixed notional filter bounded both sides.
cn,in_,on=start('notional',3);q2=request(cn,on);row(q2)['filters'][2]={'filterType':'NOTIONAL','minNotional':'0.25','maxNotional':'0.74','applyMinToMarket':False,'applyMaxToMarket':False,'avgPriceMins':0};rehash(q2)
call(cn,'instrument_preflight',q2,code=2);row(q2)['filters'][2]['maxNotional']='0.75';rehash(q2)
assert call(cn,'instrument_preflight',q2)['preflight_proof']['quote_ticks']==75
# Owner controls prohibit fresh preflight/prepare/send; no new exposure or metadata authority after pause/revoke.
for mode in ('pause','revoke'):
    cg,ig,og=start('preflight-'+mode)
    qg=request(cg,og)
    if mode=='pause':call(cg,'pause')
    else:call(cg,'revoke',revoke_payload(1))
    n=count(cg);call(cg,'instrument_preflight',qg,code=2);call(cg,'prepare',og,code=2);call(cg,'send',og,code=2)
    assert count(cg)==n and not call(cg,'recover')['pending_preflight']
rec={'status':'PASS_FIXED_INSTRUMENT_PREFLIGHT_AUTHOR_SYNTHETIC_ONLY','preflight_required_before_prepare_and_send':True,'source_metadata_and_account_proof_bound':True,'exact_grid_no_rounding':True,'preflight_incompatible_cases':len(bad),'exact_notional_min_max':True,'preflight_precommit_postcommit_replay':True,'preflight_pause_revoke_block':True,'cancel_attempt_precedes_effect':True,'cancel_effect_not_definitive':True,'cancel_precommit_postcommit_post_effect_recovery':True,'cancel_missing_receipt_no_resend':True,'cancel_wrong_bound_client_refused':True,'cancel_definitive_report_and_alias':True,'cancel_contradiction_durable_hold':True,'cancel_pause_revoke_risk_reduction_only':True,'cancel_late_full_fill_while_receipt_missing':True,'authority_before_effect':True,'local_provider_ack_only_no_matcher':True,'no_resend_after_attempt':True,'attempt_precommit_rollback_no_effect':True,'attempt_postcommit_lost_before_effect_hold':True,'actual_post_effect_receipt_loss_recovery':True,'receipt_reconciliation_precommit_postcommit_replay':True,'partial_cancel_late_fill_and_sell':True,'local_never_prepared_abandon_no_posting':True,'prepared_never_sent_conservative_hold':True,'pause_revoke_no_new_provider_effect':True,'revoked_outstanding_recovery':True,'missing_receipt_no_resend':True,'unqualified_no_provider_effect':True,'real_requests':0,'credentials_read':0,'real_orders':0,'external_dispatches':0,'actual_qualification':'NOT_RUN','actual_provider_authority':'NOT_RUN'}
with (R/'technical.json').open('x') as f:json.dump(rec,f,sort_keys=True)
print(json.dumps(rec,sort_keys=True))
