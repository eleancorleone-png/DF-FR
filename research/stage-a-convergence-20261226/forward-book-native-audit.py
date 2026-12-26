"""Actual official fresh source depth, native rc11 isolated synthetic IOC; no real order."""
import json,hashlib,datetime as dt
from pathlib import Path
from decimal import Decimal as D,ROUND_DOWN
from fractions import Fraction as F
from nautilus_trader.backtest import BacktestEngine
from nautilus_trader.config import BacktestEngineConfig,StrategyConfig,LoggerConfig
from nautilus_trader.common import LogLevel
from nautilus_trader.execution import MakerTakerFeeModel,DefaultFillModel
from nautilus_trader.model import CryptoPerpetual,InstrumentId,Symbol,AccountType,BookType,Currency,Money,OmsType,Venue,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,TimeInForce,RecordFlag
from nautilus_trader.trading import Strategy
P=Path(__file__).resolve().parent
SPECS={"PF_XBTUSD":("BTC",D("1"),D(".0001"),0,4),"PF_ETHUSD":("ETH",D(".1"),D(".001"),1,3)}
NOMINALS=(1000,10000,100000,1000000)
FEE=D(".0005");EPS=F(".00000001")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def load():
    m=json.loads((P/"kraken-current-book-acquisition.json").read_bytes());cases={}
    for x in m:
        a=x["asset"];b=(P/x["file"]).read_bytes();assert hashlib.sha256(b).hexdigest()==x["sha256"]
        j=json.loads(b,parse_float=D)["orderBook"];_,tick,lot,_,_=SPECS[a]
        b=[(D(p),D(q)) for p,q in j["bids"]];s=[(D(p),D(q)) for p,q in j["asks"]]
        assert min(len(b),len(s))>=20 and len(set(p for p,q in b))==len(b) and len(set(p for p,q in s))==len(s)
        assert all(p>0 and q>0 and p%tick==0 and q%lot==0 for p,q in b+s)
        # Actual Kraken bid arrays were ascending; normalize by price semantics not original order.
        b.sort(reverse=True);s.sort();assert b[0][0]<s[0][0]
        assert 0<=x["server_time_age_ms"]<=5000
        recv=dt.datetime.fromisoformat(x["received_utc"]);decision_ns=(int(recv.timestamp())//60+1)*60*10**9
        assert decision_ns>int(recv.timestamp()*10**9)
        cases[a]={"bids":b,"asks":s,"decision_ns":decision_ns}
    return cases
def direct(levels,q):
    left=F(q);out=[]
    for px,qty in levels:
        fill=min(left,F(qty))
        if fill:out.append((fill,F(px)));left-=fill
        if not left:break
    return out,left
def case(a,b,s,nom,prior_mid):
    base,tick,lot,pp,qp=SPECS[a];v=Venue("KRSIM");iid=InstrumentId.from_str(base+"-OBS.KRSIM");c=Currency.from_str("USD");side=OrderSide.BUY if s>0 else OrderSide.SELL
    ins=CryptoPerpetual(iid,Symbol(base+"-OBS"),Currency.from_str(base),c,c,False,pp,qp,Price.from_str(str(tick)),Quantity.from_str(str(lot)),0,0,multiplier=Quantity.from_str("1"),lot_size=Quantity.from_str(str(lot)),margin_init=D("1"),margin_maint=D(".01"))
    top=b["asks"][:20] if s>0 else b["bids"][:20]
    full=b["asks"] if s>0 else b["bids"]
    mid=(b["bids"][0][0]+b["asks"][0][0])/2
    q=(D(nom)/prior_mid).quantize(lot,rounding=ROUND_DOWN)
    cap=D(nom)*D("1.25")
    assert q>0
    if q*max(p for p,z in top)*(1+FEE)>cap:return {"status":"REJECT_BUDGET","asset":a,"side":s,"nominal_size_usd":nom,"requested_qty":str(q)}
    worst=top[-1][0]
    def pf(x):return str(x.quantize(tick))
    def qf(x):return str(x.quantize(lot))
    class One(Strategy):
        def __init__(self):super().__init__(StrategyConfig());self.fills=[];self.rejected=[];self.denied=[];self.calls=0;self.oid=None;self.canceled=0
        def on_start(self):self.subscribe_book_depth(iid,BookType.L2_MBP)
        def on_book_depth(self,data):
            self.calls+=1
            if self.calls==1:
                o=self.order_factory.limit(iid,side,Quantity.from_str(qf(q)),Price.from_str(pf(worst)),time_in_force=TimeInForce.IOC,post_only=False,reduce_only=False)
                self.oid=o.client_order_id;self.submit_order(o)
        def on_order_filled(self,f):
            self.fills.append((str(f.last_qty.as_decimal()),str(f.last_px.as_decimal()),str(f.commission.as_decimal()) if f.commission else "0",str(f.liquidity_side)))
        def on_order_canceled(self,f):self.canceled+=1
        def on_order_rejected(self,f):self.rejected.append(str(f.client_order_id))
        def on_order_denied(self,f):self.denied.append(str(f.reason))
    def bo(p,q,side,i):return BookOrder(side,Price.from_str(pf(p)),Quantity.from_str(qf(q)),i)
    e=BacktestEngine(config=BacktestEngineConfig(logging=LoggerConfig(stdout_level=LogLevel.ERROR)))
    try:
        e.add_venue(venue=v,oms_type=OmsType.NETTING,account_type=AccountType.MARGIN,book_type=BookType.L2_MBP,starting_balances=[Money.from_decimal_exact(cap,c)],base_currency=c,default_leverage=D(1),fee_model=MakerTakerFeeModel(maker_rate=D(0),taker_rate=FEE),fill_model=DefaultFillModel(prob_fill_on_limit=1.,prob_slippage=0.,random_seed=123),price_protection_points=0,liquidity_consumption=True,trade_execution=False,bar_execution=False,liquidation_enabled=False)
        e.add_instrument(ins)
        bids=[bo(p,q,OrderSide.BUY,i+1) for i,(p,q) in enumerate(b["bids"][:20])];asks=[bo(p,q,OrderSide.SELL,i+21) for i,(p,q) in enumerate(b["asks"][:20])]
        t=b["decision_ns"]
        depth=OrderBookDepth(iid,bids,asks,[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,1,t,t)
        e.add_data([depth]);st=One();e.add_strategy(st);e.run()
        assert st.calls==1 and not st.rejected and not st.denied and st.oid is not None
        o=e.cache.order(st.oid);exp,rem=direct(top,q);expfull,remfull=direct(full,q)
        actual=[(F(q0),F(px)) for q0,px,fee,liq in st.fills]
        assert actual==exp and F(o.filled_qty.as_decimal())==F(q)-rem and F(o.leaves_qty.as_decimal())==rem
        assert str(o.status)==("CANCELED" if rem else "FILLED")
        fees=F(0);notional=F(0)
        for q0,px,fee,liq in st.fills:
            q0,px,fee=F(q0),F(px),F(fee)
            expected_fee=F(round(q0*px*F(FEE)*100),100)
            assert c.precision==2 and liq=="TAKER" and fee==expected_fee
            fees+=fee;notional+=q0*px
        position=sum((F(p.signed_qty) for p in e.cache.positions_open()),F(0))
        wallet=F(e.cache.account_for_venue(v).balance_total(c).as_decimal())
        assert position==s*(F(q)-rem) and abs(wallet-(F(cap)-fees))<=EPS
        def vwap(x):return sum((q*p for q,p in x),F(0))/sum((q for q,p in x),F(0)) if x else None
        mv=vwap(exp);mf=vwap(expfull)
        return {"asset":a,"side":s,"nominal_size_usd":nom,"requested_qty":str(q),"native_status":str(o.status),"native_fills":len(actual),"native_filled_fraction":float(1-rem/F(q)),"full_displayed_fill_fraction":float(1-remfull/F(q)),"native_cost_bps_mid":float(s*(mv/F(mid)-1)*10000) if mv is not None else None,"full_static_cost_bps_mid":float(s*(mf/F(mid)-1)*10000) if mf is not None else None,"native_fee_rate_scenario":str(FEE),"native_fee_currency_precision":2,"native_fee_cent_round_exact":True,"native_position_check":True,"native_wallet_check":True,"direct_level_path_exact":True}
    finally:e.dispose()

def main():
    R=P/'forward-book-latency-private'
    m=json.loads((R/'manifest.json').read_bytes())
    assert len(m)==8 and len({(x['asset'],x['round']) for x in m})==8
    data={};times={}
    for x in m:
        a=x['asset'];i=x['round'];raw=(R/x['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==x['sha256']
        z=json.loads(raw,parse_float=D)['orderBook'];_,tick,lot,_,_=SPECS[a]
        bids=sorted([(D(p),D(q)) for p,q in z['bids']],reverse=True);asks=sorted([(D(p),D(q)) for p,q in z['asks']])
        assert min(len(bids),len(asks))>=20 and bids[0][0]<asks[0][0] and len(set(p for p,q in bids))==len(bids) and len(set(p for p,q in asks))==len(asks)
        assert all(p>0 and q>0 and p%tick==0 and q%lot==0 for p,q in bids+asks) and 0<=x['age_ms']<=5000
        recv=dt.datetime.fromisoformat(x['received_utc']);ns=int(recv.timestamp()*10**9)
        data[a,i]={'bids':bids,'asks':asks,'decision_ns':ns}
        times[a,i]=dt.datetime.fromisoformat(x['server_utc'])
    direct_file=json.loads((P/'forward-book-latency-results-private.json').read_bytes())
    controls={(x['asset'],x['pair'],x['side'],x['nominal_usd']):x for x in direct_file['rows']}
    rows=[];rejects=[];bad=[];pair_rejects=0
    for a in SPECS:
        for i in range(3):
            elapsed=(times[a,i+1]-times[a,i]).total_seconds()
            if not 60<=elapsed<=100:pair_rejects+=1;continue
            before=data[a,i];after=data[a,i+1];mid=(before['bids'][0][0]+before['asks'][0][0])/2
            for side in (1,-1):
                for n in NOMINALS:
                    try:
                        r=case(a,after,side,n,mid);r['pair']=i
                        if r.get('status')=='REJECT_BUDGET':rejects.append(r);continue
                        k=(a,i,'ask' if side>0 else 'bid',n)
                        x=controls[k];assert F(r['requested_qty'])==F(x['quantity_exact'])
                        assert abs(r['native_filled_fraction']-float(F(x['later_top20_coverage'])))<=1e-12
                        rows.append(r)
                    except Exception as e:bad.append({'asset':a,'pair':i,'side':side,'size':n,'error_type':type(e).__name__,'detail':str(e)[:100]})
    summary={'status':'L1_SCOPED_NATIVE_FORWARD_ACTUAL_BOOK_IOC' if not bad else 'L1_NATIVE_DIFFERENTIAL_HOLD','planned_cases':48,'native_matched_cases':len(rows),'native_virtual_fill_events':sum(x['native_fills'] for x in rows),'native_partial_cases':sum(0<x['native_filled_fraction']<1 for x in rows),'native_empty_cases':sum(x['native_filled_fraction']==0 for x in rows),'native_actual_cases_later_fixed_qty_verified':len(rows),'budget_rejects':len(rejects),'pair_time_rejects':pair_rejects,'errors':bad,'private_results_retained':True,'true_venue_fill':'UNKNOWN','real_orders':0,'qualified_strategies':0,'formal_stage_A':'HOLD','scope':'Each isolated native virtual IOC consumes later observed 20 levels using quantity fixed from earlier actual book; actual market arrival uncertainty and queue not established. Standard hypothetical fee and native cent precision only.'}
    private=(json.dumps({'cases':rows,'rejections':rejects,'errors':bad},sort_keys=True,indent=2)+'\n').encode()
    path=P/'forward-book-native-results-private.json'
    if path.exists():assert path.read_bytes()==private
    else:
        with path.open('xb') as f:f.write(private)
    summary['private_result_sha256']=hashlib.sha256(private).hexdigest()
    print(json.dumps(summary,sort_keys=True,indent=2))
    if bad:raise SystemExit(2)
if __name__=='__main__':main()
