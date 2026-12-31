"""Offline documented-field adapter: invented symbol, no signer, transport or credential.
Pure deterministic conversion; exact Demo receipt parser reused only as synthetic shape validator.
"""
from hashlib import sha256
from pathlib import Path
from fractions import Fraction as F
import receipts as R
PIN='6f38b53010f2a472066c26bd2018b797c35c276d9f686584cff3afbf68f0e959'
assert sha256(Path(R.__file__).read_bytes()).hexdigest()==PIN
BASE='SYNBASE';QUOTE='SYNQUOTE';SYMBOL=BASE+QUOTE;UID=777;SUB=17
def need(x,tag):
    if not x:raise ValueError(tag)
def amount(s,scale):
    x=R.text_amount(s)*scale;need(x.denominator==1 and 0<=x<=2**63-1,'EXACT_UNIT_HOLD');return int(x)
def decimal(t,scale):
    return f'{t//10**scale}.{t%10**scale:0{scale}d}'
def client(i):return 'SYN'+i['intent']['intent_id'][:32]
def cancel_client(i):return 'CXL'+i['intent']['intent_id'][:32]
def binding(o):
    return {'symbol':SYMBOL,'clientOrderId':client(o),'side':'BUY' if o['intent']['delta']>0 else 'SELL','quantity':decimal(o['qty'],3),'orderId':int(o['order_id'][1:]) if o['order_id'] else None}
def prepare(o):
    """Inert exact synthetic order fields; deliberately no endpoint, timestamp, signature or transport."""
    v=binding(o)
    return {'scope':'OFFLINE_SYNTHETIC_PARAMETER_PREPARATION_ONLY','dispatch_allowed':False,'real_orders':0,'external_dispatches':0,
            'fields':{'symbol':v['symbol'],'side':v['side'],'type':'LIMIT','timeInForce':'GTC','quantity':v['quantity'],'price':'250.00','newClientOrderId':v['clientOrderId']}}
def find(orders,cid):
    oo=[o for o in orders.values() if client(o)==cid];need(len(oo)==1,'CLIENT_ID_UNBOUND_OR_COLLISION');return oo[0]
REQ=set('e E s c S o f q p P F g C x X r i l z L n N T t I w m M O Z Y Q V'.split())
def decode_execution(raw,orders,prior):
    need(type(raw)is dict and set(raw)=={'subscriptionId','event'} and type(raw['subscriptionId'])is int and raw['subscriptionId']==SUB,'SYNTHETIC_ENVELOPE')
    e=raw['event'];need(type(e)is dict and REQ<=set(e)<=REQ|{'W'},'UNSUPPORTED_EXECUTION_FIELDS')
    need(e['e']=='executionReport' and e['s']==SYMBOL and e['o']=='LIMIT' and e['f']=='GTC' and e['V']=='NONE' and type(e['g'])is int and e['g']==-1,'UNSUPPORTED_ORDER_SCOPE')
    need(all(amount(e[k],1000 if k in ('F','Q') else 100)==0 for k in ('P','F','Q')),'UNSUPPORTED_ORDER_FEATURE')
    need(amount(e['p'],100)==25000,'FIXED_LIMIT_PRICE_HOLD')
    need(all(type(e[k])is bool for k in ('w','m','M')),'EXECUTION_BOOLEAN')
    created,tm,ev=[R.uint(e[k]) for k in ('O','T','E')];need(0<created<=tm<=ev,'ORDER_TIME_FIELDS')
    if 'W'in e:need(created<=R.uint(e['W'])<=ev,'WORKING_TIME_FIELDS')
    kind={'NEW':'ACK','TRADE':'TRADE','CANCELED':'CANCEL','REJECTED':'REJECT'}.get(e['x']);need(kind is not None,'UNSUPPORTED_EXECUTION_TYPE')
    iscancel=kind=='CANCEL';cid=e['C'] if iscancel else e['c']
    o=find(orders,cid);b=binding(o)
    need(e['S']==b['side'] and ((iscancel and e['c'] in (client(o),cancel_client(o))) or (not iscancel and e['C']=='')),'CLIENT_SIDE_CANCEL_BINDING')
    order=R.uint(e['i']);need(order>0 and b['orderId'] in (None,order),'ORDER_ID_BINDING')
    qty=amount(e['q'],1000);last=amount(e['l'],1000);cum=amount(e['z'],1000)
    lastquote=amount(e['Y'],100);cumquote=amount(e['Z'],100);fee=amount(e['n'],100)
    need(qty==o['qty'] and last<=cum<=qty,'EXECUTION_QUANTITY')
    need(cumquote==cum*25 and lastquote==last*25,'QUOTE_TOTAL_HOLD')
    exid=R.uint(e['I']);need(exid>0,'EXECUTION_ID')
    if kind=='TRADE':
        tr=R.uint(e['t']);need(tr>0 and last>0 and amount(e['L'],100)==25000 and e['N']==QUOTE and fee<=last and e['X']==('FILLED' if cum==qty else 'PARTIALLY_FILLED') and e['r']=='NONE','TRADE_AMOUNT_FEE_STATUS')
        trade='T'+str(tr);price=25;fee_asset='PAPER'
        # Only already validated earlier unique execution facts may supply cumulative fee.
        earlier={v['trade_id']:v for v in prior.values() if v['intent_id']==o['intent']['intent_id'] and v['execution']=='TRADE' and v['cumulative_qty']<cum}
        need(sum(v['last_qty'] for v in earlier.values())+last==cum,'MISSING_TRADE_EVIDENCE_HOLD')
        totalfee=sum(v['last_fee'] for v in earlier.values())+fee
    else:
        need(type(e['t'])is int and e['t']==-1 and last==lastquote==fee==amount(e['L'],100)==0 and e['N'] is None,'NONTRADE_EFFECT_HOLD')
        need(e['X']=={'ACK':'NEW','CANCEL':'CANCELED','REJECT':'REJECTED'}[kind] and (kind=='REJECT' or e['r']=='NONE') and type(e['r'])is str,'EXECUTION_STATUS')
        earlier={v['trade_id']:v for v in prior.values() if v['intent_id']==o['intent']['intent_id'] and v['execution']=='TRADE' and v['cumulative_qty']<=cum}
        need(sum(v['last_qty'] for v in earlier.values())==cum,'MISSING_TRADE_EVIDENCE_HOLD')
        totalfee=sum(v['last_fee'] for v in earlier.values());price=0;trade=None;fee_asset=None
    return {'scope':'SYNTHETIC_ORDER_REPORT_ONLY','source':'SYNTHETIC_TEST_SOURCE','report_id':'E'+str(exid),'intent_id':o['intent']['intent_id'],'order_id':'O'+str(order),'side':b['side'],'execution':kind,'status':e['X'],'last_qty':last,'cumulative_qty':cum,'last_price':price,'last_quote':lastquote,'cumulative_quote':cumquote,'fee_asset':fee_asset,'last_fee':fee,'cumulative_fee':totalfee,'trade_id':trade}
def fixture_transport(path,scope):
    # Literal synthetic premise for the old pure receipt checker. No network authority.
    return {'scheme':'https','host':R.HOST,'method':'GET','path':path,'http_status':200,'redirect_count':0,'tls_verified':True,'scope':scope}
QUERY_REQUIRED=set('symbol clientOrderId side orderId status executedQty cummulativeQuoteQty origQty time updateTime type timeInForce price'.split())
QUERY_OPTIONAL=set('orderListId origQuoteOrderQty icebergQty stopPrice selfTradePreventionMode isWorking workingTime'.split())
def query(raw,orders):
    need(type(raw)is dict and QUERY_REQUIRED<=set(raw)<=QUERY_REQUIRED|QUERY_OPTIONAL,'ORDER_QUERY_SHAPE')
    need(raw['status'] in ('NEW','PARTIALLY_FILLED','FILLED','CANCELED','REJECTED'),'QUERY_STATUS_UNSUPPORTED')
    if 'orderListId'in raw:need(type(raw['orderListId'])is int and raw['orderListId']==-1,'QUERY_ORDER_LIST_UNSUPPORTED')
    for k in ('origQuoteOrderQty','icebergQty','stopPrice'):
        if k in raw:need(R.text_amount(raw[k])==0,'QUERY_ORDER_FEATURE_UNSUPPORTED')
    if 'selfTradePreventionMode'in raw:need(raw['selfTradePreventionMode']=='NONE','QUERY_STP_UNSUPPORTED')
    if 'isWorking'in raw:need(type(raw['isWorking'])is bool,'QUERY_WORKING_FLAG')
    if 'workingTime'in raw:
        w=raw['workingTime'];need(type(w)is int and (w==-1 or R.uint(raw['time'])<=R.uint(w)<=R.uint(raw['updateTime'])),'QUERY_WORKING_TIME')
    o=find(orders,raw.get('clientOrderId'));b=binding(o)
    need(o['order_id'] is not None,'UNBOUND_QUERY_ORDER')
    need(raw.get('type')=='LIMIT' and raw.get('timeInForce')=='GTC' and amount(raw.get('price'),100)==25000,'QUERY_ORDER_UNSUPPORTED_SCOPE')
    x=R.order_query(raw,fixture_transport('/api/v3/order',R.ORDER_SCOPE),b)
    q=F(x['executedQty'])*1000;v=F(x['cummulativeQuoteQty'])*100
    need(q.denominator==v.denominator==1 and 0<=q<=o['qty'] and 0<=v<=2**63-1,'QUERY_PRECISION_HOLD')
    return {'intent_id':o['intent']['intent_id'],'order_id':o['order_id'],'status':x['status'],'cum_qty':int(q),'cum_quote':int(v)}
def query_classification(q,o):
    # Comparison concerns known bound economic/status facts, not transport certainty.
    if (q['status'],q['cum_qty'],q['cum_quote'])!=(o['status'],o['cumulative_qty'],o['cum_quote']):
        return 'MISMATCH_HOLD_NO_POSTING'
    return 'MATCHED_KNOWN_FACTS_UNCERTAIN_NO_STATE_CHANGE' if o['uncertain'] else 'MATCHED_SYNTHETIC_ONLY'
def account(raw,state):
    # Only exact two-asset synthetic account, no hidden surplus or unrelated assets.
    a,_=R.account_receipt(raw,fixture_transport('/api/v3/account',R.READ_SCOPE),expected_uid=UID)
    b=a['balances'];need(set(b)=={BASE,QUOTE} and a['permissions']==['SPOT'],'ACCOUNT_ASSET_SCOPE')
    qc=amount(b[QUOTE]['free'],100)+amount(b[QUOTE]['locked'],100);bh=amount(b[BASE]['free'],1000)+amount(b[BASE]['locked'],1000)
    return {'scope':'SYNTHETIC_ACCOUNT_SNAPSHOT_ONLY','source':'SYNTHETIC_TEST_SOURCE','cash':qc,'holding':bh,
            'remaining':state['remaining'],'reserved_cash':amount(b[QUOTE]['locked'],100),'reserved_units':amount(b[BASE]['locked'],1000)}

