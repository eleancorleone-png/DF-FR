"""Scoped candidate coverage read-side only; no execution, no raw input.
The reviewed fixed receipts, not count of task attempts, are the evidence."""
import argparse,copy,hashlib,json,os
from pathlib import Path
COMMON={"source_sha256":"1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f","panel_sha256":"7fa562c804a89a16663177f9e65c65b236012535e5d9f127fedb94a3b9d60ab2","months":60,"risk_sleeves":10,"first_month":202001,"last_month":202412,"cost_bp":25,"cost_unit":"BP_PER_RISK_SLEEVE_DRIFT_L1_FIRST_ENTRY_ONE"}
R2="0.5.14.post3+ura170.1.ebr05.faber1.ket01.sourcebound2"
PAIR=R2+".pair1"
EXPECTED={
"strict":("COMBO_TOP3","candidate",R2,"254b16db0b2ed07520dd5aae075aef2cf8127a2695a9b434223f8ab1947406b6","7de0018db70ea0fff3be307e98d515f124524294e44ac7eeef1802fcd6e50c67","0c1b86f7611a576b2cf72f4f357bc0daa8eb672fd26c17cae824ed0ebe79e5fa"),
"hold5":("COMBO_TOP3_HOLD5","candidate",PAIR,"dd10a742719bf84f3718ee8b254ec8daea949125492b0ff97cb82f05fe1bd188","ba3a0d944633d00dee80c330eccf1ba2ef01b2f55c1eff156633826e7a675475","5b0a9f44463cc2d909d756aba27880c22ac45537726d6d6ffb6128a3417f6722"),
"equal":("EQUAL10_COMPARATOR","comparator",PAIR,"fd5f80824d181cd3b5077f88817214a863d3bd50fd11a42fa78fca7e394c24a3","3fb7ce53b7f6da4400171692d1ab512b9e3695c13da15382beb1922ea8b2fe4f","79db023ee814ff5963bbb6226f156358f622f1df5887d39cb975003fac520cad")}
OLD_REVIEW=r'''{"combined_completed_checks": 349, "db_sha256": "347fad005531955bc7f3e2cc1007c8d6e589ba6e7185b57ba6d2626b489bd66e", "initial_completed_checks": 333, "initial_failure": "Independent reviewer terminal parser expected admit/repeat; actual envelope is first/duplicate.", "initial_mismatches": 0, "initial_status": "HOLD_EXCEPTION", "scope": "Read-only terminal metadata supplement only; no rerun of initial mathematical check, scorer, Worker or admission. Initial HOLD is retained and not overwritten.", "status": "PASS_LIMITED_TERMINAL_SUPPLEMENT", "supplement_checks": 16, "supplement_mismatches": []}
'''.encode()
def need(ok,msg):
 if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def readpin(path,expected):
 need(path.is_file() and not path.is_symlink(),"PATH")
 raw=path.read_bytes();need(sha(raw)==expected,"PIN")
 return json.loads(raw)
def hex64(v):return type(v) is str and len(v)==64 and all(c in "0123456789abcdef" for c in v)
def normalized(k,verified,evidence):
 p=EXPECTED[k];return {"policy":k,"policy_id":p[0],"role":p[1],"version":p[2],"target_file_sha256":p[3],"target_expression_sha256":p[4],"profile_sha256":p[5],"common":dict(COMMON),"verified":verified,"evidence":evidence}
def census(rows):
 seen={}
 for r in rows:
  k=r["policy"];need(k in EXPECTED and k not in seen,"UNKNOWN_OR_DUPLICATE_POLICY")
  need(type(r["verified"]) is bool,"VERIFIED_BOOL")
  template=normalized(k,r["verified"],r["evidence"])
  need(r==template,"CANDIDATE_ROLE_OR_COMMON_IDENTITY")
  if r["verified"]:
   need(type(r["evidence"]) is dict and all(hex64(r["evidence"].get(f)) for f in ("spec_sha256","receipt_sha256","result_sha256","independent_evidence_sha256")),"UNBOUND_VERIFICATION")
  seen[k]=r
 # Unique specs and receipts only among independently confirmed distinct offers.
 valid=[r for r in seen.values() if r["verified"]]
 for f in ("spec_sha256","receipt_sha256"):
  need(len({r["evidence"][f] for r in valid})==len(valid),"DUPLICATE_EVIDENCE")
 return {"declared_offers":3,"roles":{"candidate":2,"comparator":1},"verified_cross_version":len(valid),"verified_pair1":sum(r["version"]==PAIR for r in valid),"verified_old_r2":sum(r["version"]==R2 for r in valid),"unknown_policies":[k for k in EXPECTED if k not in seen or not seen[k]["verified"]],"new_independent_financial_observations":0,"economic_qualification":"UNKNOWN_NOT_ASSESSED","offers":[seen.get(k,normalized(k,False,None)) for k in EXPECTED]}
def controls():
 def fake(k):
  idx=list(EXPECTED).index(k)+1
  return normalized(k,True,{"spec_sha256":str(idx)*64,"receipt_sha256":str(idx+3)*64,"result_sha256":str(idx+6)*64,"independent_evidence_sha256":"a"*64})
 rows=[fake(k) for k in EXPECTED];checks=[]
 def ck(k,ok):need(ok,k);checks.append(k)
 def refusal(k,rr):
  try:census(rr)
  except ValueError:checks.append(k);return
  raise ValueError(k+"_ACCEPTED")
 ck("THREE_DISTINCT",census(rows)["verified_cross_version"]==3 and census(rows)["verified_pair1"]==2)
 c=copy.deepcopy(rows);c[1]["common"]["cost_bp"]=10;refusal("WRONG_COST_REFUSED",c)
 c=copy.deepcopy(rows);c[1]["common"]["panel_sha256"]="0"*64;refusal("WRONG_PANEL_REFUSED",c)
 c=copy.deepcopy(rows);c[1]["common"]["source_sha256"]="0"*64;refusal("WRONG_SOURCE_REFUSED",c)
 c=copy.deepcopy(rows);c[1]["common"]["cost_unit"]="CASH_INCLUSIVE";refusal("WRONG_UNIT_REFUSED",c)
 c=copy.deepcopy(rows);c[1]["common"]["months"]=59;refusal("WRONG_WINDOW_REFUSED",c)
 refusal("DUPLICATE_POLICY_REFUSED",[rows[0],rows[0],rows[2]])
 c=copy.deepcopy(rows);c[1]["evidence"]["receipt_sha256"]=c[0]["evidence"]["receipt_sha256"];refusal("DUPLICATE_RECEIPT_REFUSED",c)
 c=copy.deepcopy(rows);c[1]["role"]="comparator";refusal("WRONG_ROLE_REFUSED",c)
 c=copy.deepcopy(rows);c[1]["target_expression_sha256"]="0"*64;refusal("WRONG_TARGET_REFUSED",c)
 ck("MISSING_UNKNOWN",census([rows[0],rows[2]])["unknown_policies"]==["hold5"])
 c=copy.deepcopy(rows);c[1]["verified"]=False;ck("UNVERIFIED_UNKNOWN",census(c)["verified_cross_version"]==2 and census(c)["unknown_policies"]==["hold5"])
 c=copy.deepcopy(rows);c[1]["evidence"].pop("independent_evidence_sha256");refusal("SELF_REPORT_WITHOUT_REVIEW_REFUSED",c)
 return checks
def load_actual(old,pair):
 o=readpin(old/"receipt.json","66f3f5025edc7d600605134494a6ebb6f0dddf395cc204a30a971aa72f581c76")
 need(hashlib.sha1(b"blob "+str(len(OLD_REVIEW)).encode()+b"\0"+OLD_REVIEW).hexdigest()=="24604c7bea7781187746a5ebf125f6bdb7ec1c18","OLD_INDEPENDENT_BLOB")
 rev=json.loads(OLD_REVIEW);need(rev["db_sha256"]==o["private_db_sha256"] and rev["status"]=="PASS_LIMITED_TERMINAL_SUPPLEMENT" and rev["initial_mismatches"]==0 and rev["supplement_mismatches"]==[] and rev["combined_completed_checks"]==349,"OLD_INDEPENDENT_REVIEW")
 p=o["profile"];need(o["version"]==R2 and p["source_sha256"]==COMMON["source_sha256"] and p["panel_sha256"]==COMMON["panel_sha256"] and p["cost_bp"]==25 and p["risk_sleeves"]==10 and p["evaluation_months"]==60 and p["cost_unit"]==COMMON["cost_unit"] and p["first_month"]==202001 and p["last_month"]==202412,"OLD_COMMON")
 need(p["policy_id"]==EXPECTED["strict"][0] and p["target_file_sha256"]==EXPECTED["strict"][3] and p["target_expression_sha256"]==EXPECTED["strict"][4] and sha(canonical(p))==EXPECTED["strict"][5],"OLD_PROFILE")
 need(o["status"]=="PASS_SCOPED_SOURCE_BOUND_WORKER_ENGINEERING" and o["old_exact_numeric_metrics"] is True and o["actual_worker_runs"]==1 and o["new_scientific_results"]==0 and o["real_orders"]==0,"OLD_SCOPE")
 rows=[normalized("strict",True,{"spec_sha256":o["spec_sha256"],"receipt_sha256":o["receipt_sha256"],"result_sha256":o["result_sha256"],"independent_evidence_sha256":sha(OLD_REVIEW)})]
 l=readpin(pair/"pre-main-lock.json","e01d22ed3296608a2a963e93bc7def67cb6f1a9e94b68eb4f2e900a409a3c312")
 a=readpin(pair/"admission.json","c35e52ec96a99453cc4bc39b66a9ef50d26f29e8fa4a0d3af1998d05107b69db")
 x=readpin(pair/"receipt.json","f630d49aacd33133c398fbadcaec66282ec2dcaad03f18b07eb9e7759d357b95")
 w=readpin(pair/"worker.stdout","577c45aec7c7207819cb8dd70e6fa17b3af09f1d52aaae6a19102aea4cad5757")
 need(l["common_cost_bp"]==25 and l["common_months"]==60 and l["common_panel_sha256"]==COMMON["panel_sha256"] and l["strict_worker_runs"]==0 and l["new_financial_science"] is False,"NEW_COMMON")
 need(a["lock_sha256"]==x["lock_sha256"]=="e01d22ed3296608a2a963e93bc7def67cb6f1a9e94b68eb4f2e900a409a3c312","LOCK")
 need(x["version"]==PAIR and x["actual_worker_runs"]==w["attempted"]==2 and x["strict_worker_runs"]==x["new_scientific_results"]==x["real_orders"]==w["real_market_requests"]==w["real_orders"]==0 and x["task_counts"]==[2,2,2,0],"ACTUAL_SCOPE")
 for arr in (l["candidates"],a["admissions"],x["results"]):need([r["policy"] for r in arr]==["hold5","equal"],"POLICY_ORDER")
 need(len(w["outcomes"])==2 and len({u["task_key"] for u in w["outcomes"]})==2,"OUTCOMES")
 outs={v["task_key"]:v for v in w["outcomes"]}
 for c,d,b in zip(l["candidates"],a["admissions"],x["results"]):
  k=c["policy"];p=EXPECTED[k]
  need(c["target_file_sha256"]==p[3] and c["target_expression_sha256"]==p[4] and c["profile_sha256"]==b["profile_sha256"]==p[5],"NEW_TARGET_PROFILE")
  first,dup=d["first"],d["duplicate"];u=outs[b["task_key"]]
  need(c["spec_sha256"]==b["spec_sha256"]==first["spec_sha256"]==dup["spec_sha256"] and first["task_key"]==dup["task_key"]==b["task_key"] and first["status"]=="ADMITTED" and dup["status"]=="ALREADY_ADMITTED","ADMISSION")
  need(u["status"]=="COMMITTED" and u["generation"]==1 and u["result_sha256"]==b["result_sha256"] and b["old_exact_numeric_metrics"] is True and b["max_absolute_prior_metric_difference"]==0,"RESULT")
  asset=("URA-EBR-R-FABER-INDUSTRY10-HOLD5-20261228-1","fa41338b081001d073ced9f26c3f21aac8699087838dc32fe831376d68f896eb") if k=="hold5" else ("URA-EBR-R-FABER-INDUSTRY10-ROTATION-20261228-1","4ea7c81720a14b4f4f2ec0085b1f2e32abd1c3da6acb2f59390ff022a8db7a70")
  reconstructed={**o["profile"],"target_file_sha256":p[3],"target_expression_sha256":p[4],"asset_id":asset[0],"asset_content_hash":asset[1],"policy_id":p[0]}
  need(sha(canonical(reconstructed))==p[5],"COMMON_PROFILE_RECONSTRUCTION")
  rows.append(normalized(k,False,{"spec_sha256":b["spec_sha256"],"receipt_sha256":b["receipt_sha256"],"result_sha256":b["result_sha256"]}))
 return rows,x

def main():
 ap=argparse.ArgumentParser()
 for k in ("old","pair","cold","out"):ap.add_argument("--"+k,type=Path,required=True)
 a=ap.parse_args()
 checks=controls();rows,x=load_actual(a.old,a.pair)
 h="6799d6ba3a31e54143f0c76d8131de8307ac1a407cce722fdb8b0e9cc3c868f3"
 cold=readpin(a.cold,h);r=cold["review"];f=cold["fixed"]
 need(cold["status"]=="PASS_SCOPED_INDEPENDENT_READ_ONLY_PAIR1_REVIEW" and cold["scope"]=="EXPOSED_HISTORICAL_ENGINEERING_PARITY_ONLY" and cold["pre_run_commit"]=="7bd3fa4fcdb40419f81b227f92b4a26d16dd2f5d" and f["source_receipt_sha256"]=="f630d49aacd33133c398fbadcaec66282ec2dcaad03f18b07eb9e7759d357b95" and f["db_sha256"]==x["private_db_sha256"],"COLD_IDENTITY")
 need(r["initial_checks"]==37 and r["initial_failed_checker_assertions"]==6 and r["initial_metric_checks"]==16 and r["initial_metric_differences"]==r["supplement_failures"]==r["strict_pair1_tasks"]==r["new_financial_results"]==0 and r["supplement_checks"]==9 and r["database_unchanged"] is True and r["integrity"]=="ok" and r["counts"]==[2,2,2,0] and r["generation1_committed_claims"]==2 and r["raw_panel_targets_read"] is False,"COLD_RESULT")
 need(f["version"]==PAIR and f["panel_sha256"]==COMMON["panel_sha256"] and f["months"]==60 and f["cost_bp"]==25 and set(f["policies"])=={"hold5","equal"},"COLD_COMMON")
 for row in rows[1:]:
  cr=f["policies"][row["policy"]];ev=row["evidence"]
  need(cr["profile_sha256"]==row["profile_sha256"] and cr["receipt_sha256"]==ev["receipt_sha256"] and cr["result_sha256"]==ev["result_sha256"] and cr["old_metrics_exact"]==8,"COLD_POLICY")
  ev["independent_evidence_sha256"]=h;row["verified"]=True
 result=census(rows)
 need(result["verified_cross_version"]==3 and result["verified_pair1"]==2 and result["unknown_policies"]==[],"ACTUAL_COVERAGE")
 result.update({"status":"PASS_SCOPED_READ_SIDE_COVERAGE","common":COMMON,"synthetic_checks":checks,"synthetic_check_count":len(checks),"old_independent_review_commit":"d7cb7a53690f35e230f3b557fe79162d7ddbef69","old_independent_review_blob":"24604c7bea7781187746a5ebf125f6bdb7ec1c18","new_independent_review_sha256":h,"new_author_commit":"e1adb5046130f5d0be8ba7dfdf486f9d1bda3c11","new_independent_checker_correction":r["checker_correction"],"new_initial_checker_failed_assertions":6,"new_supplement_failures":0,"old_checker_correction":json.loads(OLD_REVIEW)["initial_failure"],"scope":"Three declared fixed exposed-history engineering offers across two versions; comparator separate; no broad strategy search, independent finance, scoring, market inputs, worker execution, or qualification."})
 os.umask(0o077);raw=canonical(result)
 with a.out.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 need(a.out.read_bytes()==raw,"OUTPUT_READBACK")
 print(json.dumps({"status":result["status"],"verified_cross_version":3,"verified_pair1":2,"synthetic_checks":len(checks),"receipt_sha256":sha(raw)}))
if __name__=="__main__":main()

