"""W2-2 scoped native observation adapter (no order, no market network).
Reuse the D4-N proven NautilusTrader observation mode with new catalog fixtures,
not the historical pinned experiment or data. Requires exact independently
installed rc11 in a separate Python 3.13 environment. No strategy qualification.
"""
from decimal import Decimal
from importlib.metadata import version,PackageNotFoundError
from . import catalog
from .contract import digest

class NativeError(ValueError):pass

ENGINE='2.0.0rc11'

def observe(path,series,decision_us):
    return observe_view(catalog.observe(path,series,decision_us))

def observe_view(view):
    series=view['series'];decision_us=view['decision_us']
    try:actual=version('nautilus-trader')
    except PackageNotFoundError as exc:raise NativeError('NATIVE_DEPENDENCY_NOT_INSTALLED') from exc
    if actual!=ENGINE:raise NativeError('NATIVE_VERSION_MISMATCH')
    from nautilus_trader.backtest import BacktestEngine
    from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
    from nautilus_trader.common import LogLevel
    from nautilus_trader.model import AccountType,BookType,Currency,Money,OmsType,Venue,Bar,BarType,Price,Quantity
    from nautilus_trader.trading import Strategy
    from nautilus_trader.execution import MakerTakerFeeModel
    from nautilus_trader.testkit.providers import TestInstrumentProvider
    rows=view['rows']
    if not 1<=len(rows)<=512:raise NativeError('NO_AVAILABLE_BARS_OR_LIMIT')
    instrument=TestInstrumentProvider.btcusdt_binance();venue=Venue('BINANCE')
    if str(instrument.id)!='BTCUSDT.BINANCE' or instrument.price_precision!=2 or instrument.size_precision!=6:raise NativeError('NATIVE_FIXTURE_PROXY_MISMATCH')
    seconds=rows[0]['bar']['interval_seconds']
    if seconds%60:raise NativeError('NATIVE_INTERVAL_UNSUPPORTED')
    bt=BarType.from_str(f'{instrument.id}-{seconds//60}-MINUTE-LAST-EXTERNAL')
    bars=[];expected=[];previous=None
    def exact(value,precision,cls):
        d=Decimal(value)
        p=cls(d,precision)
        if p.as_decimal()!=d:raise NativeError('NATIVE_PRECISION_MISMATCH')
        return p
    for row in rows:
        b=row['bar'];available=min(z['available_us'] for z in row['available_observations'])
        event=b['end_exclusive_us']*1000;arrival=available*1000
        if not event<=arrival<=decision_us*1000 or (previous is not None and arrival<=previous):raise NativeError('NATIVE_ARRIVAL_ORDER_UNSUPPORTED')
        previous=arrival
        if b['series']!=series or b['interval_seconds']!=seconds:raise NativeError('NATIVE_SERIES_MISMATCH')
        p=[exact(value,instrument.price_precision,Price) for value in b['ohlcv'][:4]]
        q=exact(b['ohlcv'][4],instrument.size_precision,Quantity)
        bars.append(Bar(bt,*p,q,event,arrival))
        expected.append([str(bt),event,arrival,arrival,*b['ohlcv']])
    class Observer(Strategy):
        def __init__(self):super().__init__(StrategyConfig());self.observed=[];self.fill_count=0
        def on_start(self):self.subscribe_bars(bt)
        def on_bar(self,b):
            self.observed.append([str(b.bar_type),b.ts_event,b.ts_init,self.clock.timestamp_ns(),*[str(v.as_decimal()) for v in (b.open,b.high,b.low,b.close,b.volume)]])
        def on_order_filled(self,event):self.fill_count+=1
    e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
    try:
        quote=Currency.from_str('USDT');base=Currency.from_str('BTC')
        e.add_venue(venue=venue,oms_type=OmsType.NETTING,account_type=AccountType.CASH,book_type=BookType.L1_MBP,
                    starting_balances=[Money(10000,quote),Money(0,base)],trade_execution=False,bar_execution=False,
                    fee_model=MakerTakerFeeModel(maker_rate=Decimal(0),taker_rate=Decimal(0)))
        e.add_instrument(instrument);e.add_data(bars);obs=Observer();e.add_strategy(obs);e.run()
        def norm(x):return x[:4]+[format(Decimal(v).normalize(),'f') for v in x[4:]]
        if [norm(x) for x in obs.observed]!=[norm(x) for x in expected]:raise NativeError('ACTUAL_NATIVE_CALLBACK_MISMATCH')
        account=e.cache.account_for_venue(venue);a=account.balance_total(quote).as_decimal();b=account.balance_total(base).as_decimal()
        if e.cache.orders() or e.cache.positions() or obs.fill_count or a!=Decimal(10000) or b!=Decimal(0):raise NativeError('UNEXPECTED_NATIVE_ACTIVITY')
        return {'status':'PASS_SCOPED_SYNTHETIC_NATIVE_OBSERVATION','engine':actual,'scope':'SYNTHETIC_CATALOG_ONLY',
                'series':series,'native_instrument_fixture_proxy':str(instrument.id),'decision_us':decision_us,
                'callback_count':len(obs.observed),'callbacks_sha256':digest([norm(x) for x in obs.observed]),
                'callbacks':[norm(x) for x in obs.observed],'available_source_refs':[r['available_observations'] for r in rows],
                'orders':0,'positions':0,'fills':0,'real_orders':0,'real_market_requests':0,
                'virtual_wallet_quote':format(a.normalize(),'f'),'virtual_wallet_base':format(b.normalize(),'f'),'qualification':'NOT_EVALUATED',
                'trade_execution':False,'bar_execution':False}
    finally:e.dispose()
