import math, tempfile, pathlib, contextlib, json, inspect, copy
import cost_sensitivity as c
a=c.load_adapter();a.pins()
from df_fr_shadow_evidence import test_analysis as f
step=f.step
checks=0
def ok(x):
 global checks
 assert x
 checks+=1
def reject(fn):
 try:fn()
 except (ValueError,KeyError,TypeError):ok(True)
 else:raise AssertionError('expected HOLD')
def run(ts,moves):
 prev=0;points=[]
 for i,(t,m) in enumerate(zip(ts,moves),50):
  n,tr,_=step([float(t),float(not t)],[float(prev),float(not prev)],[m,0.],c.BASE,first=False)
  points.append((i,t,m,n,tr));prev=t
 i,g,t,l=c.log_path(points,c.BPS,step)
 return c.aggregate(g,t,l),points
out,points=run([True,False],[0.,0.])
ok(c.near(out['sensitivity']['50']['net_compounded'],.995**2-1))
ok(c.near(out['sensitivity']['10']['net_compounded'],.999**2-1))
ok(out['risky_notional_turnover']==2 and out['original_l1_turnover']==4)
ok(out['break_even_bps']==0.)
out,_=run([True,True,False],[.03,.02,0.])
g=1.03*1.02;be=(1-g**(-.5))*10000
ok(c.near(out['break_even_bps'],be))
ok(c.near(g*(1-be/10000)**2,1.))
ok(c.near(out['gross_compounded'],g-1))
ok(c.near(out['sensitivity']['25']['net_compounded'],g*.9975**2-1))
ok(all(out['sensitivity'][str(x)]['net_compounded']>=out['sensitivity'][str(y)]['net_compounded'] for x,y in zip(c.BPS,c.BPS[1:])))
out,_=run([False,False],[.9,-.8])
ok(out['break_even_status']=='COST_INVARIANT_NO_SWITCH' and out['break_even_bps'] is None)
ok(all(v['net_compounded']==0. for v in out['sensitivity'].values()))
out,_=run([True,True],[-.02,.01])
ok(out['break_even_status']=='NO_POSITIVE_BREAK_EVEN_RATE' and out['break_even_bps'] is None)
reject(lambda:c.log_path([(50,True,0.,.99,2.)],c.BPS,step))
reject(lambda:c.log_path([(50,True,0.,-.005,0.)],c.BPS,step))
reject(lambda:c.log_path([(50,True,0.,-.005,2.),(52,False,0.,-.005,2.)],c.BPS,step))
ok(c.aggregate([],[],{b:[] for b in c.BPS})['status']=='NO_MATURE_FEEDBACK')
# Directed machine precision counterexamples from independent cold class:
# choose a risky one-period move exactly at the mathematical fee threshold.
# Native binary64 can round to 0 while log arithmetic is tiny positive/negative.
for b in (10,25,50,100):
 rate=b/10000;move=rate/(1-rate)
 for m in (math.nextafter(move,-math.inf),move,math.nextafter(move,math.inf)):
  out,_=run([True],[m]); row=out['sensitivity'][str(b)]
  known,_,_=step([1.,0.],[0.,1.],[m,0.],b/20000,first=False)
  ok(abs(row['net_compounded'])<c.SIGN_ABS_TOL)
  ok(row['direction']=='NUMERICAL_UNKNOWN')
  if b==50:
   c.assign_native(row,known)
   ok(row['net_compounded']==known and row['direction']==c.direction(known,native=True))
   ok(row['sign_authority']=='ORIGINAL_NATIVE_A1' and 'reconstructed_net_compounded' in row)
ok(c.direction(c.SIGN_ABS_TOL)=='NUMERICAL_UNKNOWN' and c.direction(-c.SIGN_ABS_TOL)=='NUMERICAL_UNKNOWN')
ok(c.direction(1.01*c.SIGN_ABS_TOL)=='POSITIVE' and c.direction(-1.01*c.SIGN_ABS_TOL)=='NEGATIVE')
ok(c.direction(0.,native=True)=='EXACT_NATIVE_ZERO' and c.direction(1e-16,native=True)=='POSITIVE' and c.direction(-1e-16,native=True)=='NEGATIVE')

# Exact existing synthetic fixture with only BASE and omitted explicit
# complete=True patched to match the actual source observer as in R2 controls.
f.FEE=c.BASE
raw=inspect.getsource(f.patched_advance)
old="s['book'][cid],q=step(s['book'][cid],t,movement);results[cid]=q"
assert raw.count(old)==2
i=raw.rfind(old);raw=raw[:i]+old.replace(";results[cid]=q",";s['book'][cid]['complete']=True;results[cid]=q")+raw[i+len(old):]
ctx={};exec(compile(raw,'<complete-flag-synthetic-fixture>','exec'),f.__dict__,ctx);f.patched_advance=ctx['patched_advance']
with tempfile.TemporaryDirectory() as td:
 fixture=f.Fixture(pathlib.Path(td),191)
 before=fixture.path.read_bytes()
 with contextlib.closing(f.connect(fixture.path,'ro')) as q:
  q.execute('BEGIN')
  base=a.evaluate(q,fixture.source,fixture.scope,fixture.epoch,fixture.marker,fixture.arm,c.BASE,f.step)
  report=c.from_snapshot(q,base,f.step)
  ok(report['paired_intervals']==189)
  ok(len(report['arms'])==5)
  for arm,rows in report['arms'].items():
   ok(c.near(rows['sensitivity']['50']['net_compounded'],base['arms'][arm]['net_compounded']))
   ok(c.near(rows['sensitivity']['50']['max_period_end_drawdown'],base['arms'][arm]['max_period_end_drawdown']))
   ok(all(rows['sensitivity'][str(x)]['net_compounded']>=rows['sensitivity'][str(y)]['net_compounded']-1e-14 for x,y in zip(c.BPS,c.BPS[1:])))
  ok(report['arms']['cash']['gross_compounded']==0)
  ok(len(report['candidate_paths'])==base['lineage']['accepted_candidates_at_window_end'])
  ok(report['positive_candidate_counts']['50']['positive']==base['candidate_descriptive']['known_positive_complete_mature_paths'])
  known={p['candidate_alias']:p for p in base['candidate_descriptive']['candidate_paths']}
  for v in report['candidate_paths']:
   if v['observations']:
    old=known[v['candidate_alias']]['as_run_lifetime_net_compounded']
    ok(v['sensitivity']['50']['net_compounded']==old)
    ok(v['sensitivity']['50']['direction']==c.direction(old,native=True))

  pairs={(p['child_alias'],p['parent_alias']):p for p in base['candidate_descriptive']['parent_child_pairs']}
  for p in report['parent_child_pairs']:
   v=pairs[(p['child_alias'],p['parent_alias'])]
   ok(p['matched_origins']==v['matched_mature_origins'])
   ok(not p['matched_origins'] or c.near(p['net_difference']['50'],v['child_minus_parent_overlap_net']))
   if p['matched_origins']:
    ok(p['net_difference']['50']==v['child_minus_parent_overlap_net'])
    ok(p['direction']['50']==c.direction(v['child_minus_parent_overlap_net'],native=True))

  ok(report['formal_qualification']=='NOT_EVALUATED' and report['actual_spread_slippage']=='UNKNOWN' and report['prospective_inference']=='UNKNOWN')
  ok(report['cases']['A3']['status'].startswith('UNKNOWN_') and report['cases']['A3']['rate_bps'] is None)
  ok(report['actual_account_fee']=='UNKNOWN')
  ok(report['cases']['A1']['bps']==50 and report['cases']['A2']['bps']==10)
  for b in c.BPS:
   k=str(b)
   for arm in c.ARMS:
    row=report['arms'][arm]
    ok(c.near(row['sensitivity'][k]['gross_minus_net_compounded'],row['gross_compounded']-row['sensitivity'][k]['net_compounded']))
    ok(c.near(report['cash_static_contrasts'][k][arm]['net_minus_static'],row['sensitivity'][k]['net_compounded']-report['arms']['static']['sensitivity'][k]['net_compounded']))
    ok(c.near(report['cash_static_contrasts'][k][arm]['net_minus_cash'],row['sensitivity'][k]['net_compounded']))
    ok(row['model_risky_leg_switches']==row['risky_notional_turnover'] and row['actual_trade_count']=='UNKNOWN_NO_ACTUAL_ORDERS')
   n=report['positive_candidate_counts'][k]
   ok(n['positive_fraction']==n['positive']/n['complete_mature_lifetimes'])
   ok(n['determinate_count']+n['numerical_unknown']==n['complete_mature_lifetimes'])
   ok(n['positive']+n['negative']+n['exact_native_zero']==n['determinate_count'])
   ok(n['positive_fraction_among_determinate']==(n['positive']/n['determinate_count'] if n['determinate_count'] else None))
   if b==50:ok(n['numerical_unknown']==0)

   groups=report['parent_child_group'][k]
   ok(groups['matched_parent_child_pairs']==groups['child_positive_increment']+groups['child_equal_increment']+groups['child_negative_increment']+groups['child_numerical_unknown'])
  rs=report['cost_resilience']
  ok(rs['gross_positive']>=rs['fee_only_positive']>=rs['original_cost_positive']>=rs['stress_positive'])

  q.rollback()
 ok(fixture.path.read_bytes()==before)

# Second independent synthetic path length, shared core API (not actual PFR30).
with tempfile.TemporaryDirectory() as td:
 fx=f.Fixture(pathlib.Path(td),30)
 with contextlib.closing(f.connect(fx.path,'ro')) as q:
  q.execute('BEGIN')
  short=f.analyze_window(q,fx.source,scope=fx.scope,epoch=fx.epoch,marker_bytes=fx.marker,arm_bytes=fx.arm,expected_fee=c.BASE,step=f.step,terminal='NORMAL_VERIFIED',plan=None)
  st=json.loads(q.execute('SELECT state FROM commits WHERE i=79').fetchone()[0])
  rc=[(i,json.loads(r)) for i,r in q.execute('SELECT i,receipt FROM commits ORDER BY i')]
  ids=sorted(st['population'],key=lambda v:(st['population'][v]['origin'],v));alias={v:f'C{i+1:02}' for i,v in enumerate(ids)}
  by={v:{x['origin']:x for x in st['feedback'] if x['candidate_id']==v} for v in ids}
  cand=[];pairs=[]
  for v in ids:
   items=by[v];net=st['book'][v]['wealth']-1 if items else None
   status='COMPLETE_MATURE_LIFETIME' if st['book'][v]['complete'] and items else 'NO_MATURE_FEEDBACK' if st['book'][v]['complete'] else 'TRUNCATED_PREFIX'
   cand.append({'candidate_alias':alias[v],'mature_feedback_count':len(items),'as_run_lifetime_net_compounded':net,'path_status':status})
   p=st['population'][v]['parent']
   if p is not None:
    common=sorted(items.keys()&by[p].keys())
    delta=math.prod(1+items[i]['net'] for i in common)-math.prod(1+by[p][i]['net'] for i in common) if common else None
    pairs.append({'child_alias':alias[v],'parent_alias':alias[p],'matched_mature_origins':len(common),'child_minus_parent_overlap_net':delta})
  short['candidate_descriptive']={'candidate_paths':cand,'parent_child_pairs':pairs,'known_positive_complete_mature_paths':sum(x['path_status']=='COMPLETE_MATURE_LIFETIME' and x['as_run_lifetime_net_compounded']>0 for x in cand)}
  rr=c.evaluate_fixed(rc,st,short,f.step,first_origin=50,decision_locks=30)
  ok(rr['paired_intervals']==28 and rr['decision_locks']==30)
  ok(rr['arms']['cash']['cash_target_intervals']==28 and rr['arms']['cash']['risk_target_intervals']==0)
  ok(rr['positive_candidate_counts']['50']['positive']==short['candidate_descriptive']['known_positive_complete_mature_paths'])
  reject(lambda:c.evaluate_fixed(rc,st,short,f.step,first_origin=50,decision_locks=31))
  reject(lambda:c.evaluate_fixed(rc,st,short,f.step,first_origin=51,decision_locks=30))
  q.rollback()
print(json.dumps({'status':'PASS_SYNTHETIC_FIXED_DECISION_ONLY','checks':checks,'actual_reads':0,'actual_market_requests':0,'real_orders':0,'economic_values_output':0,'raw_market_values_output':0},sort_keys=True))
