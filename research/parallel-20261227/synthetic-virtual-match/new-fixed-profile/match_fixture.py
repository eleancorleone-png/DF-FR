"""One closed artificial noncash match fixture. No new execution engine or authority."""
import json
from decimal import Decimal as D
from pathlib import Path
from hashlib import sha256
from .contract import canonical,digest,ContractError
from .virtual_contract import VirtualSpec
from .virtual_control import SOURCE_SHA,_verified_legacy

PROTOCOL="4db57dc1da06e752932c585b791bcfc55095a4367effec168e7dbf416171ab26"
SCHEMA="df-fr/synthetic-virtual-match-fixture-spec/v0.1"
EXPERIMENT="SYNTHETIC_MATCH_FIXTURE_V1";RUN="new-losing-control";BRANCH="B"
MARKET="SYNTHETIC.MATCH_FIXTURE_ONLY";CANDIDATE="MANUAL_MATCH_FIXTURE_V1";SCENE="MATCH_FIXTURE_FIXED_LOSING_CYCLE_V1"
ASSET="manual-match-rka";VERSION=1
CONTEXT={"requested_use":"fixture_virtual_only","market_id":MARKET,"venue":"SIM_FR032","contract_type":"SYNTHETIC_CASH_PROXY","regime":"FIXED_MATCH_FIXTURE","cadence_seconds":60,"capital_quote":100000,"depth_base":2,"fee_per_thousand":1,"half_spread_cents":5,"real_execution_authorized":False}
LITERAL={"submitted_orders":3,"fill_count":2,"partial_count":1,"zero_fill_cancels":1,"all_cancels":2,"fee_quote":"3.98","cash":"99975.82","base":"0","open_orders":0}

def need(ok,msg):
    if not ok:raise ContractError(msg)

def pin():
    raw=Path(__file__).with_name("match_fixture_protocol.json").read_bytes()
    need(sha256(raw).hexdigest()==PROTOCOL,"MATCH_FIXTURE_PROTOCOL_PIN")
    _verified_legacy()

def fixture():
    start=1735862400000;rows=[];signals=[];prev=1000
    for i in range(120):
        c=1000 if i<7 or i>=12 else 990;t=start+i*60000
        rows.append([t,t+59999,t+60000,str(prev),str(max(prev,c)+1),str(min(prev,c)-1),str(c),"10","0",0,"0","0"])
        prev=c;signals.append(None if i<5 else i in (5,6,12))
    case={"scene":SCENE,"candidate":CANDIDATE,"ast_sha":digest({"control":"fixed manual losing cycle and one zero-fill reentry","protocol":PROTOCOL}),"rows_sha":digest(rows),"signal_sha":digest(signals),"signals":signals}
    case["case_id"]=digest({k:case[k] for k in ("scene","candidate","ast_sha","rows_sha","signal_sha")})
    return {"case":case,"rows":rows}

class MatchFixtureSpec(VirtualSpec):
    @property
    def market_id(self):return MARKET
    def plan(self):
        return {**super().plan(),"adapter":"fixed_manual_match_fixture_fr032_rc11","fixture_profile":"MANUAL_NONCASH_MATCH_ONLY","protocol_sha256":PROTOCOL,"qualification":"NOT_EVALUATED"}

def obj():
    v=fixture()
    return {"schema":SCHEMA,"experiment_id":EXPERIMENT,"run_id":RUN,"branch":BRANCH,"scope":"synthetic_fixture",
            "adapter":"fixed_manual_match_fixture_fr032_rc11","inputs":v,"input_sha256":digest(v),"engine_code_sha256":SOURCE_SHA}

def parse_obj(o):
    pin();want=obj()
    need(canonical(o)==canonical(want),"MATCH_FIXTURE_FIXED_INPUT")
    return MatchFixtureSpec(EXPERIMENT,RUN,BRANCH,canonical(want["inputs"]),want["input_sha256"],digest(want))

def freeze():
    o=obj();parse_obj(o);return canonical(o)

def literal_control():
    pin();v=fixture();o=_verified_legacy().expected(100000,2,"proportional",v["rows"],v["case"]["signals"])
    orders=[x for x in o if x["action"]!="NONE"]
    need(len(orders)==3 and [x["filled_lot"] for x in orders]==[2000,2000,0],"MATCH_FIXTURE_LITERAL_ORDER_COUNT")
    need([x["price_cents"] for x in orders]==[100005,98995,100005],"MATCH_FIXTURE_LITERAL_PRICE")
    need(orders[0]["remaining_lot"]>0 and orders[1]["remaining_lot"]==0 and orders[2]["remaining_lot"]>0,"MATCH_FIXTURE_LITERAL_IOC")
    need(sum(x["fee8"] for x in o)==398000000 and o[-1]["cash_after8"]==9997582000000 and o[-1]["base_after_lot"]==0,"MATCH_FIXTURE_LITERAL_CASH")
    return {"status":"PASS_FIXED_LITERAL_ORACLE_ONLY","source_protocol":PROTOCOL,"case_id":v["case"]["case_id"],"input_sha256":digest(v),"literal":LITERAL,"actual_native_runs":0,"new_virtual_orders":0,"real_orders":0}

def literal_receipt(spec,r):
    need(isinstance(spec,MatchFixtureSpec) and spec==parse_obj(obj()),"MATCH_FIXTURE_WRONG_SPEC")
    need(r["real_orders"]==0 and r["qualification"]=="NOT_EVALUATED","MATCH_FIXTURE_NOT_AUTHORITY")
    v=r["result"];m=v["metrics"];actual=v["rows"]
    need(v["status"]=="PASS_SCOPED" and {k:m[k] for k in ("submitted_orders","fill_count","partial_count","zero_fill_cancels","all_cancels")}=={k:LITERAL[k] for k in ("submitted_orders","fill_count","partial_count","zero_fill_cancels","all_cancels")},"MATCH_FIXTURE_LITERAL_CONTROL")
    need(D(m["fee_quote"])==D(LITERAL["fee_quote"]) and D(m["end_equity_at_synthetic_mark"])==D(LITERAL["cash"]) and D(actual["cash"])==D(LITERAL["cash"]) and D(actual["base"])==0 and actual["open_orders"]==0,"MATCH_FIXTURE_LITERAL_CONTROL")
    return True

def _capture(db):
    from . import registry,task_store,worker
    registry._check_registry(db)
    asset,h=registry._load_asset(db,ASSET,VERSION)
    need(asset["qualification"]=="RESEARCH_ONLY" and asset["real_execution_authorized"] is False and asset["market_id"]==MARKET,"MATCH_FIXTURE_RKA_SCOPE")
    need((asset["known_epoch"],asset["effective_epoch"],asset["valid_until_epoch"])==(2,3,10),"MATCH_FIXTURE_RKA_WINDOW")
    spec,state,r=task_store._load(db,asset["task_key"]);claim=worker._claim(db,asset["task_key"])
    need(state=="COMPLETED" and claim is not None and claim[0]==1 and claim[2]=="COMMITTED","MATCH_FIXTURE_COMMITTED_REQUIRED")
    literal_receipt(spec,r)
    need(asset["spec_sha256"]==spec.spec_sha256 and asset["receipt_sha256"]==digest(r) and asset["source_sha256"]==spec.source_sha256,"MATCH_FIXTURE_RKA_BINDING")
    value={"schema":"df-fr/artificial-virtual-match-credential/v0.1","scope":"SYNTHETIC_FIXTURE_ONLY_NOT_AUTHORITY","issuer":"ARTIFICIAL_FIXTURE_REVIEWER_NOT_AUTHORITY","candidate":CANDIDATE,"protocol_sha256":PROTOCOL,
       "asset_id":ASSET,"asset_version":VERSION,"asset_hash":h,"task_key":asset["task_key"],"spec_sha256":spec.spec_sha256,"source_sha256":spec.source_sha256,"receipt_sha256":digest(r),"worker_generation":claim[0],
       "known_epoch":4,"effective_epoch":5,"until_epoch":9,"context":CONTEXT,"qualification":"NOT_EVALUATED","real_execution_authorized":False}
    return value,asset,h

def capture(path):
    pin()
    from . import task_store
    with task_store._open(path,"ro") as db:
        db.execute("BEGIN");value,_,_=_capture(db)
    return value

def match(path,credential,context,epoch):
    pin()
    from . import registry,task_store
    epoch=registry._ep(epoch)
    result={"status":"REFUSED_FIXTURE_ONLY","as_of_logical_epoch":epoch,"matched_fixture_count":0,"eligible_strategy_count":0,"esa_granted":False,"real_execution_authorized":False,"new_virtual_orders":0,"real_orders":0}
    if canonical(context)!=canonical(CONTEXT):
        result["reason"]="WRONG_FIXTURE_CONTEXT_OR_USE";return result
    try:
        with task_store._open(path,"ro") as db:
            db.execute("BEGIN");current,asset,h=_capture(db)
            need(canonical(credential)==canonical(current),"MATCH_FIXTURE_CREDENTIAL_BINDING")
            rev=registry._revocation(db,asset,h)
            if max(asset["known_epoch"],asset["effective_epoch"],current["known_epoch"],current["effective_epoch"])>epoch:why="NOT_AVAILABLE"
            elif rev and max(rev[0],rev[1])<=epoch:why="REVOKED"
            elif epoch>=min(asset["valid_until_epoch"],current["until_epoch"]):why="EXPIRED"
            else:
                result.update(status="MATCHED_SYNTHETIC_FIXTURE_ONLY",matched_fixture_count=1,credential_sha256=digest(current),candidate=CANDIDATE);return result
    except (ValueError,TypeError,KeyError,RecursionError) as e:
        why=str(e) if isinstance(e,(ContractError,registry.RegistryError,task_store.TaskError)) else "FIXTURE_INVALID"
    result["reason"]=why;return result
