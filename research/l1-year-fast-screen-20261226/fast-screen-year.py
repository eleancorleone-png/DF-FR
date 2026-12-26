"""L1 historical virtual screening research. No order API, real signal delivery, or strategy admission.
Fixed families and chronological train/validation/test, 1,000 parameter combinations.
"""
import datetime as dt,hashlib,json,sqlite3
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent;H=3600000
FAMILIES=("lag_return_trend","lag_return_reversal","lag_sma","lag_vol_scaled")
LOOK=range(8,58);THRESH=(0,.001,.002,.003,.004)
CAND=[(f,l,k) for f in FAMILIES for l in LOOK for k in THRESH]
FEES=np.array([.0005,.0025])[:,None];INITIAL=1000.;TARGET=100.
def time(s):return int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp())*1000
BOUNDS=(time("2025-12-01"),time("2026-06-01"),time("2026-09-01"),time("2026-12-01"))
def ro(name):return sqlite3.connect((P/name).resolve().as_uri()+"?mode=ro",uri=True)
def data():
    db=ro("year-private.sqlite");rs=db.execute("select ts_ms,open,close from bar where symbol='BTCUSDT' order by ts_ms").fetchall();db.close()
    times=np.array([x[0] for x in rs],dtype=np.int64);prices=np.array([[float(x[1]),float(x[2])] for x in rs]);assert len(times)==8760 and (np.diff(times)==H).all()
    db=ro("btc-year-mark-private.sqlite");mark={t:float(p) for t,p in db.execute("select ts_ms,open from mark")};db.close()
    db=ro("btc-year-funding-private.sqlite");fund={t:(float(r),float(p)) for t,r,p in db.execute("select distinct ts_ms,rate,associated_mark from settlement")};db.close()
    assert set(times)==set(mark) and len(fund)==1095
    return times,prices,mark,fund
def sig(c,ix,cands):
    e=ix-2;out=[]
    for f,l,k in cands:
        if e-l<0:out.append(False);continue
        cur=c[e];hist=c[e-l:e]
        if f=="lag_return_trend":value=cur/c[e-l]-1
        elif f=="lag_return_reversal":value=1-cur/c[e-l]
        elif f=="lag_sma":value=cur/hist.mean()-1
        else:
            rr=np.diff(np.log(c[e-l:e+1]));v=float(rr.std())
            value=(cur/c[e-l]-1)/(1+100*v)
        out.append(value>k)
    return np.array(out,dtype=np.bool_)
def evaluate(times,prices,mark,fund,lo,hi,cands,controls=False):
    idx={int(t):i for i,t in enumerate(times)}
    bar_times=[int(t) for t in times if lo<=t<hi];end=bar_times[-1]
    schedule=sorted([(t,1) for t in bar_times]+[(t,0) for t in fund if lo<=t<hi])
    cash=np.full((2,len(cands)),INITIAL);pos=np.zeros_like(cash);peak=cash.copy();dd=np.zeros_like(cash)
    signals=[];mutation=0
    for t,kind in schedule:
        if kind==0:
            rate,m=fund[t];cash-=pos*m*rate
        else:
            m=mark[t];i=idx[t]
            if i%8==1 or t==end:
                if t==end:direction=np.zeros(len(cands),dtype=np.bool_)
                else:
                    direction=sig(prices[:,1],i,cands)
                    if controls and i in (57,1057,2057,3057):
                        alt=prices[:,1].copy();alt[i-1:]*=3;assert np.array_equal(direction,sig(alt,i,cands));mutation+=1
                signals.append(direction)
                px=prices[i,0];target=np.floor(TARGET/px*1e6)/1e6*direction
                q=target[None,:]-pos
                cash-=q*px+np.abs(q*px)*FEES;pos+=q
        eq=cash+pos*m;peak=np.maximum(peak,eq);dd=np.maximum(dd,(peak-eq)/peak)
    assert (np.abs(pos)<1e-12).all()
    return cash/INITIAL-1,dd,np.asarray(signals),mutation,len(schedule)
def main():
    times,prices,mark,fund=data()
    ret,dd,signals,controls,events=evaluate(times,prices,mark,fund,BOUNDS[0],BOUNDS[1],CAND,True)
    # Count distinct observed development signal paths rather than claiming all parameter points distinct.
    unique={}
    for i in range(len(CAND)):
        key=np.packbits(signals[:,i]).tobytes()
        unique.setdefault(key,i)
    # Deterministic representative first by fixed candidate enumeration.
    scores=np.min(ret,axis=0)-np.max(dd,axis=0)
    eligible=[i for i in unique.values() if np.min(ret[:,i])>0 and scores[i]>0]
    winner=max(eligible,key=lambda i:(scores[i],-i)) if eligible else None
    detail=dict(development_returns=ret.tolist(),development_drawdowns=dd.tolist(),candidate_list=CAND,selected=winner)
    status="NO_DEVELOPMENT_CANDIDATE";val_events=0;test_events=0;val_positive=None;test_positive=None
    if winner is not None:
        vr,vd,_,_,val_events=evaluate(times,prices,mark,fund,BOUNDS[1],BOUNDS[2],[CAND[winner]])
        val_positive=bool(np.min(vr)>0);detail["validation_return"]=vr.tolist();detail["validation_drawdown"]=vd.tolist()
        status="VALIDATION_REJECTED"
        if val_positive:
            r,d,_,_,test_events=evaluate(times,prices,mark,fund,BOUNDS[2],BOUNDS[3],[CAND[winner]])
            test_positive=bool(np.min(r)>0);detail["test_return"]=r.tolist();detail["test_drawdown"]=d.tolist()
            status="RETROSPECTIVE_TEST_OBSERVED_NO_ADMISSION"
    # Mutations not used as search feature; record separate control on candidate prefixes.
    for i in (50,100,500,1000):
        x=prices[:,1].copy();a=sig(x,i,CAND);x[i-1:]*=3;assert np.array_equal(a,sig(x,i,CAND));controls+=1
    (P/"fast-screen-year-private.json").write_text(json.dumps(detail,indent=2,sort_keys=True))
    print(json.dumps(dict(status="L1_FROZEN_HISTORICAL_FAST_SCREEN",candidate_parameter_points=len(CAND),distinct_development_paths=len(unique),development_eligible=len(eligible),result=status,development_events_per_candidate=events,fee_arms=2,validation_events=val_events,test_events=test_events,validation_positive_both_fee_stresses=val_positive,test_positive_both_fee_stresses=test_positive,future_feature_mutation_controls=controls,real_orders=0,raw_rows_public=0,scope="Retrospective price/funding proxy, four long/flat research families, hypothetical price/fee/quantity assumptions, double precision fast screen only, no independent confirmation, actual fills, strategy eligibility or M7 scale claim."),sort_keys=True,indent=2))
if __name__=="__main__":main()
