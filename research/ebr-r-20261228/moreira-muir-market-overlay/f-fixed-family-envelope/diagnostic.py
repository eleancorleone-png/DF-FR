#!/usr/bin/env python3
"""Post-outcome diagnostic only: fixed candidate opportunity envelope, no new selection."""
import argparse,hashlib,importlib.util,json,math,statistics,sys,time
from pathlib import Path

REF="4cb6b701b8fb119ad1b817524f1e3f516626335e22695faca3ab7ae4065b36bf"
AGG="50f05fea27987d4dfdf057acb1845276a5cb5362ca92b4e04056b490dc5fbaa4"
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,reason):
 if not ok:raise ValueError(reason)
def load_module(path):
 require(sha(path.read_bytes())==REF,"REFERENCE_PIN")
 spec=importlib.util.spec_from_file_location("fixed_mm_transfer",path)
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def summary(values,base,market):
 valid=[v for v in values if v is not None]
 require(base is not None and market is not None and valid,"UNDEFINED_COMPARATOR")
 require(all(math.isfinite(v) for v in valid),"NONFINITE")
 high=max(valid);low=min(valid)
 return {"valid_count":len(valid),"max":high,"min":low,"median":statistics.median(valid),"A_cap":base,"market":market,
 "A_cap_rank_desc_competition":1+sum(v>base for v in valid),"A_cap_tie_count":sum(v==base for v in valid),
 "gap_best_minus_A_cap":high-base,"strictly_above_A_cap":sum(v>base for v in valid),"strictly_above_market":sum(v>market for v in valid),
 "best_tie_count":sum(v==high for v in valid)}
def run(m,monthly,daily,observed):
 require(len(m.FAMILY)==39 and len(m.TRAIN)==444 and len(m.EVAL)==240,"FAMILY_SAMPLE")
 var={t:m.rv(daily[t]) for t in range(m.LO,m.TRAIN[-1]+1)}
 dev=m.training({t:monthly[t] for t in m.TRAIN},var)
 require(len(dev)==39,"FAMILY_COUNT")
 var.update({t:m.rv(daily[t]) for t in range(m.EVAL[0],m.EVAL[-1])})
 em={t:monthly[t] for t in m.EVAL}
 paths={k:m.evaluate(k,dev,em,var) for k in m.FAMILY}
 market=m.evaluate(None,dev,em,var,"market")
 out={}
 for bp in m.COSTS:
  ms={k:m.metrics(g,w,bp) for k,(g,w) in paths.items()}
  ma=m.metrics(*market,bp);aa=ms[m.AUTHOR]
  gross_mean=summary([x["mean_annualized_percent"] for x in ms.values()],aa["mean_annualized_percent"],ma["mean_annualized_percent"])
  sharpe=summary([x["sharpe_annualized"] for x in ms.values()],aa["sharpe_annualized"],ma["sharpe_annualized"])
  best_mean={k for k,x in ms.items() if x["mean_annualized_percent"]==gross_mean["max"]}
  best_sharpe={k for k,x in ms.items() if x["sharpe_annualized"]==sharpe["max"]}
  actual=observed["aggregate_seed_mean_metrics"]
  for field in ("mean_annualized_percent","vol_annualized_percent","sharpe_annualized","mean_exposure","target_l1_sum"):
   require(math.isclose(aa[field],actual["A_cap"][str(bp)][field],abs_tol=1e-12,rel_tol=1e-12),"AUTHOR_READBACK_MISMATCH")
   require(math.isclose(ma[field],actual["market"][str(bp)][field],abs_tol=1e-12,rel_tol=1e-12),"MARKET_READBACK_MISMATCH")
  out[str(bp)]={"net_mean_annualized_percent":gross_mean,"net_sharpe_annualized":sharpe,
    "best_mean_and_best_sharpe_sets_intersect":bool(best_mean&best_sharpe),
    "strictly_above_A_cap_on_both":sum(x["mean_annualized_percent"]>aa["mean_annualized_percent"] and x["sharpe_annualized"] is not None and x["sharpe_annualized"]>aa["sharpe_annualized"] for x in ms.values()),
    "strictly_above_market_on_both":sum(x["mean_annualized_percent"]>ma["mean_annualized_percent"] and x["sharpe_annualized"] is not None and x["sharpe_annualized"]>ma["sharpe_annualized"] for x in ms.values()),
    "observed_seed_mean":{a:{k:actual[a][str(bp)][k] for k in ("mean_annualized_percent","vol_annualized_percent","sharpe_annualized")} for a in ("C_prime","D","E")}}
 return {"status":"POSTHOC_FIXED_FAMILY_DESCRIPTIVE_ONLY","all_candidates":len(paths),"valid_development_behaviors":len(set(x["hash"] for x in dev.values())),"training_months":len(m.TRAIN),"evaluation_months":len(m.EVAL),"candidate_cost_evaluations":len(paths)*len(m.COSTS),"author_market_aggregate_readback_checks":len(m.COSTS)*10,"cost_results":out,"nominations_rerun":False,"bootstrap_rerun":False,"hindsight_monthly_switching":False,"winning_identity_disclosed":False,"no_new_candidates":True,"true_risk_match":False,"oos":False,"actual_cost":"UNKNOWN","historical_first_availability":"UNKNOWN","real_execution":False}
def main():
 p=argparse.ArgumentParser(allow_abbrev=False)
 for k in ("reference","observed","monthly","daily"):p.add_argument("--"+k,type=Path,required=True)
 a=p.parse_args()
 try:
  require(sha(a.observed.read_bytes())==AGG,"OBSERVED_AGGREGATE_PIN")
  observed=json.loads(a.observed.read_bytes());m=load_module(a.reference)
  mo,mp=m.load(a.monthly,m.MONTHLY,False);da,dp=m.load(a.daily,m.DAILY,True)
  result=run(m,mo,da,observed)
  require(sha(a.monthly.read_bytes())==m.MONTHLY and sha(a.daily.read_bytes())==m.DAILY,"SOURCE_CHANGED")
  result["sources"]={"monthly":mp,"daily":dp};result["reference_sha256"]=REF;result["observed_aggregate_sha256"]=AGG
  print(json.dumps(result,sort_keys=True,allow_nan=False,separators=(",",":")));return 0
 except (ValueError,OSError,KeyError,TypeError,ArithmeticError,ImportError):
  print('{"status":"HOLD_POSTHOC_DIAGNOSTIC_NO_MORE_ACTION"}');return 2
if __name__=="__main__":raise SystemExit(main())
