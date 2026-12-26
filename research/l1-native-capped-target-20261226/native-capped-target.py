"""L1 native capped snapshot query wired to virtual hourly target-position observer.
No actual engine orders, margin, trading account, fills, funding or PnL.
"""
import argparse,bisect,hashlib,json,time
from pathlib import Path
from decimal import Decimal as D, localcontext, ROUND_DOWN
from nautilus_trader.model import OrderBook,OrderBookDepth,BookOrder,InstrumentId,BookType,OrderSide,Price,Quantity,RecordFlag
BOOK_PIN="9823ccc1a3eb3172b4205121301eeccdd159078746ad60fbd261aa08dde61e49"
SIGNAL_PIN="53b3876c8d85cec65632892c769c1d26df361d9a4db6fec41d67bc9d1ec47d76"
def run(b,s):
 rb=Path(b).read_bytes();rs=Path(s).read_bytes();assert hashlib.sha256(rb).hexdigest()==BOOK_PIN and hashlib.sha256(rs).hexdigest()==SIGNAL_PIN
 book=json.loads(rb);signal=json.loads(rs);out=[];maxerr=D(0);comparisons=0
 with localcontext() as ctx:
  ctx.prec=45
  for asset,data in book["assets"].items():
   pp=data["encoding_price_decimals"];qp=data["encoding_qty_decimals"];iid=InstrumentId.from_str(f"{asset}-PERP.HYPERLIQUID")
   times=[x["ts_ns"] for x in data["rows"]];quantity_step=D(1).scaleb(-qp)
   depths=[]
   for i,row in enumerate(data["rows"]):
    def typed(rows,side,start):
     return [BookOrder(side,Price.from_str(f"{D(p):.{pp}f}"),Quantity.from_str(f"{D(q):.{qp}f}"),start+j) for j,(p,q,n) in enumerate(rows)]
    b,a=row["bids"],row["asks"];t=row["ts_ns"]
    depths.append(OrderBookDepth(iid,typed(b,OrderSide.BUY,1),typed(a,OrderSide.SELL,21),[x[2] for x in b],[x[2] for x in a],RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i+1,t,t))
   for scale in (1000,10000,100000,1000000):
    for frac in (D(".1"),D(1)):
     for delay in (0,60):
      bk=OrderBook(iid,BookType.L2_MBP);pos=D(0);fees=D(0);spread_cost=D(0);turnover=D(0);full=partial=none=unchanged=0;required=D(0);done=D(0)
      for q in signal["assets"][asset]:
       t=q["decision_ns"];assert q["feature_cutoff_ns"]<=t-120000000000
       target=(D(scale)*frac/D(q["previous_closed_price"])).quantize(quantity_step,rounding=ROUND_DOWN) if q["state_up"] else D(0)
       delta=target-pos
       if delta==0:unchanged+=1;continue
       requested=abs(delta);required+=requested;sign=1 if delta>0 else -1;side=OrderSide.BUY if sign>0 else OrderSide.SELL
       earliest=t+delay*1000000000;i=bisect.bisect_left(times,earliest)
       if i==len(times):none+=1;continue
       assert times[i]>=earliest
       row=data["rows"][i];lv=row["asks"] if sign>0 else row["bids"]
       visible=sum(D(s) for p,s,n in lv);covered=min(visible,requested)
       remaining=requested-covered
       if covered==0:none+=1;continue
       # Native query only on actually displayed covered quantity, retain explicit remainder.
       bk.apply_depth(depths[i]);mid=(bk.best_bid_price().as_decimal()+bk.best_ask_price().as_decimal())/2
       av=D(str(bk.get_avg_px_for_quantity(Quantity.from_str(f"{covered:.{qp}f}"),side)));assert av.is_finite() and av>0
       # Independent Decimal static calculation on exact same observed levels.
       rem=covered;notional=D(0)
       for p,s,n in lv:
        take=min(rem,D(s));notional+=take*D(p);rem-=take
        if rem==0:break
       assert rem==0;ref=notional/covered;err=abs(av-ref)/ref;assert err<=D("1e-9");maxerr=max(err,maxerr);comparisons+=1
       pos+=D(sign)*covered;done+=covered;turnover+=av*covered;fees+=av*covered*D(".001");spread_cost+=D(sign)*(av-mid)*covered
       assert pos>=0
       if remaining>0:partial+=1
       else:full+=1
      assert full+partial+none+unchanged==22
      fmt=lambda x:str(x.quantize(D(".00000001")))
      out.append({"asset":asset,"virtual_scale":scale,"target_fraction_stress":str(frac),"delay_s":delay,"decisions":22,"full":full,"partial":partial,"none":none,"unchanged":unchanged,"completion_fraction":fmt(done/required) if required else None,"ending_virtual_base":fmt(pos),"static_quote_cost_proxy":fmt(spread_cost),"assumed_fee_proxy":fmt(fees),"virtual_turnover_proxy":fmt(turnover),"perp_total_return":"NOT_COMPUTED"})
 return {"status":"PASS_SCOPED_NATIVE_CAPPED_VIRTUAL_TARGET_PROXY","scenarios":out,"native_vs_decimal_checks":comparisons,"max_relative_error":str(maxerr),"real_orders":0,"raw_rows_public":0,"scope":"actual historical quotes with fictional hourly target and 0/60s snapshot sampling, static coverage not execution; no fills/account/margin/funding/return qualification"}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("book");a.add_argument("signal");p=a.parse_args();print(json.dumps(run(p.book,p.signal),indent=2,sort_keys=True))
