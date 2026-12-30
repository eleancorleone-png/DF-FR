"""Thin online proposal orchestration over the exact V4 gate/generate source and prefix Route.
Current-state only, actual settled feedback, no external source authority or scheduler."""
import ast,copy,hashlib,json,math,random,statistics as st
V4_SHA="7ef85b0b540e2c51f115d6ef118e7ce066bd8520c0dcc252f99c00c18151d299"
KB_BLOB="c5570ca7ebba2632e5ae8ab7b0a69ca8073f7f1e"
def need(ok,msg):
 if not ok:raise ValueError(msg)
class Online:
 def __init__(self,arrival,r3,strategy,session,strategy_source,kbraw,state_mutation,core_source,seed=3031):
  need(hashlib.sha256(strategy_source.encode()).hexdigest()==V4_SHA,"V4_SOURCE")
  need(r3.gb(kbraw.encode())==KB_BLOB,"B1_SOURCE")
  self.route=arrival.Route(r3,strategy,session);self.arrival=arrival;self.r3=r3;self.strategy=strategy;self.state_mutation=state_mutation;self.core_source=core_source
  self.kb={c["id"]:c for c in json.loads(kbraw)["components"]}
  need(all(self.kb[k]["status"]=="executable" for k in ("rsi2","supertrend_tv_10_3","conditional_net_mean")),"B1_EXECUTABLE")
  self.entries=session.entries;groups={}
  for k,d in self.entries.items():groups.setdefault(d["unit"],[]).append(k)
  eligible={k for k,d in self.entries.items() if d["kind"]=="indicator"}
  outer=[n for n in ast.parse(strategy_source).body if isinstance(n,ast.FunctionDef) and n.name=="run"]
  need(len(outer)==1,"V4_RUN")
  names={"term","gate","generate"};nodes=[n for n in outer[0].body if isinstance(n,ast.FunctionDef) and n.name in names]
  need({n.name for n in nodes}==names,"V4_PROPOSAL_SEAM")
  ctx={"r3":r3,"rng":{"adaptive":random.Random(seed+1)},"eligible":eligible,"entries":self.entries,"groups":groups,"json":json}
  exec(compile(ast.Module(body=nodes,type_ignores=[]),"exact-V4-proposal-functions","exec"),ctx)
  self.generate=ctx["generate"];self.rng=ctx["rng"]["adaptive"];self.population={};self.generations=[];self.first=None
 def extend(self,*args):return self.route.extend(*args)
 def propose_and_lock(self,i,decision_wall_ms,decision_mono_ns,commit_wall_ms,commit_mono_ns):
  route=self.route;session=route.session
  need(i==session.n-1,"PREFIX_TAIL")
  need(route.last_op_mono is None or route.last_op_mono<decision_mono_ns,"OPERATION_CLOCK")
  snap=session.snapshot(i,decision_wall_ms,decision_mono_ns)
  # Prior outcomes already actually computed, never source event or commit as maturity.
  past=[e for e in route.history if e["available_wall_ms"]<decision_wall_ms and e["available_mono_ns"]<decision_mono_ns]
  need(len(past)==len(route.history),"SETTLED_FEEDBACK_CLOCK")
  generation=None
  if self.first is None or (i-self.first)%5==0:
   # Clone RNG and generation state before proposal; rollback only synthetic memory on lock failure.
   before=self.rng.getstate();old=copy.deepcopy(self.population);oldfirst=self.first
   self.first=i if self.first is None else self.first
   preferred=snap["selected_features"] if snap["status"]=="VALID" else []
   families={self.entries[k]["family"] for k in preferred if k in self.entries}
   anchors=[k for k,f in (("rsi2","momentum"),("tv_supertrend10_3","trend")) if not families or f in families]
   stats={}
   for cid,p in self.population.items():
    use=[e for e in past if e["candidate_id"]==cid]
    conditional=[]
    if snap["status"]=="VALID":
     for e in use:
      ss=e["snapshot"]
      if ss["recipe_id"]!=snap["recipe_id"] or ss["scope"]!=snap["scope"]:continue
      dist=session.distance(snap,ss)
      if dist is not None and dist<=2 and e["target"]:conditional.append(e["net"])
    if len(use)>=3:
     stats[cid]={"count":len(use),"active_context_count":len(conditional),"conditional_net_mean":st.mean(conditional) if conditional else None,
                "fallback_path_net_mean":st.mean(e["net"] for e in use),"knowledge_id":"conditional_net_mean",
                "knowledge_identity":self.arrival.dig(self.kb["conditional_net_mean"])}
   def key(cid):
    q=stats[cid];return (q["active_context_count"]>=3,q["conditional_net_mean"] if q["active_context_count"]>=3 else q["fallback_path_net_mean"],cid)
   parent=max(stats,key=key,default=None);attempts=[]
   for slot in range(2):
    expr=self.generate("adaptive",preferred,self.population[parent]["ast"] if parent else None,anchors if slot==0 else [])
    cid=self.arrival.dig({"scope":route.scope,"typed_grammar_identity":self.r3.identity(expr,self.entries,route.pr),"expr":expr})
    used=sorted(self.r3.validate_expression(expr,self.entries,route.pr)[3]);signal=route._signal(expr,snap)
    a={"id":cid,"ast":expr,"parent":parent,"parent_evaluation":stats.get(parent),"origin":i,
       "accepted":cid not in self.population and signal is not None,"selected_context":snap["identity"],
       "knowledge":[[k,self.arrival.dig(self.kb[k])] for f,k in (("rsi2","rsi2"),("tv_supertrend10_3","supertrend_tv_10_3")) if f in used],
       "mature_parent_records":sum(e["candidate_id"]==parent for e in past)}
    attempts.append(a)
    if a["accepted"]:self.population[cid]=copy.deepcopy(a)
   generation={"origin":i,"snapshot_id":snap["identity"],"recipe_id":snap["recipe_id"],"attempts":attempts,
               "mature_records":len(past),"scope":"PURE_SOURCE_PREFIX_PROPOSAL"}
   try:
    lock=route.lock(i,[p["ast"] for p in self.population.values()],decision_wall_ms,decision_mono_ns,commit_wall_ms,commit_mono_ns)
   except Exception:
    self.rng.setstate(before);self.population=old;self.first=oldfirst;raise
   feedback=[{"snapshot_id":e["snapshot"]["identity"],"origin_index":e["origin_index"],"available_ms":e["available_wall_ms"],
              "available_mono_ns":e["available_mono_ns"],"net":e["net"],"candidate_id":e["candidate_id"],"settlement_id":self.arrival.dig(e)} for e in past]
   generation["state_mutation"]=self.state_mutation.propose_settled_mutation(session,i,feedback,self.core_source)
   self.generations.append(copy.deepcopy(generation))
  else:
   lock=route.lock(i,[p["ast"] for p in self.population.values()],decision_wall_ms,decision_mono_ns,commit_wall_ms,commit_mono_ns)
  return {"lock":lock,"generation":copy.deepcopy(generation)}
 def settle(self,*args):return self.route.settle(*args)
