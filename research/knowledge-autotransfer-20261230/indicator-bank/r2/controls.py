def controls(sources,raw):
 import copy
 counts={}
 def check(v,name):
  need(v,name)
  counts[name]=counts.get(name,0)+1
 def reject(fn,name):
  try:fn()
  except (ValueError,TypeError,KeyError):check(True,name);return
  check(False,name)
 env,pins=load(sources);entries=catalog(pins,source_descriptors(raw));pr=env["ast"]["PRIM"]
 x=dict(sources);x["ta_trend"]+="\n";reject(lambda:load(x),"source_tamper")
 reject(lambda:source_descriptors(raw+" "),"descriptor_tamper")
 rows=fixture(1001);b=bank(rows,env,entries)
 for n in [26,47,68,90]:
  p=bank(rows[:n],env,entries)
  changed=copy.deepcopy(rows)
  for r in changed[n:]:
   for k in ("open","high","low","close"):r[k]*=1.5
   r["base_qty"]*=3
  p2=bank(changed,env,entries)
  for k in entries:
   check(p[k]==b[k][:n],"prefix")
   check(p2[k][:n]==b[k][:n],"suffix_perturb")
 for k,meta in entries.items():
  w=meta["warmup_frames"]
  check(all(x is None for x in b[k][:w-1]),"warmup")
  check(b[k][w-1] is not None,"first_valid")
  check(all(v is None or math.isfinite(v) for v in b[k]),"finite")
  check(meta["identity"]==dig({a:v for a,v in meta.items() if a!="identity"}),"identity")
  check(meta["timeframe_seconds"]==86400 and meta["incremental"]=="NOT_VERIFIED","binding")
 for field,val in (("close_ms",0),("available_ms",0),("close",True),("close",float("inf")),("base_qty",-1),("high",0)):
  test=copy.deepcopy(rows);test[30][field]=val
  reject(lambda:bank(test,env,entries),"bad_input")
 reject(lambda:bank(rows[:25],env,entries),"short_input")
 test=copy.deepcopy(rows);del test[30]["close"];reject(lambda:bank(test,env,entries),"missing_input")
 flat=copy.deepcopy(rows)
 for r in flat:r.update(open=100.,high=100.,low=100.,close=100.,base_qty=0.)
 fb=bank(flat,env,entries)
 check(all(x is None for x in fb["rolling_vwap_rel.5"]),"zero_volume_no_fill")
 check(fb["rsi2"][2]==50 and fb["ta_rsi14"][14]==100,"rsi_distinct_flat")
 check(fb["ta_atr_rel"][13]==0 and fb["ta_atr_rel"][12] is None,"atr_mask")
 for r in flat:r["base_qty"]=3
 fb=bank(flat,env,entries);check(fb["ta_obv"]==[3.*(i+1) for i in range(len(flat))],"obv_tie")
 for i in range(25,len(rows)):
  for w in (5,10,20):
   cc=[r["close"] for r in rows];sl=rows[i-w+1:i+1];avg=sum(r["close"] for r in sl)/w
   vwap=sum((r["high"]+r["low"]+r["close"])/3*r["base_qty"] for r in sl)/sum(r["base_qty"] for r in sl)
   em=cc[0]
   for v in cc[1:i+1]:em=2/(w+1)*v+(1-2/(w+1))*em
   for k,expect in [(f"sma_rel.{w}",cc[i]/avg-1),(f"ema_rel.{w}",cc[i]/em-1),(f"roc.{w}",cc[i]/cc[i-w]-1),(f"rolling_vwap_rel.{w}",cc[i]/vwap-1)]:
    check(abs(b[k][i]-expect)<1e-12,"independent_formula")
  prev=rows[i-20:i]
  check(abs(b["ta_donchian_prior_width"][i]-(max(r["high"] for r in prev)-min(r["low"] for r in prev))/rows[i]["close"])<1e-12,"donchian_prior")
 for e in [["add",term("ta_obv"),term("roc.5")],["gt",term("rsi2"),term("ta_obv")],["mul",term("roc.5"),term("roc.10")],["term","n","bad"],["add",["term","b",True],term("roc.5")]]:
  reject(lambda:validate_expression(e,entries,pr),"ast_reject")
 e=term("roc.5")
 for _ in range(6):e=["add",e,term("roc.10")]
 reject(lambda:validate_expression(e,entries,pr),"deep_ast")
 check(identity(term("roc.5"),entries,pr)!=identity(term("roc.10"),entries,pr),"distinct_parameter_id")
 obs=run(sources,raw)
 for q in obs["synthetic_scenes"]:
  check(q["equal_unique_OBS"] and q["obs_unique_behaviors_by_arm"]==[5,5],"equal_behavior_budget")
  rows2=fixture(q["seed"]);last=max(e["outcome_close"] for p in q["parent_dev"] for e in p["events"])
  check(q["lock"]["feedback_mature_ms"]==rows2[last]["available_ms"],"feedback_availability")
  check(all(q["lock"]["feedback_mature_ms"]<e["decision_ms"] for child in q["obs"][-2:] for e in child["metrics"]["events"]),"feedback_before_child")
  for s in q["obs"]:
   wealth=1.;prev=False
   rows2=fixture(q["seed"])
   for event in s["metrics"]["events"]:
    i=event["signal"];position=event["position"];turn=2*int(position!=prev);gross=(rows2[i+2]["close"]/rows2[i+1]["close"]-1) if position else 0
    check(event["decision_ms"]==rows2[i]["available_ms"]+1 and rows2[i]["close_ms"]<event["decision_ms"]<rows2[i+1]["close_ms"]<rows2[i+2]["close_ms"],"maturity_order")
    check(abs(event["net"]-((1-.0025*turn)*(1+gross)-1))<1e-12 and event["turnover"]==turn,"ledger_turn_cost")
    wealth*=1+event["net"];prev=position
   check(abs(wealth*(1-.0025*2*int(prev))-s["metrics"]["wealth"])<1e-12,"exit_cost")
 return {"counts":counts,"total":sum(counts.values()),"receipt_canonical_sha":dig(obs),"source_payload_sha":hashlib.sha256(SOURCE_TEXT.encode()).hexdigest()}