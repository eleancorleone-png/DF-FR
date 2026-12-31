"""Synthetic fixed Spot preflight only. No exchange access, trusted clock, credential, or real account eligibility."""
from hashlib import sha256
from pathlib import Path
import catalog_source as C
import spot_offline as S
import receipts as R
from df_fr_c.mock_contract import sha,need
assert sha256(Path(C.__file__).read_bytes()).hexdigest()=='0c11a43b8b7ab80118bae052a3b12e3a2425eab88c6e4fb88039eadb4f0dba35'
def fields(o,n):
    need(type(o)is dict and set(o)==set(n.split()),'PREFLIGHT_FIELDS')
def window(o,tick):
    fields(o,'scope source known_tick valid_until_tick')
    need(o['scope']=='SYNTHETIC_PREFLIGHT_LOGICAL_ONLY' and o['source']=='SYNTHETIC_TEST_SOURCE' and type(o['known_tick'])is int and type(o['valid_until_tick'])is int and 1<=o['known_tick']<=tick<o['valid_until_tick']<=9,'PREFLIGHT_SOURCE_OR_STALE')
def boolean(v):
    need(type(v)is bool,'FILTER_BOOLEAN')
def integer(v):
    return R.uint(v)
FEE={'scope':'SYNTHETIC_FEE_BOUND_ONLY','fee_asset':S.QUOTE,'quote_precision':2,'max_quote_fee_per_base_step':'0.01','base_step':'0.001','real_fee_verified':False}
def verify(o,request,expected,revision):
    fields(request,'intent_id window exchange_info account fee_policy source_hashes')
    need(request['intent_id']==o['intent']['intent_id'],'PREFLIGHT_INTENT')
    tick=o['intent']['target']['tick'];window(request['window'],tick)
    e=request['exchange_info'];a=request['account'];f=request['fee_policy'];h=request['source_hashes']
    need(h=={'exchange_info':sha(e),'account':sha(a),'fee_policy':sha(f)},'PREFLIGHT_SOURCE_HASH')
    need(f==FEE and type(f['quote_precision'])is int and f['real_fee_verified'] is False,'PREFLIGHT_FEE_UNIT')
    fields(e,'timezone serverTime rateLimits exchangeFilters symbols')
    need(e['timezone']=='UTC' and integer(e['serverTime'])>0 and e['rateLimits']==[] and e['exchangeFilters']==[] and type(e['symbols'])is list and len(e['symbols'])==1,'PREFLIGHT_EXCHANGE_SCOPE')
    row=e['symbols'][0]
    # Narrow fixture subset: unknown or additional policy filters cannot silently pass.
    fields(row,'symbol status baseAsset quoteAsset baseAssetPrecision quoteAssetPrecision baseCommissionPrecision quoteCommissionPrecision orderTypes isSpotTradingAllowed isMarginTradingAllowed permissions defaultSelfTradePreventionMode allowedSelfTradePreventionModes filters')
    c=C.catalog('SPOT',[row],0)[0]
    need(c.eligible and c.product=='SPOT' and c.symbol==S.SYMBOL and c.base==S.BASE and c.quote==S.QUOTE and c.settlement==S.QUOTE,'PREFLIGHT_CATALOG_SCOPE')
    need(row['permissions']==['SPOT'] and row['isMarginTradingAllowed'] is False and row['orderTypes']==['LIMIT'] and row['defaultSelfTradePreventionMode']=='NONE' and row['allowedSelfTradePreventionModes']==['NONE'],'PREFLIGHT_ORDER_POLICY')
    for k,v in [('baseAssetPrecision',3),('quoteAssetPrecision',2),('baseCommissionPrecision',3),('quoteCommissionPrecision',2)]:
        need(type(row[k])is int and row[k]==v,'PREFLIGHT_PRECISION')
    fs={x['filterType']:x for x in row['filters']};need(len(fs)==3 and ('PRICE_FILTER'in fs and 'LOT_SIZE'in fs and (('MIN_NOTIONAL'in fs)^('NOTIONAL'in fs))),'PREFLIGHT_FILTER_POLICY')
    p=fs['PRICE_FILTER'];q=fs['LOT_SIZE']
    fields(p,'filterType minPrice maxPrice tickSize');fields(q,'filterType minQty maxQty stepSize')
    pt=S.amount(p['tickSize'],100);qt=S.amount(q['stepSize'],1000)
    need(pt==qt==1,'PREFLIGHT_EXACT_LEDGER_GRID')
    d=S.prepare(o);b=d['fields'];px=S.amount(b['price'],100);qty=S.amount(b['quantity'],1000)
    need(px==25000 and qty==o['qty'] and px%pt==qty%qt==0,'PREFLIGHT_DESCRIPTOR_GRID')
    need(0<S.amount(p['minPrice'],100)<=px<=S.amount(p['maxPrice'],100) and 0<S.amount(q['minQty'],1000)<=qty<=S.amount(q['maxQty'],1000),'PREFLIGHT_PRICE_QTY_LIMIT')
    quote=qty*25
    if 'MIN_NOTIONAL'in fs:
        n=fs['MIN_NOTIONAL'];fields(n,'filterType minNotional applyToMarket avgPriceMins');boolean(n['applyToMarket']);integer(n['avgPriceMins'])
        need(0<S.amount(n['minNotional'],100)<=quote,'PREFLIGHT_MIN_NOTIONAL')
    else:
        n=fs['NOTIONAL'];fields(n,'filterType minNotional maxNotional applyMinToMarket applyMaxToMarket avgPriceMins');boolean(n['applyMinToMarket']);boolean(n['applyMaxToMarket']);integer(n['avgPriceMins'])
        need(0<S.amount(n['minNotional'],100)<=quote<=S.amount(n['maxNotional'],100),'PREFLIGHT_NOTIONAL_LIMIT')
    fields(a,'uid accountType permissions canTrade canDeposit canWithdraw updateTime balances')
    need(a['canTrade'] is True and a['canDeposit'] is False and a['canWithdraw'] is False and integer(a['updateTime'])>0,'PREFLIGHT_ACCOUNT_POLICY')
    snap=S.account(a,expected)
    # Before any local send, external-looking synthetic account has no venue lock;
    # local independent conservative reserve exists and is NOT venue balance proof.
    need(snap['cash']==expected['cash'] and snap['holding']==expected['holding'] and snap['reserved_cash']==snap['reserved_units']==0,'PREFLIGHT_ACCOUNT_BALANCE_OR_LOCK')
    need(expected['reserved_cash']<=snap['cash'] and expected['reserved_units']<=snap['holding'],'PREFLIGHT_ACCOUNT_RESOURCE')
    return {'scope':'SYNTHETIC_FIXED_SPOT_PREFLIGHT_ONLY','intent_id':request['intent_id'],'target_tick':tick,'source_hashes':h,'descriptor_sha':sha(d),'control_revision':revision,'quote_ticks':quote,'quantity_ticks':qty,'real_account_verified':False,'actual_provider_authority':'NOT_RUN','actual_fee_verified':False}
