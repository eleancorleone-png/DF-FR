import json,hashlib,math,sys
from pathlib import Path
from fractions import Fraction as F
p=Path(sys.argv[1]);d=json.loads(p.read_text());nchecks=0
def ck(x):
 global nchecks
 assert x
 nchecks+=1
def near(a,b):return math.isclose(float(a),float(b),rel_tol=0,abs_tol=1e-15)
for v in d['views'].values():
 groups=v['groups'];runs=v['combined_runs']
 for g in groups.values():
  for lag in ('lag_1','lag_3'):
   x=g[lag];ck(sum(x[k] for k in ('S','B','M'))==x['high']);ck(sum(x[k] for k in ('S','B','M','F','N'))==x['n'])
   ck(near(F(x['S'],x['high']),x['C']));ck(near(F(x['S']+x['B'],x['high']),x['lag_high_agreement']));ck(x['lag_high_count']==x['S']+x['B']+x['F'])
  a,b=g['lag_1'],g['lag_3'];delta=F(b['S'],b['high'])-F(a['S'],a['high'])
  ck(near(delta,g['delta_C3_minus_C1']));ck((-delta>=F(1,10))==g['decline_ge_10pp']);ck(b['S']<=a['S']);ck(a['B']==0)
 for lag in ('lag_1','lag_3'):
  for k in ('n','high','S','B','M','F','N','lag_high_count'):
   ck(groups['combined'][lag][k]==groups['2026-02'][lag][k]+groups['2026-03'][lag][k])
 ck([groups[k]['lag_1']['n'] for k in ('2026-02','2026-03','combined')]==[672,744,1416])
 c=runs['status_counts_exclusive'];hours=runs['high_hours_by_run_status'];bins=runs['complete_lengths']
 ck(sum(c.values())==runs['high_runs']);ck(sum(hours.values())==runs['high_hours']==groups['combined']['lag_1']['high']);ck(sum(bins.values())==c['complete'])
 ck(runs['complete_unavailable_lag_1_count']==bins['length_1']);ck(runs['complete_unavailable_lag_3_count']==bins['length_1']+bins['length_2_to_3'])
 ck(near(F(runs['complete_unavailable_lag_1_count'],c['complete']),runs['complete_unavailable_lag_1_fraction']));ck(near(F(runs['complete_unavailable_lag_3_count'],c['complete']),runs['complete_unavailable_lag_3_fraction']))
 ck(runs['left_censored_total']==c['left_only']+c['both']);ck(runs['right_censored_total']==c['right_only']+c['both'])
 ck(runs['high_runs']==groups['combined']['lag_1']['M']+int(bool(c['left_only']+c['both'])))
ck(d['calibration_hours']==742 and d['source_members_count']==6 and d['raw_rows_public']==0 and d['real_orders']==0 and d['no_frozen_oos_read'])
print(json.dumps({'status':'PASS_SCOPED_INDEPENDENT_STORED_AGGREGATE','checks':nchecks,'output_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'independent_raw_replay':False,'limits':'Only stored count/ratio/censor conservation and prior source method review; no separate raw read or independent market test.'},sort_keys=True,indent=2))
