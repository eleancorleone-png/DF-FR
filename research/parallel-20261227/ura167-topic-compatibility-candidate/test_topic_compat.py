import hashlib,json,os,shutil,sys,subprocess,time,resource
from pathlib import Path
from importlib.metadata import version
import df_fr_runtime as oldrt

def sha(b):return hashlib.sha256(b).hexdigest()
def enc(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def require(ok,why):
    if not ok:raise AssertionError(why)
def tree_hash(root):
    out={}
    for p in root.rglob("*"):
        require(not p.is_symlink(),"SYMLINK")
        if p.is_file() and "__pycache__" not in p.parts:out[p.relative_to(root).as_posix()]=sha(p.read_bytes())
    return out
def readjson(p):return json.loads(p.read_bytes())
def writejson(p,v):p.write_bytes(enc(v));return sha(p.read_bytes())
def run(root,old_ref,new_ref):
    t=time.monotonic();cpu=time.process_time();p=readjson(root/"protocol.json");catalog=readjson(root/"topic-catalog.json")
    require(version("df-fr-runtime")==p["runtime_version"],"VERSION")
    require(sha((root/"ura_reference.py").read_bytes())==p["candidate_sha256"] and sha(enc(catalog))==p["topic_catalog_sha256"],"FROZEN_PINS")
    original=Path(oldrt.__file__).parent;source_before=tree_hash(original)
    require(source_before["ura_reference.py"]==p["old_source_sha256"],"ORIGINAL_SOURCE_PIN")
    old_before=tree_hash(old_ref);new_before=tree_hash(new_ref)
    require(old_before["URA-LIVE-REFERENCE.json"]==p["old153_manifest_pin"] and new_before["URA-LIVE-REFERENCE.json"]==p["new167_manifest_pin"],"REFERENCE_PINS")
    candidate=root/"candidate";candidate.mkdir()
    shutil.copytree(original,candidate/"df_fr_runtime",ignore=shutil.ignore_patterns("__pycache__"))
    (candidate/"df_fr_runtime"/"ura_reference.py").write_bytes((root/"ura_reference.py").read_bytes())
    after_copy=tree_hash(candidate/"df_fr_runtime")
    require(after_copy=={**source_before,"ura_reference.py":p["candidate_sha256"]},"SOURCE_CLONE_DELTA")
    env=dict(os.environ);env.pop("PYTHONPATH",None);env.pop("PYTHONHOME",None)
    def query(where,refr,pin,selector):
        a=subprocess.run([sys.executable,"-B","-m","df_fr_runtime.cli","ura-reference",str(refr),selector,"--manifest-sha256",pin],cwd=where,env=env,capture_output=True,timeout=30)
        if a.returncode==0:
            require(not a.stderr,"CLI_STDERR")
            o=json.loads(a.stdout)
            return {"exit":0,"sha256":sha(a.stdout),"bytes":len(a.stdout),"out":o}
        require(a.returncode==2 and not a.stdout,"CLI_CONTROL_EXIT")
        return {"exit":2,"sha256":sha(a.stderr),"bytes":len(a.stderr),"out":json.loads(a.stderr)}
    def counts(o):return [o["base_asset_count"],o["additive_asset_count"],o["experiment_count"]]
    def scope(o):
        require(o["scope"]=="RESEARCH_ONLY_NO_ESA" and o["esa_granted"] is False and o["real_execution_authorized"] is False and o["registry_admission"] is False and o["task_admission"] is False and o["real_orders"]==0,"CLI_SCOPE")
    controls=[];old_comparison=[]
    for selector in p["old_base_queries"]:
        a=query(root,old_ref,p["old153_manifest_pin"],selector);b=query(candidate,old_ref,p["old153_manifest_pin"],selector)
        require(a["exit"]==b["exit"]==0 and a["sha256"]==b["sha256"] and a["out"]==b["out"] and counts(b["out"])==p["expected_old_counts"],"OLD153_BYTE_REGRESSION")
        scope(b["out"]);old_comparison.append({"selector":selector,"old_sha256":a["sha256"],"candidate_sha256":b["sha256"],"bytes":b["bytes"]})
    for selector in p["old_base_queries"]:
        b=query(candidate,new_ref,p["new167_manifest_pin"],selector)
        require(b["exit"]==0 and counts(b["out"])==p["expected_new_counts"],"NEW167_OLD_LOOKUP")
        scope(b["out"])
        if selector=="X06":require(b["out"]["experiment"]["id"]=="X06" and all(e["experiment_id"]=="X06" for e in b["out"]["additive_updates"]),"ORIGINAL_X_POOL_ONLY")
        controls.append({"id":"new167-"+selector,"exit":0,"sha256":b["sha256"],"bytes":b["bytes"]})
    topics=[]
    ids={v["asset_id"]:v for v in catalog.values()}
    for aid in p["topic_asset_ids"]:
        b=query(candidate,new_ref,p["new167_manifest_pin"],aid);o=b["out"];v=ids[aid]
        scope(o);require(b["exit"]==0 and counts(o)==p["expected_new_counts"] and o["asset"]["asset_id"]==aid and o["asset"]["content_hash"]==v["asset_content_hash"] and o["additive_parent_experiments"]==[],"TOPIC_ASSET")
        q=o["research_topic_reference"];require(q=={"topic_id":v["experiment_id"],"parent_asset_ids":v["parent_assets"],"result_commit":v["manifest_entry"]["result_commit"],"result_ref":v["result_ref"],"result_sha256":v["result_sha256"],"catalog_sha256":p["topic_catalog_sha256"],"scope":"REFERENCE_ONLY_NOT_EXPERIMENT_POOL","task_admission":False,"real_execution_authorized":False,"esa_granted":False},"TOPIC_REFERENCE")
        topics.append({"asset_id":aid,"content_hash":v["asset_content_hash"],"exit":0,"sha256":b["sha256"],"bytes":b["bytes"],"topic":q})
    def refusal(name,refr,pin,sel,reason):
        a=query(candidate,refr,pin,sel);require(a["exit"]==2 and a["out"]=={"status":"REFUSED","reason":reason,"real_orders":0},name+":"+str(a["out"]))
        controls.append({"id":name,"exit":2,"reason":reason,"sha256":a["sha256"],"bytes":a["bytes"]})
    refusal("new_topic_not_pool",new_ref,p["new167_manifest_pin"],"EBR00","REFERENCE_NOT_FOUND")
    refusal("wrong_manifest_pin",new_ref,"0"*64,p["old_base_queries"][0],"MANIFEST_HASH_OR_PATH_MISMATCH")
    # Mutate only new case-specific independent copies of public reference fixture.
    def alteration(name,source,mutate,reason):
        local=root/("negative-"+name);shutil.copytree(source,local)
        mf=local/"URA-LIVE-REFERENCE.json";m=readjson(mf);mutate(local,m)
        pin=writejson(mf,m);refusal(name,local,pin,p["old_base_queries"][0],reason)
    def edit_e(local,m,i,fn):
        d=m["additive_deltas"][i];q=local/d["evidence_file"];v=readjson(q);fn(v);d["evidence_sha256"]=writejson(q,v)
    alteration("future_parent_order",new_ref,lambda l,m:m["additive_deltas"].__setitem__(slice(37,39),list(reversed(m["additive_deltas"][37:39]))),"TOPIC_PARENT_NOT_PREVIOUS")
    alteration("wrong_result_ref",new_ref,lambda l,m:edit_e(l,m,37,lambda e:e.__setitem__("raw_result_sha256","0"*64)),"TOPIC_CATALOG_MISMATCH")
    alteration("bad_result_commit",new_ref,lambda l,m:m["additive_deltas"][37].__setitem__("result_commit","0"*40),"TOPIC_CATALOG_MISMATCH")
    alteration("fake_esa",new_ref,lambda l,m:edit_e(l,m,37,lambda e:e.__setitem__("esa_granted",True)),"DELTA_SCOPE")
    alteration("topic_as_old_x",new_ref,lambda l,m:edit_e(l,m,37,lambda e:e.__setitem__("experiment_id","X06")),"TOPIC_NOT_EXPERIMENT_POOL")
    alteration("old_unknown_parent",old_ref,lambda l,m:edit_e(l,m,0,lambda e:e.__setitem__("base_assets",["UNKNOWN-BASE"])),"DELTA_MISSING_PARENT")
    alteration("delta_limit",new_ref,lambda l,m:m["additive_deltas"].extend(m["additive_deltas"][:16]),"DELTA_LIMIT")
    def unknown_topic(local,m):
        d=m["additive_deltas"][37];a=readjson(local/d["asset_file"]);e=readjson(local/d["evidence_file"])
        a["asset_id"]="URA-UNREVIEWED-TOPIC";a["content_hash"]=sha(enc({k:v for k,v in a.items() if k!="content_hash"}))
        e["new_asset_id"]=a["asset_id"];e["new_asset_content_hash"]=a["content_hash"];e["experiment_id"]="UNREVIEWED"
        path="experiments/unreviewed-topic";q=local/path;q.mkdir()
        d["asset_file"]=path+"/asset-delta.jsonl";d["evidence_file"]=path+"/evidence-delta.json"
        d["asset_sha256"]=writejson(local/d["asset_file"],a);d["evidence_sha256"]=writejson(local/d["evidence_file"],e)
    alteration("unreviewed_topic",new_ref,unknown_topic,"TOPIC_UNREVIEWED")
    require(tree_hash(old_ref)==old_before and tree_hash(new_ref)==new_before and tree_hash(original)==source_before and tree_hash(candidate/"df_fr_runtime")==after_copy,"READONLY_CHANGED")
    print(json.dumps({"status":"PASS_SCOPED_153_167_REFERENCE_TOPIC_COMPATIBILITY","old_comparison":old_comparison,"new_topics":topics,"controls":controls,
        "catalog_sha256":p["topic_catalog_sha256"],"source_only_clone":True,"runtime_version":version("df-fr-runtime"),"candidate_source_sha256":after_copy["ura_reference.py"],
        "source_file_count":len(source_before),"only_source_changed":"ura_reference.py","old_ref_file_count":len(old_before),"new_ref_file_count":len(new_before),
        "all_original_source_and_reference_hashes_unchanged":True,"candidate_tree_unchanged_on_readback":True,"experiment_count":10,"new_asset_count":167,"task_admission":False,"registry_admission":False,"esa_granted":False,"real_orders":0,"worker_runs":0,"market_rows":0,"wall_s":time.monotonic()-t,"cpu_s_parent":time.process_time()-cpu,"rss_kib":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss},sort_keys=True))
if __name__=="__main__":run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve())
