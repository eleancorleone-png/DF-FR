"""FKD NI fixed financing-tail cohort; existing R5 profile builder, no scorer/network.
Date/width-only coverage gate requires independent lock before conversions.
"""
import argparse,csv,hashlib,io,json,os,re,zipfile
from decimal import Decimal
from pathlib import Path
from df_fr_runtime import monthly_declared as M,research_catalog as C
from df_fr_runtime.contract import canonical as canon,digest
RAW_SHA="2135f3fb57323054d7c84fe9096ae01406123f9233074c611712104d886b50ae"
META_SHA="7b861311c06c4f7c1e02eb507638f978884e62816560fc1d25a7eb7eee6df837"
PROTOCOL_SHA="c7b13459fec5b1db33ec7eb5e3a1c542a6f557f6bf2d8f2056fed0dd35caa62f"
HEADER=",< 0 ,ZERO,Lo 20,Qnt 2,Qnt 3,Qnt 4,Hi 20,Lo 10,Dec 2,Dec 3,Dec 4,Dec 5,Dec 6,Dec 7,Dec 8,Dec 9,Hi 10"
TITLE="Value Weighted Returns -- Monthly"
LABELS=["NEG","ZERO","P1","P2","P3","P4","P5","CASH_ZERO"]
NAMES=["EW7","EW6_EX_P5","P5_ONLY","P1_4","NEG_ONLY","ZERO_ONLY","CASH_ONLY"]
def sha(b):return hashlib.sha256(b).hexdigest()
class Gate(ValueError):pass
def need(ok,msg):
    if not ok:raise Gate(msg)
def pin(p,h):
    p=Path(p);need(p.is_file() and not p.is_symlink(),"PIN_FILE");b=p.read_bytes();need(sha(b)==h,"PIN_HASH");return b
def save(root,name,obj):
    b=canon(obj);p=root/name
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,"WRITE_READBACK");return sha(b)
def months(a,b):
    r=[];y,m=divmod(a,100)
    while y*100+m<=b:
        r.append(y*100+m);m+=1
        if m==13:y+=1;m=1
    return r
DEV=months(199307,200806);OBS=months(200907,202406)
def member(raw,meta):
    need(len(raw)==124064,"RAW_LENGTH")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        xs=z.infolist();need(len(xs)==1 and xs[0].filename==meta["member"] and xs[0].file_size==meta["member_declared_bytes"] and format(xs[0].CRC,"08x")==meta["member_crc32"] and z.testzip() is None,"ZIP_OR_CRC")
        b=z.read(xs[0])
    return b
def rows_only(member,meta):
    """Opaque return strings only; first exact source title/header and contiguous date labels; no Decimal."""
    need(meta["section_title"]==TITLE and meta["raw_header_line"]==HEADER and meta["column_count"]==17,"METADATA_SCHEMA")
    lines=member.decode("ascii","strict").splitlines();prefix=[];state="search";rows=[]
    for line in lines:
        if state=="search":
            if line.strip()==TITLE:
                need(prefix==meta["preamble_lines"],"PREAMBLE_IDENTITY");state="header"
            else:prefix.append(line)
        elif state=="header":
            if line.strip()=="":continue
            need(line==HEADER,"HEADER_IDENTITY");state="rows"
        elif state=="rows":
            if not line.strip():break
            r=next(csv.reader([line],strict=True));need(len(r)==18 and re.fullmatch(r"[0-9]{6}",r[0].strip()),"MONTH_ROW_WIDTH_OR_DATE")
            n=int(r[0].strip());need(196307<=n<=202412 and 1<=n%100<=12,"MONTH_SCOPE")
            rows.append((n,r))
    ds=[x[0] for x in rows];need(state=="rows" and ds==months(196307,202412) and all(x in ds for x in DEV+OBS),"COVERAGE")
    return rows
def decimal_tick(token):
    need(re.fullmatch(r"[+\-]?(?:[0-9]{1,4}(?:\.[0-9]{1,2})?|\.[0-9]{1,2})",token.strip()) is not None,"DECIMAL_FORMAT")
    x=Decimal(token.strip());need(x.is_finite() and x not in (Decimal("-99.99"),Decimal("-999")) and x>Decimal("-100"),"MISSING_OR_DOMAIN")
    n=x*100;need(n==n.to_integral_value() and -10000<n<=1000000 and n not in (-9999,-99900),"TICK_DOMAIN");return int(n)
def convert(rows,required):
    out={n:[decimal_tick(r[i]) for i in range(1,8)]+[0] for n,r in rows if n in required}
    need(sorted(out)==required,"REQUIRED_MONTHS");return [out[n] for n in required]
def context(s):
    return {"source":{"dataset_id":"FRENCH_NI_FIZ202412_SEVEN_SLEEVES","source_contract_sha256":digest(s),"license_evidence_sha256":digest(s["rights"]),"review_evidence_sha256":s["coverage_sha256"],"data_mode":"EXPOSED_HISTORICAL_REVIEWED","sleeves":LABELS,"cash_sleeve":"CASH_ZERO","return_unit":M.RETURN_UNIT},"development_months":DEV,"observation_months":OBS,"fee_bp":[0,25],"primary_fee_bp":25,"cost_unit":M.COST_UNIT,"initial_state":"RESET_TO_EXPLICIT_CASH_PER_SEGMENT","kernel_sha256":M.KERNEL_SHA,"information_clock":"PRECEDING_MONTH_LABEL_NOT_AVAILABILITY"}
def candidates(ctx):
    e7=["1/7"]*7+["0/1"];e6=["1/6"]*6+["0/1"]*2
    p5=["0/1"]*6+["1/1","0/1"];p14=["0/1"]*2+["1/4"]*4+["0/1"]*2
    neg=["1/1"]+["0/1"]*7;zero=["0/1","1/1"]+["0/1"]*6;cash=["0/1"]*7+["1/1"]
    cs=[]
    for name,w in zip(NAMES,[e7,e6,p5,p14,neg,zero,cash]):
        body={"mechanism_sha256":digest({"protocol_sha256":PROTOCOL_SHA,"policy":name}),"role":"CASH_REFERENCE" if name=="CASH_ONLY" else "BASELINE","parent_id":None,**{phase+"_targets":{"dictionary":[w],"indices":[0]*len(ctx[phase+"_months"])} for phase in ("development","observation")}}
        cs.append({"id":M.candidate_id(body,ctx),"body":body})
    return cs,dict(zip(NAMES,[c["id"] for c in cs]))
def catalog(profile,release):
    v,b=M.metadata(profile);q={"experiment_id":v["research_id"]+("_DEV" if v["role"]=="development" else "_OBS"),"family":M.FAMILY,"scope":M.SCOPE,"seed":0,"seed_version":M.SEED_VERSION,"budget_version":M.BUDGET_VERSION,"budget":b,"parameters":v}
    m={"schema":C.CAT_SCHEMA_V2,"scope":C.CAT_SCOPE_V2,"release":release,"profiles":[q]};C.manifest(m);need(len(canon(C.data_obj_for(m,q,profile)))<=131072,"TASK_ENVELOPE_LIMIT");return m
def main():
    a=argparse.ArgumentParser();a.add_argument("phase",choices=("coverage","development","observation","seal"))
    for k in ("protocol","source","coverage","metadata","zip","out","parent-status","parent-lock","dev-profile"):a.add_argument("--"+k,type=Path)
    for k in ("source-sha","parent-lock-sha"):a.add_argument("--"+k)
    n=a.parse_args();os.umask(0o077);pin(n.protocol,PROTOCOL_SHA);meta=json.loads(pin(n.metadata,META_SHA))
    if n.phase=="coverage":
        raw=pin(n.zip,RAW_SHA);rows=rows_only(member(raw,meta),meta);cov={"status":"LABEL_ONLY_COVERAGE","raw_sha256":RAW_SHA,"metadata_sha256":META_SHA,"first":rows[0][0],"last":rows[-1][0],"months":len(rows),"development_months":len(DEV),"observation_months":len(OBS),"risk_columns":[1,2,3,4,5,6,7],"return_value_conversions":0}
        n.out.mkdir(mode=0o700,exist_ok=False);print(json.dumps({"coverage_sha256":save(n.out,"coverage.json",cov),"receipt":cov},sort_keys=True));return
    s=json.loads(pin(n.source,n.source_sha))
    need(set(s)=={"raw_sha256","metadata_sha256","coverage_sha256","protocol_sha256","rights","return_unit","semantic_review"} and s["raw_sha256"]==RAW_SHA and s["metadata_sha256"]==META_SHA and s["protocol_sha256"]==PROTOCOL_SHA and s["return_unit"]==M.RETURN_UNIT,"SOURCE_CONTRACT")
    cov=json.loads(pin(n.coverage,s["coverage_sha256"]));need(cov=={"status":"LABEL_ONLY_COVERAGE","raw_sha256":RAW_SHA,"metadata_sha256":META_SHA,"first":196307,"last":202412,"months":738,"development_months":180,"observation_months":180,"risk_columns":[1,2,3,4,5,6,7],"return_value_conversions":0},"COVERAGE_LOCK")
    ctx=context(s);cs,labels=candidates(ctx);M.context(ctx)
    if n.phase=="seal":
        d=json.loads(n.parent_status.read_bytes());dev=json.loads(n.dev_profile.read_bytes());r=d["receipt"];z=r["result"];lock=z["lock"]
        need(d["state"]=="COMPLETED" and z["profile_sha256"]==digest(dev) and lock==M.lock_from_dev(dev,z["results"]) and z["lock_sha256"]==digest(lock) and lock["context"]==ctx and len(lock["observation_ids"])==7,"DEV_LOCK")
        seal={"status":"ACTUAL_DEV_COMMITTED_ALL_NI_POLICIES_PRE_OBSERVATION","parent":{"task_key":d["task_key"],"spec_sha256":d["spec_sha256"],"receipt_sha256":digest(r),"result_sha256":r["result_sha256"],"generation":1},"parent_status_sha256":sha(n.parent_status.read_bytes()),"dev_profile_sha256":digest(dev),"selection_lock_sha256":z["lock_sha256"]}
        n.out.mkdir(mode=0o700,exist_ok=False);print(json.dumps({"seal_sha256":save(n.out,"pre-observation-lock.json",seal),"observation_values_parsed":0}));return
    if n.phase=="observation":
        seal=json.loads(pin(n.parent_lock,n.parent_lock_sha));need(seal["status"]=="ACTUAL_DEV_COMMITTED_ALL_NI_POLICIES_PRE_OBSERVATION","SEAL")
        d=json.loads(pin(n.parent_status,seal["parent_status_sha256"]));dev=json.loads(pin(n.dev_profile,seal["dev_profile_sha256"]));r=d["receipt"];lock=r["result"]["lock"]
        need(d["state"]=="COMPLETED" and seal["parent"]=={"task_key":d["task_key"],"spec_sha256":d["spec_sha256"],"receipt_sha256":digest(r),"result_sha256":r["result_sha256"],"generation":1} and seal["selection_lock_sha256"]==digest(lock) and lock["context"]==ctx and len(lock["observation_ids"])==7,"LOCK_IDENTITY")
    n.out.mkdir(mode=0o700,exist_ok=False)
    raw=pin(n.zip,RAW_SHA);md=ctx[n.phase+"_months"];panel={"source_contract_sha256":digest(s),"raw_capture_sha256":RAW_SHA,"availability":"EXPOSED_HISTORICAL_FIRST_AVAILABILITY_UNKNOWN","months":md,"ticks":convert(rows_only(member(raw,meta),meta),md)}
    if n.phase=="development":
        ids=[c["id"] for c in cs];profile={"family":M.FAMILY,"role":"development","research_id":"FKD_NI_FIXED","context":ctx,"panel":panel,"candidates":cs,"arms":[{"name":"FULL_FIXED_COHORT","candidate_ids":ids}],"observation_policy":{"mode":"PREDECLARED_IDS_NOT_OUTCOME_SELECTION","ids":ids,"reference_ids":[]}}
        M.validate_dev(profile)
    else:
        profile={"family":M.FAMILY,"role":"observation","parent":seal["parent"],"lock":lock,"lock_sha256":seal["selection_lock_sha256"],"panel":panel}
        M.bind_parent(profile,dev,r,d["task_key"],d["spec_sha256"],1)
    m=catalog(profile,"1.4.1" if n.phase=="development" else "1.4.2");ph=save(n.out,"private-profile.json",profile);mh=save(n.out,"catalog-metadata.json",m);save(n.out,"private-labels.json",labels)
    print(json.dumps({"profile_sha256":ph,"catalog_metadata_sha256":mh,"budget":m["profiles"][0]["budget"],"raw_values_displayed":0,"phase":n.phase,"formal_qualification":"NOT_EVALUATED","independent_financial_evidence":"NOT_ESTABLISHED"},sort_keys=True))
if __name__=="__main__":
    try:main()
    except Gate as e:
        print(json.dumps({"status":"HOLD_SOURCE_OR_SCHEMA","reason":str(e),"raw_values_displayed":0},sort_keys=True));raise SystemExit(1)
    except (ValueError,KeyError,TypeError,OSError,ArithmeticError,zipfile.BadZipFile,csv.Error):
        print(json.dumps({"status":"HOLD_SOURCE_OR_SCHEMA","raw_values_displayed":0},sort_keys=True));raise SystemExit(1)
