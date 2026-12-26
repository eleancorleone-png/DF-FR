# MSC04 drift adaptation
Read MSC01/02/03 blobs aed2410750946b3c189e93aeadf73c0f7ea6a7af, dd5f6b0c6e9d1ebbbc47eadda25de3d192491e38, 14a5e5e9f9c37873a9aea638c217567ec5b03160; FSR10 0cc4b9a54ab1197f6f33ab71605e30d1540fcc43; ER08 e6f3a250b7841978d478f08772707f1dd33cd3e8. Actual web sources https://github.com/online-ml/river/blob/main/river/drift/adwin.py ; https://github.com/online-ml/river/blob/main/river/drift/page_hinkley.py ; https://eprints.bournemouth.ac.uk/22491/1/ACM%20computing%20surveys.pdf . River unavailable in runtime. No native ADWIN/PH/BOCPD execution.
Actual Python run twice, threshold 60 and 180:
```python
import numpy as np
r=np.random.default_rng(404); n=512; T=400; z=r.integers(0,2,(n,T)); noise=r.normal(0,12,(n,T,2)); base=np.where(z[:,:,None]==np.arange(2),5.,-4.)
for scenario in ['stable','frequency','abrupt','gradual','unknown']:
 s=z.copy(); m=base.copy(); unknown=np.zeros((n,T),bool)
 if scenario=='frequency':
  s[:,200:]=0; m=np.where(s[:,:,None]==np.arange(2),5.,-4.)
 if scenario=='abrupt':m[:,200:]=m[:,200:,::-1]
 if scenario=='gradual':
  a=np.clip((np.arange(T)-200)/100,0,1)[None,:,None];m=m*(1-a)+m[:,:,::-1]*a
 if scenario=='unknown':unknown[:,200:]=True;m[:,200:]=-3
 y=m+noise-1; obs=np.where(unknown,2,s); alarms=np.zeros((n,T),bool); c=np.zeros(n)
 for t in range(1,T):
  k=obs[:,t-1]; v=y[np.arange(n),t-1,np.minimum(k,1)]; c=np.maximum(0,c+4-v-1); alarms[:,t]=(c>180)&(k<2);c[alarms[:,t]]=0
 for mode in ['fixed','rolling','trigger','downweight','cash','research']:
  est=np.tile(np.array([[4.,-5.],[-5.,4.]]),(n,1,1)); active=np.zeros(n,bool); prev=np.full(n,2); net=np.zeros((n,T)); until=np.zeros(n,int)
  for t in range(T):
   k=obs[:,t]; j=np.minimum(k,1); ix=np.arange(n)
   if mode in ['trigger','downweight','research']:active|=alarms[:,t]
   if mode=='research':until=np.where(alarms[:,t],t+20,until)
   a=j.copy() if mode=='fixed' else est[ix,j].argmax(1)
   if mode in ['rolling','trigger','research']:a=np.where(est[ix,j].max(1)>0,a,2)
   if mode=='cash':a[:]=2
   if mode=='research':a=np.where(t<until,2,a)
   a=np.where(k==2,2,a); w=np.where((mode=='downweight')&active,.25,1.)
   net[:,t]=np.where(a<2,y[ix,t,np.minimum(a,1)]*w,0)-2*(a!=prev);prev=a
   if mode in ['rolling','trigger','research']:
    rate=np.where((mode=='rolling')|active,.08,0);est[ix,j]+=rate[:,None]*(y[:,t]-est[ix,j])*(k<2)[:,None]
  print(scenario,mode,round(net[:,:200].mean(),3),round(net[:,200:].mean(),3))
 first=np.argmax(alarms[:,200:],1); hit=alarms[:,200:].any(1);print('alarm',scenario,round(alarms[:,:200].any(1).mean(),3),round(hit.mean(),3),round(first[hit].mean(),2) if hit.any() else None)
```
Actual outputs, post-200 mean bp per step in order fixed/rolling/trigger/downweight/cash/research:
threshold60 stable 2.983 2.734 2.737 .007 0 1.906; frequency 3.981 3.695 3.697 1.002 0 2.604; abrupt -6.017 1.845 1.84 -2.256 0 -.138; gradual -3.744 1.183 1.184 -1.682 0 .048; unknown -.01 -.009 -.009 -.01 0 -.006.
threshold180 stable 2.983 2.734 2.913 2.093 0 2.842; frequency 3.981 3.695 3.904 3.098 0 3.813; abrupt -6.017 1.845 1.185 -2.536 0 -.222; gradual -3.744 1.183 .894 -1.521 0 .077; unknown -.01 -.009 -.01 -.01 0 -.01.
Alarm outputs (pre200 any alarm, post200 any alarm, conditional first delay): threshold60 stable .98 .973 42.07; frequency .98 .975 44.3; abrupt .98 1 6.05; gradual .98 1 25.44; unknown .98 .018 0. threshold180 stable .193 .23 92.07; frequency .193 .232 93.97; abrupt .193 1 17.59; gradual .193 1 59.28; unknown .193 0 None.
512*400*5*6=6144000 steps per threshold, repeated same paths not independent. Threshold sensitivity not independent calibration. Alarm monitors old mapping shadow payoff even after adaptation, so repeated alarms can unnecessarily pause; trigger never turns off after first alarm; research is 20-step pause with EWMA, not new hypothesis generation. Full counterfactual expert feedback available after each step, not actual execution. Unknown state given explicitly, no novelty detector; unknown alarm suppression by design, not missed detection metric. State frequency change is not conditional payoff drift. Post-change alarm fraction not clean first-event recall because prechange false alarms possible. No actual market, independent OOS, native execution, or separate cost drift experiment. Cost proxy scales active cost with weight but switch cost fixed, no actual position turnover. All parameters chosen by researcher. 
Reuse: monitor separate feature, conditional shadow utility, realized execution cost streams; rolling baseline first, River candidates in installed environment; calibrate false alarms and delay on independent chronological blocks; alarm creates research request not automatic promotion; retain old and challenger version, run existing fast/precise virtual replay, qualify under existing PRD, preserve cash option and unknown data semantics. No PRD change, no Dot dispatch, no new gate, no real orders.