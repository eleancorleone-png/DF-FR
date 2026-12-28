import copy,json,hashlib,time,resource,sys
from pathlib import Path
from importlib.metadata import version
import df_fr_runtime as rt
from df_fr_runtime import contract,ura_reference
import h7_recipe as h
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def require(ok,why):
    if not ok:raise AssertionError(why)
def run(root):
    t=time.monotonic();cpu=time.process_time()
    p=json.loads((root/"protocol.json").read_bytes());assets=json.loads((root/"ura-records.json").read_bytes());pkg=Path(rt.__file__).parent
    def pins():return {k:sha(pkg/k) for k in p["source_pins"]}
    require(version("df-fr-runtime")==p["runtime_version"] and pins()==p["source_pins"],"SOURCE_PIN")
    panel=p["panel"];decision=p["decision_at"]
    recipes=h.define_candidates(p,assets);results=[];checks=[]
    def reject(name,f,expected):
        try:f()
        except (contract.ContractError,ura_reference.UraReferenceError) as e:got=str(e)
        else:got="UNEXPECTED_ACCEPT"
        require(got==expected,name+":"+got);checks.append({"name":name,"status":got})
    def ok(name):checks.append({"name":name,"status":"PASS"})
    for i,c in enumerate(recipes):
        exp=p["expected"][i];result=h.evaluate(c,panel,decision,exp["selected_sha256"],p,assets)
        require(all(result[k]==exp[k] for k in ("start_value","end_value","roc_exact","sign")) and result["selected_rows"]==exp["rows"],"LITERAL_ROC")
        results.append(result)
    require(results[0]["candidate_id"]!=results[1]["candidate_id"] and results[0]["sign"]!=results[1]["sign"],"DISTINCT_FEATURE_BEHAVIOR")
    ok("two_maturity_bound_lookbacks_literal_roc")
    def altered(key,value,index=22):
        out=copy.deepcopy(panel);out[index][key]=value;return out
    pin=p["expected"][0]["selected_sha256"]
    def evaluate(rows=panel,source=pin,candidate=recipes[0],dt=decision):
        return h.evaluate(candidate,rows,dt,source,p,assets)
    reject("unknown_availability",lambda:evaluate(altered("available_time",None)),"INVALID_AVAILABLE_TIME")
    reject("late_availability",lambda:evaluate(altered("available_time","2025-03-31T00:00:01Z")),"OBSERVATION_NOT_AVAILABLE")
    reject("contradictory_availability",lambda:evaluate(altered("available_time","2025-03-28T23:59:59Z")),"AVAILABILITY_BEFORE_EVENT")
    reject("missing_day",lambda:evaluate(panel[:10]+panel[11:]),"H7_WINDOW_INCOMPLETE")
    reject("zero_price",lambda:evaluate(altered("value",0)),"H7_NONPOSITIVE_OR_INVALID_PRICE")
    reject("wrong_unit",lambda:evaluate(altered("unit","PERCENT")),"H7_WRONG_UNIT")
    reject("label_as_feature",lambda:evaluate(altered("role","LABEL_OFFLINE_ONLY")),"H7_FEATURE_FIELD_ROLE")
    reject("wrong_field",lambda:evaluate(altered("field","funding_rate")),"H7_FEATURE_FIELD_ROLE")
    reject("changed_source",lambda:evaluate(altered("value",121)),"H7_SELECTED_SOURCE_PIN")
    reject("wrong_source_pin",lambda:evaluate(source="0"*64),"H7_SELECTED_SOURCE_PIN")
    reject("off_grid_decision",lambda:evaluate(dt="2025-03-31T00:00:01Z"),"H7_DECISION_GRID")
    wrong=copy.deepcopy(recipes[0]);wrong["definition"]["recipe"]["holding_days"]=10;wrong["candidate_id"]=contract.digest(wrong["definition"])
    reject("rehashed_unapproved_definition",lambda:evaluate(candidate=wrong),"H7_CANDIDATE_NOT_FIXED")
    damaged=copy.deepcopy(assets);damaged[0]["summary"]+="X"
    reject("asset_content_tamper",lambda:h.define_candidates(p,damaged),"ASSET_HASH_MISMATCH")
    future=altered("value",-999,index=24)
    latest_excluded=altered("value",123456,index=23)
    require(evaluate(future)==results[0] and evaluate(latest_excluded)==results[0],"LAG_NONCAUSAL_INFLUENCE")
    ok("future_and_latest_excluded_day_invariance")
    negatives={k:h.needed(k,["reference_price"]) for k in ("VALUE_BOOK_TO_MARKET","PERPETUAL_CARRY")}
    require(negatives["VALUE_BOOK_TO_MARKET"]["missing"]==["book_equity_asof","market_equity_asof"] and negatives["PERPETUAL_CARRY"]["missing"]==["funding_effective_at","funding_rate_asof","funding_rule_version"] and all(v["status"]=="HOLD_REQUIRED_FIELDS_MISSING" and not v["formula_computed"] for v in negatives.values()),"FIELD_NEGATIVE")
    ok("value_carry_missing_inputs_no_formula")
    require(pins()==p["source_pins"],"RUNTIME_CHANGED")
    ok("runtime_sources_unchanged")
    print(json.dumps({"status":"PASS_SCOPED_H7_FIXED_RESEARCH_DEFINITION_AND_SYNTHETIC_ROC","runtime":version("df-fr-runtime"),"source_pins_after":pins(),"results":results,"controls":checks,"control_count":len(checks),"missing_field_controls":negatives,
        "scope":{"candidate_definitions":2,"mechanism_count":1,"formula_values":2,"new_strategy_search":0,"worker_claims":0,"real_market_rows":0,"orders":0,"formal_esa":0,"holding_execution_labels_evaluated":False},
        "ura_records_validated":len(assets),"wall_s":time.monotonic()-t,"cpu_s":time.process_time()-cpu,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},sort_keys=True))
if __name__=="__main__":run(Path(sys.argv[1]))
