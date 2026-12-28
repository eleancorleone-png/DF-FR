"""Focused isolated URA184 source-only candidate checks; no worker, market or private data."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,time,resource
def sha(b):return hashlib.sha256(b).hexdigest()
def pins(p):return {str(x.relative_to(p)):sha(x.read_bytes()) for x in p.rglob("*") if x.is_file() and "__pycache__" not in x.parts}
def req(x,reason):
    if not x:raise ValueError(reason)
def main(a):
    archive=Path(a.archive).resolve();base=Path(a.base_package).resolve();old153=Path(a.reference153).resolve();old170=Path(a.reference170).resolve();root=Path(a.new_workdir).resolve();t=time.monotonic()
    root.mkdir(mode=0o700)
    plan=json.loads((archive/"source-pins.json").read_text());proof=json.loads((archive/"source-result-verification.json").read_text());bundle=json.loads((archive/"public-delta-bundle.json").read_text())
    baseline=pins(base);ref153=pins(old153);ref170=pins(old170)
    req(baseline==plan["baseline_package"],"BASE_PACKAGE_PIN")
    req(ref153["URA-LIVE-REFERENCE.json"]==plan["old153_manifest"] and ref170["URA-LIVE-REFERENCE.json"]==plan["old170_manifest"],"REFERENCE_BASE_PINS")
    oldm=json.loads((old170/"URA-LIVE-REFERENCE.json").read_bytes());newm=json.loads(bundle["manifest"])
    req(len(newm["additive_deltas"])==66 and oldm["additive_deltas"]==newm["additive_deltas"][:52] and oldm["base_files"]==newm["base_files"],"MANIFEST_PREFIX")
    candidate=root/"candidate";candidate.mkdir();newpkg=candidate/"df_fr_runtime";shutil.copytree(base,newpkg,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
    for n in ("ura_reference.py","reviewed-topic-catalog.json"):shutil.copy2(archive/n,newpkg/n)
    req(pins(newpkg)==plan["candidate_package"],"CANDIDATE_PACKAGE_PIN")
    newref=root/"reference184";shutil.copytree(old170,newref)
    for n,b in bundle["files"].items():
        p=newref/n;req(newref in p.resolve().parents and not p.exists(),"ADD_ONLY_PATH")
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b.encode("utf-8"))
    mf=newref/"URA-LIVE-REFERENCE.json";mf.write_bytes(bundle["manifest"].encode("utf-8"));newpins=pins(newref)
    req(newpins["URA-LIVE-REFERENCE.json"]==plan["new184_manifest"],"MANIFEST_PIN")
    for d in newm["additive_deltas"][52:]:
        req(newpins[d["asset_file"]]==d["asset_sha256"] and newpins[d["evidence_file"]]==d["evidence_sha256"],"NEW_DELTA_PIN")
    cat=json.loads((newpkg/"reviewed-topic-catalog.json").read_bytes())
    req(len(cat["topics"])==29 and len(cat["reviewed_manifests"][plan["new184_manifest"]])==29,"TOPIC_SCOPE")
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",PYTHONPATH=str(candidate));controls=[]
    def query(ref,m,sel,pin=None):
        args=[sys.executable,"-B","-m","df_fr_runtime.cli","ura-reference",str(ref),sel,"--manifest-sha256",m]
        if pin is not None:args+=["--topic-catalog-sha256",pin]
        p=subprocess.run(args,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        return p
    def check(n,p,count=None,reason=None):
        row={"name":n,"exit":p.returncode,"stdout_bytes":len(p.stdout),"stdout_sha256":sha(p.stdout),"stderr_bytes":len(p.stderr),"stderr_sha256":sha(p.stderr)}
        if reason:
            req(p.returncode==2 and not p.stdout and json.loads(p.stderr)=={"status":"REFUSED","reason":reason,"real_orders":0},n);row["reason"]=reason;controls.append(row);return None
        req(p.returncode==0 and not p.stderr,n)
        v=json.loads(p.stdout);req(v["base_asset_count"]==118 and v["additive_asset_count"]==count and v["experiment_count"]==10 and v["scope"]=="RESEARCH_ONLY_NO_ESA" and all(v[k] is False for k in ("esa_granted","real_execution_authorized","registry_admission","task_admission")) and v["real_orders"]==0,n+"_SCOPE");controls.append(row);return v
    mp=plan["new184_manifest"];cp=plan["new_catalog_sha256"];p= query(old153,plan["old153_manifest"],"URA-R02-1");check("old153_exact",p,35);req(sha(p.stdout)==plan["old153_stdout_sha256"],"OLD153_BYTES")
    oldsel="URA-HMA-LONG-REFERENCE-TREND-20261228-1";v=check("old170_topic_subset",query(old170,plan["old170_manifest"],oldsel,cp),52)
    req(v["asset"]["content_hash"]==plan["old170_topic_content_hash"] and v["research_topic_reference"]["catalog_sha256"]==cp and v["research_topic_reference"]["result_sha256"]==plan["old170_topic_result_sha256"],"OLD170_TOPIC")
    lookup_names=("URA-EBR-NPORT-FUND-FLOW-2021-20261228-1","URA-EBR-NPORT-FUND-FLOW-2023-REPLICATION-20261228-1","URA-HMA-TIPS-INITIAL-ADJUSTMENT-20261228-1","URA-EBR-AEMO-VIC1-LAGGED-DEMAND-20261228-1")
    selected=[]
    for aid in lookup_names:
        v=check(aid,query(newref,mp,aid,cp),66);topic=next(x for x in cat["topics"].values() if x["asset_id"]==aid);r=v["research_topic_reference"]
        req(v["asset"]["asset_id"]==aid and v["asset"]["content_hash"]==topic["asset_content_hash"] and r["result_commit"]==topic["manifest_entry"]["result_commit"] and r["result_ref"]==topic["result_ref"] and r["result_sha256"]==topic["result_sha256"] and r["parent_asset_ids"]==topic["parent_assets"] and r["catalog_sha256"]==cp and r["scope"]=="REFERENCE_ONLY_NOT_EXPERIMENT_POOL" and r["task_admission"] is False and r["esa_granted"] is False and r["real_execution_authorized"] is False,"TOPIC_PROVENANCE")
        selected.append({"asset_id":aid,"asset_type":v["asset"]["asset_type"],"asset_content_hash":v["asset"]["content_hash"],"result_commit":r["result_commit"],"result_ref":r["result_ref"],"result_sha256":r["result_sha256"],"parents":r["parent_asset_ids"]})
    check("legacy64_still_refuses_66_unpinned",query(newref,mp,lookup_names[0]),reason="DELTA_LIMIT")
    check("wrong_catalog_pin",query(newref,mp,lookup_names[0],"0"*64),reason="TOPIC_CATALOG_HASH_OR_PATH_MISMATCH")
    check("new_topic_not_experiment",query(newref,mp,"EBR-NPORT-2021-FUND-FLOW",cp),reason="REFERENCE_NOT_FOUND")
    def variant(n,mut,reason):
        d=root/n;d.mkdir();m=json.loads(bundle["manifest"]);mut(m)
        raw=json.dumps(m,sort_keys=True,separators=(",",":")).encode();(d/"URA-LIVE-REFERENCE.json").write_bytes(raw)
        # Unreviewed manifest validation reads immutable base before the topic catalog; no additive files present.
        for k in m["base_files"]:shutil.copy2(newref/k,d/k)
        check(n,query(d,sha(raw),lookup_names[0],cp),reason=reason)
    variant("unreviewed_66",lambda m:m["limits"].append("not reviewed"),"TOPIC_MANIFEST_UNREVIEWED")
    variant("over128",lambda m:m["additive_deltas"].extend([m["additive_deltas"][0]]*63),"DELTA_LIMIT")
    req(pins(base)==baseline and pins(old153)==ref153 and pins(old170)==ref170 and pins(newref)==newpins and pins(newpkg)==plan["candidate_package"],"READ_ONLY")
    print(json.dumps({"status":"PASS_SCOPED_URA184_SOURCE_READONLY","controls":controls,"selected_topic_refs":selected,"catalog_topics":29,"manifest_sha256":mp,"catalog_sha256":cp,"base_asset_count":118,"additive_count":66,"pool_experiments":10,"legacy_limit":64,"explicit_reviewed_limit":128,"all_preexisting_unchanged":True,"new_reference_and_candidate_unchanged_after_queries":True,"source_only":True,"worker_runs":0,"market_rows":0,"real_orders":0,"registry_admission":False,"task_admission":False,"esa_granted":False,"wall_s":time.monotonic()-t,"child_rss_kib":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss},sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("archive","base-package","reference153","reference170","new-workdir"):p.add_argument("--"+k,required=True)
    try:main(p.parse_args())
    except Exception as e:
        print(json.dumps({"status":"HOLD","reason_type":type(e).__name__,"real_orders":0}));sys.exit(2)
