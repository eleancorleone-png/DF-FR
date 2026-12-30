"""One bounded current-state expression lineage delta; fixed synthetic daily R3 only."""
import copy,hashlib,json
def run_delta(r1,r3,sources,desc):
 env,pins=r3.load(sources);entries=r3.catalog(pins,r3.source_descriptors(desc));pr=env["ast"]["PRIM"];step=env["economic"]["step"]
 rows=r3.fixture(2029,64);bank=r3.bank(rows,env,entries);candidate=r1.candidates(r3,entries,env,bank)
 need=r1.need;dig=r1.dig;t=r3.term
 parent=["and",["gt",t("sma_rel.10"),["sub",t("sma_rel.10"),t("sma_rel.10")]],["gt",t("roc.10"),["sub",t("roc.10"),t("roc.10")]]]
 parent_id=r3.identity(parent,entries,pr)
 parent_series=r3.eval_series(parent,bank,entries,env)
 control={}
 def check(v,k):need(v,k);control[k]=control.get(k,0)+1
 def mutate(history,decision):
  # Only mature evaluations of the exact parent expression and fixed hold candidate.
  e=[v for v in history if v["id"]==candidate["hold"]["id"] and v["available"]<decision]
  seen=set()
  for v in e:
   need(v["scope"]==r1.SCOPE and v["identity"]==dig({k:x for k,x in v.items() if k!="identity"}),"EVIDENCE_BIND")
   need(v["model_id"]==parent_id and v["origin_decision"]<v["reference"]<v["outcome"]<v["available"],"EVIDENCE_SCOPE_CLOCK")
   need(v["origin"] not in seen,"DUPLICATE_MUTATION_EVIDENCE");seen.add(v["origin"])
  pos=[v["net"] for v in e if v["states"]["trend_momentum"]==[1]]
  neg=[v["net"] for v in e if v["states"]["trend_momentum"]==[0]]
  if min(len(pos),len(neg))<r1.MIN:return None
  # Predeclared illustrative responsive heuristic: distinguish positive-state vs complement net means.
  # Wider/slower if positive state's historical reference advantage was stronger; else shorter.
  # This is not a calibrated or claimed economically effective update.
  win=20 if sum(pos)/len(pos)>sum(neg)/len(neg) else 5
  child=copy.deepcopy(parent);needle="roc.10";replacement=f"roc.{win}"
  def walk(x):
   if x[0]=="term":
    if x[2]==needle:x[2]=replacement
   else:
    for y in x[1:]:walk(y)
  walk(child)
  typ,unit,count,used=r3.validate_expression(child,entries,pr)
  cid=r3.identity(child,entries,pr);need(typ=="b" and cid!=parent_id and replacement in used and needle not in used,"MUTATION_BIND")
  rec={"parent_id":parent_id,"child_id":cid,"parent_ast":parent,"child_ast":child,"window_before":10,"window_after":win,
       "sibling_of":"roc","source_operator":entries[replacement]["identity"],"decision":decision,"feedback_ids":[v["identity"] for v in e],
       "positive_count":len(pos),"complement_count":len(neg),"positive_mean":sum(pos)/len(pos),"complement_mean":sum(neg)/len(neg),"mode":"ONE_FIXED_DAILY_SYNTHETIC_HEURISTIC_ONLY"}
  rec["identity"]=dig(rec);return rec
 def snapshot(i,decision,expr,expr_id,val):
  snap=r1.state(bank,entries,rows,i,r1.SCOPE,decision)
  typ,_,_,used=r3.validate_expression(expr,entries,pr)
  need(typ=="b" and r3.identity(expr,entries,pr)==expr_id and type(val)is bool,"STATE_EXPRESSION_BIND")
  for k in used:
   d=entries[k];need(d["timeframe_seconds"]==r1.SCOPE["timeframe_seconds"] and d["product"]==r1.SCOPE["product"],"STATE_SCOPE")
   snap["features"][k]={"id":d["identity"],"unit":d["unit"],"value":bank[k][i]}
  snap["states"]={"trend_momentum":[int(val)],"strength_flow":None};snap["model_id"]=expr_id
  snap["identity"]=dig({k:v for k,v in snap.items() if k!="identity"});return snap
 def add_feedback(i,dec,snap,n,q,val):
  e={"scope":dict(r1.SCOPE),"id":q["id"],"origin":i,"origin_decision":dec,"reference":rows[i+1]["close_ms"],"outcome":rows[i+2]["close_ms"],"available":rows[i+2]["available_ms"],"states":snap["states"],"model_id":snap["model_id"],"state_identity":snap["identity"],"net":val}
  e["identity"]=dig(e);return e
 history=[];new_history=[];child_series=None;lineage=None;events=[];cw={n:[0.,1.] for n in candidate}
 for i in range(28,62):
  dec=rows[i]["available_ms"]+1
  a=snapshot(i,dec,parent,parent_id,parent_series[i])
  check(bool(parent_series[i])==(bank["sma_rel.10"][i]>0 and bank["roc.10"][i]>0),"parent_exact_original_condition")
  if i==46: # this one predeclared mutation time only
   check(mutate([],dec) is None,"no_feedback_no_child")
   lineage=mutate(history,dec);need(lineage is not None,"MATURE_CONTEXT_INSUFFICIENT")
   check(mutate([v for v in history if v["available"]<dec],dec)==lineage,"future_feedback_no_effect")
   child_series=r3.eval_series(lineage["child_ast"],bank,entries,env)
  plans={n:{"id":v["id"],"signal":v["signal"][i]} for n,v in candidate.items()}
  if child_series is not None:
   b=snapshot(i,dec,lineage["child_ast"],lineage["child_id"],child_series[i])
   if i==46:
    check(r1.choose(new_history,r1.SCOPE,b,plans,False,"adaptive_state")[0]=="cash","child_cold_cash")
   choice=r1.choose(new_history,r1.SCOPE,b,plans,False,"adaptive_state")
   events.append({"decision":dec,"child_state":b,"parent_state":a["states"],"child_choice":choice[0],"child_scores":choice[2],"mature_feedback_used":choice[3]})
   if i in (46,55):
    pref=r3.bank(rows[:i+1],env,entries)
    pv=r3.eval_series(lineage["child_ast"],pref,entries,env)[-1]
    check(pv==child_series[i],"child_prefix_invariance")
  else:b=None
  # Same fixed per-candidate shadow path return/transition as R1; no strategy executed by the child route here.
  r=rows[i+2]["close"]/rows[i+1]["close"]-1
  for n,q in plans.items():
   val,turn,cw[n]=step([float(q["signal"]),float(not q["signal"])],cw[n],[r,0.],r1.SCOPE["cost"],first=False)
   history.append(add_feedback(i,dec,a,n,q,val))
   if b is not None:new_history.append(add_feedback(i,dec,b,n,q,val))
 check(lineage["window_after"] in (5,20),"single_supported_period_sibling")
 check(any(e["child_state"]["states"]!=e["parent_state"] for e in events),"actual_state_changed")
 check(all(e["decision"]>=lineage["decision"] for e in events),"no_retrofit_child")
 check(any(e["mature_feedback_used"]>0 for e in events),"child_matured_feedback_consumption")
 return {"schema":"DF_FR_CURRENT_STATE_MUTATION_DELTA_R2","scope":"SYNTHETIC_ONLY_NO_FINANCIAL_INFERENCE","source_pins":pins,"lineage":lineage,"events":events,"controls":control,
         "parent_candidate_feedback":len(history),"child_candidate_feedback":len(new_history),"new_state_expression_count":1,"real_orders":0,"native_worker_runs":0,
         "prediction":"NOT_IMPLEMENTED","economic_comparative_result":"NOT_EVALUATED_CHILD_COLD_START_NOT_EQUAL_BUDGET","qualification":"NOT_EVALUATED"}
