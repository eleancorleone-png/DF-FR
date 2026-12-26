"""Use current public rule evidence only as declared counterfactual; fail closed on unproved historical applicability.
No account lookup, no venue orders; source official docs + fixed prior project receipt.
"""
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime,timezone
import json,hashlib,importlib.util
P=Path(__file__).resolve().parent
RULE=dict(venue="HYPERLIQUID_PERP",symbols=["BTC","ETH"],source_fee="https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees",source_funding="https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding",source_project_ref="c688f2c71b377e07c7efc09f0c78aa8193e94153",evidence_asof_date="2026-12-26",historically_effective_from=None,historically_effective_to=None,base_taker_rate="0.00045",settlement_reference="ORACLE",observed_reference_proxy="STRICTLY_PRIOR_SOURCE_INDEX",historical_rule_verified=False)
def resolve(venue,instrument,t,purpose):
 if venue!=RULE["venue"] or instrument not in RULE["symbols"]:return dict(status="OUT_OF_SCOPE",fee=None)
 if not isinstance(t,int):return dict(status="INVALID_TIME",fee=None)
 if purpose=="HISTORICAL_EFFECTIVE_VERIFIED":
  if not RULE["historical_rule_verified"] or RULE["historically_effective_from"] is None or RULE["historically_effective_to"] is None:
   return dict(status="HISTORICAL_RULE_APPLICABILITY_UNKNOWN",fee=None)
  raise AssertionError("no qualified historical rule exists in this evidence")
 if purpose!="L1_DECLARED_CURRENT_COUNTERFACTUAL":return dict(status="PURPOSE_UNSUPPORTED",fee=None)
 return dict(status="CURRENT_RULE_COUNTERFACTUAL_ONLY",fee=RULE["base_taker_rate"],funding_reference=RULE["settlement_reference"],proxy=RULE["observed_reference_proxy"],qualified=False)
def main():
 r=(P/"native-week-strategy-inputs-private.json").read_bytes();assert hashlib.sha256(r).hexdigest()=="9bc95d2e082df40dcfd9f26d31ae32132a78063dc1bf029b06cc8cbf45b80f7d";d=json.loads(r);events=[x["decision_ns"] for x in d["books"]]+[x["time_ns"] for x in d["rates"]]
 assert len(events)==336
 historical=[resolve("HYPERLIQUID_PERP","BTC",t,"HISTORICAL_EFFECTIVE_VERIFIED") for t in events];assert all(x["status"]=="HISTORICAL_RULE_APPLICABILITY_UNKNOWN" and x["fee"] is None for x in historical)
 counter=[resolve("HYPERLIQUID_PERP","BTC",t,"L1_DECLARED_CURRENT_COUNTERFACTUAL") for t in events];assert all(x["fee"]=="0.00045" and not x["qualified"] for x in counter)
 assert resolve("BINANCE_USDM","BTC",events[0],"L1_DECLARED_CURRENT_COUNTERFACTUAL")["status"]=="OUT_OF_SCOPE"
 assert resolve("HYPERLIQUID_PERP","INVALID",events[0],"L1_DECLARED_CURRENT_COUNTERFACTUAL")["status"]=="OUT_OF_SCOPE"
 assert resolve("HYPERLIQUID_PERP","BTC","not-time","L1_DECLARED_CURRENT_COUNTERFACTUAL")["status"]=="INVALID_TIME"
 assert resolve("HYPERLIQUID_PERP","BTC",events[0],"UNSPECIFIED")["status"]=="PURPOSE_UNSUPPORTED"
 # Historical branch never invokes native engine; explicit hypothesis branch binds actual fee into unchanged native day research.
 src=P/"native-day-strategy-research.py";spec=importlib.util.spec_from_file_location("prior_native_day",src);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 m.FEE=D(counter[0]["fee"]);res=m.run("trend",D(1000));m.audit(res)
 baseline=json.loads((P/"native-day-strategy-first-private.json").read_bytes());orig=next(x for x in baseline["rows"] if x["policy"]=="trend" and x["cap"]=="1000");assert res==orig
 print(json.dumps(dict(status="L1_ACTUAL_EFFECTIVE_TIME_RULE_BOUNDARY",historical_resolution_unknown=len(historical),counterfactual_resolutions=len(counter),negative_controls=4,historical_native_calls=0,counterfactual_native_calls=1,actual_native_path_equal_to_prior=True,rule_evidence=RULE,raw_rows_public=0,real_orders=0,scope="No historic effective fee interval was found in current public rule documents. Strict historical mode cannot activate and makes no native call; explicitly declared current-rule hypothetical research runs exact prior native path. This is not a historical fee certification, strategy eligibility or trading."),sort_keys=True,indent=2))
if __name__=="__main__":main()
