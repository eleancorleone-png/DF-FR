"""Same-market public-book/mark/rate virtual ledger with prior observed oracle proxy.
All displayed depth is static, no execution certainty, historical fee/margin truth or real orders."""
import json,hashlib,sqlite3
from pathlib import Path
from decimal import Decimal as D,localcontext,ROUND_DOWN
from fractions import Fraction as F
from nautilus_trader.model import InstrumentId,BookType,OrderBook,OrderBookDepth,BookOrder,OrderSide,Price,Quantity,RecordFlag
P=Path(__file__).resolve().parent
def load(file,pin):
    raw=(P/file).read_bytes();assert hashlib.sha256(raw).hexdigest()==pin;return json.loads(raw)
def main():
    bridge=load("account-input-bridge-private.json","615069b94137defb8284e5c16b788bf79c857464a781c460016b7fa4876d4a94")
    snaps=load("minute-book-bridge-private.json",bridge["source_book_sha256"])
    minute_index={s["decision_ns"]:i for i,s in enumerate(snaps)}
    pp=max(-D(p).normalize().as_tuple().exponent for r in snaps for side in ("bids","asks") for p,q,n in r[side])
    qp=max(-D(q).normalize().as_tuple().exponent for r in snaps for side in ("bids","asks") for p,q,n in r[side])
    step=D(1).scaleb(-qp);iid=InstrumentId.from_str("BTC-PERP.HYPERLIQUID")
    def depth(i):
        r=snaps[i]
        def typed(side,which,start):return [BookOrder(which,Price.from_str(f"{D(p):.{pp}f}"),Quantity.from_str(f"{D(q):.{qp}f}"),start+j) for j,(p,q,n) in enumerate(r[side])]
        # Source count unknown; one is only native encoding placeholder.
        return OrderBookDepth(iid,typed("bids",OrderSide.BUY,1),typed("asks",OrderSide.SELL,21),[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i+1,r["received_ns"],r["received_ns"])
    events=[(bridge["missing_initial_settlement_ns"],"INITIAL_MISSING_REF",None)]
    events += [(x["arrival_ns"],"TARGET",x) for x in bridge["decisions"]]+[(x["settlement_ns"],"FUNDING",x) for x in bridge["funding_pairs"]]+[(bridge["final"]["time_ns"],"FINAL",bridge["final"])]
    events.sort(key=lambda x:(x[0],x[1]));assert len(events)==46
    db=sqlite3.connect(P/"native-causal-virtual-private.sqlite")
    db.execute("pragma synchronous=FULL")
    db.execute("create table if not exists ledger(scenario text,seq integer,time_ns integer,kind text,mark text,oracle text,qty text,notional text,fee text,flow text,pos text,cash text,equity text,remainder text,primary key(scenario,seq))")
    new=dup=checks=static_queries=fund_postings=partial=budget_limited=book_limited=missing_flat=midpoint_differs=flat=ending_open=0
    details=[]
    with localcontext() as ctx:
        ctx.prec=50
        for cap in (1000,10000,100000,1000000):
            for policy,fraction in (("flat",D(0)),("fixed_small",D(".1")),("fixed_large",D(".9")),("lagged_large",D(".9"))):
                for cost in (D(".0005"),D(".0025")):
                    key=f"{cap}:{policy}:{cost}";cash=peak=D(cap);pos=dd=fees=funding=D(0);cf=F(cap);pf=F(0);book=OrderBook(iid,BookType.L2_MBP)
                    with db:
                        for seq,(t,kind,x) in enumerate(events):
                            q=notional=fee=flow=rem=D(0);mark=None;oracle=None
                            if kind=="INITIAL_MISSING_REF":
                                assert pos==0;missing_flat+=1
                            elif kind=="FUNDING":
                                mark=D(x["mark_preceding"]);oracle=D(x["oracle_preceding"]);rate=D(x["official_rate"])
                                flow=-pos*oracle*rate;cash+=flow;funding+=flow;fund_postings+=int(pos!=0)
                                assert F(flow)==-F(pos)*F(oracle)*F(rate)
                                bi=minute_index.get(t//(60*10**9)*(60*10**9))
                                if bi is not None:
                                    a=snaps[bi];assert a["received_ns"]<t and a["event_ns"]<t
                                    midpoint=(D(a["bids"][0][0])+D(a["asks"][0][0]))/2
                                    midpoint_differs+=int(pos!=0 and -pos*midpoint*rate!=flow)
                            elif kind=="TARGET":
                                mark=D(x["mark_proxy"]);assert x["feature_cutoff_ns"]<x["signal_ns"]<t and x["mark_received_ns"]<t
                                requested=(D(cap)*fraction/D(x["prior_closed_trade"])).quantize(step,rounding=ROUND_DOWN)
                                if policy=="lagged_large" and not x["direction_up"]:requested=D(0)
                                delta=requested-pos
                                if delta:
                                    i=x["book_index"];r=snaps[i];assert r["received_ns"]<t and r["event_ns"]<t
                                    sign=1 if delta>0 else -1;levels=r["asks" if sign>0 else "bids"];allowed=abs(delta)
                                    if sign>0:
                                        equity=cash+pos*mark;worst=max(D(v[0]) for v in levels);capfrac=D(".90")
                                        denom=mark+capfrac*(worst-mark+worst*cost);assert denom>0
                                        budget=max(D(0),(capfrac*equity-pos*mark)/denom).quantize(step,rounding=ROUND_DOWN)
                                        allowed=min(allowed,budget);budget_limited+=int(allowed<abs(delta))
                                    visible=sum(D(z[1]) for z in levels);covered=min(allowed,visible);rem=abs(delta)-covered
                                    book_limited+=int(visible<allowed);partial+=int(rem>0)
                                    if covered>0:
                                        book.apply_depth(depth(i));avg=D(str(book.get_avg_px_for_quantity(Quantity.from_str(f"{covered:.{qp}f}"),OrderSide.BUY if sign>0 else OrderSide.SELL)))
                                        remain=covered;exact=D(0)
                                        for p,sz,n in levels:
                                            v=min(remain,D(sz));exact+=v*D(p);remain-=v
                                            if remain==0:break
                                        assert remain==0 and abs(avg*covered-exact)/exact<=D("1e-9")
                                        static_queries+=1;q=sign*covered;notional=sign*exact;fee=exact*cost;cash-=notional+fee;fees+=fee;pos+=q
                                        if sign>0:assert pos*mark<=D(".90")*(cash+pos*mark)+D("1e-25")
                            elif kind=="FINAL":mark=D(x["mark_proxy"]);assert x["mark_received_ns"]<t
                            else:raise AssertionError(kind)
                            eq=cash+pos*mark if mark is not None else cash
                            cf+=-F(notional)-F(fee)+F(flow);pf+=F(q)
                            assert pf==F(pos) and abs(cf-F(cash))<F("1e-30") and (mark is not None or pos==0)
                            assert abs(cf+(pf*F(mark) if mark is not None else 0)-F(eq))<F("1e-30")
                            assert pos>=0;peak=max(peak,eq);dd=max(dd,(peak-eq)/peak);checks+=1
                            row=(key,seq,t,kind,str(mark) if mark is not None else None,str(oracle) if oracle is not None else None,str(q),str(notional),str(fee),str(flow),str(pos),str(cash),str(eq),str(rem))
                            old=db.execute("select * from ledger where scenario=? and seq=?",row[:2]).fetchone()
                            if old is None:db.execute("insert into ledger values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",row);new+=1
                            elif old==row:dup+=1
                            else:raise ValueError("LEDGER_CONFLICT")
                    ending_open+=int(pos>0)
                    if policy=="flat":assert pos==fees==funding==dd==0 and eq==D(cap);flat+=1
                    details.append(dict(scenario=key,ending_equity_proxy=str(eq),event_drawdown=str(dd),funding_oracle_proxy=str(funding),fee_stress=str(fees),ending_virtual_position=str(pos)))
    assert len(details)==32 and checks==32*46 and db.execute("select count(*) from ledger").fetchone()==(checks,)
    db.close();(P/"native-causal-virtual-private-scenarios.json").write_text(json.dumps(details,sort_keys=True,indent=2))
    print(json.dumps(dict(status="L1_HYPERLIQUID_CAUSAL_ORACLE_PROXY_VIRTUAL_LEDGER",scenarios=len(details),events_per_scenario=46,exact_fraction_checks=checks,native_capped_static_queries=static_queries,partial_or_budget_limited_decisions=partial,budget_limited=budget_limited,book_limited=book_limited,active_virtual_funding_postings=fund_postings,active_funding_oracle_proxy_differs_from_book_midpoint=midpoint_differs,missing_initial_reference_flat_controls=missing_flat,flat_scenarios=flat,ending_open_positions=ending_open,new=new,duplicates=dup,raw_rows_public=0,real_orders=0,scope="Actual public same-market oracle samples and mark valuation, official funding rate, prior observed static depth cap; settlement oracle proxy not exact, fee stresses hypothetical, no real fills, no forced exit or margin/liquidation truth, provider-selected day. CryptoHFTData CC BY-NC 4.0."),sort_keys=True,indent=2))
if __name__=="__main__":main()
