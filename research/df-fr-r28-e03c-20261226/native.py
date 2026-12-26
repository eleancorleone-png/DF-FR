import pathlib,json,hashlib,sys
from decimal import Decimal as D
from importlib.metadata import version
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
from nautilus_trader.model import AccountType,BookType,Currency,Money,OmsType,Venue,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,TimeInForce,RecordFlag
from nautilus_trader.trading import Strategy
from nautilus_trader.testkit.providers import TestInstrumentProvider
p=pathlib.Path(__file__).parent
f=json.loads((p/"freeze.json").read_text())
assert version("nautilus-trader")==f["native_version"]
T=1728000000*10**9
def arm(sign,arm_name):
    ins=TestInstrumentProvider.btcusdt_perp_binance();iid=ins.id;v=Venue("BINANCE");c=Currency.from_str("USDT")
    side=OrderSide.BUY if sign>0 else OrderSide.SELL
    price=f["ask"] if sign>0 else f["bid"]
    class Seat(Strategy):
        def __init__(self):
            super().__init__(StrategyConfig());self.orders=[];self.order_indices=[];self.fills=[];self.cancels=[];self.rejects=[];self.denied=[];self.observed=[]
        def on_start(self):self.subscribe_book_depth(iid,BookType.L2_MBP)
        def on_book_depth(self,b):
            i=len(self.observed);t=T+i*60*10**9
            assert b.ts_event==b.ts_init==self.clock.timestamp_ns()==t
            target=b.asks if sign>0 else b.bids
            assert sum((x.size.as_decimal() for x in target),D(0))==D(f["target_side_sizes"][i])
            self.observed.append({"index":i,"target_size":f["target_side_sizes"][i]})
            if i not in f['arms'][arm_name]:return
            o=self.order_factory.limit(iid,side,Quantity.from_str(f["quantity"]),Price.from_str(price),time_in_force=TimeInForce.IOC,post_only=False,reduce_only=False)
            self.orders.append(o.client_order_id);self.order_indices.append(i);self.submit_order(o)
        def on_order_filled(self,x):
            self.fills.append({"id":str(x.client_order_id),"qty":str(x.last_qty.as_decimal()),"price":str(x.last_px.as_decimal()),"fee":str(x.commission.as_decimal()) if x.commission else None,"liquidity":str(x.liquidity_side)})
        def on_order_canceled(self,x):self.cancels.append(str(x.client_order_id))
        def on_order_rejected(self,x):self.rejects.append(str(x.client_order_id))
        def on_order_denied(self,x):self.denied.append(str(x.client_order_id))
    e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
    try:
        e.add_venue(venue=v,oms_type=OmsType.NETTING,account_type=AccountType.MARGIN,book_type=BookType.L2_MBP,starting_balances=[Money.from_decimal_exact(D(f["wallet"]),c)],base_currency=c,default_leverage=D(1),fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=D(f["fee"])),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),price_protection_points=0,liquidity_consumption=True,trade_execution=False,bar_execution=False,liquidation_enabled=False)
        e.add_instrument(ins);data=[]
        def level(s,p,q,i):return [] if D(q)==0 else [BookOrder(s,Price.from_str(p),Quantity.from_str(q),i)]
        for i,qty in enumerate(f["target_side_sizes"]):
            b=level(OrderSide.BUY,f["bid"],f["opposite_size"] if sign>0 else qty,1)
            a=level(OrderSide.SELL,f["ask"],qty if sign>0 else f["opposite_size"],2)
            t=T+i*60*10**9
            data.append(OrderBookDepth(iid,b,a,[1]*len(b),[1]*len(a),RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i+1,t,t))
        e.add_data(data);s=Seat();e.add_strategy(s);e.run()
        rows=[]
        for i,oid in zip(s.order_indices,s.orders):
            o=e.cache.order(oid);fl=[z for z in s.fills if z["id"]==str(oid)]
            rows.append({"index":i,"target_size":s.observed[i]["target_size"],"requested":str(o.quantity.as_decimal()),"filled":str(o.filled_qty.as_decimal()),"leaves":str(o.leaves_qty.as_decimal()),"status":str(o.status),"fills":fl})
        position=sum((p.signed_qty for p in e.cache.positions_open()),D(0))
        wallet=e.cache.account_for_venue(v).balance_total(c).as_decimal()
        return {"side":sign,"arm_name":arm_name,"rows":rows,"wallet":str(wallet),"position":str(position),"callback_count":len(s.observed),"cancels":len(s.cancels),"rejects":len(s.rejects),"denied":len(s.denied),"open_orders":e.cache.orders_open_count()}
    finally:e.dispose()
if __name__=="__main__":
    outputs=[]
    for sign in f["sides"]:
        for name in f["arms"]:
            try:outputs.append(arm(sign,name))
            except Exception as e:outputs.append({"side":sign,"arm_name":name,"status":"HOLD_NATIVE_ERROR","error_type":type(e).__name__,"error":str(e)[:150]})
    print(json.dumps({"status":"OBSERVED_NATIVE_SYNTHETIC","arms":outputs,"real_orders":0,"raw_real_data":False},sort_keys=True))
