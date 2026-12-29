"""Fixed local historical engineering bridge to existing portfolio-step arithmetic.
No candidate search, no real trading, no network, no new market acquisition.
Not a quantity/fill ledger or worker integration.
"""
import os,sys,stat,math,json,hashlib,importlib.util,datetime
from pathlib import Path
from fractions import Fraction as F
ROOT=Path('/home/northstarlab')
SRC=ROOT/'df-fr-fkd-btc-sampling-local-20261229-private/sampling.py'
KERNEL=ROOT/'df-fr-ket-monthly-declared-profile-20261229-private/prepared-r5/actual-run/venv/lib/python3.12/site-packages/df_fr_runtime/faber_kernel.py'
INPUT=ROOT/'df-fr-fkd-btc-1h-202003-202212-private'
DEST=ROOT/'df-fr-binance-shadow-local-preflight-20261229-private'
def load(path,sha,name):
 assert path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==sha
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def emit(o):
 print(json.dumps(o,sort_keys=True,allow_nan=False))
def main():
 os.umask(0o077);sys.dont_write_bytecode=True
 assert DEST.is_dir() and not DEST.is_symlink() and stat.S_IMODE(DEST.stat().st_mode)==0o700
 dst=DEST/'private-reference-weight-ledger.json';assert not dst.exists()
 parser=load(SRC,'63d6ee1576c6c6efc517ad3e3a9b84ea379f0b4bcaecf8b957689a0c022682ec','known_parser')
 kernel=load(KERNEL,'8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697','known_portfolio_kernel')
 t=lambda mo:int(datetime.datetime(2020,mo,1,tzinfo=datetime.timezone.utc).timestamp())*1000
 hourly,coarse,_=parser.read_input(INPUT,(t(3),t(4)))
 segments,_=parser.segments(hourly,coarse,(t(3),t(4)))
 # Fixed target schedule, no optimization and no economic score.
 segment=next(z for z in segments if len(z)>=7)
 weights=[F(0),F(1,4),F(1,4),F(0)]
 prev=[0.,1.];prev_q=[F(0),F(1)];fee=F(25,10000);rows=[];checks=0
 for j,risk in zip(range(2,6),weights):
  opened,_,bar=segment[j];nxt,_,next_bar=segment[j+1];prior,_,_=segment[j-2]
  assert opened-prior==2*parser.BUCKET and nxt-opened==parser.BUCKET
  assert prior+parser.BUCKET<opened
  check=(prior+parser.BUCKET,opened,nxt)
  r=next_bar[0]/bar[0]-1;w=[risk,1-risk];ret=[r,F(0)]
  # Existing kernel produces relative wealth/weight accounting, NOT venue fills.
  net,turn,drift=kernel.step([float(v) for v in w],prev,[float(v) for v in ret],float(fee))
  # Independent exact rational state oracle.
  gross=sum(a*b for a,b in zip(w,ret));expected_turn=sum(abs(a-b) for a,b in zip(w,prev_q))
  exact_net=(1-fee*expected_turn)*(1+gross)-1
  exact_drift=[a*(1+b)/(1+gross) for a,b in zip(w,ret)]
  for actual,expected in [(net,exact_net),(turn,expected_turn),*zip(drift,exact_drift)]:
   assert math.isfinite(actual) and math.isclose(actual,float(expected),rel_tol=1e-11,abs_tol=1e-11);checks+=1
  assert min(drift)>=0 and abs(sum(drift)-1)<1e-12 and 0<=turn<=2;checks+=1
  prev=drift;prev_q=exact_drift
  rows.append({'reference_only_clock_ms':check,'target_weights':[str(v) for v in w],'reference_return':str(r),'net_weight_return':net,'gross_l1_weight_change':turn,'next_weights':drift})
 assert len(rows)==4 and checks==20
 obj={'schema':'DF-FR.BINANCE.VISION.LOCAL.REFERENCE.WEIGHT.TECHNICAL.v1','scope':'PREVIOUSLY_EXPOSED_HISTORICAL_REFERENCE_ONLY_NOT_EXECUTION','instrument':'BTCUSDT','event_timestamps_not_availability':True,'historical_first_availability':'UNKNOWN','pricing':'4h complete UTC bucket opening reference; no fill evidence','cost':'hypothetical 25bp per gross weight L1 including artificial cash; not exchange commission','target_design':'FIXED_NON_DATA_DEPENDENT_TECHNICAL_TARGETS_ONLY','rows':rows,'decision_eligible':False,'formal_qualification':'NOT_EVALUATED','independent_financial_evidence':'NOT_ESTABLISHED','real_orders':0,'virtual_fills_claimed':False}
 with dst.open('x') as f:json.dump(obj,f,allow_nan=False,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 assert stat.S_IMODE(dst.stat().st_mode)==0o600
 local=json.loads(dst.read_bytes());assert local==json.loads(json.dumps(obj)) and len(local['rows'])==4
 emit({'status':'PASS_REAL_HISTORICAL_SOURCE_TO_EXISTING_REFERENCE_WEIGHT_KERNEL_ONLY','fixed_reference_intervals':4,'exact_rational_checks':checks,'private_readback_pass':True,'actual_virtual_order_fill_ledger':'NOT_ENABLED','live_shadow':'NOT_ENABLED','economic_values_output':0,'derived_hashes_output':0,'new_market_requests':0,'real_orders':0,'decision_eligible':False,'formal_qualification':'NOT_EVALUATED'})
if __name__=='__main__':
 try:main()
 except Exception:emit({'status':'HOLD_LOCAL_REFERENCE_WEIGHT_BRIDGE','economic_values_output':0,'derived_hashes_output':0,'new_market_requests':0,'real_orders':0});raise SystemExit(1) from None
