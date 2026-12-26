"""Compare native OrderBook's static price query to Decimal arithmetic on real snapshots.
No actual order or execution. Quantization is encoding-only, not venue rule.
"""
import argparse,hashlib,json,statistics,time
from pathlib import Path
from decimal import Decimal as D,localcontext,ROUND_DOWN
from nautilus_trader.model import InstrumentId,BookType,OrderBook,OrderBookDepth,BookOrder,OrderSide,Price,Quantity,RecordFlag
PIN="9823ccc1a3eb3172b4205121301eeccdd159078746ad60fbd261aa08dde61e49"
SCALES=(1000,10000,100000,1000000)
def one(asset,data):
 pp,qp=data["encoding_price_decimals"],data["encoding_qty_decimals"]
 iid=InstrumentId.from_str(f"{asset}-PERP.HYPERLIQUID");book=OrderBook(iid,BookType.L2_MBP)
 counters={"full":0,"partial":0,"zero":0,"native_nonfinite":0,"native_covered_quantity_mismatch":0,"partial_native_zero":0,"partial_native_nonzero":0};maxerr=D(0)
 for i,row in enumerate(data["rows"]):
  t=row["ts_ns"];b,a=row["bids"],row["asks"]
  def typed(rows,side,start):return [BookOrder(side,Price.from_str(f"{D(p):.{pp}f}"),Quantity.from_str(f"{D(q):.{qp}f}"),start+j) for j,(p,q,n) in enumerate(rows)]
  depth=OrderBookDepth(iid,typed(b,OrderSide.BUY,1),typed(a,OrderSide.SELL,21),[x[2] for x in b],[x[2] for x in a],RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i+1,t,t)
  book.apply_depth(depth)
  bp,ap=D(b[0][0]),D(a[0][0]);assert book.best_bid_price().as_decimal()==bp and book.best_ask_price().as_decimal()==ap
  mid=(bp+ap)/2
  for scale in SCALES:
   target=(D(scale)/mid).quantize(D(1).scaleb(-qp),rounding=ROUND_DOWN);assert target>0
   for side,L in ((OrderSide.BUY,a),(OrderSide.SELL,b)):
    remain=target;cost=D(0)
    for p,q,n in L:
     v=min(remain,D(q));cost+=v*D(p);remain-=v
     if remain==0:break
    got=target-remain
    # Static visible quantity is not full order capacity. Explicitly cap the native query.
    visible=sum(D(q) for p,q,n in L)
    capped=min(target,visible)
    remaining=target-capped
    assert got==capped and remain==remaining
    if capped==0:counters["zero"]+=1;continue
    if remaining>0:counters["partial"]+=1
    else:counters["full"]+=1
    native=book.get_avg_px_for_quantity(Quantity.from_str(f"{capped:.{qp}f}"),side)
    av=D(str(native))
    if not av.is_finite():counters["native_nonfinite"]+=1;continue
    expected=cost/got;error=abs(av-expected)/expected;maxerr=max(maxerr,error)
    if error>D("0.000000001"):counters["native_covered_quantity_mismatch"]+=1
    if remaining>0:counters["partial_native_zero" if av==0 else "partial_native_nonzero"]+=1
 return {"asset":asset,"snapshots":len(data["rows"]),"queries":len(data["rows"])*8,**counters,"max_relative_error_covered_quantity":str(maxerr)}
def run(path):
 b=Path(path).read_bytes();assert hashlib.sha256(b).hexdigest()==PIN
 r=json.loads(b);start=time.perf_counter()
 with localcontext() as c:c.prec=45;out=[one(k,v) for k,v in r["assets"].items()]
 return {"source_bridge_sha256":PIN,"assets":out,"wall_seconds":time.perf_counter()-start,"status":"PASS_SCOPED" if all(x["native_covered_quantity_mismatch"]==0 and x["native_nonfinite"]==0 for x in out) else "HOLD_MISMATCH","scope":"snapshot-only native static query capped at visible reported quantity; explicitly retain remainder; all full and partial covered-quantity prices compared, not execution fills","raw_rows_public":0,"real_orders":0}
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("source");a=p.parse_args();print(json.dumps(run(a.source),indent=2,sort_keys=True))
