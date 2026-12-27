"""Fixed non-trading measurement audit; input old exposed close panel only."""
import numpy as np
LO=1767225600000; FEB=1769904000000; MAR=1772323200000; HI=1775001600000
M=60000; H=3600000; N=129600
def need(ok,why):
    if not ok:raise ValueError(why)
def summarize(times,panel):
    need(np.__version__=='2.3.5','NUMPY_PIN')
    need(np.array_equal(times,np.arange(LO,HI,M,dtype=np.int64)),'TIME_SCOPE')
    ends=times.reshape(-1,60)[:,-1]+M
    need(np.array_equal(ends,np.arange(LO+H,HI+H,H,dtype=np.int64)),'HOUR_SCOPE')
    def proxy(kind):
        p=panel[kind];need(len(p)==N and np.isfinite(p).all(),'PRICE_SCOPE')
        r=np.empty(N);r[0]=np.nan;r[1:]=np.diff(p)
        a=10000*np.sqrt(np.sum(r.reshape(-1,60)**2,axis=1))
        need(np.isnan(a[0]) and np.isfinite(a[1:]).all(),'PROXY_SCOPE')
        return a
    trade=proxy('klines');mark=proxy('markPriceKlines')
    calibration=np.flatnonzero((ends<FEB)&np.isfinite(trade))
    need(len(calibration)==742 and ends[calibration[-1]]==FEB-H,'CALIBRATION_SCOPE')
    threshold=np.quantile(trade[calibration],.75,method='linear');need(np.isfinite(threshold) and threshold>0,'ZERO_THRESHOLD')
    monthly={}
    for name,lo,hi,n in [('2026-02',FEB,MAR,672),('2026-03',MAR,HI,744)]:
        idx=np.flatnonzero((ends>=lo)&(ends<hi))
        need(len(idx)==n and idx[0]>=2 and idx[-1]+1<len(ends),'MONTH_SCOPE')
        # At nominal decision time t=ends[i], both state inputs end t-1h; outcome proxy t→t+1.
        a=trade[idx-1]>=threshold;b=mark[idx-1]>=threshold;y=trade[idx+1]
        counts=[[int(np.sum((a==u)&(b==v))) for v in (False,True)] for u in (False,True)]
        gi=int(a.sum());gj=int(b.sum());union=gi+gj-counts[1][1]
        disag=(counts[0][1]+counts[1][0])/n
        def cond(tags):
            groups={}
            for k in (False,True):
                v=y[tags==k];groups['high' if k else 'normal']={'n':len(v),'median_future_trade_vol_proxy_bps':float(np.median(v)) if len(v)>=30 else None,'status':'DESCRIPTIVE' if len(v)>=30 else 'UNKNOWN_SMALL_GROUP'}
            return groups
        def transitions(tags):return int(np.count_nonzero(tags[1:]!=tags[:-1]))
        monthly[name]={'n':n,'cross_counts_trade_rows_mark_cols_normal_high':counts,'trade_high_occupancy':gi/n,'mark_high_occupancy':gj/n,'disagreement_fraction':disag,'jaccard_high':counts[1][1]/union if union else None,'price_view_sensitive_ge_0_05':disag>=.05,'within_month_trade_transitions':transitions(a),'within_month_mark_transitions':transitions(b),'future_proxy_by_trade_tag':cond(a),'future_proxy_by_mark_tag':cond(b)}
    drift={k:abs(monthly['2026-03'][k]-monthly['2026-02'][k]) for k in ('trade_high_occupancy','mark_high_occupancy')}
    return {'status':'SCOPED_EXPOSED_HISTORICAL_STATE_MEASUREMENT','calibration_hours':742,'future_proxy_is_not_return_or_profit':True,'monthly':monthly,'absolute_monthly_occupancy_drift':drift,'occupancy_drift_ge_0_10':{k:v>=.1 for k,v in drift.items()},'historical_first_availability':'UNKNOWN','source_same_market_not_independent':True,'raw_rows_public':0,'threshold_public':False,'new_market_requests':0,'model_fitting':False,'strategy_generation':False,'real_orders':0,'esa_granted':False,'no_OOS_read':True,'limits':['only previously exposed Jan–Mar 2026; not independent sample','observed label from historical archive nominal clock, not verified contemporaneous availability','trade/mark prices from single market; proxy is realized sum of minute squared log changes, not latent truth','common dev threshold used without publication; conditional group medians descriptive, no significance or causal inference','no actual or simulated trading, forecast validation, strategy or qualification']}
