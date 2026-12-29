"""FKD accrual cohort data-only adapter; no network or market values printed.
Structural receipt must be independently fixed before economic conversion.
Run through existing R5 catalog/TaskStore; this is a profile builder, not a scorer.
"""
import argparse,csv,hashlib,io,json,math,os,re,zipfile
from decimal import Decimal
from pathlib import Path
from df_fr_runtime import monthly_declared as M,research_catalog as C
from df_fr_runtime.contract import canonical as canon,digest
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(p,h):
    p=Path(p);need(p.is_file() and not p.is_symlink(),"PIN_FILE");b=p.read_bytes();need(sha(b)==h,"PIN_HASH");return b
def save(root,name,x):
    b=canon(x);p=root/name
    with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,"WRITE_READBACK");return sha(b)
def months(a,b):
    r=[];y,m=divmod(a,100)
    while y*100+m<=b:
        r.append(y*100+m);m+=1
        if m==13:y+=1;m=1
    return r
def raw_member(path,rawsha):
    raw=pin(path,rawsha)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist();need(len(names)==1 and names[0].lower().endswith(".csv") and "/" not in names[0] and z.testzip() is None,"ZIP_LAYOUT")
        member=z.read(names[0])
    return raw,member,names[0]
def metadata_only(member):
    """Do not convert/print numeric financial cells. Report only row labels, titles and adjacent column identities."""
    rows=list(csv.reader(io.StringIO(member.decode("utf-8-sig"))));out=[]
    for i,r in enumerate(rows):
        if not r or not re.fullmatch(r"[0-9]{6}",r[0].strip()):continue
        if i and rows[i-1] and re.fullmatch(r"[0-9]{6}",rows[i-1][0].strip()):continue
        j=i-1
        while j>=0 and not any(v.strip() for v in rows[j]):j-=1
        need(j>=0,"NO_HEADER")
        header=rows[j];need(header[0].strip()=="" and all(not re.fullmatch(r"[+\-]?[0-9]+(?:\.[0-9]+)?",v.strip()) for v in header[1:]),"AMBIGUOUS_HEADER")
        k=j-1
        while k>=0 and not any(v.strip() for v in rows[k]):k-=1
        need(k>=0 and len([v for v in rows[k] if v.strip()])==1 and rows[k][0].strip() and not re.match(r"^[+\-]?[0-9]",rows[k][0].strip()),"AMBIGUOUS_SECTION")
        dates=[];end=i
        while end<len(rows) and rows[end] and re.fullmatch(r"[0-9]{6}",rows[end][0].strip()):
            dates.append(int(rows[end][0].strip()));need(len(rows[end])==len(header),"WIDTH");end+=1
        need(all(190001<=d<=202412 and 1<=d%100<=12 for d in dates) and dates==months(dates[0],dates[-1]),"NONCONTIGUOUS_OR_UNEXPECTED_DATES")
        out.append({"section":rows[k][0].strip(),"header":header,"start":dates[0],"end":dates[-1],"months":len(dates)})
    need(out,"NO_MONTHLY_SECTION");return out
def decimal_tick(token):
    need(re.fullmatch(r"[+\-]?(?:[0-9]{1,4}(?:\.[0-9]{1,2})?|\.[0-9]{1,2})",token.strip()) is not None,"DECIMAL_FORMAT")
    x=Decimal(token.strip());need(x.is_finite() and x not in (Decimal("-99.99"),Decimal("-999")) and x>Decimal("-100"),"MISSING_OR_DOMAIN")
    n=x*100;need(n==n.to_integral_value() and -10000<n<=1000000 and n not in (-9999,-99900),"TICK_DOMAIN");return int(n)
def dataset(member,s,required):
    structs=metadata_only(member)
    q=s["mapping"];matches=[x for x in structs if x==q["section_metadata"]]
    need(len(matches)==1,"SECTION_MAPPING_IDENTITY")
    header=q["section_metadata"]["header"];ix=q["quintile_indices"];labs=q["quintile_labels"]
    need(len(ix)==len(labs)==5 and ix==sorted(set(ix)) and min(ix)>0 and max(ix)<len(header) and [header[i] for i in ix]==labs,"QUINTILE_MAPPING_IDENTITY")
    rows={}
    # Separate iterator with explicit section/header and only chosen month rows.
    phase="search"
    for row in csv.reader(io.StringIO(member.decode("utf-8-sig"))):
        if phase=="search":
            if row and row[0].strip()==q["section_metadata"]["section"]:phase="header"
        elif phase=="header":
            if row==header:phase="data"
            else:need(not any(v.strip() for v in row),"HEADER_MISMATCH")
        elif phase=="data":
            if not row or not re.fullmatch(r"[0-9]{6}",row[0].strip()):break
            n=int(row[0].strip())
            if n not in required:continue
            need(n not in rows and len(row)==len(header),"DUP_OR_WIDTH")
            rows[n]=[decimal_tick(row[i]) for i in ix]+[0]
    need(sorted(rows)==required,"REQUIRED_MONTHS")
    return [rows[n] for n in required]
def context(s):
    return {"source":{"dataset_id":"FRENCH_AC_FIZ_202412_WITH_ZERO_CASH_PROXY","source_contract_sha256":digest(s),"license_evidence_sha256":digest(s["rights"]),"review_evidence_sha256":s["metadata_receipt_sha256"],"data_mode":"EXPOSED_HISTORICAL_REVIEWED","sleeves":["AC.Q1","AC.Q2","AC.Q3","AC.Q4","AC.Q5","SYNTHETIC.CASH_ZERO_PROXY"],"cash_sleeve":"SYNTHETIC.CASH_ZERO_PROXY","return_unit":M.RETURN_UNIT},"development_months":months(196307,199506),"observation_months":months(199507,202412),"fee_bp":[0,25],"primary_fee_bp":25,"cost_unit":M.COST_UNIT,"initial_state":"RESET_TO_EXPLICIT_CASH_PER_SEGMENT","kernel_sha256":M.KERNEL_SHA,"information_clock":"PRECEDING_MONTH_LABEL_NOT_AVAILABILITY"}
def candidates(ctx):
    names=["Q1","Q2","Q3","Q4","Q5","EW5","CASH"];ws=[[("1/1" if j==i else "0/1") for j in range(6)] for i in range(5)]+[["1/5"]*5+["0/1"],["0/1"]*5+["1/1"]]
    cs=[]
    for name,w in zip(names,ws):
        b={"mechanism_sha256":digest({"mechanism":"FKD_AC_FIXED_SLEEVE","label":name}),"role":"CASH_REFERENCE" if name=="CASH" else "BASELINE","parent_id":None,**{phase+"_targets":{"dictionary":[w],"indices":[0]*len(ctx[phase+"_months"])} for phase in ("development","observation")}}
        cs.append({"id":M.candidate_id(b,ctx),"body":b})
    return cs,dict(zip(names,[c["id"] for c in cs]))
def catalog(profile,release):
    v,b=M.metadata(profile);q={"experiment_id":v["research_id"]+("_DEV" if v["role"]=="development" else "_OBS"),"family":M.FAMILY,"scope":M.SCOPE,"seed":0,"seed_version":M.SEED_VERSION,"budget_version":M.BUDGET_VERSION,"budget":b,"parameters":v}
    m={"schema":C.CAT_SCHEMA_V2,"scope":C.CAT_SCOPE_V2,"release":release,"profiles":[q]};C.manifest(m);need(len(canon(C.data_obj_for(m,q,profile)))<=131072,"TASK_ENVELOPE_LIMIT");return m
def derive_nominee(dev,status):
    r=status["receipt"];z=r["result"];need(status["state"]=="COMPLETED" and z["lock"]==M.lock_from_dev(dev,z["results"]) and z["lock_sha256"]==digest(z["lock"]),"DEV_LOCK")
    score={x["candidate_id"]:round(x["metrics"]["25"]["net_log"],12) for x in z["results"]};ids=dev["arms"][0]["candidate_ids"]
    need(len(z["results"])==len(ids)==len(score)==7 and all(math.isfinite(x) for x in score.values()) and set(score)==set(ids)==set(z["lock"]["observation_ids"]),"FULL_LABEL_LOCK")
    winner=sorted(ids,key=lambda i:(-score[i],i))[0]
    return winner
def main():
    a=argparse.ArgumentParser();a.add_argument("phase",choices=("metadata","development","observation","seal"))
    for k in ("zip","out","source","parent-status","parent-lock","dev-profile","metadata-receipt"):a.add_argument("--"+k,type=Path)
    for k in ("raw-sha","source-sha","parent-lock-sha"):a.add_argument("--"+k)
    n=a.parse_args();os.umask(0o077)
    if n.phase=="metadata":
        raw,member,name=raw_member(n.zip,n.raw_sha);m={"raw_sha256":sha(raw),"raw_bytes":len(raw),"member_name":name,"member_sha256":sha(member),"sections":metadata_only(member),"economic_values_converted":0}
        n.out.mkdir(mode=0o700,exist_ok=False);print(json.dumps({"metadata_sha256":save(n.out,"metadata.json",m),"receipt":m},sort_keys=True));return
    s=json.loads(pin(n.source,n.source_sha));need(s["url"]=="https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/ftp_202412/Portfolios_Formed_on_AC_CSV.zip","SOURCE_URL")
    meta=json.loads(pin(n.metadata_receipt,s["metadata_receipt_sha256"]));need(meta["raw_sha256"]==s["raw_sha256"] and s["mapping"]["section_metadata"] in meta["sections"],"METADATA_SOURCE")
    ctx=context(s);cs,ids=candidates(ctx);M.context(ctx)
    if n.phase=="seal":
        d=json.loads(n.parent_status.read_bytes());dev=json.loads(n.dev_profile.read_bytes());r=d["receipt"];z=r["result"];winner=derive_nominee(dev,d)
        seal={"status":"ACTUAL_DEV_COMMITTED_FULL_LABEL_NOMINEE_PRE_OBSERVATION","parent":{"task_key":d["task_key"],"spec_sha256":d["spec_sha256"],"receipt_sha256":digest(r),"result_sha256":r["result_sha256"],"generation":1},"parent_status_sha256":sha(n.parent_status.read_bytes()),"dev_profile_sha256":digest(dev),"selection_lock_sha256":z["lock_sha256"],"nominee_id":winner,"benchmark_id":ids["EW5"],"cash_id":ids["CASH"]}
        n.out.mkdir(mode=0o700,exist_ok=False);print(json.dumps({"seal_sha256":save(n.out,"pre-observation-lock.json",seal),"observation_values_parsed":0}));return
    if n.phase=="observation":
        seal=json.loads(pin(n.parent_lock,n.parent_lock_sha));need(seal["status"]=="ACTUAL_DEV_COMMITTED_FULL_LABEL_NOMINEE_PRE_OBSERVATION","SEAL")
        d=json.loads(pin(n.parent_status,seal["parent_status_sha256"]));dev=json.loads(pin(n.dev_profile,seal["dev_profile_sha256"]));r=d["receipt"];lock=r["result"]["lock"]
        need(d["state"]=="COMPLETED" and seal["parent"]=={"task_key":d["task_key"],"spec_sha256":d["spec_sha256"],"receipt_sha256":digest(r),"result_sha256":r["result_sha256"],"generation":1} and seal["nominee_id"]==derive_nominee(dev,d) and seal["selection_lock_sha256"]==digest(lock) and lock["context"]==ctx,"LOCK_IDENTITY")
    n.out.mkdir(mode=0o700,exist_ok=False)
    raw,member,name=raw_member(n.zip,s["raw_sha256"]);need(sha(member)==meta["member_sha256"] and len(raw)==meta["raw_bytes"] and name==meta["member_name"],"SOURCE_CAPTURE")
    md=ctx[n.phase+"_months"];p={"source_contract_sha256":digest(s),"raw_capture_sha256":s["raw_sha256"],"availability":"EXPOSED_HISTORICAL_FIRST_AVAILABILITY_UNKNOWN","months":md,"ticks":dataset(member,s,md)}
    if n.phase=="development":
        allids=[c["id"] for c in cs];profile={"family":M.FAMILY,"role":"development","research_id":"FKD_AC_FULL_LABEL","context":ctx,"panel":p,"candidates":cs,"arms":[{"name":"FULL_COHORT","candidate_ids":allids}],"observation_policy":{"mode":"PREDECLARED_IDS_NOT_OUTCOME_SELECTION","ids":allids,"reference_ids":[]}}
        M.validate_dev(profile)
    else:
        profile={"family":M.FAMILY,"role":"observation","parent":seal["parent"],"lock":lock,"lock_sha256":seal["selection_lock_sha256"],"panel":p}
        M.bind_parent(profile,dev,r,d["task_key"],d["spec_sha256"],1)
    m=catalog(profile,"1.2.1" if n.phase=="development" else "1.2.2");ph=save(n.out,"private-profile.json",profile);mh=save(n.out,"catalog-metadata.json",m);save(n.out,"private-labels.json",ids)
    print(json.dumps({"profile_sha256":ph,"catalog_metadata_sha256":mh,"budget":m["profiles"][0]["budget"],"raw_values_displayed":0,"phase":n.phase,"formal_qualification":"NOT_EVALUATED","independent_financial_evidence":"NOT_ESTABLISHED"},sort_keys=True))
if __name__=="__main__":main()
