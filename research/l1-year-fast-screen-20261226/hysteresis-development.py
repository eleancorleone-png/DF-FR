"""Development-only causal hysteresis experiment matched to 1000 previous parameter points.
Inspired by Novy-Marx & Velikov turnover/hold bands, not their exact strategy or market.
No validation/test data accessed, no strategy promotion, actual orders or real signals.
"""
import importlib.util,json,numpy as np
from pathlib import Path
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("screen",P/"fast-screen-year.py");s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
# Enter criterion same as original; relax exit to half original nonnegative threshold.
# For zero-threshold points both policies use identical state logic. This control is useful.
def signal_values(c,i):
    e=i-2;out=[]
    for f,l,k in s.CAND:
        if e-l<0:out.append(float("-inf"));continue
        cur=c[e];h=c[e-l:e]
        if f=="lag_return_trend":v=cur/c[e-l]-1
        elif f=="lag_return_reversal":v=1-cur/c[e-l]
        elif f=="lag_sma":v=cur/h.mean()-1
        else:v=(cur/c[e-l]-1)/(1+100*np.diff(np.log(c[e-l:e+1])).std())
        out.append(v)
    return np.array(out)
def main():
    times,prices,mark,fund=s.data()
    old=json.loads((P/"hold-quantity-counterfactual-private.json").read_text())
    lo,hi=s.BOUNDS[:2];idx={int(t):i for i,t in enumerate(times)}
    bars=[int(t) for t in times if lo<=t<hi];end=bars[-1]
    schedule=sorted([(t,1) for t in bars]+[(t,0) for t in fund if lo<=t<hi]);n=len(s.CAND)
    cash=np.full((2,2,n),s.INITIAL);pos=np.zeros_like(cash);peak=cash.copy();dd=np.zeros_like(cash);turnover=np.zeros_like(cash)
    hold_state=np.zeros(n,dtype=bool);enter=np.array([x[2] for x in s.CAND])
    for t,kind in schedule:
        if kind==0:
            rate,m=fund[t];cash-=pos*m*rate
        else:
            m=mark[t];i=idx[t]
            if i%8==1 or t==end:
                if t==end:base=np.zeros(n,dtype=bool);hold_state=base.copy()
                else:
                    v=signal_values(prices[:,1],i);base=v>enter
                    assert np.array_equal(base,s.sig(prices[:,1],i,s.CAND))
                    hold_state=np.where(hold_state,v>enter/2,base)
                px=prices[i,0]
                entry=np.floor(s.TARGET/px*1e6)/1e6*np.stack([base,hold_state])
                directions=np.stack([base,hold_state])
                goal=np.where(directions[:,None,:] & (pos>0),pos,entry[:,None,:]);q=goal-pos;notional=q*px
                cash-=notional+np.abs(notional)*s.FEES[None,:,:];turnover+=np.abs(notional);pos+=q
        eq=cash+pos*m;peak=np.maximum(peak,eq);dd=np.maximum(dd,(peak-eq)/peak)
    assert (np.abs(pos)<1e-12).all()
    ret=cash/s.INITIAL-1
    assert np.array_equal(ret[0],np.array(old["counterfactual_returns"])) and np.array_equal(dd[0],np.array(old["counterfactual_dd"]))
    z=enter==0
    assert np.array_equal(ret[0,:,z],ret[1,:,z]) and np.array_equal(dd[0,:,z],dd[1,:,z]) and np.array_equal(turnover[0,:,z],turnover[1,:,z])
    out={};fams=np.array([x[0] for x in s.CAND]);tol=1e-10
    for f in s.FAMILIES:
        mask=fams==f;a=ret[0,:,mask];b=ret[1,:,mask]
        av=turnover[0,0,mask];bv=turnover[1,0,mask]
        out[f]=dict(points=int(mask.sum()),reduced_turnover=int(np.sum(bv<av-tol)),worse_turnover=int(np.sum(bv>av+tol)),higher_high_cost_return=int(np.sum(b[:,1]>a[:,1]+tol)),stronger_gate_positive_both=int(np.sum(np.min(b,axis=1)>0)))
    (P/"hysteresis-development-private.json").write_text(json.dumps(dict(hold_hysteresis_returns=ret[1].tolist(),hold_hysteresis_dd=dd[1].tolist(),hold_hysteresis_turnover=turnover[1].tolist()),sort_keys=True))
    print(json.dumps(dict(status="L1_MATCHED_DEVELOPMENT_HYSTERESIS_DIAGNOSTIC",points=n,zero_threshold_identity_controls=int(z.sum()),original_hold_quantity_arm_exact=True,families=out,holdout_inspected=False,real_orders=0,raw_rows_public=0,references=["https://doi.org/10.1093/rfs/hhv063","https://doi.org/10.1016/j.jfineco.2011.11.003","https://doi.org/10.3386/w20592","https://doi.org/10.21314/JCF.2016.322"],scope="Higher entry criterion than maintenance is a hypothesis inspired by equity-anomaly cost studies; crypto evidence here is retrospective development only. More persistence may also worsen loss/turnover. No independent conclusion or strategy admission."),sort_keys=True,indent=2))
if __name__=="__main__":main()
