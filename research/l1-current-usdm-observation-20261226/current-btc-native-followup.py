"""Actual public Binance market snapshot, native static visible-book queries only.
No account, trade, strategy activation, order routing or order count inference."""
import json,hashlib,math,datetime as dt,sqlite3
from pathlib import Path
from decimal import Decimal as D,localcontext,ROUND_DOWN
from nautilus_trader import __version__
from nautilus_trader.model import InstrumentId,BookType,OrderBook,OrderBookDepth,BookOrder,OrderSide,Price,Quantity,RecordFlag
P=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def received(m):return int(dt.datetime.fromisoformat(m["received_utc"]).timestamp()*1000)
def load():
    meta={x["kind"]:x for x in json.loads((P/"current-btc-followup-receipt.json").read_bytes())}
    j={}
    for k in ("kline","book"):
        raw=(P/f"current-btc-{k}-20261226-followup.json").read_bytes()
        assert meta[k]["status"]=="RECEIVED_PRIVATE" and sha(raw)==meta[k]["sha256"]
        j[k]=json.loads(raw)
    return j,meta
def main():
    j,meta=load();asset_raw=(P/"binance-current-research-asset.json").read_bytes();asset=json.loads(asset_raw)
    assert asset["venue"]=="BINANCE_USDM" and asset["instrument"]=="BTCUSDT" and asset["esa_qualified"] is False and asset["eligible_count"]==0
    ks=j["kline"];assert all(len(x)==12 and x[6]==x[0]+3599999 for x in ks)
    assert all(b[0]-a[0]==3600000 for a,b in zip(ks,ks[1:]))
    done=[r for r in ks if r[6]<received(meta["kline"])];assert len(done)==199
    assert 0<=received(meta["kline"])-done[-1][6]<7200000
    oldmeta={x["kind"]:x for x in json.loads((P/"current-btc-observation-receipt.json").read_bytes())}
    oldraw=(P/"current-btc-kline-20261226.json").read_bytes();assert sha(oldraw)==oldmeta["kline"]["sha256"]
    prior={r[0]:r for r in json.loads(oldraw) if r[6]<received(oldmeta["kline"])}
    current={r[0]:r for r in done}
    overlap=prior.keys()&current.keys()
    changed=sum(prior[t]!=current[t] for t in overlap)
    advanced=len(current.keys()-prior.keys())
    assert advanced>0 and changed==0
    def variance(rows):
        return math.fsum(math.log(float(D(x[4])/D(x[1])))**2 for x in rows)
    baseline=variance(done[-192:-24])/7;assert baseline>0
    ratio=variance(done[-24:])/baseline
    state="LOWER_PROXY" if ratio<.75 else "HIGHER_PROXY" if ratio>1.25 else "MIDDLE_PROXY"
    q=j["book"];b=[[D(p),D(sz)] for p,sz in q["bids"]];a=[[D(p),D(sz)] for p,sz in q["asks"]]
    assert len(b)==len(a)==20 and all(p>0 and v>0 and p.is_finite() and v.is_finite() for p,v in a+b)
    assert all(x[0]>y[0] for x,y in zip(b,b[1:])) and all(x[0]<y[0] for x,y in zip(a,a[1:])) and b[0][0]<a[0][0]
    assert isinstance(q["lastUpdateId"],int) and 0<=received(meta["book"])-q["E"]<60000 and q["T"]<=q["E"]
    pp=max(-p.normalize().as_tuple().exponent for p,v in a+b)
    qp=max(-v.normalize().as_tuple().exponent for p,v in a+b)
    iid=InstrumentId.from_str("BTCUSDT-PERP.BINANCE")
    book=OrderBook(iid,BookType.L2_MBP)
    def typed(rows,side,start):
        return [BookOrder(side,Price.from_str(f"{p:.{pp}f}"),Quantity.from_str(f"{v:.{qp}f}"),start+k) for k,(p,v) in enumerate(rows)]
    # Source reports quantities per price, not order counts. Count=1 is native encoding placeholder only.
    depth=OrderBookDepth(iid,typed(b,OrderSide.BUY,1),typed(a,OrderSide.SELL,21),[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,1,q["E"]*10**6,q["E"]*10**6)
    book.apply_depth(depth)
    assert book.best_bid_price().as_decimal()==b[0][0] and book.best_ask_price().as_decimal()==a[0][0]
    partial=full=0;maxerr=D(0)
    with localcontext() as ctx:
        ctx.prec=45;mid=(b[0][0]+a[0][0])/2
        for amount in (1000,10000,100000,1000000):
            qty=(D(amount)/mid).quantize(D(1).scaleb(-qp),rounding=ROUND_DOWN);assert qty>0
            for side,levels in ((OrderSide.BUY,a),(OrderSide.SELL,b)):
                covered=min(qty,sum(v for p,v in levels));remain=covered;cost=D(0)
                for p,v in levels:
                    z=min(remain,v);cost+=p*z;remain-=z
                    if remain==0:break
                assert remain==0 and covered>0
                av=D(str(book.get_avg_px_for_quantity(Quantity.from_str(f"{covered:.{qp}f}"),side)))
                expected=cost/covered;err=abs(av-expected)/expected;maxerr=max(maxerr,err)
                assert err<D("1e-9")
                partial+=int(covered<qty);full+=int(covered==qty)
    identity=sha(canonical([meta["kline"]["sha256"],meta["book"]["sha256"],sha(asset_raw)]).encode())
    rows=[dict(kind="OBSERVED_MARKET_FACT",completed_candles=len(done),levels_per_side=20,book_received=meta["book"]["received_utc"],kline_received=meta["kline"]["received_utc"],source_pins=[meta[k]["sha256"] for k in ("kline","book")]),
          dict(kind="INFERENCE_ONLY",descriptive_variance_state=state,confidence="UNVALIDATED",native_static_queries=full+partial,partial_visible_qty=partial),
          dict(kind="VIRTUAL_RESEARCH_DISPOSITION",decision="REJECT_NO_QUALIFIED_ESA",asset_pin=sha(asset_raw),virtual_orders=0,real_orders=0,ledger_changes=0)]
    db=sqlite3.connect(P/"current-btc-research-events-private.sqlite");db.execute("create table if not exists event(id text,seq integer,payload text,primary key(id,seq))")
    new=dup=0
    with db:
        for i,x in enumerate(rows):
            payload=canonical(x);old=db.execute("select payload from event where id=? and seq=?",(identity,i)).fetchone()
            if old is None:db.execute("insert into event values(?,?,?)",(identity,i,payload));new+=1
            elif old==(payload,):dup+=1
            else:raise ValueError("EVENT_CONFLICT")
    assert db.execute("select count(*) from event").fetchone()==(6,);db.close()
    print(json.dumps(dict(status="L1_CURRENT_USDM_RESEARCH_FOLLOWUP",native_version=__version__,completed_candles=len(done),unclosed_candles_excluded=len(ks)-len(done),levels_per_side=20,static_native_decimal_queries=full+partial,full_visible_quantity_queries=full,partial_visible_quantity_queries=partial,max_relative_native_error=str(maxerr),registered_research_assets=1,advanced_completed_hours=advanced,overlap_completed_hours=len(overlap),overlap_row_changes=changed,new=new,duplicates=dup,virtual_orders=0,real_orders=0,disposition="REJECT_NO_QUALIFIED_ESA",source_sha256=[meta[k]["sha256"] for k in ("kline","book")],asset_sha256=sha(asset_raw),scope="Second actual public current observation, observed new completed time bucket; static capped visible-book comparison NOT execution or capacity. Unknown order counts encoded as placeholders. No strategy activation or Stage A formal acceptance."),sort_keys=True,indent=2))
if __name__=="__main__":main()
