"""Fixed D/P compatibility-only private data adapter. No data fetch or arbitrary strategy loader.
Source parser inherited from pinned old trial-r3; conversion changes percent Decimal -> exact integer ticks.
All data-bearing files remain local. Only a safe summary is printed.
"""
import argparse,csv,hashlib,io,json,os,re,sys,zipfile
from decimal import Decimal,InvalidOperation
from pathlib import Path
from df_fr_runtime import monthly_declared as M,research_catalog as C
from df_fr_runtime.contract import canonical as canon,digest
import finite_supply as F
PROTOCOL_SHA="51989dd510c5c31784dbd246440125df53cb8727ab73be2208dfa35273c4c5f4"
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(p,h):
    p=Path(p);need(p.is_file() and not p.is_symlink(),"PIN_FILE")
    b=p.read_bytes();need(sha(b)==h,"PIN_HASH");return b
def save(root,name,x):
    b=canon(x);p=root/name
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,"WRITE_READBACK")
    return sha(b)
def norm(s):return "".join(c for c in s.lower() if c.isalnum())
ALIASES=({"dp0","dpzero","dividends0","zero","nodividends","0"},
         {"lo20","low20"},{"qnt2","quintile2"},{"qnt3","quintile3"},{"qnt4","quintile4"},{"hi20","high20"})
def columns(row):
    h=[norm(x) for x in row];ix=[]
    for allowed in ALIASES:
        cand=[i for i,v in enumerate(h) if v in allowed]
        need(len(cand)==1,"HEADER_D_P_QUINTILE_IDENTITY");ix.append(cand[0])
    need(ix==sorted(ix) and min(ix)>0,"HEADER_ORDER");return ix
def decimal_tick(token):
    need(type(token) is str and re.fullmatch(r"[+-]?(?:[0-9]{1,4}(?:\.[0-9]{1,2})?|\.[0-9]{1,2})",token.strip()) is not None,"DECIMAL_FORMAT_OR_PRECISION")
    try:x=Decimal(token.strip())
    except (InvalidOperation,ValueError,TypeError,AttributeError):raise ValueError("DECIMAL_FORMAT") from None
    need(x.is_finite() and x not in (Decimal("-99.99"),Decimal("-999")) and x>Decimal("-100"),"MISSING_OR_RETURN_DOMAIN")
    t=x*100
    need(t==t.to_integral_value(),"NONINTEGRAL_PERCENT_TO_TICK")
    n=int(t);need(-10000<n<=1000000 and n not in (-9999,-99900),"TICK_DOMAIN");return n
def dataset(path,src,months):
    raw=pin(path,src["raw_zip_sha256"]);need(len(raw)==src["raw_zip_bytes"],"ZIP_PIN_LENGTH")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        need(len(names)==1 and names[0].lower().endswith(".csv") and "/" not in names[0],"ZIP_LAYOUT")
        need(z.testzip() is None,"ZIP_CRC")
        member=z.read(names[0])
    # Raw archive bytes necessarily enter process. Interpret economic cells only
    # for the explicitly fixed months; OBS is called separately after DEV commit.
    lines=csv.reader(io.StringIO(member.decode("utf-8-sig")));found=False;ix=None;rows={};all_dates=[]
    for row in lines:
        if not row:continue
        left=row[0].strip()
        if not found:
            if left==src["section"]:found=True
            continue
        if ix is None:
            if all(not x.strip() for x in row):continue
            ix=columns(row);continue
        if not (len(left)==6 and left.isdigit()):
            if all(not x.strip() for x in row):continue
            break
        n=int(left);need(1<=n%100<=12 and n<=202412,"MONTH_BOUND");all_dates.append(n)
        if n not in months:continue
        need(n not in rows and len(row)>max(ix),"MONTH_DUP_OR_WIDTH")
        rows[n]=[decimal_tick(row[i]) for i in ix]+[0]  # explicit artificial cash proxy, not a source cash series
    need(found and ix is not None and len(all_dates)==len(set(all_dates)) and all_dates==sorted(all_dates) and all_dates[-1]==202412,"SOURCE_MONTHLY_SECTION")
    need(sorted(rows)==list(months),"REQUIRED_MONTHS")
    return [rows[n] for n in months],{"zip_sha256":src["raw_zip_sha256"],"member_sha256":sha(member),"raw_zip_bytes":len(raw),"member_bytes":len(member),"converted_risk_cells":len(months)*len(ix),"cash_proxy_cells":len(months),"last_label":all_dates[-1]}
def context(p):
    s=p["source_contract"]
    return {"source":{"dataset_id":"FRENCH_DP_FIZ_202412_WITH_ZERO_CASH_PROXY","source_contract_sha256":p["source_contract_sha256"],
    "license_evidence_sha256":p["license_reference_sha256"],"review_evidence_sha256":s["prior_protocol_sha256"],"data_mode":p["source_mode"],
    "sleeves":s["risk_sleeves"]+[s["cash_sleeve"]],"cash_sleeve":s["cash_sleeve"],"return_unit":M.RETURN_UNIT},
    "development_months":p["development_months"],"observation_months":p["observation_months"],"fee_bp":p["fee_bp"],"primary_fee_bp":p["primary_fee_bp"],
    "cost_unit":p["cost_unit"],"initial_state":p["initial_state"],"kernel_sha256":p["kernel_sha256"],"information_clock":p["information_clock"]}
def catalog(profile,release):
    v,b=M.metadata(profile);q={"experiment_id":v["research_id"]+("_DEV" if v["role"]=="development" else "_OBS"),
      "family":M.FAMILY,"scope":M.SCOPE,"seed":0,"seed_version":M.SEED_VERSION,"budget_version":M.BUDGET_VERSION,"budget":b,"parameters":v}
    m={"schema":C.CAT_SCHEMA_V2,"scope":C.CAT_SCOPE_V2,"release":release,"profiles":[q]};C.manifest(m)
    need(len(canon(C.data_obj_for(m,q,profile)))<=131072,"TASK_ENVELOPE_LIMIT");return m
def main():
    a=argparse.ArgumentParser()
    a.add_argument("phase",choices=("development","observation"))
    for k in ("protocol","zip","prior-protocol","prior-capture","prior-trial","out"):a.add_argument("--"+k,type=Path,required=True)
    for k in ("parent-status","parent-lock","parent-lock-sha","dev-profile"):a.add_argument("--"+k)
    n=a.parse_args();os.umask(0o077)
    p=json.loads(pin(n.protocol,PROTOCOL_SHA));s=p["source_contract"]
    need(digest(s)==p["source_contract_sha256"] and digest(s["license_reference_statement"])==p["license_reference_sha256"],"SOURCE_CONTRACT")
    old=json.loads(pin(n.prior_protocol,s["prior_protocol_sha256"]));cap=json.loads(pin(n.prior_capture,s["prior_capture_receipt_sha256"]))
    pin(n.prior_trial,s["prior_trial_parser_sha256"])
    need(old["source"]["rights"]==s["license_reference_statement"] and cap["url"]==s["url"] and cap["sha256"]==s["raw_zip_sha256"] and cap["nbytes"]==s["raw_zip_bytes"],"PRIOR_SOURCE_EVIDENCE")
    need(sha(Path(M.__file__).read_bytes())==p["monthly_declared_sha256"] and sha(Path(F.__file__).read_bytes())==p["finite_supply_sha256"],"R5_SUPPLY_PIN")
    ctx=context(p);M.context(ctx);months=ctx[n.phase+"_months"]
    need(not n.out.exists(),"NO_PHASE_RETRY")
    # For observation, authenticate local lock/receipt consistency BEFORE reading source bytes.
    if n.phase=="observation":
        need(all((n.parent_status,n.parent_lock,n.parent_lock_sha,n.dev_profile)),"PARENT_LOCK_REQUIRED")
        seal=json.loads(pin(Path(n.parent_lock),n.parent_lock_sha))
        need(seal["status"]=="ACTUAL_DEV_COMMITTED_LOCK_BEFORE_OBSERVATION_PARSE" and seal["generation"]==1 and seal["claim_state"]=="COMMITTED","DEV_NOT_COMMITTED")
        d=json.loads(pin(Path(n.parent_status),seal["parent_status_sha256"]));r=d["receipt"];lock=r["result"]["lock"]
        need(d["state"]=="COMPLETED" and seal["parent"]=={"task_key":d["task_key"],"spec_sha256":d["spec_sha256"],"receipt_sha256":digest(r),"result_sha256":r["result_sha256"],"generation":1},"DEV_RECEIPT_PIN")
        need(lock["context"]==ctx and seal["selection_lock_sha256"]==digest(lock)==r["result"]["lock_sha256"],"DEV_SELECTION_PIN")
        dev=json.loads(pin(Path(n.dev_profile),seal["dev_profile_sha256"]))
    else:need(not any((n.parent_status,n.parent_lock,n.parent_lock_sha,n.dev_profile)),"DEV_FUTURE_PARENT")
    n.out.mkdir(mode=0o700,exist_ok=False)
    ticks,meta=dataset(n.zip,s,months)
    panel={"source_contract_sha256":p["source_contract_sha256"],"raw_capture_sha256":s["raw_zip_sha256"],"availability":s["availability"],"months":months,"ticks":ticks}
    M.panel(panel,ctx,n.phase);panel_sha=save(n.out,"private-panel.json",panel)
    if n.phase=="development":
        b=p["producer"]
        review={"schema":F.SCHEMA,"context_sha256":digest(ctx),"panel_sha256":digest(panel),"research_id":p["research_id"],
          "seed":b["seed"],"risk_budget":b["risk_budget"],"prefix_months":b["prefix_months"],"initial_parents":b["initial_parents"],
          "grammar":b["grammar"],"fixed_baseline":b["fixed_baseline"],
          "knowledge":{"status":"NEUTRAL","scope_sha256":F.scope(ctx),"evidence_sha256":s["prior_protocol_sha256"],"candidate_labels":[]},
          "cash_mechanism_sha256":b["cash_mechanism_sha256"]}
        review_sha=save(n.out,"private-supply-review.json",review)
        profile,prod=F.supply(review,review_sha,ctx,panel)
        save(n.out,"private-supply-result.json",prod);release="1.1.1"
        safe_producer={"producer_runs":1,"prefix_economic_evaluations":prod["shared_prefix"]["actual_economic_evaluations"],"prefix_oracle_evaluations":prod["shared_prefix"]["independent_oracle_evaluations"],"prefix_month_steps":prod["shared_prefix"]["actual_month_steps"],
         "arm_declared_and_path_budgets":prod["declared_budgets"],"physical_final_unique_target_paths":prod["physical_final_unique_target_paths"],"knowledge_supply":prod["knowledge_supply"]}
    else:
        profile={"family":M.FAMILY,"role":"observation","parent":seal["parent"],"lock":lock,"lock_sha256":seal["selection_lock_sha256"],"panel":panel}
        M.bind_parent(profile,dev,r,d["task_key"],d["spec_sha256"],seal["generation"])
        release="1.1.2";safe_producer={"producer_runs":0}
    manifest=catalog(profile,release);ph=save(n.out,"private-profile.json",profile);mh=save(n.out,"catalog-metadata.json",manifest)
    safe={"status":"PRIVATE_CAPTURE_PROFILE_PREPARED","phase":n.phase,"protocol_sha256":PROTOCOL_SHA,"source_contract_sha256":p["source_contract_sha256"],"source_meta":meta,"panel_sha256":panel_sha,"profile_sha256":ph,
      "catalog_metadata_sha256":mh,"catalog_metadata_bytes":len(canon(manifest)),"profile_bytes":len(canon(profile)),"budget":manifest["profiles"][0]["budget"],"producer":safe_producer,
      "actual_data_mode":"EXPOSED_HISTORICAL_REVIEWED","cash_proxy":"EXPLICIT_ZERO_NOT_SOURCE","cost_unit":p["cost_unit"],"initial_full_risk_l1":2,"prior_D_P_cost_parity":False,"first_availability":"UNKNOWN","independent_financial_evidence":"NOT_ESTABLISHED","raw_values_displayed":0,"new_market_gets":0,"formal_qualification":"NOT_EVALUATED"}
    print(json.dumps({"safe_receipt_sha256":save(n.out,"safe-capture-receipt.json",safe),"receipt":safe},sort_keys=True))
if __name__=="__main__":main()
