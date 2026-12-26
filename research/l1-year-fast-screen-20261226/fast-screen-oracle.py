"""Scoped Decimal/Fraction-independent execution comparison on four fixed screening points."""
import sqlite3,json,math
from pathlib import Path
from decimal import Decimal as D,localcontext,ROUND_DOWN
from fractions import Fraction as F
P=Path(__file__).resolve().parent
def ro(n):return sqlite3.connect((P/n).resolve().as_uri()+"?mode=ro",uri=True)
d=ro("year-private.sqlite");trade={t:(D(o),D(c)) for t,o,c in d.execute("select ts_ms,open,close from bar where symbol='BTCUSDT' order by ts_ms")};d.close()
d=ro("btc-year-mark-private.sqlite");mark={t:D(p) for t,p in d.execute("select ts_ms,open from mark")};d.close()
d=ro("btc-year-funding-private.sqlite");fund={t:(D(r),D(m)) for t,r,m in d.execute("select distinct ts_ms,rate,associated_mark from settlement")};d.close()
s=json.loads((P/"fast-screen-year-private.json").read_text())
cut=1780272000000;H=3600000;begin=min(trade);end=cut-H
schedule=sorted([(t,1) for t in trade if t<cut]+[(t,0) for t in fund if t<cut])
assert len(schedule)==4914
checks=0;max_ret=D(0);max_dd=D(0)
def direction(i,f,l,k):
    e=i-2
    if e-l<0:return 0
    c=lambda j:trade[begin+j*H][1]
    if f=="lag_return_trend":v=c(e)/c(e-l)-1
    elif f=="lag_return_reversal":v=1-c(e)/c(e-l)
    elif f=="lag_sma":v=c(e)/(sum(c(j) for j in range(e-l,e))/l)-1
    else:
        rr=[math.log(float(c(j)/c(j-1))) for j in range(e-l+1,e+1)]
        avg=math.fsum(rr)/len(rr);vol=math.sqrt(math.fsum((x-avg)**2 for x in rr)/len(rr))
        v=(c(e)/c(e-l)-1)/(1+D(str(100*vol)))
    return int(v>D(str(k)))
with localcontext() as ctx:
    ctx.prec=50
    for index in (17,267,517,767):
        f,l,k=s["candidate_list"][index]
        for arm,cost in enumerate((D(".0005"),D(".0025"))):
            cash=D(1000);pos=D(0);peak=cash;dd=D(0);cf=F(1000);pf=F(0)
            for t,kind in schedule:
                if kind==0:
                    rate,m=fund[t];flow=-pos*m*rate;cash+=flow;cf+=-pf*F(m)*F(rate)
                else:
                    m=mark[t];i=(t-begin)//H
                    if i%8==1 or t==end:
                        p=trade[t][0];sgn=0 if t==end else direction(i,f,l,k)
                        target=(D(100)*sgn/p).quantize(D(".000001"),rounding=ROUND_DOWN)
                        q=target-pos;notional=q*p;fee=abs(notional)*cost
                        cash-=notional+fee;pos+=q;cf-=F(notional)+F(fee);pf+=F(q)
                e=cash+pos*m;peak=max(peak,e);dd=max(dd,(peak-e)/peak)
                assert abs(F(e)-(cf+pf*F(m)))<F("1e-30");checks+=1
            assert pos==0
            er=abs((cash-D(1000))/D(1000)-D(str(s["development_returns"][arm][index])))
            ed=abs(dd-D(str(s["development_drawdowns"][arm][index])))
            max_ret=max(max_ret,er);max_dd=max(max_dd,ed)
            assert er<D("1e-8") and ed<D("1e-8")
print(json.dumps(dict(status="L1_FAST_SCREEN_DECIMAL_ORACLE_CHECK",fixed_candidates=4,fee_arms=2,independent_event_checks=checks,max_return_abs_error=str(max_ret),max_drawdown_abs_error=str(max_dd),scope="Four fixed candidate points on development only, not qualification of all candidates, no validation/test inspected or actual fills or orders.",real_orders=0,raw_rows_public=0),sort_keys=True,indent=2))
