import os,sys,math,json,random,contextlib,io
from decimal import Decimal as D,localcontext
from pathlib import Path
P=Path.home()/'df-fr-pfr02-cost-sensitivity-20270101-synthetic-r2';sys.path.insert(0,str(P));sys.dont_write_bytecode=True
import cost_sensitivity as c
a=c.load_adapter();a.pins()
from df_fr_shadow_evidence.test_analysis import step
checks=0
def ck(v):
 global checks
 assert v;checks+=1
def close(x,y):return math.isclose(float(x),float(y),abs_tol=2e-12,rel_tol=2e-10)
def native_path(t,m,fee):
 prev=0.;wealth=peak=1.;dd=0.;rows=[]
 for i,(target,mv) in enumerate(zip(t,m),50):
  x,turn,drift=step([float(target),float(not target)],[prev,1-prev],[mv,0.],fee,first=False)
  wealth*=1+x;peak=max(peak,wealth);dd=min(dd,wealth/peak-1);rows.append((i,target,mv,x,turn));prev=float(target)
 return rows,wealth-1,dd
try:
 # Independently derived high precision path arithmetic for both bounded lengths.
 rng=random.Random(188)
 for size in (28,189):
  for k in range(7):
   t=[bool(rng.randrange(2)) for _ in range(size)]
   m=[rng.uniform(-.04,.04) for _ in range(size)]
   rows,base,bd=native_path(t,m,c.BASE)
   _,g,turn,logs=c.log_path(rows,c.BPS,step);v=c.aggregate(g,turn,logs)
   with localcontext() as ctx:
    ctx.prec=60;gross=D(1);prev=False;switches=0
    for target,mv in zip(t,m):
     switches+=int(prev!=target);gross*=1+D(str(mv))*int(target);prev=target
    ck(v['risky_notional_turnover']==switches and v['original_l1_turnover']==2*switches)
    ck(close(v['gross_compounded'],gross-1))
    for b in c.BPS:
     wealth=peak=D(1);dd=D(0);prior=False
     for target,mv in zip(t,m):
      risk=D(str(mv))*int(target);cost=(D(b)/10000)*int(prior!=target)
      wealth*= (1+risk)*(1-cost);peak=max(wealth,peak);dd=min(dd,wealth/peak-1);prior=target
     u=v['sensitivity'][str(b)]
     ck(close(u['net_compounded'],wealth-1) and close(u['max_period_end_drawdown'],dd))
    c.assign_native(v['sensitivity']['50'],base,bd)
    ck(v['sensitivity']['50']['net_compounded']==base and v['sensitivity']['50']['max_period_end_drawdown']==bd)
    if switches and gross>1 and abs(gross-1)>c.SIGN_ABS_TOL:
     be=D(str(v['break_even_bps']))/10000;ck(close(gross*(1-be)**switches,1))
 # Exact former disagreement class on 0.5% and direction at each endpoint.
 rate=.005;boundary=rate/(1-rate)
 for d in (-math.inf,math.inf):
  mv=math.nextafter(boundary,d);rows,n,dd=native_path([True],[mv],c.BASE)
  _,g,t,l=c.log_path(rows,c.BPS,step);o=c.aggregate(g,t,l)
  ck(o['sensitivity']['50']['direction']=='NUMERICAL_UNKNOWN')
  c.assign_native(o['sensitivity']['50'],n,dd);ck(o['sensitivity']['50']['net_compounded']==n and o['sensitivity']['50']['direction']==('POSITIVE' if n>0 else 'NEGATIVE' if n<0 else 'EXACT_NATIVE_ZERO'))
 # Independently reconstruct short all-flat ledger for denominator accounting.
 for count in (30,191):
  origin=50;end=origin+count-1;settled=count-2
  # All arms cash except fixed and static always risk; actual synthetic moves zero.
  targets={x:bool(x in ('fixed','static')) for x in c.ARMS}
  points={};armbase={}
  for label,t in targets.items():
   rr,n,dd=native_path([t]*settled,[0.]*settled,c.BASE);points[label]=rr
   armbase[label]={'intervals':settled,'net_compounded':n,'max_period_end_drawdown':dd,'turnover_l1_sum':sum(x[4] for x in rr)}
  receipts=[]
  for i in range(origin,end+1):
   s=None
   if i>=origin+2:
    j=i-origin-2
    s={'origin':i-2,'cost':c.BASE,'movement':0.,'paired':{'all_paired':True,'origin':i-2,'arms':{a:{'target':points[a][j][1],'net':points[a][j][3],'turn':points[a][j][4]} for a in c.ARMS}}}
   receipts.append((i,{'record_index':i,'settlement':s}))
  rr,n,dd=native_path([False]*settled,[0.]*settled,c.BASE)
  rr2,n2,dd2=native_path([True]*settled,[0.]*settled,c.BASE)
  st={'population':{'A':{'origin':origin,'parent':None},'B':{'origin':origin,'parent':'A'}},'book':{'A':{},'B':{}},'feedback':[]}
  for key,items in [('A',rr),('B',rr2)]:
   for i,t,m,net,_ in items:st['feedback'].append({'candidate_id':key,'target':t,'origin':i,'movement':m,'net':net})
  baseline={'status':'DESCRIPTIVE_COMMON_PREFIX','paired_intervals':settled,'pending_unscored':2,'fee_reference_multiplier':c.BASE,'arms':armbase,'candidate_descriptive':{'candidate_paths':[{'candidate_alias':'C01','mature_feedback_count':settled,'as_run_lifetime_net_compounded':n,'path_status':'COMPLETE_MATURE_LIFETIME'},{'candidate_alias':'C02','mature_feedback_count':settled,'as_run_lifetime_net_compounded':n2,'path_status':'COMPLETE_MATURE_LIFETIME'}],'parent_child_pairs':[{'child_alias':'C02','parent_alias':'C01','matched_mature_origins':settled,'child_minus_parent_overlap_net':n2-n}],'known_positive_complete_mature_paths':0}}
  q=c.evaluate_fixed(receipts,st,baseline,step,first_origin=origin,decision_locks=count)
  ck(q['paired_intervals']==settled and q['decision_locks']==count)
  for b in c.BPS:
   key=str(b);z=q['positive_candidate_counts'][key];g=q['parent_child_group'][key]
   ck(z['complete_mature_lifetimes']==2 and z['positive']+z['negative']+z['exact_native_zero']+z['numerical_unknown']==2)
   ck(g['matched_parent_child_pairs']==1 and g['child_positive_increment']+g['child_equal_increment']+g['child_negative_increment']+g['child_numerical_unknown']==1)
   if b==50:
    ck(z['exact_native_zero']==1 and z['negative']==1 and z['numerical_unknown']==0)
    ck(g['child_negative_increment']==1 and q['parent_child_pairs'][0]['net_difference']['50']==n2-n)
   elif b==0:ck(z['numerical_unknown']==2 and g['child_numerical_unknown']==1)
   else:ck(z['numerical_unknown']==1 and z['negative']==1 and g['child_negative_increment']==1)
  ck(q['cases']['A3']['rate_bps'] is None and q['actual_fill_cost']=='UNKNOWN' and q['formal_qualification']=='NOT_EVALUATED')
 res={'status':'GO_ENGINEERING_ONLY_E01_R2_FIXED_PATH_NUMERIC_SIGN','checks':checks,'author_replay':294,'synthetic_window_lengths':[30,191],'actual_reads':0,'actual_market_requests':0,'actual_runs':0,'raw_values_output':0,'economic_values_output':0,'private_hashes_output':0}
 out=Path.home()/'df-fr-pfr02-cost-sensitivity-20270101-synthetic-r2-independent-cold';out.mkdir(mode=0o700)
 (out/'safe-technical.json').write_text(json.dumps(res,sort_keys=True)+'\n')
 print(json.dumps(res,sort_keys=True))
except BaseException as ex:
 print('HOLD_E01_DIRECTED_COLD',type(ex).__name__,checks);sys.exit(1)
