"""Bounded zero-LLM strategy supply and coevolution; synthetic source-bound session only."""
import random, math, statistics as st, json, hashlib
ARMS=("unconditional","fixed","adaptive")
COST=.0025
PROPOSALS=2
BATCH=12
MIN_SUPPORT=3
def estimate(step,w,signal,x):
    if len(x)<MIN_SUPPORT:return None
    m=st.mean(x) if signal else 0.
    se=st.stdev(x)/math.sqrt(len(x)) if len(x)>1 and signal else 0.
    fee,turn,_=step([float(signal),float(not signal)],w,[0.,0.],COST,first=False)
    return ((1+fee)*(1+m-se)-1,len(x),m,se,fee,turn)
def run(r3,core,sources,desc,kbraw,seed=3031,n=128):
    assert r3.gb(kbraw.encode())=="c5570ca7ebba2632e5ae8ab7b0a69ca8073f7f1e"
    kb={c["id"]:c for c in json.loads(kbraw)["components"]}
    assert all(kb[k]["status"]=="executable" for k in ("rsi2","supertrend_tv_10_3","conditional_net_mean"))
    session=core.build(r3,sources,desc,seed=seed,n=n)
    rows,bank,entries,env=session.rows,session.bank,session.entries,session.env
    pr=env["ast"]["PRIM"];step=env["economic"]["step"]
    kd={k:r3.dig(v) for k,v in kb.items()}
    groups={}
    for k,d in entries.items():groups.setdefault(d["unit"],[]).append(k)
    eligible={k for k,d in entries.items() if d["kind"]=="indicator"}
    rng={a:random.Random(seed+1) for a in ARMS}
    pools={a:{} for a in ARMS};all_receipts={a:[] for a in ARMS}
    history={a:[] for a in ARMS};snapshots={};route={a:[0.,1.] for a in ARMS};prior_target={a:False for a in ARMS}
    wealth={a:1. for a in ARMS};static_weights=[0.,1.];static_wealth=1.;events=[];state_mutations=[];match_cache={};controls={}
    def term(k):return r3.term(k)
    def gate(a,preferred):
        rr=rng[a];preferred=sorted(eligible&set(preferred))
        k=rr.choice(preferred or sorted(eligible))
        options=sorted(set(groups[entries[k]["unit"]])-{k})
        right=term(rr.choice(options)) if options else ["sub",term(k),term(k)]
        return [rr.choice(["gt","lt"]),term(k),right]
    def generate(a,preferred,parent=None,knowledge_pref=None):
        rr=rng[a]
        # Exact existing R3 bounded typed algebra; mutate a same-unit leaf, or replace one Boolean branch.
        if parent is None:return [rr.choice(["and","or"]),gate(a,knowledge_pref or preferred),gate(a,preferred)]
        x=json.loads(json.dumps(parent))
        x[rr.choice([1,2])]=gate(a,knowledge_pref or preferred)
        if rr.random()<.5:x[0]=rr.choice(["and","or"])
        return x
    def cid(expr): return r3.identity(expr,entries,pr)
    def conditional_eval(ev,ident,a,snap):
        # URA conditional_net_mean: active mean and coverage on actual matured context only;
        # calendar mean withheld since inactive path may pay exit fees.
        use=[e for e in ev if e["candidate_id"]==ident and match(a,snapshots[e["origin_index"]],snap)]
        active=[e["net"] for e in use if e["target"]]
        return {"knowledge_id":"conditional_net_mean","identity":kd["conditional_net_mean"],"support":len(active),"context_count":len(use),
                "conditional_net_mean":st.mean(active) if active else None,"coverage":len(active)/len(use) if use else None,
                "calendar_mean":None,"calendar_reason":"INACTIVE_EXIT_COST_POSSIBLE"}
    def mature(a,i):
        dec=rows[i]["available_ms"]+1
        return [e for e in history[a] if e["available_ms"]<dec]
    def match(a,past,snap):
        if a=="unconditional":return True
        if a=="fixed":return past["fixed_state"]==snap["fixed_state"]
        if snap["state"]["status"]!="VALID" or past["state"]["status"]!="VALID":return False
        if snap["state"]["recipe_id"]!=past["state"]["recipe_id"]:return False
        key=(snap["state"]["index"],past["state"]["index"])
        if key not in match_cache:
            d=session.distance(snap["state"],past["state"])
            match_cache[key]=d is not None and math.isfinite(d) and d<=2.
        return match_cache[key]
    # route and candidate path settlement only after next reference and outcome closes; no actual fills.
    def settle(w,target,movement):
        net,turn,new=step([float(target),float(not target)],w,[movement,0.],COST,first=False)
        assert net>-1 and math.isfinite(net)
        return net,turn,new
    def score(a,p,i,snap,ev,signal=None):
        if signal is None:signal=p["vals"][i]
        if signal is None:return None
        # Matched gross directional observations, same candidate, matured origin after birth only.
        x=[e["movement"] for e in ev if e["candidate_id"]==p["id"] and e["target"]==signal and match(a,snapshots[e["origin_index"]],snap)]
        return estimate(step,[float(prior_target[a]),float(not prior_target[a])],signal,x)
    # Fixed mathematical control only, no performance simulation or cost tuning. 
    shelf=[estimate(step,[0.,1.],True,x) for x in ([.03,.03,.03],[-.03,-.03,-.03],[.03,.03],[.03,.03,.03])]
    assert shelf[0][0]>0 and shelf[1][0]<0 and shelf[2] is None and shelf[3][0]>0
    assert abs(shelf[0][4]+2*COST)<1e-12
    assert estimate(step,[1.,0.],True,[.03]*3)[4]==0
    controls["positive_negative_sparse_revive_control"]={"scores":[x[0] if x else None for x in shelf],"opening_fee":shelf[0][4],"same_target_fee":estimate(step,[1.,0.],True,[.03]*3)[4],"scope":"ARITHMETIC_CONTROL_ONLY_NO_FINANCIAL_INFERENCE"}
    for i in range(42,n-2):
        dec=rows[i]["available_ms"]+1;s=session.snapshot(i)
        snap={"state":s,"fixed_state":bank["sma_rel.10"][i]>0 and bank["roc.10"][i]>0}
        snapshots[i]=snap
        decisions={}
        evs={a:mature(a,i) for a in ARMS}
        # Matched acceptance: each arm gets two attempts. Reject an entire paired slot if any arm
        # is duplicate/unknown using only data available by this decision. No outcome-based retry.
        if (i-42)%BATCH==0:
            for attempt in range(PROPOSALS):
                batch={}
                for a in ARMS:
                    ev=evs[a];active=list(pools[a].values())
                    pref=(s.get("selected_feature_ids",[]) if a=="adaptive" and s["status"]=="VALID" else (["sma_rel.10","roc.10","ta_adx14"] if a=="fixed" else []))
                    ready=[p for p in active if len([e for e in ev if e["candidate_id"]==p["id"]])>=MIN_SUPPORT]
                    # Parent ranking uses matured complete candidate path economics (not route outcome from future).
                    stats={p["id"]:conditional_eval(ev,p["id"],a,snap) for p in ready}
                    def priority(p):
                        q=stats[p["id"]]
                        return (q["support"]>=MIN_SUPPORT,q["conditional_net_mean"] if q["support"]>=MIN_SUPPORT else st.mean(e["net"] for e in ev if e["candidate_id"]==p["id"]),p["id"])
                    par=max(ready,key=priority,default=None)
                    # One matched slot per generation uses exact executable B1 indicator anchors, if the
                    # chosen scope/family applies; second slot remains ordinary typed exploration.
                    available_anchors={"rsi2":"momentum","tv_supertrend10_3":"trend"}
                    families={entries[k]["family"] for k in pref if k in eligible}
                    compatible=sorted(k for k,f in available_anchors.items() if k in eligible and (not families or f in families))
                    knowledge_pref=compatible if attempt==0 else []
                    expr=generate(a,pref,par["expr"] if par else None,knowledge_pref)
                    ident=cid(expr);vals=r3.eval_series(expr,bank,entries,env)
                    known=tuple(vals[:i+1])
                    duplicate=ident in pools[a] or any(tuple(p["vals"][:i+1])==known for p in pools[a].values())
                    used=sorted(r3.validate_expression(expr,entries,pr)[3]);know=[]
                    if "rsi2" in used:know.append(["rsi2",kd["rsi2"]])
                    if "tv_supertrend10_3" in used:know.append(["supertrend_tv_10_3",kd["supertrend_tv_10_3"]])
                    rec={"origin":i,"id":ident,"parent_id":par["id"] if par else None,"ast":expr,"used":used,
                         "conditional_supply":sorted(set(pref)&set(used)),"knowledge":know,"knowledge_supply":knowledge_pref,"parent_evaluation":stats.get(par["id"]) if par else None,"parent_ranking_basis":("CONDITIONAL_MATURE_NET" if stats[par["id"]]["support"]>=MIN_SUPPORT else "UNCONDITIONAL_MATURE_PATH_NET_FALLBACK") if par else "NO_MATURE_PARENT","eligible":not duplicate and vals[i] is not None}
                    batch[a]=(rec,vals)
                matched=all(x[0]["eligible"] for x in batch.values())
                for a,(rec,vals) in batch.items():
                    rec["accepted"]=matched;all_receipts[a].append(rec)
                    if matched:
                        ident=rec["id"];pools[a][ident]={"id":ident,"expr":rec["ast"],"vals":vals,"born":i,"weights":[0.,1.],"dormant":False,"suitability":"UNOBSERVED"}
        for a in ARMS:
            ev=evs[a]
            ranked=[];all_scores=[];unknown=0;suitability_counts={"INSUFFICIENT_CONTEXT_UNKNOWN":0,"NONPOSITIVE_RANK_HEURISTIC":0,"POSITIVE_RANK_HEURISTIC":0}
            for p in pools[a].values():
                v=score(a,p,i,snap,ev)
                prev=p["dormant"];before=p["suitability"];p["dormant"]=v is None or v[0]<=0
                reason="INSUFFICIENT_CONTEXT_UNKNOWN" if v is None else ("NONPOSITIVE_RANK_HEURISTIC" if v[0]<=0 else "POSITIVE_RANK_HEURISTIC")
                p["suitability"]=reason;suitability_counts[reason]+=1
                if v is None:unknown+=1
                else:all_scores.append(v[0])
                if v and v[0]>0:ranked.append((v[0],p["id"],v))
                if prev!=p["dormant"]:events.append({"kind":"revive" if prev else "dormant","i":i,"arm":a,"candidate_id":p["id"],"prior_suitability":before,"current_suitability":reason,"mature_context_support":v[1] if v else None})
                elif before!=reason:events.append({"kind":"suitability_change","i":i,"arm":a,"candidate_id":p["id"],"prior_suitability":before,"current_suitability":reason,"mature_context_support":v[1] if v else None})
            # Explicit hold/current allocation vs switch/cash; cash exit has exact fee and all pathways share actual step.
            cashfee,_,_=settle([float(prior_target[a]),float(not prior_target[a])],False,0.)
            best=max(ranked,default=None)
            candidate_id=best[1] if best and best[0]>cashfee else None
            target=pools[a][candidate_id]["vals"][i] if candidate_id else False
            decisions[a]={"selected":candidate_id,"target":target,"score":best[2] if candidate_id else None,"mature":len(ev),"unknown_scores":unknown,"known_scores":len(all_scores),"max_score":max(all_scores,default=None),"suitability_counts":suitability_counts}
        movement=rows[i+2]["close"]/rows[i+1]["close"]-1
        avail=rows[i+2]["available_ms"];assert dec<rows[i+1]["close_ms"]<avail
        net0,_,static_weights=settle(static_weights,True,movement);static_wealth*=1+net0
        for a in ARMS:
            for p in pools[a].values():
                signal=p["vals"][i]
                if signal is None:continue
                net,turn,p["weights"]=settle(p["weights"],signal,movement)
                history[a].append({"snapshot_id":s["identity"],"origin_index":i,"available_ms":avail,"net":net,"candidate_id":p["id"],"target":signal,"movement":movement})
            d=decisions[a];net,turn,route[a]=settle(route[a],d["target"],movement);wealth[a]*=1+net;prior_target[a]=d["target"]
            d.update(net=net,turn=turn)
        # At fixed cadence choose one causal state structure update, from actually selected mature route observations.
        # Use source-origin candidate shadow receipts only; exclude same-time and immature.
        if (i-42)%BATCH==BATCH-1:
            mature_by_origin={}
            for e in mature("adaptive",i):
                j=e["origin_index"];selected=next((z["route"]["adaptive"]["selected"] for z in events if z.get("kind")=="step" and z["i"]==j),None)
                old=mature_by_origin.get(j)
                # Candidate full-information feedback; one sample per origin avoids pseudoreplication.
                if old is None or (e["candidate_id"]==selected) or (old["candidate_id"]!=selected and e["candidate_id"]<old["candidate_id"]):
                    mature_by_origin[j]=e
            m=session.propose_mutation(i,[{k:e[k] for k in ("snapshot_id","origin_index","available_ms","net","candidate_id")} for e in mature_by_origin.values()])
            if m:state_mutations.append(m)
        events.append({"kind":"step","i":i,"snapshot_id":s["identity"],"recipe_id":s["recipe_id"],"state_status":s["status"],"route":decisions})
    for a in ARMS:
        exitnet,_,_=settle(route[a],False,0.);wealth[a]*=1+exitnet
    exit0,_,_=settle(static_weights,False,0.);static_wealth*=1+exit0
    return {"static_hold_wealth":static_wealth,"cash_wealth":1.,"scope":"synthetic-only","seed":seed,"budget":{"proposal_attempts":{a:len(all_receipts[a]) for a in ARMS},"shared_route_intervals":n-44,
            "candidate_feedback_counts":{a:len(history[a]) for a in ARMS},"accepted_unique":{a:len(pools[a]) for a in ARMS},"equal_candidate_observation_budget":len({len(history[a]) for a in ARMS})==1,"equal_candidate_acceptance":len({len(pools[a]) for a in ARMS})==1},
            "wealth":wealth,"proposals":all_receipts,"events":events,"state_mutations":state_mutations,"knowledge_bound":kd,"controls":controls,
            "ranking_scope":"Uncalibrated mean-minus-one-SE heuristic, not a confidence interval or qualification; no permanent failure classification; dormant paths continue full-information virtual observations","qualification":"NOT_EVALUATED","real_market_consumers":0,"native_worker_runs":0,"prediction":"NOT_IMPLEMENTED"}
