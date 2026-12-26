"""L1 hourly virtual decision / static-book execution proxy on real same-day perps.
No actual trades, private account, full perp P&L, funding/liquidation or strategy claim.
"""
import argparse,datetime as dt,hashlib,json,bisect
from pathlib import Path
from decimal import Decimal as D,localcontext
import pyarrow.dataset as ds
BOOK_PIN="8262f885e2fb5119b5c6857563167da7ed3899366a377eb41e92166764374173"
CANDLE_PIN="3df14f7bc58969715353a263b331c8e83a32a9c60b112082ba7f4905d43a1e05"
DAY=dt.datetime(2026,12,20,tzinfo=dt.timezone.utc)
SCALES=(1000,10000,100000,1000000);DELAYS=(0,60);FEE=D(".001")
def as_utc(t):return t.replace(tzinfo=dt.timezone.utc) if t.tzinfo is None else t.astimezone(dt.timezone.utc)
def exact_file(path,pin):
 assert hashlib.sha256(path.read_bytes()).hexdigest()==pin
 return ds.dataset(str(path),format="parquet")
def source(book,candle,asset):
 f=(ds.field("coin")==asset)&(ds.field("dex")=="hyperliquid")
 cr=candle.to_table(filter=f&(ds.field("asset_class")=="perp")).to_pylist()
 br=book.to_table(filter=f).to_pylist()
 assert len(cr)==len(br)==1440
 c={as_utc(x["minute"]):x["close"] for x in cr};assert len(c)==1440 and set(c)=={DAY+dt.timedelta(minutes=i) for i in range(1440)}
 assert all(isinstance(x,D) and x.is_finite() and x>0 for x in c.values())
 br.sort(key=lambda x:x["time"]);t=[as_utc(x["time"]) for x in br]
 assert len(set(t))==1440 and {x.replace(second=0,microsecond=0) for x in t}==set(c)
 return c,br,t
def scenario(c,books,book_times,scale,delay):
 pos=D(0);proxy_fees=D(0);quote_cost=D(0);turnover=D(0);requested=D(0);filled=D(0);targets=0;full=partial=none=unchanged=0;latest_wait=0;invalid=0
 for h in range(2,24):
  decision=DAY+dt.timedelta(hours=h);targets+=1
  # Prior minute t-2 and t-62 have ended before decision under declared historical assumption.
  prior=c[decision-dt.timedelta(minutes=2)];older=c[decision-dt.timedelta(minutes=62)]
  target=D(scale)*D(".1")/prior if prior>older else D(0)
  change=target-pos
  if change==0:unchanged+=1;continue
  sign=1 if change>0 else -1;remaining=abs(change);requested+=remaining
  earliest=decision+dt.timedelta(seconds=delay);idx=bisect.bisect_left(book_times,earliest)
  if idx==len(book_times):none+=1;continue
  t=book_times[idx];assert t>=earliest
  latest_wait=max(latest_wait,(t-earliest).total_seconds())
  book=books[idx];bids=[(D(x["px"]),D(x["sz"])) for x in book["bids"]];asks=[(D(x["px"]),D(x["sz"])) for x in book["asks"]]
  if not bids or not asks or bids[0][0]>=asks[0][0]:invalid+=1;none+=1;continue
  mid=(bids[0][0]+asks[0][0])/2;got=D(0)
  for price,qty in (asks if sign>0 else bids):
   vol=min(remaining,qty)
   if sign<0:vol=min(vol,pos)
   if vol<=0:continue
   actual=price*vol;pos+=D(sign)*vol
   quote_cost+=D(sign)*(price-mid)*vol
   turnover+=actual;proxy_fees+=actual*FEE
   got+=vol;remaining-=vol
   if remaining==0:break
  filled+=got
  if got==0:none+=1
  elif remaining==0:full+=1
  else:partial+=1
 assert targets==full+partial+none+unchanged and pos>=0
 fmt=lambda x:str(x.quantize(D(".00000001")))
 return {"virtual_nominal_scale":scale,"sampling_delay_seconds":delay,"hourly_decisions":targets,"full_targets":full,"partial_targets":partial,"no_fill_targets":none,"unchanged_targets":unchanged,"invalid_book":invalid,"max_wait_after_earliest_snapshot_s":latest_wait,"completion_fraction":fmt(filled/requested) if requested else None,"remaining_virtual_base":fmt(pos),"static_quote_cost_proxy":fmt(quote_cost),"assumed_fee_proxy":fmt(proxy_fees),"hypothetical_turnover":fmt(turnover),"total_perp_pnl":"NOT_COMPUTED_MISSING_FUNDING_AND_MARGIN"}
def run(b,c):
 book=exact_file(Path(b),BOOK_PIN);cand=exact_file(Path(c),CANDLE_PIN)
 result=[]
 with localcontext() as ctx:
  ctx.prec=40
  for asset in ("BTC","ETH"):
   bars,rows,times=source(book,cand,asset)
   result.append({"asset":asset,"matched_minute_buckets":len(bars),"scenarios":[scenario(bars,rows,times,s,d) for s in SCALES for d in DELAYS]})
 return {"status":"L1_SAME_VENUE_CANDLE_BOOK_PROXY","source_pins":{"book":BOOK_PIN,"candles":CANDLE_PIN},"assets":result,"raw_rows_public":0,"real_orders":0,"scope":"Hourly lagged price-state rule with actual historical top-20 snapshot after target time. Static walk, no actual fills/arrival-time visibility, capacity or strategy performance. No perp P&L without funding/risk/margin. One venue, one date, no Binance equivalence."}
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("book");ap.add_argument("candle");a=ap.parse_args()
 print(json.dumps(run(a.book,a.candle),indent=2,sort_keys=True))
