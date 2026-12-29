import hashlib,json,sys
from pathlib import Path
from importlib.metadata import version
from df_fr_runtime import typed_rank_contract as C,typed_rank_generator as G
root=Path(__file__).parent
source=Path("/home/northstarlab/df-fr-wide-shadow-synthetic-20261229-private/synthetic-pool-summary.json")
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(name,obj):
    with (root/name).open('x') as f:json.dump(obj,f,indent=2,sort_keys=True);f.write('\n')
d=json.loads(source.read_bytes())
old={a["id"]:a["attempt"] for a in d["generation"]["attempts"] if a["outcome"]=="ACCEPTED"}
assert len(old)==32
pool={p["id"] for p in d["candidate_pool"]};assert len(pool)==17
v=lambda x:["term","n",x]
gt=lambda x:["gt",v(x),v("0")]
lt=lambda x:["lt",v(x),v("0")]
spec=[("cash",["term","b",False],"static cash reference",[]),("long",["term","b",True],"static long target reference",[])]
for f in ("body","delta1","delta5"):
    spec += [(f+"_up",gt(f),"positive signed price difference",[]),(f+"_down",lt(f),"negative signed price difference",[])]
for a,b in (("up","up"),("down","up"),("down","down"),("up","down")):
    p,q=f"delta1_{a}",f"delta5_{b}"
    spec.append((p+"__"+q,["and",(gt if a=="up" else lt)("delta1"),(gt if b=="up" else lt)("delta5")],"cross-horizon sign agreement" if a==b else "cross-horizon sign disagreement",[p,q]))
rows=[];ids={};check=0
for label,ast,meaning,parents in spec:
    n=C.ast_count(ast);m=G.validate_ast(ast);assert n==m;check+=1
    cid=C.astid(ast);assert cid==G.contentid(ast);check+=1
    assert cid not in ids.values();check+=1
    assert all(p in ids for p in parents);check+=1
    rows.append({"label":label,"ast":ast,"native_candidate_id":cid,"nodes":n,"mechanism_label":meaning,"condition_component_ids":[ids[p] for p in parents],"condition_component_labels":parents,"ancestry_semantics":"CONSTRUCTED_COMPONENT_REFERENCE_NOT_EVOLUTION_EVENT","old_generation_attempt":old.get(cid),"in_prior_retained_pool":cid in pool,"research_status":"VALID_AST_ONLY_NOT_SCORED","qualification":"NOT_EVALUATED"})
    ids[label]=cid
assert len(rows)==12;check+=1
assert {r["label"] for r in rows if r["old_generation_attempt"] is not None}=={"cash","delta5_down"};check+=1
out={"schema":"df-fr/research-fixed-typed-structure-seeds/v0.1","grammar":"M12_S0_TYPED_BOOL_V1","scope":"RESEARCH_ONLY_NO_MARKET_NO_ECONOMICS","signal":{"body":"close_i-open_i","delta1":"close_i-close_(i-1)","delta5":"close_i-close_(i-5)","price_units":"integer synthetic cents in existing fixture; not source binding","decision_ms":60000,"warmup_bars":5,"decision":"after complete bar i; earliest admissible future execution quote strictly subsequent; old synthetic fixture uses next bar close","true":"long target intent","false":"flat target intent; not short"},"risk_input_contract":{"reference_only":"existing wide artificial run policy; no real deployment","cash":100000,"max_inventory_lots":2000,"leverage":False,"lot_unit":"0.001","guards":"per-step cash/inventory; fail closed on unknown/missing contract; no risk qualification"},"previous_reference":{"commit":"93bfbe110c8f6973c1e80be435d845728a0d2686","summary_sha256":sha(source.read_bytes()),"accepted_ast_count":len(old),"retained_behavior_representatives":len(pool)},"rows":rows,"counts":{"valid_structures":len(rows),"prior_exact_ast_ids":2,"not_in_prior_32_ast_ids":10,"prior_retained_pool_exact_ids":3,"not_in_prior_union_of_generation_and_pool":9,"new_behavior_count":"UNKNOWN","distinct_economic_mechanisms":"NOT_ESTABLISHED"},"limitations":["No score, no behavior dedup run, no actual market, no financial evidence, no formal qualification","AST identity is structural, not equivalent to economic mechanism, account identity, or source binding","Sign-based price grammar cannot claim Supertrend, Chan theory, or independent financial-information coverage"]}
dump("candidate-seeds.json",out)
dump("technical-receipt.json",{"status":"PASS_VALIDATOR_NATIVE_STRUCTURAL_ID_ONLY","checks":check,"python_version":sys.version.split()[0],"runtime_distribution":version("df-fr-runtime"),"validator_sha256":{Path(m.__file__).name:sha(Path(m.__file__).read_bytes()) for m in (C,G)},"source_sha256":sha(source.read_bytes()),"candidate_file_sha256":sha((root/"candidate-seeds.json").read_bytes()),"actual_market_requests":0,"actual_orders":0,"economic_scoring_runs":0})
print(json.dumps({"status":"PASS","checks":check,"ids":{r["label"]:r["native_candidate_id"] for r in rows}}))

