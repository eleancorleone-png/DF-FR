"""Artificial model-value inspection only. No private clients, node, gateway or external data."""
from decimal import Decimal
from importlib import metadata
import json,socket
def denied(*a,**k):raise AssertionError('PYTHON_NETWORK_REFUSED')
socket.create_connection=denied
# No network clients constructed. This socket control supplements, not claims native isolation.
socket.socket.connect=denied
socket.socket.connect_ex=denied
import nautilus_trader
from nautilus_trader.execution.reports import FillReport,OrderStatusReport,ExecutionMassStatus
from nautilus_trader.model.events import AccountState
from nautilus_trader.model.identifiers import AccountId,InstrumentId,VenueOrderId,TradeId,ClientId,Venue
from nautilus_trader.model.enums import AccountType,LiquiditySide,OrderSide,OrderType,OrderStatus,TimeInForce
from nautilus_trader.model.objects import Money,Price,Quantity,Currency,AccountBalance
from nautilus_trader.core.uuid import UUID4

checks=[]
def ck(name,cond):
    checks.append({'name':name,'pass':bool(cond)})
    if not cond:raise AssertionError(name)
def u():return UUID4()
account=AccountId('MOCK-001');instrument=InstrumentId.from_str('PAPER.MOCK');oid=VenueOrderId('O1');tid=TradeId('T1')
ccy=Currency.from_str('USD')
def fill(amount='0.07',qty='2.125'):
    return FillReport(account,instrument,oid,tid,OrderSide.BUY,Quantity.from_str(qty),Price.from_str('12.345'),Money.from_str(amount+' USD'),LiquiditySide.MAKER,u(),101,201)
def evidence(f,source,packet_complete,fee_known):
    if source!='FIXED_CONFIRMED_ARTIFICIAL':return 'NON_ECONOMIC_HOLD'
    if not packet_complete or not fee_known:return 'INCOMPLETE_HOLD'
    d=f.to_dict()
    return {'source':source,'account':d['account_id'],'trade_id':d['trade_id'],'amount':str(f.last_qty.as_decimal()),'price':str(f.last_px.as_decimal()),'fee':str(f.commission.as_decimal()),'real_funds':False}
ck('exact distribution identity',metadata.version('nautilus_trader')=='1.231.0')
f=fill();g=fill('0.08','2.126');z=fill('0.00')
ck('exact quantity',f.last_qty.as_decimal()==Decimal('2.125'))
ck('exact price',f.last_px.as_decimal()==Decimal('12.345'))
ck('exact fee',f.commission.as_decimal()==Decimal('0.07'))
ck('report equality misses changed economics',f==g and f.last_qty.as_decimal()!=g.last_qty.as_decimal() and f.commission.as_decimal()!=g.commission.as_decimal())
d=f.to_dict();roundtrip=FillReport.from_dict(d)
ck('canonical economics roundtrip',roundtrip.to_dict()==d)
ck('zero fee is not known fee',z.commission.as_decimal()==0 and evidence(z,'FIXED_CONFIRMED_ARTIFICIAL',True,False)=='INCOMPLETE_HOLD')
ck('inferred report is not evidence',evidence(f,'ENGINE_INFERRED',True,True)=='NON_ECONOMIC_HOLD')
ck('incomplete report is hold',evidence(f,'FIXED_CONFIRMED_ARTIFICIAL',False,True)=='INCOMPLETE_HOLD')
ck('fixed confirmed packet only yields artificial fact',evidence(f,'FIXED_CONFIRMED_ARTIFICIAL',True,True)=={'source':'FIXED_CONFIRMED_ARTIFICIAL','account':'MOCK-001','trade_id':'T1','amount':'2.125','price':'12.345','fee':'0.07','real_funds':False})
ck('external identity retained',f.client_order_id is None)
mass=ExecutionMassStatus(ClientId('MOCK'),account,Venue('MOCK'),u(),301)
ck('empty mass report is not authority',not mass.fill_reports and not mass.order_reports and not mass.position_reports)
mass.add_fill_reports([f,g])
ck('mass status does not deduplicate economic conflict',len(mass.fill_reports[oid])==2)
order=OrderStatusReport(account_id=account,instrument_id=instrument,venue_order_id=oid,order_side=OrderSide.BUY,order_type=OrderType.LIMIT,time_in_force=TimeInForce.GTC,order_status=OrderStatus.PARTIALLY_FILLED,quantity=Quantity.from_str('3.000'),filled_qty=Quantity.from_str('2.125'),report_id=u(),ts_accepted=100,ts_last=101,ts_init=201,price=Price.from_str('12.345'))
ck('order status quantity not actual fill ID',order.filled_qty.as_decimal()==Decimal('2.125') and order.leaves_qty.as_decimal()==Decimal('0.875') and 'trade_id' not in order.to_dict())
balance=AccountBalance(Money.from_str('20.00 USD'),Money.from_str('3.00 USD'),Money.from_str('17.00 USD'))
reported=AccountState(account,AccountType.CASH,ccy,True,[balance],[],{},u(),101,201)
generated=AccountState(account,AccountType.CASH,ccy,False,[balance],[],{},u(),101,201)
ck('reported versus calculated explicit',reported.is_reported and not generated.is_reported)
ck('snapshot precision and times',reported.balances[0].free.as_decimal()==Decimal('17.00') and reported.ts_event==101 and reported.ts_init==201)
print(json.dumps({'scope':'ARTIFICIAL_TYPED_REPORT_ONLY','version':metadata.version('nautilus_trader'),'checks':checks,'fill_economics':evidence(f,'FIXED_CONFIRMED_ARTIFICIAL',True,True),'report_equality_conflict':True,'empty_coverage':'UNKNOWN','real_orders':0,'real_funds':False},indent=2,sort_keys=True))
