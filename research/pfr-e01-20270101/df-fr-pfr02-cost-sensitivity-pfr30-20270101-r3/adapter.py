"""PFR30 fixed-decision sensitivity bridge, separately bound and local-only.
The core pin is supplied after its final author revision and independent cold.
No source request, service control, or data access on module import.
"""
from pathlib import Path
import hashlib,types,sys,re,json,os
HERE=Path(__file__).resolve().parent;H=Path.home()
PFR=H/'df-fr-pfr30-local-aggregate-20270101/projection.py'
PFR_SHA='1f8337d18ef8ff8a64a5a2bae9528724a35f8b9ef49c9ddee4cb468af64bc5a7'
CORE=H/'df-fr-pfr02-cost-sensitivity-20270101-synthetic-r2/cost_sensitivity.py'
CORE_SHA='a9d52a4e287f10aaa3197f56746c26d5ef4dbdc2dd1d4971ea6192d19dbed825'
def need(v):
 if not v:raise ValueError('PFR30_COST_HOLD')
def read_code(p,sha):
 need(p.is_file() and not p.is_symlink() and p.resolve()==p)
 raw=p.read_bytes();need(hashlib.sha256(raw).hexdigest()==sha);return raw.decode()
def one(s,a,b):
 need(s.count(a)==1);return s.replace(a,b,1)
def cost_module():
 raw=read_code(CORE,CORE_SHA)
 # R2 core accepts explicit immutable cohort bounds. No formula patch.
 m=types.ModuleType('pfr30_pinned_cost_core');m.__file__=str(CORE)
 exec(compile(raw,'pinned-pfr30-cost-core','exec'),m.__dict__);return m
def cost_package(report,state,C,R,P,evidence,rows,step):
 # The reused exact PFR30 independent-source report gate ran BEFORE this.
 need(report['status']=='DESCRIPTIVE_COMMON_PREFIX' and report['evidence']==evidence and report['terminal']=='UNKNOWN')
 for k,n in {'witnessed_decisions':30,'mature_intervals':28,'paired_intervals':28,'pending_unscored':2,'unwitnessed_tail':0,'unpaired_mature_tail':0}.items():need(type(report[k]) is int and report[k]==n)
 c=cost_module();report['candidate_descriptive']=C.summarize(state,report)
 fixed=[(x[0],json.loads(x[6])) for x in rows]
 need([i for i,_ in fixed]==list(range(50,80)))
 out=c.evaluate_fixed(fixed,state,report,step,first_origin=50,decision_locks=30)
 need(out['paired_intervals']==28 and out['formal_qualification']=='NOT_EVALUATED' and out['prospective_inference']=='UNKNOWN')
 need(out['cases']['A3']['status']=='UNKNOWN_NO_CAUSALLY_MATCHED_LEVEL1_DEPTH_OR_FILLS_IN_C01' and out['actual_account_fee']=='UNKNOWN')
 out['cases']['A3']['status']='UNKNOWN_NO_CAUSALLY_MATCHED_LEVEL1_DEPTH_OR_FILLS_IN_PFR30'
 cash=out['arms']['cash']
 need(cash['observations']==28 and cash['risky_notional_turnover']==0 and all(v['net_compounded']==0 and v['max_period_end_drawdown']==0 for v in cash['sensitivity'].values()))
 out.update(cohort='DISTINCT_PFR30_COMPLETED_REFERENCE_ONLY',locked_decisions=30,pending_unscored=2,other_cohorts='C01_NOT_COMBINED_C02_NOT_EVALUATED',cash_control='NO_SWITCH_NO_COST_ALL_SCENARIOS',decision_rule='ORIGINAL_FIXED_TARGETS_NEVER_RESELECTED')
 return out
def save_verified(R,path,out):
 # Preserve the exact canonical persisted JSON object. The immutable cost
 # grid is a Python tuple in R2 core, and JSON represents it as an array;
 # comparing a parsed JSON object to the Python object caused a false HOLD
 # after a successful durable save. No change to economics or custody.
 payload=json.dumps(out,allow_nan=False,sort_keys=True)+'\n'
 expected=json.loads(payload)
 R.save(path,payload)
 need(R.private_input(path)==expected)
def build():
 raw=read_code(PFR,PFR_SHA)
 raw=one(raw,"HERE==H/'df-fr-pfr30-local-aggregate-20270101'","HERE==H/'df-fr-pfr02-cost-sensitivity-pfr30-20270101-r3'")
 raw=one(raw,"out=package(r,json.loads(rows[-1][5]),C,R,P,'REFERENCE_ONLY');q.rollback()","out=cost_package(r,json.loads(rows[-1][5]),C,R,P,'REFERENCE_ONLY',rows,module.env['economic']['step']);q.rollback()")
 raw=one(raw,"R.save(HERE/'aggregate.private.json',json.dumps(out,allow_nan=False,sort_keys=True)+'\\n');need(R.private_input(HERE/'aggregate.private.json')==out)","save_verified(R,HERE/'cost-sensitivity.private.json',out)")
 m=types.ModuleType('pinned_pfr30_cost_custody');m.__file__=str(HERE/'custody.py');m.cost_package=cost_package;m.save_verified=save_verified
 exec(compile(raw,'pinned-pfr30-cost-custody','exec'),m.__dict__);return m
def actual():
 need(os.getuid()==1000 and HERE==H/'df-fr-pfr02-cost-sensitivity-pfr30-20270101-r3')
 # Refuse to read even local market records before explicit cold-reviewed core pin.
 cost_module()
 build().actual()
def main():
 fd=os.dup(1);null=os.open(os.devnull,os.O_WRONLY);os.dup2(null,1);os.dup2(null,2);os.close(null)
 status='HOLD_PFR30_COST_SENSITIVITY';rc=1
 try:
  need(sys.argv[1:]==['--actual-pfr30-private-only']);actual();status='PASS_PFR30_PRIVATE_FIXED_DECISION_ONLY';rc=0
 except BaseException:pass
 with os.fdopen(fd,'w') as f:f.write(json.dumps({'status':status,'actual_market_requests':0,'raw_market_values_output':0,'economic_values_output':0,'private_hashes_output':0,'real_orders':0,'qualification':'NOT_EVALUATED'},sort_keys=True)+'\n')
 return rc
if __name__=='__main__':sys.exit(main())
