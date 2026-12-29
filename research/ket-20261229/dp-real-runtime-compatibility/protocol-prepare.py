"""Pre-fix a limited engineering compatibility protocol. No raw ZIP access."""
import hashlib,json,os,sys
from pathlib import Path
root=Path(sys.argv[1]);os.umask(0o077);root.mkdir(mode=0o700,exist_ok=False)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
source={"url":"https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/ftp_202412/Portfolios_Formed_on_D-P_CSV.zip",
"raw_zip_sha256":"5aaaa49c29d5196672e6cac044b87d8116e00e6477e95d662bd157012a94068d","raw_zip_bytes":198099,
"prior_research_commit":"c4d83074f4c833c64591fd2b755a4ef2ced38bac",
"prior_protocol_sha256":"d5073674134b8a14afbdb485cda04e8d4cf2b036333af687d2b56a7c73cb31a4",
"prior_capture_receipt_sha256":"7c03243ea327efefe13086f89fdcdf219023dcab588588c86f42818dd7cbe830",
"prior_trial_parser_sha256":"e7edc55e16f53fcae7cfbf8626c6f7f68d4d8e521b3c930389ec69e4642de938",
"license_reference_statement":"https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/data_library.html ; Kenneth R. French and Eugene F. Fama, academic aggregate summary only, no raw redistribution, no securities data, restricted private processing, no account fee",
"license_reference_hash_type":"prior fixed research review statement identity, NOT a new license authentication",
"section":"Value Weight Returns -- Monthly","risk_sleeves":["ZERO","Q1","Q2","Q3","Q4","Q5"],"cash_sleeve":"SYNTHETIC.CASH_ZERO_PROXY","cash_origin":"explicit engineering zero-return proxy, not source cash, no funding or executable cash claim",
"source_input_unit":"documented monthly percentage return; Decimal x 100 -> exact integer simple return 1e-4; reject non-integral or missing",
"availability":"EXPOSED_HISTORICAL_FIRST_AVAILABILITY_UNKNOWN","source_access":"existing authorized private raw only, no new request; raw values not distributed"}
sourcehash=sha(canon(source));licensehash=sha(canon(source["license_reference_statement"]))
def vec(indices):
 n=len(indices);return [f"1/{n}" if j in indices and n>1 else "1/1" if j in indices else "0/1" for j in range(7)]
grammar=[]
for label,i in (("ZERO",(0,)),("Q1",(1,)),("Q5",(5,)),("EW6",(0,1,2,3,4,5))):
 w=vec(i);grammar.append({"label":label,"weights":w,"mechanism_sha256":sha(canon({"label":label,"weights":w,"source_contract_sha256":sourcehash,"scope":"STATIC_DECLARED_COMPATIBILITY_ONLY"}))})
p={"schema":"DF_FR_R5_DP_EXPOSED_COMPATIBILITY_PROTOCOL_V1","scope":"EXPOSED_PRIVATE_HISTORICAL_ENGINEERING_COMPATIBILITY_ONLY_NO_NEW_SCIENCE",
"research_id":"DP_COMPAT_1952","source_contract":source,"source_contract_sha256":sourcehash,"license_reference_sha256":licensehash,
"source_mode":"EXPOSED_HISTORICAL_REVIEWED","development_months":[195201,195202,195203,195204],"observation_months":[195205,195206,195207],
"date_selection_rule":"earliest four+following three previously exposed DEV1 months; chosen before current parse; not original D/P evaluation window or independent data",
"fee_bp":[0,25],"primary_fee_bp":25,"cost_unit":"BP_PER_GROSS_DRIFT_L1_INCLUDING_CASH","initial_state":"RESET_TO_EXPLICIT_CASH_PER_SEGMENT",
"cost_limit":"First full-risk entry from explicit zero-cash has L1=2, unlike old D/P first-entry=1; hypothetical proxy, no old metric parity or actual execution.",
"information_clock":"PRECEDING_MONTH_LABEL_NOT_AVAILABILITY",
"kernel_sha256":"8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697",
"runtime_wheel_sha256":"e06befffe3d0c042e272824697f84ede17536f8a0590d24afd3e0a659d64046a",
"runtime_source_map_sha256":"e0cb7ed4823acc261b8923eb23298780e9d3e8b510f6fee1219fe0b9f22e6631",
"monthly_declared_sha256":"72b784a2011b2950f07e70aae14883ce9b3e7ad880d89185e8f9524b9866f877",
"finite_supply_sha256":"b7bf5b75e6d9ea38c9085f827b1a8ad29f6e96bf0fb3a34cb305cb34452ae789",
"producer":{"seed":sha(b"DF_FR_R5_DP_COMPAT_195201_07_V1"),"risk_budget":3,"initial_parents":2,"prefix_months":2,"grammar":grammar,"fixed_baseline":["ZERO","Q1","EW6"],"knowledge":"NEUTRAL","cash_mechanism_sha256":sha(canon({"scope":"SYNTHETIC.CASH_ZERO_PROXY","source":sourcehash}))},
"execution":{"raw_access_max_per_phase":1,"dev_producer_runs":1,"dev_worker_runs":1,"obs_worker_runs":1,"new_market_gets":0,"no_retries":True,"observation_parse":"Only after actual DEV COMPLETED and claim COMMITTED, separately persisted lock/receipt hashes; same old exposed raw artifact is not independent evidence",
"private_data":"Private machine-only source values, panel, candidate paths, profiles, full receipts, metrics, SQLite/log. Public archives only fixed source code, identity hashes/safe aggregate structural counts/status/elapsed; no actual returns, winner labels, or reversibly encoded values."}}
b=canon(p);(root/"protocol.json").write_bytes(b)
print(json.dumps({"protocol_sha256":sha(b),"source_contract_sha256":sourcehash,"license_reference_sha256":licensehash,"seed":p["producer"]["seed"],"raw_source_reads":0,"primary_runs":0}))
