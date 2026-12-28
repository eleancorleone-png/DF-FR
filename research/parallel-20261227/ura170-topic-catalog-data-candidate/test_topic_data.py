import hashlib,json,os,shutil,subprocess,sys,time,resource
from pathlib import Path
from importlib.metadata import version
import df_fr_runtime as oldrt
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def need(ok,why):
    if not ok:raise AssertionError(why)
def tree_hash(root):
    out={}
    for x in root.rglob("*"):
        need(not x.is_symlink(),"SYMLINK")
        if x.is_file() and "__pycache__" not in x.parts:out[x.relative_to(root).as_posix()]=sha(x.read_bytes())
    return out
def run(root,old153,old167):
    t=time.monotonic();cpu=time.process_time()
    p=json.loads((root/"protocol.json").read_bytes());need(version("df-fr-runtime")==p["runtime_version"],"VERSION")
    for n,h in p["candidate_source_pins"].items():need(sha((root/n).read_bytes())==h,"CANDIDATE_PIN")
    need(sha((root/"new-delta-bundle.json").read_bytes())==p["new170_bundle_sha256"] and sha((root/"source-result-verification.json").read_bytes())==p["new170_source_proof_sha256"],"BUNDLE_PINS")
    cat=json.loads((root/"reviewed-topic-catalog.json").read_bytes());cpin=p["candidate_source_pins"]["reviewed-topic-catalog.json"]
    need(len(cat["topics"])==15 and len(cat["reviewed_manifests"][p["old167_pin"]])==12 and len(cat["reviewed_manifests"][p["new170_pin"]])==15,"CATALOG_COUNTS")
    original=Path(oldrt.__file__).parent;source_before=tree_hash(original)
    need(all(source_before[n]==h for n,h in p["old_source_pins"].items()),"OLD_SOURCE_PINS")
    o153=tree_hash(old153);o167=tree_hash(old167)
    need(o153["URA-LIVE-REFERENCE.json"]==p["old153_pin"] and o167["URA-LIVE-REFERENCE.json"]==p["old167_pin"],"OLD_REFERENCE_PIN")
    candidate=root/"candidate";candidate.mkdir()
    shutil.copytree(original,candidate/"df_fr_runtime",ignore=shutil.ignore_patterns("__pycache__"))
    for n in p["candidate_source_pins"]:(candidate/"df_fr_runtime"/n).write_bytes((root/n).read_bytes())
    source_clone=tree_hash(candidate/"df_fr_runtime")
    need(source_clone=={**source_before,**p["candidate_source_pins"]},"CLONE_DIFF")
    # Only known public 167 reference copy is extended; originals unchanged.
    new=root/"reference170";shutil.copytree(old167,new)
    b=json.loads((root/"new-delta-bundle.json").read_bytes())
    mf=json.loads(b["manifest"]);need(len(mf["additive_deltas"])==52,"NEW_MANIFEST_COUNT")
    last=mf["additive_deltas"][-3:];expected={}
    for x in last:expected[x["asset_file"]]=x["asset_sha256"];expected[x["evidence_file"]]=x["evidence_sha256"]
    need(set(b["files"])==set(expected),"BUNDLE_FILE_SET")
    for n,s in b["files"].items():
        dest=new/n;dest.parent.mkdir(parents=True,exist_ok=True);raw=s.encode();need(sha(raw)==expected[n],"BUNDLE_FILE_HASH")
        with dest.open("xb") as f:f.write(raw)
    (new/"URA-LIVE-REFERENCE.json").write_bytes(b["manifest"].encode())
    n170=tree_hash(new);need(n170=={**o167,**expected,"URA-LIVE-REFERENCE.json":p["new170_pin"]},"REFERENCE170_EXACT")
    env=dict(os.environ);env.pop("PYTHONPATH",None);env.pop("PYTHONHOME",None)
    def query(where,ref,mp,sel,catpin=None):
        args=[sys.executable,"-B","-m","df_fr_runtime.cli","ura-reference",str(ref),sel,"--manifest-sha256",mp]
        if catpin is not None:args+=["--topic-catalog-sha256",catpin]
        a=subprocess.run(args,cwd=where,env=env,capture_output=True,timeout=30)
        if a.returncode==0:
            need(not a.stderr,"CLI_STDERR");return {"exit":0,"sha256":sha(a.stdout),"bytes":len(a.stdout),"out":json.loads(a.stdout)}
        need(a.returncode==2 and not a.stdout,"CLI_EXIT");return {"exit":2,"sha256":sha(a.stderr),"bytes":len(a.stderr),"out":json.loads(a.stderr)}
    controls=[]
    def scope(o,count):
        need([o["base_asset_count"],o["additive_asset_count"],o["experiment_count"]]==[118,count,10] and o["scope"]=="RESEARCH_ONLY_NO_ESA" and o["esa_granted"] is False and o["real_execution_authorized"] is False and o["registry_admission"] is False and o["task_admission"] is False and o["real_orders"]==0,"CLI_SCOPE")
    def positive(name,r,count):
        need(r["exit"]==0,name);scope(r["out"],count);controls.append({"id":name,"exit":0,"sha256":r["sha256"],"bytes":r["bytes"]})
    orig=query(root,old153,p["old153_pin"],"URA-R02-1");legacy=query(candidate,old153,p["old153_pin"],"URA-R02-1")
    positive("old153_no_catalog_pin",legacy,35);need(orig["exit"]==0 and orig["sha256"]==legacy["sha256"] and orig["out"]==legacy["out"],"OLD153_EXACT")
    prior=query(candidate,old167,p["old167_pin"],"X06",cpin);positive("old167_x06",prior,49);need(prior["sha256"]==p["old167_x06_stdout_sha256"],"OLD167_X06_EXACT")
    topics={v["asset_id"]:v for v in cat["topics"].values()}
    def topic(r,aid,count):
        positive(aid,r,count);o=r["out"];v=topics[aid]
        need(o["asset"]["asset_id"]==aid and o["asset"]["content_hash"]==v["asset_content_hash"] and o["additive_parent_experiments"]==[],"TOPIC_IDENTITY")
        q=o["research_topic_reference"];need(q=={"topic_id":v["experiment_id"],"parent_asset_ids":v["parent_assets"],"result_commit":v["manifest_entry"]["result_commit"],"result_ref":v["result_ref"],"result_sha256":v["result_sha256"],"catalog_sha256":cpin,"scope":"REFERENCE_ONLY_NOT_EXPERIMENT_POOL","task_admission":False,"real_execution_authorized":False,"esa_granted":False},"TOPIC_RESULT")
        return {"asset_id":aid,"asset_content_hash":v["asset_content_hash"],"topic_reference":q,"stdout_sha256":r["sha256"]}
    sub=topic(query(candidate,old167,p["old167_pin"],p["old_topic"],cpin),p["old_topic"],49)
    results=[topic(query(candidate,new,p["new170_pin"],aid,cpin),aid,52) for aid in p["new_topics"]]
    rg=query(candidate,new,p["new170_pin"],"X06",cpin);positive("new170_original_x06_pool",rg,52)
    need(all(x["experiment_id"]=="X06" for x in rg["out"]["additive_updates"]),"OLD_X_GROUP")
    def refusal(name,ref,mp,sel,pin,reason):
        a=query(candidate,ref,mp,sel,pin);need(a["exit"]==2 and a["out"]=={"status":"REFUSED","reason":reason,"real_orders":0},name+":"+str(a["out"]))
        controls.append({"id":name,"exit":2,"reason":reason,"sha256":a["sha256"],"bytes":a["bytes"]})
    refusal("missing_catalog_pin",new,p["new170_pin"],p["new_topics"][0],None,"TOPIC_CATALOG_PIN_REQUIRED")
    refusal("wrong_catalog_pin",new,p["new170_pin"],p["new_topics"][0],"0"*64,"TOPIC_CATALOG_HASH_OR_PATH_MISMATCH")
    refusal("wrong_manifest_pin",new,"0"*64,p["new_topics"][0],cpin,"MANIFEST_HASH_OR_PATH_MISMATCH")
    refusal("topic_not_experiment",new,p["new170_pin"],"HMA09-EBR03",cpin,"REFERENCE_NOT_FOUND")
    # New catalog only approves exact manifest snapshots. Repinned omissions or unknown changes are not admitted.
    def variant(name,mutate,catpin,why):
        local=root/("negative-"+name);shutil.copytree(new,local);f=local/"URA-LIVE-REFERENCE.json";m=json.loads(f.read_bytes());mutate(local,m);f.write_bytes(enc(m));refusal(name,local,sha(f.read_bytes()),"URA-R02-1",catpin,why)
    variant("topic_omission",lambda l,m:m["additive_deltas"].pop(),cpin,"TOPIC_MANIFEST_UNREVIEWED")
    variant("unknown_manifest_topic",lambda l,m:m["additive_deltas"][37].__setitem__("result_commit","0"*40),cpin,"TOPIC_MANIFEST_UNREVIEWED")
    def masquerade(l,m):
        d=m["additive_deltas"][37];f=l/d["evidence_file"];e=json.loads(f.read_bytes());e["experiment_id"]="X06";f.write_bytes(enc(e));d["evidence_sha256"]=sha(f.read_bytes())
    variant("no_pin_known_topic_as_x",masquerade,None,"TOPIC_CATALOG_PIN_REQUIRED")
    need(tree_hash(original)==source_before and tree_hash(candidate/"df_fr_runtime")==source_clone and tree_hash(old153)==o153 and tree_hash(old167)==o167 and tree_hash(new)==n170,"READONLY")
    print(json.dumps({"status":"PASS_SCOPED_170_PACKAGE_LOCAL_REVIEWED_CATALOG","controls":controls,"old153_exact_sha256":legacy["sha256"],"old167_x06_exact_sha256":prior["sha256"],"old167_topic_subset":sub,"new170_topic_reads":results,"catalog_sha256":cpin,"candidate_source_only":True,"source_file_count":len(source_before),"changed_source_files":["ura_reference.py","cli.py"],"new_package_data":["reviewed-topic-catalog.json"],"reference_file_counts":[len(o153),len(o167),len(n170)],"all_preexisting_source_reference_unchanged":True,"new170_reference_unchanged_after_lookup":True,"pool_experiments":10,"runtime_status_catalog_integration":"HOLD_NOT_IN_SCOPE","registry_admission":False,"task_admission":False,"esa_granted":False,"worker_runs":0,"real_orders":0,"market_rows":0,"wall_s":time.monotonic()-t,"cpu_s_parent":time.process_time()-cpu,"rss_kib":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss},sort_keys=True))
if __name__=="__main__":run(*(Path(x).resolve() for x in sys.argv[1:]))
