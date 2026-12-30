def run(r3,core_source,r3_source,sources,desc,intake,strategy,arrival):
 import copy,hashlib,json
 DAY=86400000;base=DAY*20000;binding={"source_id":"artificial-daily-01","venue":"SYNTHETIC","instrument":"SYNTHETIC.DAILY","product":"SPOT","timeframe_seconds":86400,"base_unit":"base_qty","boot_id":"ARTIFICIAL_BOOT_1","clock_state":"ARTIFICIAL_SAME_BOOT","source_lock_sha256":"a"*64}
 rr=r3.fixture(3031,74);rows=[]
 for i,r in enumerate(rr):
  end=base+(i+1)*DAY; rx=end+7+(i%5)*11; mono=(i+1)*DAY*1000000+8000+(i%4)*1000
  rows.append({"index":i,"open_ms":end-DAY,"end_exclusive_ms":end,"received_wall_ms":rx,"commit_wall_ms":rx+3+(i%3),"received_mono_ns":mono,"commit_mono_ns":mono+300+(i%3),"closed":True,"ohlc":[str(r[k]) for k in ("open","high","low","close")],"base_qty":str(r["base_qty"])})
 def rec(n):return {"schema":intake.SCHEMA,"binding":copy.deepcopy(binding),"rows":copy.deepcopy(rows[:n])}
 def build(n):
  z=rec(n);return intake.build_from_receipt(r3_source,core_source,sources,desc,z,intake.dig(z),binding)
 route=arrival.Route(r3,strategy,build(64));checks={}
 def ck(ok,k):
  assert ok,k; checks[k]=checks.get(k,0)+1
 def reject(fn,k):
  try:fn()
  except (ValueError,KeyError,IndexError):ck(True,k);return
  ck(False,k)
 def ext(route,n):
  z=rec(n);route.extend(intake,r3_source,core_source,sources,desc,z,intake.dig(z),binding)
 expr=[["gt",r3.term("rsi2"),r3.term("threshold.rsi70")],["gt",r3.term("tv_supertrend10_3"),r3.term("donchian20_state")],["gt",r3.term("roc.10"),r3.term("sma_rel.10")]]
 out=[];locks={}
 for i in range(63,71):
  if i>63:ext(route,i+1)
  w=rows[i]; wall=w["commit_wall_ms"]+3;mono=w["commit_mono_ns"]+30
  if i>=65:
   p=locks[i-2];bad=copy.deepcopy(p);bad["target"]=not p["target"]
   reject(lambda:route.settle(bad,wall-1,mono-1),"tampered_lock_reject")
   result=route.settle(p,wall-1,mono-1);out.append(result)
   ck(result["reference_end"]==i and result["mature_mono_ns"]<mono,"later_reference_settled")
   reject(lambda:route.settle(p,wall-1,mono-1),"duplicate_settle_reject")
  lock=route.lock(i,expr,wall,mono,wall+1,mono+1);locks[i]=lock
  ck(route.session.n==i+1 and lock["origin_index"]==i,"prefix_tail_at_decision")
  ck(lock["mature_history_count"]==len(out)*len(expr),"mature_feedback_budget")
  reject(lambda:route.lock(i,expr,wall,mono,wall+1,mono+1),"duplicate_lock_reject")
  reject(lambda:route.settle(lock,wall+2,mono+2),"no_future_at_decision")
 # Extend exactly two later observations and close pending reference paths in original order.
 for i in (71,72):
  ext(route,i+1);w=rows[i];out.append(route.settle(locks[i-2],w["commit_wall_ms"]+3,w["commit_mono_ns"]+30))
 ck(not route.pending and len(out)==8,"all_pending_settled")
 # Separate prefix negative: decision exists, commit witness claims later than next receipt; extension fail atomically.
 bad=arrival.Route(r3,strategy,build(64));w=rows[63]
 bad.lock(63,expr,w["commit_wall_ms"]+3,w["commit_mono_ns"]+30,w["commit_wall_ms"]+4,rows[64]["received_mono_ns"]+1)
 reject(lambda:ext(bad,65),"late_lock_commit_reject");ck(bad.session.n==64 and len(bad.pending)==1,"failed_extension_preserved")
 return {"scope":"synthetic_irregular_clock_only","checks":checks,"locks":len(locks),"settlements":len(out),"mature_candidates":len(route.history),
         "wealth_before_exit":route.wealth,"candidate_results":[len(x["candidate_results"]) for x in out],
         "native_persistence":"HOLD_NO_FILE_FSYNC_OR_WORKER_ON_ORIGINAL","real_orders":0,"actual_fills":0}
