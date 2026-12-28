"""Extracted fixed fast price/fee/funding proxy kernel (synthetic control only).
Based on archived minute-fast-load-arrow.py blob dcc9cb1; no new search, private
path reads, or engine/fill/capacity claim. Existing float vectorized accounting
semantics are reused; independent exact Fraction oracle compares on fresh fixture.
"""
from fractions import Fraction as F
from importlib.metadata import version,PackageNotFoundError
from .contract import digest,canonical
import json

NUMPY='2.3.5'
SOURCE_REF='research/l1-real-minute-fast-load-20261226/minute-fast-load-arrow.py@dcc9cb192104456d12b4a0d0c0ff65990520ffa4'
class FastProxyError(ValueError):pass

def fixture():
    # Artificial minute index only; distinct quote/mark, deterministic chosen
    # signals (engineering transition control, not generated trading strategy).
    n=360;times=list(range(n))
    trade={t:str(97+(t%13)) for t in times};mark={t:str(96+(t%13)+(1 if t%5==0 else 0)) for t in times}
    decisions={60:True,120:True,180:False,300:True}
    funding={90:('0.001','101'),240:('-0.001','100'),330:('-0.002','102')}
    data={'times':times,'trade_open':trade,'mark_open':mark,'decisions':decisions,'funding':funding,'capital':'1000','target_notional':'100','fees':['0.0005','0.0025'],'qty_scale':1000000}
    return data

def _numpy_result(data):
    try:actual=version('numpy')
    except PackageNotFoundError as exc:raise FastProxyError('FAST_DEPENDENCY_NOT_INSTALLED') from exc
    if actual!=NUMPY:raise FastProxyError('FAST_VERSION_MISMATCH')
    import numpy as np
    # Preserve the archived two-fee-arm vectorized calculation: explicit funding
    # event before price event, fixed 100 notional, floor to 1e-6 qty, last close.
    times=data['times'];decisions=data['decisions'];trade=data['trade_open'];mark=data['mark_open'];fund=data['funding'];n=1
    cash=np.full((2,n),1000.);pos=np.zeros_like(cash);peak=cash.copy();dd=np.zeros_like(cash)
    fees=np.array([float(x) for x in data['fees']])[:,None];counts=np.zeros((2,n),dtype=np.int64)
    schedule=sorted([(t,1) for t in times]+[(t,0) for t in fund]);last=times[-1]
    for t,kind in schedule:
        if kind==0:
            rate,m=map(float,fund[t]);cash-=pos*m*rate
        else:
            m=float(mark[t])
            if t in decisions or t==last:
                px=float(trade[t]);sgn=np.zeros(n,dtype=bool) if t==last else np.array([decisions[t]])
                target=np.floor(100./px*1e6)/1e6*sgn
                qty=target[None,:]-pos;value=qty*px;cash-=value+np.abs(value)*fees;pos+=qty;counts+=np.abs(qty)>1e-12
        equity=cash+pos*m;peak=np.maximum(peak,equity);dd=np.maximum(dd,(peak-equity)/peak)
    if not (np.abs(pos)<1e-12).all() or not np.isfinite(cash).all() or not np.isfinite(dd).all():raise FastProxyError('FAST_PROXY_INVARIANT')
    return {'cash_final':cash[:,0].tolist(),'return':(cash[:,0]/1000-1).tolist(),'drawdown':dd[:,0].tolist(),'virtual_proxy_order_counts':counts[:,0].tolist()}

def oracle(data):
    # Separate exact rational per-arm recurrence. Not actual executable depth.
    times=data['times'];fund=data['funding'];last=times[-1]
    results=[]
    for f in data['fees']:
        fee=F(f);cash=F(data['capital']);position=F(0);peak=cash;maxdd=F(0);orders=0
        for t,kind in sorted([(t,1) for t in times]+[(t,0) for t in fund]):
            if kind==0:
                rate,m=map(F,fund[t]);cash-=position*m*rate
            else:
                m=F(data['mark_open'][t]);
                if t in data['decisions'] or t==last:
                    p=F(data['trade_open'][t]);units=F(data['target_notional'])*data['qty_scale']/p
                    target=F(units.numerator//units.denominator,data['qty_scale']) if t!=last and data['decisions'][t] else F(0)
                    delta=target-position;cash-=delta*p+abs(delta*p)*fee;position=target;orders+=int(delta!=0)
            equity=cash+position*m;peak=max(peak,equity);maxdd=max(maxdd,(peak-equity)/peak)
        if position!=0:raise FastProxyError('FAST_ORACLE_OPEN_POSITION')
        results.append({'cash_final':str(cash),'return':str(cash/F(data['capital'])-1),'drawdown':str(maxdd),'virtual_proxy_order_counts':orders})
    return results

def run():
    data=fixture();actual=_numpy_result(data);expected=oracle(data)
    errors=[]
    for i,row in enumerate(expected):
        for k in ('cash_final','return','drawdown'):
            errors.append(abs(actual[k][i]-float(F(row[k]))))
        if actual['virtual_proxy_order_counts'][i]!=row['virtual_proxy_order_counts']:raise FastProxyError('FAST_ORACLE_ORDER_COUNT_MISMATCH')
    if max(errors)>1e-9:raise FastProxyError('FAST_ORACLE_MISMATCH')
    return {'status':'PASS_SCOPED_FRESH_SYNTHETIC_FAST_PROXY','source_ref':SOURCE_REF,'numpy_version':NUMPY,
        'input_sha256':digest(json.loads(canonical(data))),'rows':len(data['times']),'funding_events':len(data['funding']),'fee_arms':2,
        'actual':actual,'oracle':expected,'max_absolute_numeric_error':max(errors),
        'scope':'SYNTHETIC_FIXED_PRICE_PROXY_ONLY','actual_fills':'NOT_APPLICABLE','qualified_strategies':0,'real_orders':0,'real_market_requests':0,'new_strategy_search':False}
