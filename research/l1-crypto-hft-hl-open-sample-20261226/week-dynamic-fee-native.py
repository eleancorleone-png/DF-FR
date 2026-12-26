"""Actual weekly minute virtual ledger with current documented hypothetical rolling volume fee: explicit stale book and unknown mark handling.
No real orders or real account. Static visible-depth proxy, not actual fill probability."""
import json,hashlib,sqlite3,collections
from datetime import datetime,timezone,timedelta
from pathlib import Path
from decimal import Decimal as D,localcontext,ROUND_DOWN
from fractions import Fraction as F
from nautilus_trader.model import InstrumentId,BookType,OrderBook,OrderBookDepth,BookOrder,OrderSide,Price,Quantity,RecordFlag
P=Path(__file__).resolve().parent
raw=(P/"week-account-bridge-private.json").read_bytes();assert hashlib.sha256(raw).hexdigest()=="df2198bf3ac3a1e43714855dc7decb2bc55f6ffac92440da887ab44b6efb1c81"
data=json.loads(raw);M=60*10**9;H=3600*10**9
events=[(x["decision_ns"],1,x) for x in data["schedule"]]+[(x["time_ns"],0,x) for x in data["funding"]];events.sort(key=lambda p:(p[0],p[1]));assert len(events)==10248
assert data["funding"][0]["reference"] is None and all(x["reference"] is not None for x in data["funding"][1:])
pp=max(-D(p).normalize().as_tuple().exponent for x in data["schedule"] if x["book_available"] for s in ("bids","asks") for p,q in x["book"][s])
qp=max(-D(q).normalize().as_tuple().exponent for x in data["schedule"] if x["book_available"] for s in ("bids","asks") for p,q in x["book"][s])
step=D(1).scaleb(-qp);iid=InstrumentId.from_str("BTC-PERP.HYPERLIQUID")
def depth(b,seq):
    def typed(side,which,base):return [BookOrder(which,Price.from_str(f"{D(p):.{pp}f}"),Quantity.from_str(f"{D(q):.{qp}f}"),base+j) for j,(p,q) in enumerate(b[side])]
    return OrderBookDepth(iid,typed("bids",OrderSide.BUY,1),typed("asks",OrderSide.SELL,21),[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,seq+1,b["received_ns"],b["received_ns"])
S=[(0,D("0.00045")),(5_000_000,D("0.00040")),(25_000_000,D("0.00035")),(100_000_000,D("0.00030")),(500_000_000,D("0.00028")),(2_000_000_000,D("0.00026")),(7_000_000_000,D("0.00024"))]
def main():
    db=sqlite3.connect(P/"week-dynamic-fee-private.sqlite");db.execute("pragma synchronous=FULL")
    db.execute("create table if not exists event(scenario text,seq integer,time_ns integer,kind text,status text,mark text,oracle text,qty text,notional text,fee text,funding text,pos text,cash text,equity text,primary key(scenario,seq))")
    new=dup=checks=queries=partial=stale_book=stale_mark=reject=nav_unknown=active_fund=flat=0
    details=[];tier_transitions=0;above_base=0
    with localcontext() as ctx:
        ctx.prec=50
        for cap in (1000,10000,100000,1000000):
            for policy,frac in (("flat",D(0)),("fixed_small",D(".1")),("fixed_large",D(".9")),("lagged_large",D(".9"))):
                for fee_mode in ("base_current","rolling_current"):
                    key=f"{cap}:{policy}:{fee_mode}";cash=peak=D(cap);pos=dd=D(0);cf=F(cap);pf=F(0);book=OrderBook(iid,BookType.L2_MBP);history=collections.defaultdict(D);last=None;k=0;highest=0
                    with db:
                        for seq,(t,kind,x) in enumerate(events):
                            qty=notional=fee=flow=D(0);mark=None;oracle=None;status="OBSERVATION_ONLY"
                            day=datetime.fromtimestamp(t//10**9,timezone.utc).date()
                            if day!=last:
                                volume=sum((history[day-timedelta(days=i)] for i in range(1,15)),D(0));new_tier=max(i for i,(threshold,_) in enumerate(S) if i==0 or (fee_mode=="rolling_current" and volume>threshold))
                                tier_transitions+=int(last is not None and new_tier!=k);k=new_tier;highest=max(highest,k);last=day
                            cost=S[k][1]
                            if kind==0:
                                ref=x["reference"]
                                if ref is None:
                                    assert pos==0 and seq==0;status="FUNDING_MISSING_REFERENCE_FLAT"
                                else:
                                    assert ref["received_ns"]<t and t-ref["received_ns"]<=120*10**9
                                    mark=D(ref["mark"]);oracle=D(ref["oracle"]);rate=D(x["rate"]);flow=-pos*oracle*rate;cash+=flow;active_fund+=int(pos!=0);status="FUNDING_ORACLE_PROXY"
                                    assert F(flow)==-F(pos)*F(oracle)*F(rate)
                            else:
                                ref=x["mark"];stale_mark+=int(ref is None);stale_book+=int(not x["book_available"])
                                if ref:mark=D(ref["mark"]);assert ref["received_ns"]<t
                                prior=x["prior_trade_close"];up=x["lag_state_up"]
                                desired=bool(prior is not None and frac>0 and (policy!="lagged_large" or up is True))
                                if not x["book_available"] or mark is None:
                                    status="REJECT_UNAVAILABLE_BOOK_OR_MARK";reject+=1
                                elif t%H!=0: # never change position at the hour funding boundary
                                    # Hold quantity through state persistence. Enter only when flat, exit when state falls.
                                    target=(D(cap)*frac/D(prior)).quantize(step,rounding=ROUND_DOWN) if desired and pos==0 else pos if desired else D(0)
                                    delta=target-pos
                                    if delta:
                                        b=x["book"];assert b["received_ns"]<t and b["event_ns"]<t
                                        sign=1 if delta>0 else -1;levels=b["asks" if sign>0 else "bids"];allowed=abs(delta)
                                        if sign>0:
                                            equity=cash+pos*mark;worst=max(D(p) for p,q in levels);capfrac=D(".90")
                                            den=mark+capfrac*(worst-mark+worst*cost);assert den>0
                                            budget=max(D(0),(capfrac*equity-pos*mark)/den).quantize(step,rounding=ROUND_DOWN)
                                            allowed=min(allowed,budget)
                                        covered=min(allowed,sum(D(q) for p,q in levels));partial+=int(covered<abs(delta))
                                        if covered:
                                            book.apply_depth(depth(b,seq));avg=D(str(book.get_avg_px_for_quantity(Quantity.from_str(f"{covered:.{qp}f}"),OrderSide.BUY if sign>0 else OrderSide.SELL)))
                                            remain=covered;exact=D(0)
                                            for p,q in levels:
                                                z=min(remain,D(q));exact+=D(p)*z;remain-=z
                                                if remain==0:break
                                            assert remain==0 and abs(avg*covered-exact)/exact<=D("1e-9")
                                            qty=sign*covered;notional=sign*exact;fee=exact*cost;history[day]+=exact;cash-=notional+fee;pos+=qty;queries+=1
                                            if sign>0:assert pos*mark<=D(".90")*(cash+pos*mark)+D("1e-25")
                                            status="STATIC_CAPPED_PROXY"
                            cf+=-F(notional)-F(fee)+F(flow);pf+=F(qty);assert pf==F(pos) and abs(cf-F(cash))<F("1e-30") and pos>=0
                            if mark is None:
                                eq=None;nav_unknown+=1
                            else:
                                eq=cash+pos*mark;assert abs(cf+pf*F(mark)-F(eq))<F("1e-30");peak=max(peak,eq);dd=max(dd,(peak-eq)/peak)
                            if status=="REJECT_UNAVAILABLE_BOOK_OR_MARK":assert qty==notional==fee==0
                            row=(key,seq,t,str(kind),status,str(mark) if mark is not None else None,str(oracle) if oracle is not None else None,str(qty),str(notional),str(fee),str(flow),str(pos),str(cash),str(eq) if eq is not None else None)
                            old=db.execute("select * from event where scenario=? and seq=?",row[:2]).fetchone()
                            if old is None:db.execute("insert into event values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",row);new+=1
                            elif old==row:dup+=1
                            else:raise ValueError("EVENT_CONFLICT")
                            checks+=1
                    if policy=="flat":assert pos==dd==0 and cash==D(cap);flat+=1
                    above_base+=int(highest>0);details.append(dict(scenario=key,virtual_cash=str(cash),ending_pos=str(pos),sampled_drawdown=str(dd),highest_tier=highest))
    assert len(details)==32 and checks==32*10248
    assert db.execute("select count(*) from event").fetchone()==(checks,)
    db.close();(P/"week-dynamic-fee-private-scenarios.json").write_text(json.dumps(details,sort_keys=True,indent=2))
    print(json.dumps(dict(status="L1_WEEK_DYNAMIC_CURRENT_TIER_NATIVE_VIRTUAL_LEDGER",scenarios=32,utc_day_tier_transitions=tier_transitions,scenarios_above_base=above_base,events_per_scenario=10248,exact_fraction_checks=checks,native_static_queries=queries,partial_or_budget_capped=partial,stale_book_scenario_minutes=stale_book,stale_mark_scenario_minutes=stale_mark,rejected_unavailable_scenario_minutes=reject,unknown_equity_sample_events=nav_unknown,active_funding_proxy_postings=active_fund,flat_controls=flat,new=new,duplicates=dup,real_orders=0,raw_rows_public=0,scope="Full provider week, strictly prior received book and mark, real funding rate and prior observed oracle proxy; no price fabricated in missing mark, no position change in stale book/mark, 1-minute-plus decision, documented current hypothetical un-discounted base/14-day volume fee with empty prehistory, no dated historical applicability or actual fills or exact settlement/liquidation."),sort_keys=True,indent=2))
if __name__=="__main__":main()
