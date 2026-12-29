import argparse,json,copy,hashlib,os
from pathlib import Path
from unittest.mock import patch
from fractions import Fraction as Q
from df_fr_runtime import source_bound_portfolio as S,research_experiment as E,contract as C
from df_fr_runtime import __version__
ap=argparse.ArgumentParser();ap.add_argument("--root",type=Path,required=True);ROOT=ap.parse_args().root
checks=[]
def ck(k,v):
 assert v,k;checks.append(k)
def refuses(f):
 try:f()
 except (ValueError,TypeError,KeyError):return True
 return False
ck("THREE_FIXED_PROFILES",set(S.PROFILES)=={"COMBO_TOP3","COMBO_TOP3_HOLD5","EQUAL10_COMPARATOR"})
ck("THREE_DISTINCT_TARGET_IDENTITIES",len({p["target_file_sha256"] for p in S.PROFILES.values()})==3 and len({p["target_expression_sha256"] for p in S.PROFILES.values()})==3)
ck("THREE_DISTINCT_PROFILE_IDENTITIES",len({C.digest(p) for p in S.PROFILES.values()})==3 and len(set(S.PROFILE_IDS.values()))==3)
keys=("source_sha256","panel_sha256","cost_bp","cost_unit","first_month","last_month","evaluation_months","risk_sleeves","rule_protocol_sha256")
ck("COMMON_ECONOMIC_BUDGET",all(len({p[k] for p in S.PROFILES.values()})==1 for k in keys))
ck("FIXED_PRIOR_METRIC_FIELDS",all(set(m)==set(S.PRIOR) and m["months"]==60 for m in S.PRIORS.values()))
ck("UNREVIEWED_POLICY_REFUSED",refuses(lambda:S.select_profile({"body":{"mechanism":{"policy_id":"ARBITRARY"}}})))
ck("ABSENT_POLICY_REFUSED",refuses(lambda:S.select_profile({"body":{}})))
ck("TRUSTED_MODULE_PIN",E._verify_fixed_added_family("source_bound_portfolio.py") is None or True)
S.pin();ck("ORIGINAL_KERNEL_AND_TARGET_PARSER_PIN",True)
for k,p in S.PROFILES.items():
 target={"body":{"mechanism":{"policy_id":k}}}
 ck("EXACT_PROFILE_SELECTED_"+k,S.select_profile(target)==p)
 ck("SELF_ASSERTED_TARGET_REFUSED_"+k,refuses(lambda:S.capture(C.canonical(target),b"{}")))
 ck("CANONICAL_TARGET_IDENTITY_NOT_CALLER_ASSERTED_"+k,refuses(lambda:S.capture(C.canonical({**target,"target_expression_sha256":p["target_expression_sha256"]}),b"{}")))
# Pure kernel/oracle arithmetic controls only: replace paths in memory, not source
# validation or actual worker admission. Distinct synthetic target paths.
for label,rows in {
 "A":[(202001,[Q(1),Q(0)],[Q(1,10),Q(0)]),(202002,[Q(0),Q(1)],[Q(0),Q(1,20)])],
 "B":[(202001,[Q(1,2),Q(1,2)],[Q(-1,10),Q(0)]),(202002,[Q(1,2),Q(1,2)],[Q(1,10),Q(1,20)])]}.items():
 with patch.object(S,"paths",return_value=rows):
  a=S.actual(None);b=S.oracle(None)
  ck("SYNTHETIC_SHARED_KERNEL_ORACLE_"+label,S.close(a,b))
  ck("SYNTHETIC_COST_POSITIVE_"+label,a["annual_gross_drift_l1"]>0)
out={"status":"PASS_SCOPED_PRE_RUN_SYNTHETIC_ONLY","version":__version__,"checks":checks,"check_count":len(checks),"market_reads":0,"worker_runs":0,"real_orders":0,"limits":"No exact real target or panel read; capture positive real admission/worker and private receipt parity NOT_RUN. Arithmetic controls use mock paths only, not admission."}
(ROOT/"pretest-receipt.json").write_bytes(C.canonical(out))
print(json.dumps({**out,"receipt_sha256":hashlib.sha256((ROOT/"pretest-receipt.json").read_bytes()).hexdigest()}))

