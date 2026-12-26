"""Private L1 retrospective virtual cash ledger, native static snapshot prices.
Actual rates, prior book midpoint funding oracle proxy (not actual oracle).
No exchange orders, leverage/margin engine or fill reconstruction.
"""
import bisect,hashlib,json,sqlite3,os
from decimal import Decimal as D, localcontext, ROUND_DOWN
from pathlib import Path
from nautilus_trader.model import OrderBook,OrderBookDepth,BookOrder,InstrumentId,BookType,OrderSide,Price,Quantity,RecordFlag
P=Path(__file__).parent
pins={'native-bridge-private.json':'9823ccc1a3eb3172b4205121301eeccdd159078746ad60fbd261aa08dde61e49','private-signal-bridge.json':'53b3876c8d85cec65632892c769c1d26df361d9a4db6fec41d67bc9d1ec47d76','fundingHistory-BTC-2026-12-20.json':'f47b3277bcad9926720da23001359f2ae32ccf2e4d383bae2941d57567898fac','fundingHistory-ETH-2026-12-20.json':'206116ab586e8217eece6aca05d60fea9eccea23b728d31354a61e5f443e393d'}
def read(n):
 r=(P/n).read_bytes();assert hashlib.sha256(r).hexdigest()==pins[n];return json.loads(r)
def run():
 book,signal=read('native-bridge-private.json'),read('private-signal-bridge.json')
 rows=[];summaries=[];checks=0;coverage=[]
 with localcontext() as ctx:
  ctx.prec=45
  for asset,data in book['assets'].items():
   pp,qp=data['encoding_price_decimals'],data['encoding_qty_decimals']; step=D(1).scaleb(-qp)
   iid=InstrumentId.from_str(f'{asset}-PERP.HYPERLIQUID');times=[x['ts_ns'] for x in data['rows']]; ds=[]
   def mid(i):
    r=data['rows'][i];return (D(r['bids'][0][0])+D(r['asks'][0][0]))/2
   for i,r in enumerate(data['rows']):
    def typed(level,side,base):
     return [BookOrder(side,Price.from_str(f'{D(p):.{pp}f}'),Quantity.from_str(f'{D(q):.{qp}f}'),base+j) for j,(p,q,n) in enumerate(level)]
    ds.append(OrderBookDepth(iid,typed(r['bids'],OrderSide.BUY,1),typed(r['asks'],OrderSide.SELL,21),[x[2] for x in r['bids']],[x[2] for x in r['asks']],RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i+1,times[i],times[i]))
   fund=read(f'fundingHistory-{asset}-2026-12-20.json')
   assert len(fund)==24 and len({x['time'] for x in fund})==24 and all(x['coin']==asset for x in fund)
   for scale in (1000,10000,100000,1000000):
    for fraction in (D('.1'),D(1)):
     for delay in (0,60):
      key=f'{asset}:{scale}:{fraction}:{delay}'; events=[]
      for d in signal['assets'][asset]:
       t=d['decision_ns']+delay*10**9;i=bisect.bisect_left(times,t);assert i<len(times)
       assert d['feature_cutoff_ns']<=d['decision_ns']-120*10**9
       target=(D(scale)*fraction/D(d['previous_closed_price'])).quantize(step,rounding=ROUND_DOWN) if d['state_up'] else D(0)
       events.append((times[i],1,i,target))
      missed=0
      for f in fund:
       t=f['time']*10**6;i=bisect.bisect_left(times,t)-1
       if i<0:missed+=1;continue
       events.append((t,0,i,D(f['fundingRate'])))
      events.append((times[-1],2,len(times)-1,D(0)))
      assert len(events)==47-missed
      bk=OrderBook(iid,BookType.L2_MBP);cash=D(scale);pos=D(0);fees=funding=turnover=spread=D(0);peak=D(scale);dd=D(0);max_exposure=D(0);fills=part=unchanged=0;budget_limited=0;post_action_over=0;book_limited=0;budget_zero=0;book_zero=0
      for n,(t,kind,i,value) in enumerate(sorted(events)):
       prior_cash,prior_pos=cash,pos;m=mid(i); fee=flow=q=notional=rem=D(0)
       if kind==0:
        assert times[i]<t
        flow=-pos*m*value;cash+=flow;funding+=flow
       elif kind==1:
        delta=value-pos
        if not delta:
         unchanged+=1;coverage.append((key,n,'UNCHANGED','0','0',None,'0'))
        else:
         sign=1 if delta>0 else -1
         levels=data['rows'][i]['asks' if sign>0 else 'bids']; allowed=abs(delta)
         if sign>0:
          cap=D('.90');e=cash+pos*m;worst=max(D(x[0]) for x in levels)
          budget=max(D(0),(cap*e-pos*m)/(m+cap*(worst-m+worst*D('.001')))).quantize(step,rounding=ROUND_DOWN)
          allowed=min(allowed,budget);budget_limited+=int(allowed<abs(delta))
         visible=sum(D(x[1]) for x in levels)
         covered=min(allowed,visible);rem=abs(delta)-covered
         book_limited+=int(visible<allowed);budget_zero+=int(allowed==0)
         book_zero+=int(allowed>0 and covered==0)
         reason='BUDGET_AND_BOOK' if allowed<abs(delta) and visible<allowed else 'BUDGET' if allowed<abs(delta) else 'BOOK' if visible<allowed else 'FULL_PROXY'
         coverage.append((key,n,reason,str(abs(delta)),str(allowed),str(visible),str(covered)))
         if covered:
          bk.apply_depth(ds[i]);av=D(str(bk.get_avg_px_for_quantity(Quantity.from_str(f'{covered:.{qp}f}'),OrderSide.BUY if sign>0 else OrderSide.SELL)))
          remain=covered;ref=D(0)
          for p,s,_ in levels:
           take=min(remain,D(s));ref+=take*D(p);remain-=take
           if remain==0: break
          assert remain==0 and abs(av*covered-ref)/ref<=D('1e-9');checks+=1
          # Use exact depth notional for accounting after native price comparison.
          q=D(sign)*covered;notional=D(sign)*ref;fee=ref*D('.001');pos+=q;cash-=notional+fee;fees+=fee;turnover+=ref;spread+=notional-q*m
          fills+=1;part+=int(rem>0)
          if sign>0:assert pos*m <= D('.90')*(cash+pos*m)+D('1e-30')
       assert pos==prior_pos+q and abs(cash-(prior_cash-notional-fee+flow))<D('1e-30') and pos>=0
       equity=cash+pos*m;assert equity.is_finite();peak=max(peak,equity);dd=max(dd,(peak-equity)/peak)
       if equity>0:max_exposure=max(max_exposure,pos*m/equity)
       if kind==1 and equity>0:post_action_over+=int(pos*m/equity>D('.90'))
       rows.append((key,n,t,kind,str(m),str(q),str(notional),str(fee),str(flow),str(pos),str(cash),str(equity),str(rem)))
      summaries.append(dict(asset=asset,scale=scale,fraction=str(fraction),delay=delay,events=len(events),funding_missing_prior_book=missed,quote_executions=fills,partial=part,unchanged=unchanged,budget_limited=budget_limited,book_limited=book_limited,budget_zero=budget_zero,book_zero=book_zero,post_action_over=post_action_over,fee=str(fees),funding_proxy=str(funding),ending_equity_proxy=str(equity),max_event_drawdown_proxy=str(dd),peak_exposure_to_equity_proxy=str(max_exposure)))
 # Independent reconstruct via exact Fraction; values are finite decimal accounting inputs except division in metrics.
 from fractions import Fraction as F
 by={}
 for key,n,t,kind,m,q,notional,fee,flow,pos,cash,equity,rem in rows:
  c,p=by.get(key,(F(key.split(':')[1]),F(0)));c+=-F(notional)-F(fee)+F(flow);p+=F(q)
  assert abs(c-F(cash))<=F('1e-30') and p==F(pos) and abs(c+p*F(m)-F(equity))<=F('1e-30')
  by[key]=(c,p)
 dbpath=P/'native-virtual-account-guarded.sqlite';db=sqlite3.connect(dbpath);db.execute('pragma synchronous=FULL')
 db.execute('create table if not exists ledger(scenario text,seq integer,ts integer,kind integer,mark text,qty text,notional text,fee text,funding text,pos text,cash text,equity text,remainder text,primary key(scenario,seq))')
 new=dup=0
 with db:
  for row in rows:
   old=db.execute('select * from ledger where scenario=? and seq=?',row[:2]).fetchone()
   if old:assert old==row;dup+=1
   else:db.execute('insert into ledger values(?,?,?,?,?,?,?,?,?,?,?,?,?)',row);new+=1
 assert db.execute('select count(*) from ledger').fetchone()[0]==len(rows) and db.execute('pragma integrity_check').fetchone()==('ok',);db.close()
 assert len(coverage)==32*22
 trace=P/'guarded-v3-coverage-private.json'
 body=json.dumps(coverage,separators=(',',':')).encode()
 if trace.exists():assert trace.read_bytes()==body
 else:trace.write_bytes(body)
 return dict(coverage_trace_sha256=hashlib.sha256(body).hexdigest(),coverage_trace_rows=len(coverage),status='L1_RETROSPECTIVE_PROXY_EXPOSURE_BUDGET_CAUSE_SPLIT',real_orders=0,source_pins=pins,native_price_checks=checks,fraction_ledger_checks=len(rows),new=new,duplicate=dup,scenarios=summaries,limitations=['historical availability unknown','static displayed quote not executed fill','funding uses actual rates times prior book midpoint, not actual spot oracle','fee illustrative 10bps','90% gross exposure budget for new buy at static quote, not exchange margin or continuous risk cap','event drawdown not liquidation or intraminute risk','no formal validation or strategy promotion'])
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
