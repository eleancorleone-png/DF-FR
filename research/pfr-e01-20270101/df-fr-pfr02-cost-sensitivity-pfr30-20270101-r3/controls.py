"""PFR30 synthetic fixture, exact R2 core and actual custody source code."""
import pathlib,tempfile,contextlib,copy,json,inspect,math
import adapter as A
M=A.build();an,C,R,P=M.modules()
from df_fr_shadow_evidence.test_analysis import Fixture,connect,step
from df_fr_shadow_evidence import test_analysis as f
f.FEE=A.cost_module().BASE
raw=inspect.getsource(f.patched_advance);old="s['book'][cid],q=step(s['book'][cid],t,movement);results[cid]=q"
assert raw.count(old)==2
i=raw.rfind(old);raw=raw[:i]+old.replace(";results[cid]=q",";s['book'][cid]['complete']=True;results[cid]=q")+raw[i+len(old):]
ctx={};exec(compile(raw,"<synthetic-fixture>","exec"),f.__dict__,ctx);f.patched_advance=ctx["patched_advance"]
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError,FileExistsError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
with tempfile.TemporaryDirectory(dir=A.HERE) as tmp:
 d=pathlib.Path(tmp);fx=Fixture(d,30)
 before=fx.path.read_bytes()
 with contextlib.closing(connect(fx.path,'ro')) as q:
  q.execute('BEGIN');r=an.analyze_window(q,fx.source,scope=fx.scope,epoch=fx.epoch,marker_bytes=fx.marker,arm_bytes=fx.arm,expected_fee=f.FEE,step=step,terminal='NORMAL_VERIFIED',plan=None)
  rows=q.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i LIMIT 31').fetchall()
  s=json.loads(rows[-1][5]);base=copy.deepcopy(r)
  out=A.cost_package(copy.deepcopy(r),s,C,R,P,'SYNTHETIC_ONLY',rows,step);q.rollback()
 ck(fx.path.read_bytes()==before)
 ck(out['cohort']=='DISTINCT_PFR30_COMPLETED_REFERENCE_ONLY' and out['paired_intervals']==28 and out['pending_unscored']==2)
 ck(out['other_cohorts']=='C01_NOT_COMBINED_C02_NOT_EVALUATED')
 ck(out['decision_rule']=='ORIGINAL_FIXED_TARGETS_NEVER_RESELECTED')
 ck(out['cases']['A3']['rate_bps'] is None and out['actual_account_fee']=='UNKNOWN')
 for a in ('adaptive','fixed','static','random','cash'):
  x=out['arms'][a];y=base['arms'][a];ck(x['observations']==28)
  ck(math.isclose(x['sensitivity']['50']['net_compounded'],y['net_compounded'],abs_tol=2e-12,rel_tol=2e-10))
  ck(math.isclose(x['sensitivity']['50']['max_period_end_drawdown'],y['max_period_end_drawdown'],abs_tol=2e-12,rel_tol=2e-10))
  ck(x['original_l1_turnover']==y['turnover_l1_sum'])
  ck(all(x['sensitivity'][str(i)]['net_compounded']>=x['sensitivity'][str(j)]['net_compounded']-1e-14 for i,j in zip((0,10,25,50),(10,25,50,100))))
 ck(out['cash_control']=='NO_SWITCH_NO_COST_ALL_SCENARIOS')
 ck(out['arms']['cash']['risky_notional_turnover']==0 and all(v['net_compounded']==0 for v in out['arms']['cash']['sensitivity'].values()))
 bad=copy.deepcopy(r);bad['paired_intervals']=27;reject(lambda:A.cost_package(bad,s,C,R,P,'SYNTHETIC_ONLY',rows,step))
 reject(lambda:A.cost_package(copy.deepcopy(r),s,C,R,P,'SYNTHETIC_ONLY',rows[:-1],step))
 reject(lambda:A.cost_package(copy.deepcopy(r),s,C,R,P,'REFERENCE_ONLY',rows,step))
 # Directed JSON tuple false-HOLD reproduction on this exact synthetic
 # cost core output and corrected durable canonical readback.
 ck(type(out['bps_risky_notional_grid']) is tuple)
 canon=json.loads(json.dumps(out,allow_nan=False,sort_keys=True))
 ck(type(canon['bps_risky_notional_grid']) is list and canon!=out)
 path=d/'synthetic-cost.private.json';A.save_verified(R,path,out)
 ck(R.private_input(path)==canon and R.private_input(path)!=out)
 reject(lambda:A.save_verified(R,path,out))
 ck(R.private_input(path)==canon)
 ck(not (A.HERE/'cost-sensitivity.private.json').exists())
print(json.dumps({'status':'PASS_PFR30_COST_SYNTHETIC_ONLY','checks':n,'actual_reads':0,'actual_runs':0,'new_requests':0,'economic_values_output':0,'real_orders':0},sort_keys=True))
