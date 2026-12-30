def run(r3,core_source,r3_source,sources,desc,intake,strategy,arrival,online,kbraw,strategy_source,mutator):
 import copy
 DAY=86400000;base=DAY*20000;binding={"source_id":"artificial-online-daily","venue":"SYNTHETIC","instrument":"SYNTHETIC.DAILY","product":"SPOT","timeframe_seconds":86400,"base_unit":"base_qty","boot_id":"ARTIFICIAL_BOOT_2","clock_state":"ARTIFICIAL_SAME_BOOT","source_lock_sha256":"b"*64}
 rows=[]
 for i,r in enumerate(r3.fixture(3031,84)):
  end=base+(i+1)*DAY;rx=end+9+i%7;mono=(i+1)*DAY*1000000+9000+i%9*100
  rows.append({"index":i,"open_ms":end-DAY,"end_exclusive_ms":end,"received_wall_ms":rx,"commit_wall_ms":rx+3,"received_mono_ns":mono,"commit_mono_ns":mono+200,"closed":True,
               "ohlc":[str(r[k]) for k in ("open","high","low","close")],"base_qty":str(r["base_qty"])})
 def rec(n):return {"schema":intake.SCHEMA,"binding":copy.deepcopy(binding),"rows":copy.deepcopy(rows[:n])}
 z=rec(64);session=intake.build_from_receipt(r3_source,core_source,sources,desc,z,intake.dig(z),binding)
 owner=online.Online(arrival,r3,strategy,session,strategy_source,kbraw,mutator,core_source);locks={};settles=[];checks={};observed_reasons={};refusals={};aggregate={"INSUFFICIENT_CONTEXT_UNKNOWN":0,"NONPOSITIVE_RANK_HEURISTIC":0,"POSITIVE_RANK_HEURISTIC":0}
 def ck(ok,k):
  assert ok,k;checks[k]=checks.get(k,0)+1
 def ext(n):
  z=rec(n);owner.extend(intake,r3_source,core_source,sources,desc,z,intake.dig(z),binding)
 for i in range(63,80):
  if i>63:ext(i+1)
  w=rows[i];wall=w["commit_wall_ms"]+5;mono=w["commit_mono_ns"]+50
  if i>=65:
   e=owner.settle(locks[i-2],wall-1,mono-1);settles.append(e)
   ck(e["mature_wall_ms"]<wall and e["mature_mono_ns"]<mono,"actually_settled_before_next_decision")
  before=len(owner.route.history);old_population=copy.deepcopy(owner.population)
  out=owner.propose_and_lock(i,wall,mono,wall+1,mono+1);lock=out["lock"];locks[i]=lock
  ck(lock["mature_history_count"]==before and owner.route.session.n==i+1,"current_prefix_only")
  ck(sum(out["suitability_counts"].values())==len(lock["plans"]),"suitability_partition")
  for k,n in out["suitability_counts"].items():aggregate[k]+=n
  for cid,p in lock["plans"].items():
   expected="INSUFFICIENT_CONTEXT_UNKNOWN" if p["score"] is None else "POSITIVE_RANK_HEURISTIC" if p["score"]>0 else "NONPOSITIVE_RANK_HEURISTIC"
   ck(p["suitability"]==expected,"score_suitability")
   prev=observed_reasons.get(cid,"UNOBSERVED");observed_reasons[cid]=expected
   ev=[e for e in out["lifecycle"] if e["candidate_id"]==cid]
   ck((len(ev)==1 and ev[0]["prior_suitability"]==prev and ev[0]["current_suitability"]==expected) if prev!=expected else not ev,"lifecycle_exact_change")
  if out["generation"]:
   g=out["generation"];ck(g["mature_records"]==before and len(g["attempts"])==2,"predeclared_generation_budget")
   bank=owner.route.session.bank
   def sig(ast):return tuple(r3.eval_series(ast,bank,owner.entries,owner.route.session.env))
   seen={sig(p["ast"]) for p in old_population.values()};ids=set(old_population)
   for p in g["attempts"]:
    if p["parent"] is not None:ck(p["mature_parent_records"]>=3,"mature_parent")
    s=sig(p["ast"]);expected="DUP_ID" if p["id"] in ids else "DUP_PREFIX_BEHAVIOR" if s in seen else "UNKNOWN_AT_DECISION" if s[-1] is None else None
    ck(p["prefix_length"]==i+1 and p["refusal"]==expected and p["accepted"]==(expected is None),"independent_prefix_dedup")
    if expected is None:seen.add(s);ids.add(p["id"])
    else:refusals[expected]=refusals.get(expected,0)+1
 for i in (80,81):
  ext(i+1);w=rows[i];settles.append(owner.settle(locks[i-2],w["commit_wall_ms"]+5,w["commit_mono_ns"]+50))
 ck(not owner.route.pending and len(settles)==len(locks),"all_pending_settled")
 children=[p for g in owner.generations for p in g["attempts"] if p["accepted"] and p["parent"] is not None]
 ck(bool(children),"actual_online_child")
 childids={p["id"] for p in children};ck(any(e["candidate_id"] in childids for e in owner.route.history),"actual_child_later_settlement")
 # Check the same-source recipe mutation is actual: next prefix snapshot uses child recipe, not retrospective.
 mutations=[g["state_mutation"] for g in owner.generations if g["state_mutation"] is not None]
 ck(bool(mutations),"settled_feedback_state_mutation")
 for m in mutations:
  ck(locks[m["effective_index"]]["recipe_id"]==m["child"] and m["distinct_mature_origins"]>=8,"new_recipe_only_later")
 return {"scope":"synthetic_irregular_clock_online_no_native","checks":checks,"generation_attempts":sum(len(g["attempts"]) for g in owner.generations),
         "accepted_candidates":len(owner.population),"accepted_children":len(children),"state_mutations":mutations,
         "knowledge_candidates":sum(bool(p["knowledge"]) for p in owner.population.values()),"locks":len(locks),"settlements":len(settles),
         "candidate_feedback":len(owner.route.history),"wealth_before_exit":owner.route.wealth,"real_orders":0,"prediction":"NOT_IMPLEMENTED",
         "native_persistence":"HOLD_NO_ACTUAL_WORKER_TASKSTORE_FSYNC","dedup_refusals":refusals,"suitability_counts":aggregate,
         "lifecycle_counts":{k:sum(e["kind"]==k for e in owner.lifecycle) for k in ("dormant","revive","suitability_change")}}
