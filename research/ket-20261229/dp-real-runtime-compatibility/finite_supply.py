"""Reviewed finite candidate supply for existing declared monthly profile.
No new evaluator, data loading, observation access, registry or task runner.
"""
from hashlib import sha256
from pathlib import Path
from df_fr_runtime import monthly_declared as M
MODULE_SHA="72b784a2011b2950f07e70aae14883ce9b3e7ad880d89185e8f9524b9866f877"
SCHEMA="DF_FR_FINITE_DECLARED_SUPPLY_V1"
ARMS=("RANDOM_SUPPLY","FIXED_BASELINE","KNOWLEDGE_SUPPLY","CULTIVATED_SUPPLY")
def fields(x,ks,tag):M._fields(x,ks,tag)
def fmt(x):return f"{x.numerator}/{x.denominator}"
def scope(ctx):
    return M.digest({k:ctx[k] for k in ("source","cost_unit","initial_state","kernel_sha256","information_clock","primary_fee_bp")})
def compact(weights,n):return {"dictionary":[weights],"indices":[0]*n}
def candidate(ctx,mechanism,role,parent,w):
    body={"mechanism_sha256":mechanism,"role":role,"parent_id":parent,
          "development_targets":compact(w,len(ctx["development_months"])),
          "observation_targets":compact(w,len(ctx["observation_months"]))}
    return {"id":M.candidate_id(body,ctx),"body":body}
def supply(review,review_sha,ctx,panel):
    """Review is frozen externally; no observation panel is accepted.
    Returns data profile plus audit receipt; caller separately runs M.calculate.
    """
    M.need(sha256(Path(M.__file__).read_bytes()).hexdigest()==MODULE_SHA,"MONTHLY_DECLARED_PIN")
    M.hexhash(review_sha);M.need(M.digest(review)==review_sha,"REVIEW_PIN")
    fields(review,("schema","context_sha256","panel_sha256","research_id","seed","risk_budget","prefix_months","initial_parents","grammar","fixed_baseline","knowledge","cash_mechanism_sha256"),"REVIEW_FIELDS")
    M.context(ctx);ticks=M.panel(panel,ctx,"development")
    M.need(review["schema"]==SCHEMA and review["context_sha256"]==M.digest(ctx) and review["panel_sha256"]==M.digest(panel),"REVIEW_BINDING")
    M.label(review["research_id"]);M.hexhash(review["seed"]);M.hexhash(review["cash_mechanism_sha256"])
    k=review["risk_budget"];p=review["initial_parents"];months=review["prefix_months"]
    M.need(type(k) is int and 3<=k<=5 and type(p) is int and 2<=p<k and type(months) is int and 1<=months<len(ticks),"SUPPLY_BUDGET")
    n=len(ctx["source"]["sleeves"]);grammar=review["grammar"]
    M.need(type(grammar) is list and k<=len(grammar)<=12,"GRAMMAR_COUNT")
    g={};w={};cashw=["0/1"]*(n-1)+["1/1"]
    for r in grammar:
        fields(r,("label","mechanism_sha256","weights"),"GRAMMAR_ROW")
        name=M.label(r["label"]);M.hexhash(r["mechanism_sha256"])
        M.need(name not in g and name!="CASH" and type(r["weights"]) is list and len(r["weights"])==n,"GRAMMAR_ID")
        q=M.weights(r["weights"]);M.need(r["weights"]!=cashw,"GRAMMAR_CASH_DUP")
        g[name]=r;w[name]=q
    M.need(len({tuple(v) for v in w.values()})==len(g),"DUPLICATE_TARGET_GRAMMAR")
    def slate(v):return type(v) is list and len(v)==k and len(set(v))==k and all(x in g for x in v)
    M.need(slate(review["fixed_baseline"]),"BASELINE_SLATE")
    z=review["knowledge"];fields(z,("status","scope_sha256","evidence_sha256","candidate_labels"),"KNOWLEDGE_FIELDS")
    M.need(z["status"] in ("MATCHED","NEUTRAL","UNKNOWN","MISMATCHED"),"KNOWLEDGE_STATUS")
    M.need(type(z["candidate_labels"]) is list and len(z["candidate_labels"])<=len(g) and len(set(z["candidate_labels"]))==len(z["candidate_labels"]) and all(x in g for x in z["candidate_labels"]),"KNOWLEDGE_CANDIDATES")
    M.hexhash(z["scope_sha256"]);M.hexhash(z["evidence_sha256"])
    matched=z["status"]=="MATCHED" and z["scope_sha256"]==scope(ctx) and slate(z["candidate_labels"])
    # Frozen deterministic supply and allowed neighbor grammar.
    common=sorted(g,key=lambda x:(M.digest([review["seed"],"COMMON",x]),x))[:k]
    initial=common[:p];prefix={}
    # Shared parent evaluation in explicit cash cost semantics, no duplicate score code.
    # The existing M arithmetic and exact oracle both consume only dev prefix.
    for x in initial:
        rows=[w[x]]*months
        a=M._actual(rows,ticks[:months],ctx["primary_fee_bp"]);b=M._exact(rows,ticks[:months],ctx["primary_fee_bp"])
        M.need(M.close(a,b),"PREFIX_ORACLE");prefix[x]=a
    champion=min(initial,key=lambda x:(-round(prefix[x]["net_log"],12),x))
    def dist(x):return sum(abs(a-b) for a,b in zip(w[champion],w[x]))
    children=sorted(set(g)-set(initial),key=lambda x:(dist(x),M.digest([review["seed"],"NEIGHBOR",x]),x))[:k-p]
    labels={"RANDOM_SUPPLY":common,"FIXED_BASELINE":review["fixed_baseline"],
            "KNOWLEDGE_SUPPLY":z["candidate_labels"] if matched else common,"CULTIVATED_SUPPLY":initial+children}
    fixed={};cs=[]
    def baseline(x):
        if x not in fixed:
            c=candidate(ctx,g[x]["mechanism_sha256"],"BASELINE",None,g[x]["weights"]);fixed[x]=c;cs.append(c)
        return fixed[x]
    cash=candidate(ctx,review["cash_mechanism_sha256"],"CASH_REFERENCE",None,cashw);cs.append(cash)
    arms=[];lineage={}
    for arm in ARMS:
        ids=[]
        for x in labels[arm]:
            if arm=="CULTIVATED_SUPPLY" and x in children:
                parent=baseline(champion)
                c=candidate(ctx,g[x]["mechanism_sha256"],"CHILD",parent["id"],g[x]["weights"])
                cs.append(c);lineage[c["id"]]={"label":x,"parent_id":parent["id"],"parent_label":champion,"target_l1_distance":fmt(dist(x))}
            else:c=baseline(x)
            ids.append(c["id"])
        arms.append({"name":arm,"candidate_ids":ids+[cash["id"]]})
    profile={"family":M.FAMILY,"role":"development","research_id":review["research_id"],"context":ctx,"panel":panel,"candidates":cs,"arms":arms,
      "observation_policy":{"mode":"PER_ARM_MAX_PRIMARY_NET_LOG_12DP","ids":[],"reference_ids":[cash["id"]]}}
    # Reject, never silently trim, if the reviewed grammar induces too many structures.
    M.validate_dev(profile)
    paths={c["id"]:M.digest({"context_sha256":M.digest(ctx),"role":"development","targets":c["body"]["development_targets"]}) for c in cs}
    by_arm={a["name"]:{"candidate_ids":len(a["candidate_ids"]),"unique_target_paths":len({paths[i] for i in a["candidate_ids"]}),"logical_candidate_month_steps":len(a["candidate_ids"])*len(ticks)*len(ctx["fee_bp"])} for a in arms}
    M.need(all(v["candidate_ids"]==v["unique_target_paths"]==k+1 for v in by_arm.values()),"DUPLICATE_WITHIN_ARM_BUDGET")
    receipt={"status":"GENERATED_DECLARED_PROFILE_RESEARCH_ONLY","review_sha256":review_sha,"profile_sha256":M.digest(profile),"context_sha256":M.digest(ctx),"development_panel_sha256":M.digest(panel),"module_sha256":MODULE_SHA,
      "common_labels":common,"supplied_labels":labels,"knowledge_supply":"MATCHED_SOFT_OFFER" if matched else "NEUTRAL_COMMON_OFFER",
      "shared_prefix":{"labels":initial,"months":months,"actual_economic_evaluations":len(prefix),"independent_oracle_evaluations":len(prefix),"actual_month_steps":len(prefix)*months,"primary_fee_bp":ctx["primary_fee_bp"],"metrics":prefix,"champion_label":champion,"shared_information_not_per_arm_search":True},
      "lineage":lineage,"target_behavior_sha256":paths,"declared_budgets":by_arm,"physical_final_unique_target_paths":len(set(paths.values())),
      "selection_policy":"PER_ARM_MAX_PRIMARY_NET_LOG_12DP_INCLUDING_CASH","observation":"NOT_RUN","formal_qualification":"NOT_EVALUATED"}
    return profile,receipt
