"""Pure mature-origin PFR01 decision seam; no source, market, or persistence interface."""
import math,statistics
MIN_SUPPORT=12
MIN_SIGN=2
def need(v,m):
 if not v:raise ValueError(m)
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def forecast(step,weights,fee,origin,past):
 need(type(origin)is int and origin>=50 and finite(fee) and 0<=fee<.5,'SCOPE')
 need(type(past)is list,'ROWS')
 # Input selected by native causal context and candidate identity. No current
 # outcome: current decision precedes settlement, hence latest admitted i-3.
 last=0;mov=[]
 for x in past:
  need(type(x)is dict and set(x)=={'origin','movement'},'FIELDS')
  j=x['origin'];r=x['movement']
  need(type(j)is int and 50<=j<=origin-3 and j>last and finite(r) and r>-1,'MATURE_DISTINCT_ORIGIN')
  last=j;mov.append(r)
 def estimate(a):
  up=[r for r in a if r>0];down=[r for r in a if r<=0]
  if len(up)<MIN_SIGN or len(down)<MIN_SIGN:return None
  # Beta(1,1) smoothed sign mass; empirical conditional severity; actual
  # continuous support retained rather than imposing synthetic fixed bins.
  p=(len(up)+1)/(len(a)+2)
  def increment(r):
   long=step([1.,0.],weights,[r,0.],fee,first=False)[0]
   cash=step([0.,1.],weights,[r,0.],fee,first=False)[0]
   return long-cash
  delta=p*statistics.fmean(map(increment,up))+(1-p)*statistics.fmean(map(increment,down))
  return {'p_up':p,'up_mean':statistics.fmean(up),'nonup_mean':statistics.fmean(down),'increment_vs_cash':delta}
 if len(mov)<MIN_SUPPORT:return None
 whole=estimate(mov);early=estimate(mov[:len(mov)//2]);late=estimate(mov[len(mov)//2:])
 if any(x is None for x in (whole,early,late)):return None
 # Heuristic split consistency, not a confidence interval or IID evidence.
 return {'origin':origin,'origins':[x['origin'] for x in past],'n':len(mov),**whole,
         'min_split_increment':min(early['increment_vs_cash'],late['increment_vs_cash']),
         'eligible':whole['increment_vs_cash']>0 and min(early['increment_vs_cash'],late['increment_vs_cash'])>0,
         'uncertainty':'UNKNOWN_NO_INDEPENDENT_VALIDATION'}
def score(f,origin,movement):
 need(type(origin)is int and origin==f['origin'] and finite(movement) and movement>-1,'SCORE_BIND')
 p=f['p_up'];need(finite(p) and 0<p<1,'PROB')
 y=int(movement>0)
 return {'origin':origin,'direction_brier':(p-y)**2,'direction_logloss':-math.log(p if y else 1-p),
         'probability_only_not_net_value':True}
