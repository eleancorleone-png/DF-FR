"""FKD EPU six-policy historical R5 adapter. No download, model, or evaluator.
Both schedules come from independently reviewed pre-return target lock.
"""
import argparse,csv,hashlib,io,json,os,re,zipfile
from decimal import Decimal
from pathlib import Path
from df_fr_runtime import monthly_declared as M,research_catalog as C
from df_fr_runtime.contract import canonical as canon,digest
import compile_targets as T
PROTOCOL_SHA="389632ea69ddfafc8dd9eeb6e3e88930a672ff58780fbee726ebf04bd0949f13"
COMPILER_SHA="b6a009595d11868a78f408607974579bca5522c0d0839a834492cba2fb456f75"
FF_SHA="1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f"
FF_RECEIPT="aec63fa3ff264431e66f42f9e51179bb24f700b1"
FF_NAMES=["nodur","durbl","manuf","enrgy","hitec","telcm","shops","hlth","utils","other"]
FF_SELECTED=["nodur","hlth","utils","durbl","manuf","shops"]
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(p,h):
    p=Path(p);need(p.is_file() and not p.is_symlink(),"PIN_FILE");b=p.read_bytes();need(sha(b)==h,"PIN_HASH");return b
def save(root,name,obj):
    b=canon(obj);p=root/name
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,"WRITE_READBACK");return sha(b)
def decimal_tick(token):
    need(re.fullmatch(r"[+\-]?(?:[0-9]{1,4}(?:\.[0-9]{1,2})?|\.[0-9]{1,2})",token.strip()) is not None,"DECIMAL_FORMAT")
    x=Decimal(token.strip());need(x.is_finite() and x not in (Decimal("-99.99"),Decimal("-999")) and x>Decimal("-100"),"MISSING_OR_DOMAIN")
    n=x*100;need(n==n.to_integral_value() and -10000<n<=1000000 and n not in (-9999,-99900),"TICK_DOMAIN");return int(n)
def panel_values(raw,required):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist();need(len(members)==1 and members[0].file_size<=10000000 and "/" not in members[0].filename and members[0].filename.lower().endswith(".csv") and z.testzip() is None,"ZIP_LAYOUT")
        member=z.read(members[0])
    marker=False;header=False;rows={};dates=[];ix=[1+FF_NAMES.index(v) for v in FF_SELECTED]
    for line in member.decode("utf-8-sig").splitlines():
        s=line.strip()
        if not marker:
            if re.fullmatch(r"average\s+value\s+weighted\s+returns\s*[-–]+\s*monthly",s,re.I):marker=True
            continue
        v=[x.strip() for x in next(csv.reader([line]))]
        if not header:
            if len(v)==11 and [x.lower() for x in v[1:]]==FF_NAMES and v[0]=="":header=True
            elif s and len(v)>1:raise ValueError("FF_HEADER")
            continue
        if len(v)!=11 or not re.fullmatch(r"[0-9]{6}",v[0]):
            if dates:break
            continue
        m=int(v[0]);need(192607<=m<=202412 and 1<=m%100<=12,"FF_DATE");dates.append(m)
        if m not in required:continue
        need(m not in rows,"FF_DUP_DATE");rows[m]=[decimal_tick(v[i]) for i in ix]+[0]
    need(marker and header and dates and dates[0]==192607 and dates==T.months(dates[0],dates[-1]) and dates[-1]>=201912 and sorted(rows)==required,"FF_COVERAGE")
    return [rows[m] for m in required]
def contract(s,ts):
    required={"epu_raw_sha256","epu_review_sha256","epu_normalized_sha256","target_sha256","protocol_sha256","compiler_sha256","return_source_sha256","return_prior_commit","rights","return_unit"}
    need(set(s)==required and s["protocol_sha256"]==PROTOCOL_SHA and s["compiler_sha256"]==COMPILER_SHA and s["return_source_sha256"]==FF_SHA and s["return_prior_commit"]==FF_RECEIPT and s["return_unit"]==M.RETURN_UNIT,"COMPOSITE_SOURCE")
    need(digest(ts)==s["target_sha256"] and ts["raw_sha256"]==s["epu_raw_sha256"] and ts["review_sha256"]==s["epu_review_sha256"] and ts["normalized_sha256"]==s["epu_normalized_sha256"] and ts["status"]=="EXPOSED_HISTORICAL_RULE_ONLY","TARGET_SOURCE")
    need(ts["schema"]=="FKD_EPU_FIXED_TARGETS_V1" and ts["development_months"]==T.DEV and ts["observation_months"]==T.OBS and ts["sleeves"]==T.SLEEVES and [v["name"] for v in ts["policies"]]==T.NAMES,"TARGET_CONTRACT")
    return {"source":{"dataset_id":"FKD_EPU_OLD_FF10_FIZ202412","source_contract_sha256":digest(s),"license_evidence_sha256":digest(s["rights"]),"review_evidence_sha256":s["epu_review_sha256"],"data_mode":"EXPOSED_HISTORICAL_REVIEWED","sleeves":T.SLEEVES,"cash_sleeve":"CASH_ZERO","return_unit":M.RETURN_UNIT},"development_months":T.DEV,"observation_months":T.OBS,"fee_bp":[0,25],"primary_fee_bp":25,"cost_unit":M.COST_UNIT,"initial_state":"RESET_TO_EXPLICIT_CASH_PER_SEGMENT","kernel_sha256":M.KERNEL_SHA,"information_clock":"PRECEDING_MONTH_LABEL_NOT_AVAILABILITY"}
def catalog(profile,release):
    v,b=M.metadata(profile);q={"experiment_id":v["research_id"]+("_DEV" if v["role"]=="development" else "_OBS"),"family":M.FAMILY,"scope":M.SCOPE,"seed":0,"seed_version":M.SEED_VERSION,"budget_version":M.BUDGET_VERSION,"budget":b,"parameters":v}
    m={"schema":C.CAT_SCHEMA_V2,"scope":C.CAT_SCOPE_V2,"release":release,"profiles":[q]};C.manifest(m);need(len(canon(C.data_obj_for(m,q,profile)))<=131072,"TASK_ENVELOPE_LIMIT");return m
def main():
    a=argparse.ArgumentParser();a.add_argument("phase",choices=("development","observation","seal"))
    for k in ("protocol","source","targets","zip","out","parent-status","parent-lock","dev-profile"):a.add_argument("--"+k,type=Path)
    for k in ("source-sha","target-sha","parent-lock-sha"):a.add_argument("--"+k)
    n=a.parse_args();os.umask(0o077);pin(n.protocol,PROTOCOL_SHA);pin(Path(T.__file__),COMPILER_SHA)
    s=json.loads(pin(n.source,n.source_sha));need(s["target_sha256"]==n.target_sha,"EXTERNAL_TARGET_LOCK")
    ts=json.loads(pin(n.targets,n.target_sha));ctx=contract(s,ts);M.context(ctx)
    if n.phase=="seal":
        d=json.loads(n.parent_status.read_bytes());dev=json.loads(n.dev_profile.read_bytes());r=d["receipt"];z=r["result"];lock=z["lock"]
        need(d["state"]=="COMPLETED" and z["profile_sha256"]==digest(dev) and lock==M.lock_from_dev(dev,z["results"]) and z["lock_sha256"]==digest(lock) and lock["context"]==ctx and len(lock["observation_ids"])==6,"DEV_LOCK")
        seal={"status":"ACTUAL_DEV_COMMITTED_ALL_EPU_POLICIES_PRE_OBSERVATION","parent":{"task_key":d["task_key"],"spec_sha256":d["spec_sha256"],"receipt_sha256":digest(r),"result_sha256":r["result_sha256"],"generation":1},"parent_status_sha256":sha(n.parent_status.read_bytes()),"dev_profile_sha256":digest(dev),"selection_lock_sha256":z["lock_sha256"],"target_lock_sha256":n.target_sha}
        n.out.mkdir(mode=0o700,exist_ok=False);print(json.dumps({"seal_sha256":save(n.out,"pre-observation-lock.json",seal),"observation_values_parsed":0}));return
    if n.phase=="observation":
        seal=json.loads(pin(n.parent_lock,n.parent_lock_sha));need(seal["status"]=="ACTUAL_DEV_COMMITTED_ALL_EPU_POLICIES_PRE_OBSERVATION" and seal["target_lock_sha256"]==n.target_sha,"SEAL")
        d=json.loads(pin(n.parent_status,seal["parent_status_sha256"]));dev=json.loads(pin(n.dev_profile,seal["dev_profile_sha256"]));r=d["receipt"];lock=r["result"]["lock"]
        need(d["state"]=="COMPLETED" and seal["parent"]=={"task_key":d["task_key"],"spec_sha256":d["spec_sha256"],"receipt_sha256":digest(r),"result_sha256":r["result_sha256"],"generation":1} and seal["selection_lock_sha256"]==digest(lock) and lock["context"]==ctx and len(lock["observation_ids"])==6,"LOCK_IDENTITY")
    n.out.mkdir(mode=0o700,exist_ok=False)
    # Only here after external target/parent locks do we open exact private return archive.
    raw=pin(n.zip,FF_SHA);need(len(raw)==116861,"FF_CAPTURE_SIZE")
    md=ctx[n.phase+"_months"];panel={"source_contract_sha256":digest(s),"raw_capture_sha256":FF_SHA,"availability":"EXPOSED_HISTORICAL_FIRST_AVAILABILITY_UNKNOWN","months":md,"ticks":panel_values(raw,md)}
    if n.phase=="development":
        profile=T.build_development(ctx,panel,ts,n.target_sha,PROTOCOL_SHA,M.digest(ctx));labels=dict(zip(T.NAMES,[c["id"] for c in profile["candidates"]]))
    else:
        profile={"family":M.FAMILY,"role":"observation","parent":seal["parent"],"lock":lock,"lock_sha256":seal["selection_lock_sha256"],"panel":panel}
        M.bind_parent(profile,dev,r,d["task_key"],d["spec_sha256"],1);labels=dict(zip(T.NAMES,[c["id"] for c in dev["candidates"]]))
    m=catalog(profile,"1.3.1" if n.phase=="development" else "1.3.2");ph=save(n.out,"private-profile.json",profile);mh=save(n.out,"catalog-metadata.json",m);save(n.out,"private-labels.json",labels)
    print(json.dumps({"profile_sha256":ph,"catalog_metadata_sha256":mh,"budget":m["profiles"][0]["budget"],"target_lock_sha256":n.target_sha,"raw_values_displayed":0,"phase":n.phase,"formal_qualification":"NOT_EVALUATED","independent_financial_evidence":"NOT_ESTABLISHED"},sort_keys=True))
if __name__=="__main__":main()
