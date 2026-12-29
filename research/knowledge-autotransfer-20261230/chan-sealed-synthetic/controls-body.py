C=[]
def check(n,fn,err=None):
 try:
  z=fn()
  if err:raise AssertionError("accepted "+n)
  assert z is True,n
 except Hold as e:
  if str(e)!=err:raise
 C.append(n)
conv,supply,material,candidate=bind(b1,sources,upstream)
rows=fixture()
check("original_hold_preserved",lambda:conv["original_component"]["original_status"]=="hold" and conv["real_market_conversion"]=="HOLD")
check("existing_material_ids_exact",lambda:[c["candidate_id"] for c in candidate]==EXPECTED_IDS)
check("bad_batch_pin",lambda:bind(b1+b" ",sources,upstream),"HOLD_BATCH_PIN")
for k in sources:
 bad=dict(sources);bad[k]+=b" "
 check("source_tamper_"+k,lambda:bind(b1,bad,upstream),"HOLD_SOURCE_PIN")
for k in upstream:
 bad=dict(upstream);bad[k]+=b" "
 check("upstream_tamper_"+k,lambda:bind(b1,sources,bad),"HOLD_UPSTREAM_PIN")
check("below_warmup",lambda:target_after_arrival(conv,supply,material,rows[:22]),"HOLD_WARMUP")
for name,k,v,err in [("gap","index",7,"HOLD_NONCONTIGUOUS_FRAME"),("wrong_symbol","symbol","OTHER","HOLD_SOURCE_CONTEXT"),("wrong_period","timeframe_seconds",60,"HOLD_SOURCE_CONTEXT"),("not_closed","closed",False,"HOLD_FRAME_CLOCK"),("before_close","available_at",BASE.isoformat(),"HOLD_FRAME_CLOCK"),("bad_ohlc","ohlc",[10,9,8,10],"HOLD_OHLC"),("missing_price","ohlc",[10,12,None,10],"HOLD_FRAME_DOMAIN")]:
 bad=copy.deepcopy(rows[:23]);bad[-1][k]=v
 check(name,lambda:target_after_arrival(conv,supply,material,bad),err)
intent,sig,events=target_after_arrival(conv,supply,material,rows[:23])
check("later_reference_required",lambda:reference_after_later_arrival(intent,rows[23]),"HOLD_NONCONTIGUOUS_FRAME")
wrong=copy.deepcopy(intent);wrong["target_fractions"][EXPECTED_IDS[1]]="0"
check("mutated_intent_reject",lambda:reference_after_later_arrival(wrong,rows[24]),"HOLD_INTENT_IDENTITY")
check("causal_later_closed_reference",lambda:reference_after_later_arrival(intent,rows[24])["reference_closed_frame"]==25)
a=run(b1,sources,upstream)
check("post_warmup_both_sealed_labels",lambda:{i["new_event_label"] for i in a["intents"]}>={"TOP","BOTTOM"})
check("exact_reference_lag",lambda:all(r["reference_closed_frame"]==r["signal_frame"]+2 for r in a["later_reference_materials"]))
check("terminal_pending_no_imputation",lambda:len(a["pending_intents"])==2 and len(a["later_reference_materials"])==len(a["intents"])-2)
check("no_economic_or_fill",lambda:a["economic_runs"]==0 and all(not r["market_fill"] and not r["economic_scoring"] for r in a["later_reference_materials"]))
print(canon({"controls":C,"result":a}).decode())
