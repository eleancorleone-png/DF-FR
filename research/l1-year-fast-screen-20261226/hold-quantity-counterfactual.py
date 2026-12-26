"""Matched L1 development-only test of trading-cost mechanism: no rebalancing while long.
Same frozen signal paths; no new data, live strategy, or holdout evaluation.
"""
import importlib.util,json
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("screen",P/"fast-screen-year.py")
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
def replay():
    times,prices,mark,fund=s.data();lo,hi=s.BOUNDS[:2]
    idx={int(t):i for i,t in enumerate(times)};bars=[int(t) for t in times if lo<=t<hi];end=bars[-1]
    schedule=sorted([(t,1) for t in bars]+[(t,0) for t in fund if lo<=t<hi])
    old=json.loads((P/"fast-screen-year-private.json").read_text())
    assert "validation_return" not in old and "test_return" not in old
    # Compute both arms side by side with identical features, times, mark and funding.
    n=len(s.CAND);cash=np.full((2,2,n),s.INITIAL);pos=np.zeros_like(cash);peak=cash.copy();dd=np.zeros_like(cash);turnover=np.zeros_like(cash);orders=np.zeros_like(cash,dtype=np.int64)
    for t,kind in schedule:
        if kind==0:
            rate,m=fund[t];cash-=pos*m*rate
        else:
            m=mark[t];i=idx[t]
            if i%8==1 or t==end:
                direction=np.zeros(n,dtype=bool) if t==end else s.sig(prices[:,1],i,s.CAND)
                px=prices[i,0]
                entry=np.floor(s.TARGET/px*1e6)/1e6*direction
                goal=np.stack([np.broadcast_to(entry,(2,n)),np.where(direction[None,:] & (pos[1]>0),pos[1],entry[None,:])])
                q=goal-pos;notional=q*px
                cash-=notional+np.abs(notional)*s.FEES[None,:,:];turnover+=np.abs(notional);orders+=np.abs(q)>1e-12;pos+=q
        eq=cash+pos*m;peak=np.maximum(peak,eq);dd=np.maximum(dd,(peak-eq)/peak)
    assert (np.abs(pos)<1e-12).all()
    ret=cash/s.INITIAL-1
    assert np.array_equal(ret[0],np.array(old["development_returns"])) and np.array_equal(dd[0],np.array(old["development_drawdowns"]))
    # No guarantee less turnover in every path: unchanged positions can differ on exit.
    tol=1e-10
    by={}
    fams=np.array([x[0] for x in s.CAND])
    for f in s.FAMILIES:
        mask=fams==f;a=ret[0,:,mask];b=ret[1,:,mask] # shape point x fee due numpy advanced indexing
        assert a.shape==(250,2)
        av=turnover[0,0,mask];bv=turnover[1,0,mask]
        by[f]=dict(points=int(mask.sum()),reduced_turnover=int(np.sum(bv<av-tol)),lower_high_cost_loss_or_higher_return=int(np.sum(b[:,1]>a[:,1]+tol)),original_positive_both=int(np.sum(np.min(a,axis=1)>0)),hold_quantity_positive_both=int(np.sum(np.min(b,axis=1)>0)))
    (P/"hold-quantity-counterfactual-private.json").write_text(json.dumps(dict(original_returns=ret[0].tolist(),counterfactual_returns=ret[1].tolist(),original_dd=dd[0].tolist(),counterfactual_dd=dd[1].tolist(),turnover=turnover.tolist(),virtual_orders=orders.tolist()),sort_keys=True))
    print(json.dumps(dict(status="L1_MATCHED_DEVELOPMENT_TURNOVER_COUNTERFACTUAL",points=n,events=len(schedule),fee_arms=2,original_arm_exact_match=True,families=by,holdout_inspected=False,real_orders=0,raw_rows_public=0,scope="Holding original quantity until exit changes exposure path as well as turnover; not a pure fee intervention or independent strategy selection. Same development data; all results retrospective."),sort_keys=True,indent=2))
if __name__=="__main__":replay()
