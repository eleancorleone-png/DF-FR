import argparse,difflib,hashlib,json,os,shutil
from pathlib import Path
p=argparse.ArgumentParser()
for k in ("base","module","out"):p.add_argument("--"+k,type=Path,required=True)
a=p.parse_args();os.umask(0o077)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def read(p,h):b=p.read_bytes();assert sha(b)==h;return b
oldmap=json.loads(read(a.base/"source-map.json","3dab432fe9d66183b9af0156d7a0000e7a6b7dac75b42cbcd4fc57adb25a75a5"))["new"]
assert all(sha((a.base/"candidate"/n).read_bytes())==h for n,h in oldmap.items())
a.out.mkdir(mode=0o700,exist_ok=False);dest=a.out/"candidate";shutil.copytree(a.base/"candidate",dest);root=dest/"src/df_fr_runtime"
module=read(a.module,"72b784a2011b2950f07e70aae14883ce9b3e7ad880d89185e8f9524b9866f877")
(root/"monthly_declared.py").write_bytes(module)
def replace(n,old,new):
    p=root/n;s=p.read_text();assert s.count(old)==1,(n,old,s.count(old));p.write_text(s.replace(old,new))
pins={n:sha((root/n).read_bytes()) for n in ("monthly_declared.py","faber_kernel.py","portfolio_target.py","source_bound_portfolio.py")}
pintext=repr(pins);implementation=sha(canon(pins))
replace("research_catalog.py","MAX_CATALOG_BYTES=16384",f"""from . import monthly_declared as M
DECLARED_PINS={pintext}
DECLARED_IMPLEMENTATION_SHA="{implementation}"
MAX_CATALOG_BYTES=16384""")
replace("research_catalog.py","need(family in (FAMILY,MINI_FAMILY,FB.FAMILY,FC.FAMILY)","need(family in (FAMILY,MINI_FAMILY,FB.FAMILY,FC.FAMILY,M.FAMILY)")
replace("research_catalog.py","    if family==MINI_FAMILY:",'''    if family==M.FAMILY:
        need(digest(DECLARED_PINS)==DECLARED_IMPLEMENTATION_SHA,"CATALOG_BUILTIN_IMPLEMENTATION_PIN")
        pins=DECLARED_PINS
    elif family==MINI_FAMILY:''')
replace("research_catalog.py","def profile(p):\n",'''def profile(p):
    if type(p) is dict and p.get("family")==M.FAMILY:return M.reviewed_profile(p)
''')
replace("research_catalog.py","def find(m,ident):",'''@dataclass(frozen=True)
class DataBoundCatalogSpec(CatalogSpec):
    data_bytes:bytes
    def data(self):return json.loads(self.data_bytes)
    @property
    def source_sha256(self):return self.captured_profile()["parameters"]["source_contract_sha256"]
    @property
    def market_id(self):return "REFERENCE.DECLARED_MONTHLY.DATA_BOUND_RESEARCH_ONLY"
    def plan(self):
        p=self.captured_profile();return {**ExperimentSpec.plan(self),
          "schema":"df-fr/reviewed-monthly-declared-plan/v0.1","scope":M.SCOPE,"adapter":M.ADAPTER,
          "catalog_sha256":self.catalog_sha256,"catalog_release":self.catalog_release,"profile_sha256":self.profile_sha256,
          "family":M.FAMILY,"role":p["parameters"]["role"],"source_sha256":self.source_sha256,"capture_sha256":p["parameters"]["capture_sha256"],"context_sha256":p["parameters"]["context_sha256"],
          "data_mode":p["parameters"]["data_mode"],"source_review_digests_not_legal_proof":True,"first_availability":"UNKNOWN" if p["parameters"]["data_mode"]=="EXPOSED_HISTORICAL_REVIEWED" else "SYNTHETIC_LOGICAL_CLOCK_ONLY",
          "historical_data_access":p["parameters"]["data_mode"]=="EXPOSED_HISTORICAL_REVIEWED",
          "independent_financial_evidence":"NOT_ESTABLISHED","decision_eligible":False,"real_execution_authorized":False}

def data_obj_for(m,p,data):
    from .contract import LIMIT_BYTES
    M.match_review(p,data);verify_family(M.FAMILY)
    v=p["parameters"];o={"schema":M.SCHEMA_DEV if v["role"]=="development" else M.SCHEMA_OBS,
      "experiment_id":p["experiment_id"],"run_id":"catalog-"+p["experiment_id"].lower(),"branch":"B",
      "scope":M.SCOPE,"adapter":M.ADAPTER,"protocol_sha256":digest(p),"implementation_sha256":DECLARED_IMPLEMENTATION_SHA,
      "seed":0,"seed_version":M.SEED_VERSION,"budget_version":M.BUDGET_VERSION,"budget_sha256":digest(p["budget"]),
      "catalog_sha256":digest(m),"catalog_release":m["release"],"profile_sha256":digest(p),"manifest":m,"data":data}
    need(len(canonical(o))<=LIMIT_BYTES,"DECLARED_CAPTURE_ENVELOPE_LIMIT")
    return o

def parse_data(o):
    m=manifest(o["manifest"]);p=find(m,o["experiment_id"]);need(p["family"]==M.FAMILY,"DECLARED_FAMILY")
    need(canonical(o)==canonical(data_obj_for(m,p,o["data"])),"DECLARED_CAPTURE_SPEC_MISMATCH")
    return DataBoundCatalogSpec(o["experiment_id"],o["run_id"],"B",o["protocol_sha256"],o["implementation_sha256"],
      o["seed"],o["seed_version"],o["budget_version"],o["budget_sha256"],digest(o),o["catalog_sha256"],
      o["catalog_release"],o["profile_sha256"],canonical(m),canonical(o["data"]))

def find(m,ident):''')
replace("research_catalog.py","def parse_obj(o):\n",'''def parse_obj(o):
    if type(o) is dict and o.get("schema") in (M.SCHEMA_DEV,M.SCHEMA_OBS):return parse_data(o)
''')
replace("research_catalog.py","def freeze(ident,catalog_sha,profile_sha):",'''def freeze(ident,catalog_sha,profile_sha,data_raw=None):''')
replace("research_catalog.py","    o=obj_for(m,p);parse_obj(o);return canonical(o)",'''    if p["family"]==M.FAMILY:
        from .contract import LIMIT_BYTES
        v=p["parameters"]
        need(type(data_raw) is bytes and len(data_raw)<=LIMIT_BYTES and len(data_raw)==v["capture_bytes"] and sha256(data_raw).hexdigest()==v["capture_sha256"],"DECLARED_PRIVATE_CAPTURE_PIN")
        try:data=json.loads(data_raw,object_pairs_hook=_pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError("NONFINITE")))
        except (ValueError,TypeError,UnicodeError,RecursionError):raise ResearchCatalogError("DECLARED_PRIVATE_CAPTURE_JSON") from None
        need(data_raw==canonical(data),"DECLARED_PRIVATE_CAPTURE_CANONICAL")
        o=data_obj_for(m,p,data);parse_obj(o);return canonical(o)
    need(data_raw is None,"UNEXPECTED_PRIVATE_CAPTURE")
    o=obj_for(m,p);parse_obj(o);return canonical(o)''')
replace("research_catalog.py","def wrap(spec,result):\n",'''def wrap(spec,result):
    if type(spec) is DataBoundCatalogSpec:
        return {"status":"COMPLETED_DECLARED_MONTHLY_RESEARCH_ONLY",**spec.plan(),"result":result,"result_sha256":digest(result)}
''')
replace("research_catalog.py","def validate_captured(spec):\n    m=manifest(json.loads(spec.manifest_bytes));p=find(m,spec.experiment_id)",'''def validate_captured(spec):
    m=manifest(json.loads(spec.manifest_bytes));p=find(m,spec.experiment_id)
    if type(spec) is DataBoundCatalogSpec:
        need(spec==parse_data(data_obj_for(m,p,spec.data())),"DECLARED_CAPTURE_MISMATCH")
        return p''')
replace("research_catalog.py","    p=validate_captured(spec)\n    if p[\"family\"]==FC.FAMILY:",'''    p=validate_captured(spec)
    if type(spec) is DataBoundCatalogSpec:
        result=M.calculate(spec.data());return wrap(spec,result)
    if p["family"]==FC.FAMILY:''')
replace("research_catalog.py","        p=validate_captured(spec)\n        if p[\"family\"]==FC.FAMILY:",'''        p=validate_captured(spec)
        if type(spec) is DataBoundCatalogSpec:
            result=receipt["result"];return M.verify(spec.data(),result) and canonical(receipt)==canonical(wrap(spec,result))
        if p["family"]==FC.FAMILY:''')
replace("contract.py","    if type(obj) is dict and obj.get('schema') in ('df-fr/fixed-catalog-contract-fixture-spec/v0.1'", """    if type(obj) is dict and obj.get('schema') in ('df-fr/reviewed-monthly-declared-development/v0.1','df-fr/reviewed-monthly-declared-observation/v0.1'):
        from .research_catalog import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema') in ('df-fr/fixed-catalog-contract-fixture-spec/v0.1'""")
replace("cli.py","p.add_argument('--profile-sha256',required=True)","p.add_argument('--profile-sha256',required=True);p.add_argument('--data-stdin',action='store_true')")
replace("cli.py","            payload=research_catalog.freeze(ns.experiment_id,ns.catalog_sha256,ns.profile_sha256)",'''            if ns.data_stdin:
                payload=research_catalog.freeze(ns.experiment_id,ns.catalog_sha256,ns.profile_sha256,sys.stdin.buffer.read(LIMIT_BYTES+1))
            else:payload=research_catalog.freeze(ns.experiment_id,ns.catalog_sha256,ns.profile_sha256)''')
replace("task_store.py","        verify_parent(db,spec)\n    r = db.execute",'''        verify_parent(db,spec)
    from .research_catalog import DataBoundCatalogSpec
    if type(spec) is DataBoundCatalogSpec:
        from .monthly_declared import verify_parent_db
        verify_parent_db(db,spec)
    r = db.execute''')
replace("task_store.py","            verify_parent(db,spec)\n        if db.execute('SELECT 1 FROM tasks",'''            verify_parent(db,spec)
        from .research_catalog import DataBoundCatalogSpec
        if type(spec) is DataBoundCatalogSpec:
            from .monthly_declared import verify_parent_db
            verify_parent_db(db,spec)
        if db.execute('SELECT 1 FROM tasks''')
replace("batch_worker.py","def dependency(spec):\n",'''def dependency(spec):
    from .research_catalog import DataBoundCatalogSpec
    if type(spec) is DataBoundCatalogSpec:
        try:
            from .monthly_declared import MISSING if False else pin
        except SyntaxError:raise
'''.replace("            from .monthly_declared import MISSING if False else pin\n        except SyntaxError:raise","            from .monthly_declared import pin,FAMILY\n            from .research_catalog import verify_family\n            verify_family(FAMILY);pin();return None\n        except (ValueError,OSError):return \"FIXED_RESEARCH_FAMILY_PIN_MISMATCH\""))
# Dedicated batch status; old family flags remain unchanged.
replace("batch_worker.py","feedback_seen=False;other_seen=False","feedback_seen=False;other_seen=False;declared_seen=False")
replace("batch_worker.py","                if spec.captured_profile()[\"family\"] in (FEEDBACK_FAMILY,FEEDBACK_CHILD_FAMILY):feedback_seen=True",'''                from .research_catalog import DataBoundCatalogSpec
                if type(spec) is DataBoundCatalogSpec:declared_seen=True
                elif spec.captured_profile()["family"] in (FEEDBACK_FAMILY,FEEDBACK_CHILD_FAMILY):feedback_seen=True''')
replace("batch_worker.py","    return {'status':'BOUNDED_RESEARCH_CATALOG_MATURE_FEEDBACK_DRAIN_COMPLETE'","    return {'status':('BOUNDED_DECLARED_MONTHLY_RESEARCH_DRAIN_COMPLETE' if not (feedback_seen or catalog_seen or mini_seen or experiment_seen or research_seen or other_seen) else 'BOUNDED_MIXED_RESEARCH_DRAIN_COMPLETE') if declared_seen else 'BOUNDED_RESEARCH_CATALOG_MATURE_FEEDBACK_DRAIN_COMPLETE'")
replace("research_projection.py","def kind(spec):\n",'''def kind(spec):
    from .research_catalog import DataBoundCatalogSpec
    if type(spec) is DataBoundCatalogSpec:return "DECLARED_MONTHLY_"+spec.data()["role"].upper()+"_RESEARCH_ONLY"
''')
replace("research_projection.py","    r=receipt[\"result\"]\n",'''    r=receipt["result"]
    from .research_catalog import DataBoundCatalogSpec
    if type(spec) is DataBoundCatalogSpec:
        ans=take(r,("status","profile_sha256","panel_sha256","lock_sha256","structural_candidate_count","unique_economic_paths","duplicate_structure_paths","fee_sensitivity_points","economics_evaluations","economic_period_steps","observation_status","formal_qualification","independent_financial_evidence"))
        for k in ("declared_candidate_id_budgets","arm_behavioral_path_counts","arm_behavioral_duplicates","behavioral_budget_equal","arm_observation_coverage"):
            if k in r:ans[k]=r[k]
        return ans
''')
replace("research_projection.py",'    elif classification=="EXPOSED_HISTORICAL_ARCHIVED_AGGREGATES":','''    elif classification.startswith("DECLARED_MONTHLY_"):
        for k in ("data_mode","role","capture_sha256","context_sha256","source_sha256","first_availability","independent_financial_evidence"):info[k]=p[k]
        info["limits"]+=["reviewed capture identity only, source license digests not legal proof; preceding month labels not actual availability; explicit cash and cost; bounded Fraction verification, not market acquisition or qualification"]
    elif classification=="EXPOSED_HISTORICAL_ARCHIVED_AGGREGATES":''')
replace("projection.py","        cultivation_tasks=db.execute",'''        declared_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema') IN ('df-fr/reviewed-monthly-declared-development/v0.1','df-fr/reviewed-monthly-declared-observation/v0.1')").fetchone()[0]
        declared_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='BOUNDED_DECLARED_MONTHLY_RESEARCH_ONLY'").fetchone()[0]
        cultivation_tasks=db.execute''')
replace("projection.py","    if cultivation_tasks:",'''    if declared_tasks:
        scope=scope.replace("LOCAL_SYNTHETIC_RUNTIME_READ_MODEL","LOCAL_RESEARCH_RUNTIME_READ_MODEL",1)
        scope += "_PLUS_DECLARED_MONTHLY_RESEARCH"
        domains["overview"][2]["label"]="Submitted research task results"
        domains["controls"][0]["label"]="Claimed tasks"
        domains["overview"][0]["value"]="BOUNDED_DECLARED_MONTHLY_RESEARCH_ONLY"
        domains["research"].append(row("declared-monthly-research-receipts","Declared monthly research receipts",declared_receipts,"tasks","items"))
    if cultivation_tasks:''')
replace("projection.py","+typed_batch_tasks+cultivation_tasks\n","+typed_batch_tasks+cultivation_tasks+declared_tasks\n")
replace("projection.py","typed_batch_tasks,cultivation_tasks))>1:","typed_batch_tasks,cultivation_tasks,declared_tasks))>1:")
old="0.5.14.post3+ura170.1.ebr05.faber1.ket01.sourcebound2.pair1.readside1.cultivation1"
replace("__init__.py",old,old+".declared1")
p=dest/"pyproject.toml";s=p.read_text();assert s.count(old)==1;p.write_text(s.replace(old,old+".declared1"))
newmap={str(p.relative_to(dest)):sha(p.read_bytes()) for p in sorted(dest.rglob("*")) if p.is_file()}
changes=sorted(n for n in newmap if oldmap.get(n)!=newmap[n])
assert all(sha((a.base/"candidate"/n).read_bytes())==h for n,h in oldmap.items())
for n in changes:
 if n.endswith(".py"):compile((dest/n).read_bytes(),n,"exec")
patch=""
for n in changes:
 v=(a.base/"candidate"/n).read_text().splitlines(True) if n in oldmap else []
 patch+="".join(difflib.unified_diff(v,(dest/n).read_text().splitlines(True),fromfile="a/"+n,tofile="b/"+n))
(a.out/"candidate.patch").write_text(patch)
(a.out/"source-map.json").write_bytes(canon({"base":oldmap,"new":newmap,"changed":changes}))
print(json.dumps({"implementation_sha256":implementation,"files":len(newmap),"changed":changes,"patch_sha256":sha((a.out/"candidate.patch").read_bytes()),"source_map_sha256":sha((a.out/"source-map.json").read_bytes())}))
