"""Bounded research-evidence computation on two immutable published packets.
Never executes archived code, reruns a search, opens market data, or admits ESA.
Only fixed X06a EDGE aggregate recomputation and X01a result arithmetic.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json
import math
import statistics
from .contract import canonical,digest,_fields,_id,ContractError

SCHEMA="df-fr/fixed-research-evidence-spec/v0.1"
SCOPE="FIXED_RESEARCH_EVIDENCE_CHECK_ONLY"
PINS={
 "X06a":{
  "experiment.py":"a9e68e20c1cbefdd543413001b393860442b72b336ced94b684dd0579669fd25",
  "freeze.json":"2a8ddd45fd7dd449b06787f456b09dcee33f896d5d89644ff1651c7d073c1a5d",
  "aggregate-receipt.json":"5be559301bf5e0f211957c81b0edab1a7e42cacab4b37e3dc25347fcf0036012",
  "replica-edge.jsonl":"1cf61e1efc8d32426290f8a92e9a0be6a2a752bdcedd1988737409c4a8499c76"},
 "X01a":{
  "experiment.py":"45bfcaabc61294373a21dd83666d79edf73899d40c5f3c25d0942381a9113723",
  "freeze.json":"063bf4e20b92cc60370f43c4b5f0b1edadde0ba7c856a745c9d90aefd2347e88",
  "result.json":"c35da70f9fb7b40e555f9ff6791a758b6dd779b5f66131a8f558b94b8297763e"}
}
RESULT={"X06a":"aggregate-receipt.json","X01a":"result.json"}
CLASS={"X06a":"SYNTHETIC_ARCHIVED_AGGREGATES","X01a":"EXPOSED_HISTORICAL_ARCHIVED_AGGREGATES"}
class ResearchEvidenceError(ValueError):pass
def need(x,why):
    if not x:raise ResearchEvidenceError(why)
def read(root,name,pin):
    path=(root/name).resolve()
    need(root in path.parents and path.is_file(),"FIXED_EVIDENCE_PATH")
    with path.open("rb") as f:raw=f.read(65537)
    need(len(raw)<=65536 and sha256(raw).hexdigest()==pin,"FIXED_EVIDENCE_PIN")
    return raw.decode("utf-8")

@dataclass(frozen=True)
class EvidenceSpec:
    experiment_id:str;run_id:str;branch:str;packet:bytes;source_sha256:str;spec_sha256:str
    @property
    def market_id(self):return "RESEARCH_EVIDENCE_ONLY"
    def inputs(self):return json.loads(self.packet)
    def plan(self):
        return {"schema":"df-fr/fixed-research-evidence-plan/v0.1","experiment_id":self.experiment_id,
          "run_id":self.run_id,"branch":self.branch,"spec_sha256":self.spec_sha256,
          "source_sha256":self.source_sha256,"source_class":CLASS[self.experiment_id],"scope":SCOPE,
          "adapter":"fixed_archived_evidence_check_v1","market_id":self.market_id,
          "qualification":"NOT_EVALUATED","esa_granted":False,"real_execution_authorized":False,"real_orders":0,
          "archived_experiment_rerun":False,"new_market_requests":0}

def parse_obj(o):
    _fields(o,("schema","experiment_id","run_id","branch","scope","adapter","files"),"RESEARCH_EVIDENCE_FIELDS")
    selector=o["experiment_id"];run=_id(o["run_id"],"INVALID_RUN_ID")
    if type(selector) is not str or selector not in PINS or o["branch"]!="B" or o["scope"]!=SCOPE or o["adapter"]!="fixed_archived_evidence_check_v1":
        raise ContractError("RESEARCH_EVIDENCE_SCOPE")
    files=o["files"]
    if type(files) is not dict or set(files)!=set(PINS[selector]):
        raise ContractError("FIXED_EVIDENCE_FILES")
    if any(type(files[n]) is not str or sha256(files[n].encode("utf-8")).hexdigest()!=h for n,h in PINS[selector].items()):
        raise ContractError("FIXED_EVIDENCE_PIN")
    return EvidenceSpec(selector,run,"B",canonical(files),PINS[selector][RESULT[selector]],digest(o))

def freeze(root,selector,run_id):
    need(type(selector) is str and selector in PINS,"FIXED_EVIDENCE_SELECTOR")
    root=Path(root).resolve(); files={n:read(root,n,h) for n,h in PINS[selector].items()}
    need(all(read(root,n,h)==files[n] for n,h in PINS[selector].items()),"FIXED_EVIDENCE_CHANGED")
    o={"schema":SCHEMA,"experiment_id":selector,"run_id":run_id,"branch":"B","scope":SCOPE,
       "adapter":"fixed_archived_evidence_check_v1","files":files}
    parse_obj(o);return canonical(o)

def n12(x):
    need(type(x) in (float,int) and math.isfinite(x),"EVIDENCE_NONFINITE")
    return round(x,12)
def interval(x):return [n12(v) for v in x]
def docs(spec):
    files=spec.inputs();f=json.loads(files["freeze.json"]);r=json.loads(files[RESULT[spec.experiment_id]])
    need(f["code_sha256"]==PINS[spec.experiment_id]["experiment.py"] and r["code_sha256"]==f["code_sha256"]
         and r["freeze_sha256"]==PINS[spec.experiment_id]["freeze.json"] and r["esa_granted"] is False and r["real_orders"]==0,
         "EVIDENCE_PROVENANCE")
    return files,f,r
def summary(spec,result):
    return {"status":"COMPLETED_FIXED_RESEARCH_EVIDENCE_CHECK",**spec.plan(),"result":result,"result_sha256":digest(result)}

def expected(spec):
    """Independent expected result: derive solely from the frozen published totals."""
    files,f,r=docs(spec)
    if spec.experiment_id=="X06a":
        p=r["primary_and_secondary"]
        rec=p["edge_retention_recovery_effect"];util=p["edge_retention_static_utility_effect"]
        out={"selector":"X06a","checked_edge_replicas":rec["n"],"checked_arm_summary_rows":rec["n"]*r["arms"],
            "retention_recovery_mean":n12(rec["mean"]),"retention_recovery_ci97_5":interval(rec["ci97_5_paired_t"]),
            "retention_static_mean":n12(util["mean"]),"retention_static_ci97_5":interval(util["ci97_5_paired_t"]),
            "supports_joint_increment":p["supports_joint_increment"],"archived_attempt_count":r["total_attempts"],
            "archived_valid_scores":r["valid_scores"],"new_search_attempts":0,"new_historical_reads":0}
    else:
        out={"selector":"X01a","archived_target_count":r["target_count"],"historical_first_availability":r["historical_first_availability"],
             "baseline_mae_bps":n12(r["mae_baseline_bps"]),"challenger_mae_bps":n12(r["mae_challenger_bps"]),
             "paired_delta_bps":n12(r["paired_delta_bps"]),"relative_delta_fraction":n12(r["relative_delta_fraction"]),
             "archived_ci72":interval(r["block_sensitivity"]["72"]["delta_mae_ci95_descriptive"]),
             "disposition":r["disposition"],"sensitivity_intervals_exclude_zero_same_direction":r["sensitivity_intervals_exclude_zero_same_direction"],
             "new_search_attempts":0,"new_historical_reads":0}
    return summary(spec,out)

def run(spec):
    """Small deterministic differential computation, no original experiment functions."""
    files,f,r=docs(spec)
    if spec.experiment_id=="X06a":
        need(r["status"]=="SCOPED_ACTUAL_SYNTHETIC_NEGATIVE_JOINT_CRITERION" and f["scope"]=="PURE_SYNTHETIC_NOT_STAGE_A"
             and r["no_frozen_oos_read"] is True and r["new_market_requests"]==0,"X06A_SCOPE")
        rows=[json.loads(line) for line in files["replica-edge.jsonl"].splitlines()]
        need(len(rows)==32 and [x["replica"] for x in rows]==list(range(32)) and all(x["world"]=="EDGE" for x in rows),"X06A_EDGE_SCOPE")
        arms=("random:niche","random:topK","perturb:niche","perturb:topK")
        def contrast(key):
            vals=[]
            for x in rows:
                a=x["arms"];need(set(a)==set(arms),"X06A_ARM_SCOPE")
                vals.append(math.fsum([a[arms[0]][key],-a[arms[1]][key],a[arms[2]][key],-a[arms[3]][key]])/2)
            mean=statistics.mean(vals);margin=2.3555682821599135*statistics.stdev(vals)/math.sqrt(len(vals))
            return n12(mean),interval([mean-margin,mean+margin])
        rec,rc=contrast("recovered");util,uc=contrast("static")
        attempts=sum(x["attempts"] for x in r["group_summary"].values())
        valid=sum(x["status_counts"]["ACCEPTED"]+x["status_counts"]["DUPLICATE_DEV_BEHAVIOR"] for x in r["group_summary"].values())
        need(attempts==61440 and valid==attempts and r["total_attempts"]==attempts,"X06A_ARCHIVE_COUNT")
        out={"selector":"X06a","checked_edge_replicas":len(rows),"checked_arm_summary_rows":len(rows)*len(arms),
             "retention_recovery_mean":rec,"retention_recovery_ci97_5":rc,"retention_static_mean":util,"retention_static_ci97_5":uc,
             "supports_joint_increment":rc[0]>.25 and uc[0]>.2,"archived_attempt_count":attempts,"archived_valid_scores":valid,
             "new_search_attempts":0,"new_historical_reads":0}
    else:
        need(r["status"]=="SCOPED_EXPOSED_HISTORICAL_DESCRIPTION" and r["no_OOS_read"] is True and r["new_market_requests"]==0
             and r["new_search"] is False and r["historical_first_availability"]=="UNKNOWN","X01A_SCOPE")
        baseline,challenger=r["mae_baseline_bps"],r["mae_challenger_bps"]; delta=baseline-challenger
        need(baseline>0 and r["calibration_hour_count"]==1415 and r["target_count"]==744,"X01A_ARCHIVE_COUNT")
        c=r["block_sensitivity"];q=c["72"]["delta_mae_ci95_descriptive"];other=[c[k]["delta_mae_ci95_descriptive"] for k in ("24","168")]
        disposition="FIXED_COMPARISON_SUPPORTED" if q[0]>.1 else "FIXED_COMPARISON_REVERSED" if q[1]<-.1 else "UNRESOLVED"
        out={"selector":"X01a","archived_target_count":r["target_count"],"historical_first_availability":"UNKNOWN",
             "baseline_mae_bps":n12(baseline),"challenger_mae_bps":n12(challenger),"paired_delta_bps":n12(delta),
             "relative_delta_fraction":n12(delta/baseline),"archived_ci72":interval(q),"disposition":disposition,
             "sensitivity_intervals_exclude_zero_same_direction":bool((q[0]>0 and all(v[0]>0 for v in other)) or (q[1]<0 and all(v[1]<0 for v in other))),
             "new_search_attempts":0,"new_historical_reads":0}
    return summary(spec,out)
