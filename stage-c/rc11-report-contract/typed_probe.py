"""One synthetic offline typed-model probe; no client, engine, execution, market, account or network."""
from decimal import Decimal
from importlib import metadata
from pathlib import Path
from hashlib import file_digest
import json,socket,sys
# Explicit Python connection guard. No native client or transport is imported/instantiated.
def deny(*a,**k):raise RuntimeError("PYTHON_NETWORK_REFUSED")
socket.create_connection=deny
socket.socket.connect=deny
socket.socket.connect_ex=deny
checks=[];obs={}
def ck(name,condition):
    checks.append({'name':name,'pass':bool(condition)})
    if not condition:raise AssertionError(name)
def pin(path,expected):
    with path.open('rb') as f:ck('pinned '+path.name,file_digest(f,'sha256').hexdigest()==expected)
def run():
    ck('CP313.5',sys.version_info[:3]==(3,13,5))
    dist=metadata.distribution('nautilus-trader')
    ck('existing rc11 only',dist.version=='2.0.0rc11')
    pkg=Path(dist.locate_file('nautilus_trader'))
    pin(pkg.parent/'nautilus_trader-2.0.0rc11.dist-info'/'METADATA','41e8cdca7f12889213b0630b3130a96f05e055b2f00d2f84fbb147ecbc4dde19')
    pin(pkg/'model'/'__init__.pyi','3722791f7d2b7d4f533406b21092cfddec5b2d0fcbbc1c00d87581a130658b3d')
    pin(pkg/'_libnautilus.cpython-313-x86_64-linux-gnu.so','b428b229dca8ac765dd52081f9fb7ea8e3d0de9c62a7fadc2fc48744e1cb97f9')
    from nautilus_trader.core import UUID4
    from nautilus_trader.model import (FillReport,ExecutionMassStatus,OrderStatusReport,OrderFilled,AccountState,AccountBalance,AccountId,InstrumentId,VenueOrderId,TradeId,ClientId,Venue,TraderId,StrategyId,ClientOrderId,Currency,Money,Quantity,Price,AccountType,LiquiditySide,OrderSide,OrderType,OrderStatus,TimeInForce)
    def uid(n):return UUID4.from_str(f'00000000-0000-4000-8000-{n:012d}')
    a=AccountId('MOCK-001');i=InstrumentId.from_str('COUPON.MOCK');o=VenueOrderId('O1');t=TradeId('T1');side=OrderSide.BUY;liq=LiquiditySide.MAKER;ccy=Currency.from_str('USD')
    def money(v):return Money.from_str_exact(v+' USD')
    def fill(q='2.125',p='12.345',fee='0.07',rid=1,receive=201):
        return FillReport(a,i,o,t,side,Quantity.from_str(q),Price.from_str(p),money(fee),liq,101,receive,report_id=uid(rid))
    first=fill();same=fill(rid=2,receive=202);changed=fill(q='2.126',p='12.346',fee='0.08');zero=fill(fee='0.00');exact=FillReport.from_dict(first.to_dict())
    def economic(f):
        return (str(f.account_id),str(f.instrument_id),str(f.venue_order_id),str(f.trade_id),int(f.ts_event),f.order_side.name,str(f.last_qty.as_decimal()),str(f.last_px.as_decimal()),str(f.commission.as_decimal()),str(f.commission.currency))
    obs['comparison']={'same_economics_object_equal':first==same,'changed_economics_object_equal':first==changed,'identical_roundtrip_object_equal':first==exact,'same_economics_tuple_equal':economic(first)==economic(same),'changed_economics_tuple_equal':economic(first)==economic(changed)}
    ck('same economics different report and receive not object equal',first!=same)
    ck('same report identity changed economic fields not equal',first!=changed)
    ck('same raw roundtrip equal',first==exact and first.to_dict()==exact.to_dict())
    ck('explicit economic comparator separates identity from delivery and conflict',economic(first)==economic(same) and economic(first)!=economic(changed))
    ck('exact decimal quantity/price/fee',first.last_qty.as_decimal()==Decimal('2.125') and first.last_px.as_decimal()==Decimal('12.345') and first.commission.as_decimal()==Decimal('.07'))
    ck('external attribution unmapped',first.client_order_id is None)
    # The constructed packet labels are fixed local artificial metadata, never proof of actual provenance.
    def classify(f,source,coverage,fee_known):
        if not isinstance(f,FillReport) or source!='FIXED_CONFIRMED_ARTIFICIAL':return 'NON_ECONOMIC_HOLD'
        if coverage!='FIXED_EXPLICIT_TEST_PACKET' or not fee_known:return 'PARTIAL_UNCERTAIN_HOLD'
        return 'ARTIFICIAL_FACT_ONLY'
    ck('zero typed fee does not prove known fee',zero.commission.as_decimal()==0 and classify(zero,'FIXED_CONFIRMED_ARTIFICIAL','FIXED_EXPLICIT_TEST_PACKET',False)=='PARTIAL_UNCERTAIN_HOLD')
    ck('missing coverage hold',classify(first,'FIXED_CONFIRMED_ARTIFICIAL',None,True)=='PARTIAL_UNCERTAIN_HOLD')
    ck('explicit fixed synthetic packet only',classify(first,'FIXED_CONFIRMED_ARTIFICIAL','FIXED_EXPLICIT_TEST_PACKET',True)=='ARTIFICIAL_FACT_ONLY')
    m=ExecutionMassStatus(ClientId('MOCK'),a,Venue('MOCK'),301,uid(3))
    ck('empty default true, no coverage window',m.reports_complete and m.lookback_start is None and not m.fill_reports and not m.order_reports and not m.position_reports)
    raw=m.to_dict();legacy={k:v for k,v in raw.items() if k not in ('reports_complete','lookback_start')}
    legacy_m=ExecutionMassStatus.from_dict(legacy)
    ck('missing serialized coverage fields default true/none',legacy_m.reports_complete and legacy_m.lookback_start is None)
    incomplete=ExecutionMassStatus.from_dict({**raw,'reports_complete':False,'lookback_start':100})
    ck('explicit incomplete report survives conversion',not incomplete.reports_complete and incomplete.lookback_start==100)
    m.add_fill_reports([first,exact,changed])
    ck('mass aggregation retains repeated and conflicting reports',len(m.fill_reports[o])==3)
    obs['mass']={'default_reports_complete':raw['reports_complete'],'default_lookback':raw['lookback_start'],'legacy_reports_complete':legacy_m.reports_complete,'legacy_lookback':legacy_m.lookback_start,'explicit_incomplete':not incomplete.reports_complete,'retained_reports':len(m.fill_reports[o]),'actual_coverage':'UNKNOWN'}
    order=OrderStatusReport(a,i,o,side,OrderType.LIMIT,TimeInForce.GTC,OrderStatus.PARTIALLY_FILLED,Quantity.from_str('3.000'),Quantity.from_str('2.125'),100,101,201,report_id=uid(4))
    ck('aggregate order quantity no individual trade identity',order.filled_qty.as_decimal()==Decimal('2.125') and 'trade_id' not in order.to_dict())
    generated=OrderFilled(TraderId('MOCK-001'),StrategyId('MOCK-001'),i,ClientOrderId('C1'),o,a,t,side,OrderType.LIMIT,Quantity.from_str('2.125'),Price.from_str('12.345'),ccy,liq,uid(5),101,201,True,commission=None)
    ck('generated reconciliation event can lack commission',generated.reconciliation and generated.commission is None)
    ck('reconciliation event is not a source fill report',classify(generated,'FIXED_CONFIRMED_ARTIFICIAL','FIXED_EXPLICIT_TEST_PACKET',True)=='NON_ECONOMIC_HOLD')
    ck('reconciliation event roundtrip retains null commission',OrderFilled.from_dict(generated.to_dict()).commission is None)
    bal=AccountBalance(money('20.00'),money('3.00'),money('17.00'))
    reported=AccountState(a,AccountType.CASH,[bal],[],True,uid(6),101,201,base_currency=ccy)
    calculated=AccountState(a,AccountType.CASH,[bal],[],False,uid(7),101,201,base_currency=ccy)
    ck('account reported flag distinct from calculated',reported.is_reported and not calculated.is_reported)
    ck('account snapshot exact times and balance',reported.ts_event==101 and reported.ts_init==201 and reported.balances[0].free.as_decimal()==Decimal('17.00'))
    obs['economic_first']=list(economic(first));obs['generated_commission']=None;obs['generated_reconciliation']=True;obs['account_reported_flags']=[reported.is_reported,calculated.is_reported]
def main():
    try:run();status='PASS_SCOPED_RC11_ARTIFICIAL_TYPES_ONLY';code=0
    except Exception as e:
        status='HOLD_ACTUAL_TYPE_MISMATCH';code=2;obs['failure_type']=type(e).__name__;obs['failed_check']=checks[-1]['name'] if checks and not checks[-1]['pass'] else 'UNEXPECTED_TYPE_OR_API';obs['failure_detail']=str(e)[:240]
    print(json.dumps({'status':status,'scope':'ARTIFICIAL_EXISTING_RESEARCH_RC11_ONLY','checks':checks,'observations':obs,'real_orders':0,'real_funds':False,'external_client_instances':0,'real_data':False,'production_compatibility':'NOT_PROVEN','v1_compatibility':'NOT_RUN'},indent=2,sort_keys=True))
    return code
if __name__=='__main__':raise SystemExit(main())
