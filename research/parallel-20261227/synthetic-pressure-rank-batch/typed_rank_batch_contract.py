"""Sealed 16-slot synthetic D/P profile. Old v0.1 contract remains byte exact."""
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from .contract import canonical,digest,ContractError,LIMIT_BYTES
from .research_experiment import ExperimentSpec,checked_hash
from . import typed_rank_contract as V1
import json
from importlib.metadata import version,PackageNotFoundError
import sys
need=V1.need
exact_fields=V1.exact_fields
NAMES,DEV,CAL,TEST,PRECISION=V1.NAMES,V1.DEV,V1.CAL,V1.TEST,V1.PRECISION
astid,signals,metric,expected_ledger,rank_metrics,select,validate_panel=V1.astid,V1.signals,V1.metric,V1.expected_ledger,V1.rank_metrics,V1.select,V1.validate_panel
PROTOCOL="7021734e6a8295f0030bbeb17fd4c1cfdb922623ae8a50babd510c75e5b1cc1c"
BASE_PINS={"typed_rank_batch_protocol.json":PROTOCOL,
           "typed_rank_batch_entry.py":"ecc33a07f021a2702ec27b9a555605a982d4dfa698ceea2218c326ad750b0c9c",
           "typed_rank_contract.py":"8e3400b1da165da973e1484edb79cac87fa8112c0f1619a77c6f9eafeef06baa",
           "typed_rank_compute.py":"7ff5443d7c628fc6e39b5a748e1d4d2698a3a53bfbe7f83630ab845357569878",
           "typed_rank_batch_compute.py":"c75f5f808d451364706a6cce5e6bfae2d601f4a638d47c21cf57c608bff71e5a"}
IMPLEMENTATION=digest({**BASE_PINS,"typed_rank_batch_contract.py":sha256(Path(__file__).read_bytes()).hexdigest()})
PREP="df-fr/typed-pressure-rank-batch-prepare-spec/v0.2"
CHILD="df-fr/typed-pressure-rank-batch-child-spec/v0.2"
SCOPE="SEALED_SYNTHETIC_PRESSURE_RANK_16_SLOT_RESEARCH_ONLY"
BUDGET={"slots":16,**V1.BUDGET}
def pin():
    V1.pin()
    root=Path(__file__).resolve().parent
    for n,h in BASE_PINS.items():need(sha256((root/n).read_bytes()).hexdigest()==h,"TYPED_BATCH_SOURCE_PIN")
def manifest():
    raw=Path(__file__).with_name("typed_rank_batch_protocol.json").read_bytes()
    need(sha256(raw).hexdigest()==PROTOCOL,"TYPED_BATCH_MANIFEST_PIN")
    m=json.loads(raw);slots=m["slots"]
    need([s["slot"] for s in slots]==list(range(16)) and len({s["gp_seed"] for s in slots})==16,"TYPED_BATCH_MANIFEST")
    return slots
def profile(slot):
    need(type(slot) is int and 0<=slot<16,"TYPED_BATCH_SLOT")
    return manifest()[slot]
def dependency(spec):
    expected=(3,12) if spec.role=="prepare" else (3,13)
    if sys.version_info[:2]!=expected:return "TYPED_BATCH_WRONG_INTERPRETER"
    pkgs=(("numpy","2.3.5"),("deap","1.4.3")) if spec.role=="prepare" else (("nautilus-trader","2.0.0rc11"),)
    for n,w in pkgs:
        try:a=version(n)
        except PackageNotFoundError:return n+":NOT_INSTALLED"
        if a!=w:return n+":VERSION_MISMATCH"
    return None
def scene_meta(scenes,slot):
    r=V1.scene_meta(scenes)
    return {**r,"slot":slot,"source_protocol":PROTOCOL,"profile_sha256":digest(profile(slot))}
@dataclass(frozen=True)
class BatchRankSpec(ExperimentSpec):
    slot:int
    role:str
    control_sha256:str
    parent:dict|None
    panel:tuple
    nominations:dict|None
    @property
    def market_id(self):return "SYNTHETIC.TYPED_PRESSURE_RANK_BATCH_ONLY"
    def plan(self):
        return {**super().plan(),"schema":"df-fr/typed-pressure-rank-batch-plan/v0.2","scope":SCOPE,
                "adapter":"typed_pressure_rank_batch_"+self.role,"slot":self.slot,"role":self.role,"control_sha256":self.control_sha256,
                "parent":self.parent,"panel_sha256":digest(list(self.panel)),"nominations":self.nominations}
def obj(slot,role,control,parent=None,panel=None,nominations=None):
    return {"schema":PREP if role=="prepare" else CHILD,"experiment_id":"TYPED_PRESSURE_RANK_BATCH_V2",
            "run_id":f"{role}-{slot:02d}","slot":slot,"branch":"B","role":role,
            "scope":SCOPE,"protocol_sha256":PROTOCOL,"implementation_sha256":IMPLEMENTATION,
            "seed":profile(slot)["gp_seed"],"seed_version":"TYPED_RANK_BATCH_SLOT_V2","budget_version":"TYPED_RANK_BATCH_BUDGET_V2",
            "budget_sha256":digest(BUDGET),"control_sha256":control,"parent":parent,"panel":panel or [],"nominations":nominations}
def parse_obj(o):
    need(type(o) is dict and o.get("role") in ("prepare","native"))
    exact_fields(o,("schema","experiment_id","run_id","slot","branch","role","scope","protocol_sha256","implementation_sha256","seed","seed_version","budget_version","budget_sha256","control_sha256","parent","panel","nominations"))
    slot=o["slot"];profile(slot);role=o["role"];control=checked_hash(o["control_sha256"]);par=o["parent"];panel=o["panel"];nom=o["nominations"]
    need(o==obj(slot,role,control,par,panel,nom),"TYPED_RANK_SPEC_MISMATCH")
    if role=="prepare":need(par is None and panel==[] and nom is None)
    else:
        exact_fields(par,("task_key","spec_sha256","result_sha256","receipt_sha256","generation"))
        for k in ("task_key","spec_sha256","result_sha256","receipt_sha256"):checked_hash(par[k])
        need(type(par["generation"]) is int and par["generation"]>=1)
        exact_fields(nom,("D","P"))
        for v in nom.values():
            if v is not None:checked_hash(v)
        validate_panel(panel,nom)
    need(len(canonical(o))<=LIMIT_BYTES,"TYPED_RANK_CHILD_TOO_LARGE")
    return BatchRankSpec(o["experiment_id"],o["run_id"],"B",PROTOCOL,IMPLEMENTATION,profile(slot)["gp_seed"],o["seed_version"],o["budget_version"],o["budget_sha256"],digest(o),slot,role,control,par,tuple(panel),nom)
def freeze_prepare(slot,control):
    pin();o=obj(slot,"prepare",checked_hash(control));parse_obj(o);return canonical(o)
def parent_projection(db,parent_key,receipt_sha):
    # Same task transaction and original generation fencing, never open another DB.
    from . import task_store,worker
    spec,state,r=task_store._load(db,parent_key)
    need(isinstance(spec,BatchRankSpec) and spec.role=="prepare" and state=="COMPLETED" and r is not None,"TYPED_PARENT_NOT_COMPLETED")
    claim=worker._claim(db,parent_key)
    need(claim is not None and claim[2]=="COMMITTED","TYPED_PARENT_NOT_COMMITTED")
    need(digest(r)==receipt_sha,"TYPED_PARENT_RECEIPT_PIN")
    v=r["result"];need(v["status"]=="PREPARED_SYNTHETIC_RANK_ONLY","TYPED_PARENT_HOLD")
    return obj(spec.slot,"native",spec.control_sha256,{"task_key":parent_key,"spec_sha256":spec.spec_sha256,"result_sha256":r["result_sha256"],"receipt_sha256":receipt_sha,"generation":claim[0]},v["panel"],v["nominations"])
def freeze_child(path,parent_key,receipt_sha):
    from . import task_store
    pin();checked_hash(parent_key);checked_hash(receipt_sha)
    with task_store._open(path,"ro") as db:
        db.execute("BEGIN");o=parent_projection(db,parent_key,receipt_sha);parse_obj(o)
    return canonical(o)
def verify_parent(db,spec):
    if spec.role=="native":
        p=spec.parent;need(parse_obj(parent_projection(db,p["task_key"],p["receipt_sha256"]))==spec,"TYPED_PARENT_PROJECTION_MISMATCH")
def verify_generation(r,rows,seed):
    need(r["seed"]==seed and r["fixture"]==digest(rows) and len(r["attempts"])==48)
    ids=set();accepted={};counts={"ACCEPTED":0,"DUPLICATE":0,"REJECTED":0}
    for i,a in enumerate(r["attempts"],1):
        need(a["attempt"]==i and a["seed"]==seed and all(j in accepted and j<i for j in a["parents"]))
        status=a["outcome"];need(status in counts);counts[status]+=1
        if status in ("ACCEPTED","DUPLICATE"):
            id=astid(a["ast"]);need(id==a["id"])
            if status=="ACCEPTED":
                need(id not in ids);ids.add(id);accepted[i]=a
                s=signals(a["ast"],rows);need(a["behavior_sha"]==digest(s) and a["true_count"]==sum(v is True for v in s))
            else:need(id in ids)
    need(counts==r["counts"] and all(v in accepted for v in r["selection"]))
def verify_prepare(spec,r):
    if r.get("status")=="HOLD_TYPED_PREPARE":
        return type(r.get("reason")) is str and type(r.get("partial")) is dict and set(r["partial"])<={"generation","outcomes","nominations"} and r.get("real_orders")==0
    need(r["status"]=="PREPARED_SYNTHETIC_RANK_ONLY" and r["real_orders"]==0 and r["real_market_data"] is False and r["no_frozen_oos_read"] is True)
    scenes=r["scenes"];need(digest(scene_meta(scenes,spec.slot))==spec.control_sha256)
    verify_generation(r["generation"],scenes["generation"],spec.seed)
    seen={};outs=r["outcomes"];need(len(outs)==48)
    for a,o in zip(r["generation"]["attempts"],outs):
        need(o["attempt"]==a["attempt"] and o["generation_outcome"]==a["outcome"])
        if a["outcome"]!="ACCEPTED":need(o["status"]=="GENERATION_"+a["outcome"]);continue
        ast=a["ast"];need(o["id"]==a["id"] and o["ast"]==ast)
        seq=[signals(ast,scenes[n]) for n in DEV];key=digest(seq)
        need(o["behavior_sha256"]==key)
        if key in seen:need(o["status"]=="BEHAVIOR_DUPLICATE" and o["representative"]==seen[key]);continue
        seen[key]=a["id"]
        if not any(True in v and False in v for v in seq):need(o["status"]=="NON_DYNAMIC");continue
        need(o["status"]=="SCORED")
        mets=[]
        for n in (*DEV,CAL):
            s=signals(ast,scenes[n]);m=metric(expected_ledger(scenes[n],s),scenes[n]);need(o["metrics"][n]==m);mets.append(m)
        need(o["ranking"]==rank_metrics(mets[:2],mets[2]))
    nom=select(outs);need(nom==r["nominations"])
    validate_panel(r["panel"],nom)
    for x in r["panel"]:need(x["rows"]==scenes[x["scene"]])
    need(r["cash"]=={n:metric(expected_ledger(scenes[n],[None]*5+[False]*115),scenes[n]) for n in (*DEV,CAL)})
    return True
def wrap(spec,result):
    return {"status":"COMPLETED_FIXED_TYPED_BATCH_"+("PREPARE" if spec.role=="prepare" else "NATIVE"),**spec.plan(),"result":result,"result_sha256":digest(result)}
def valid_result(spec,r):
    try:return verify_prepare(spec,r) if spec.role=="prepare" else V1.verify_native(spec,r)
    except (ValueError,TypeError,KeyError,OSError,RecursionError,OverflowError,AttributeError):return False
def verified_receipt(spec,receipt):
    try:
        pin();r=receipt["result"]
        if r.get("status")=="HOLD_TYPED_RESULT_VALIDATION":
            ok=(set(r)=={"status","reason","observed_result","real_orders"} and r["reason"]=="INDEPENDENT_RESULT_VALIDATION_REFUSED" and
                r["real_orders"]==0 and type(r["observed_result"]) is dict and r["observed_result"].get("status")!="HOLD_TYPED_RESULT_VALIDATION" and
                not valid_result(spec,r["observed_result"]))
        else:ok=valid_result(spec,r)
        return ok and canonical(receipt)==canonical(wrap(spec,r))
    except (ValueError,TypeError,KeyError,OSError,RecursionError,OverflowError,AttributeError):return False
def run(spec):
    pin();need(dependency(spec) is None,"TYPED_RANK_DEPENDENCY")
    from . import typed_rank_batch_compute as C
    r=C.prepare(spec) if spec.role=="prepare" else C.native(spec)
    if not valid_result(spec,r):r={"status":"HOLD_TYPED_RESULT_VALIDATION","reason":"INDEPENDENT_RESULT_VALIDATION_REFUSED","observed_result":r,"real_orders":0}
    out=wrap(spec,r);need(verified_receipt(spec,out),"TYPED_RANK_RECEIPT_ORACLE");return out
