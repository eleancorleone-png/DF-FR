def run(r3,core_source,r3_source,sources,desc,intake,strategy,arrival,kbraw):
 import copy,hashlib,json,types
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
 # Materialize actual previously fixed V4 proposal ASTs before this artificial source prefix.
 # The V4 exact canonical digest prevents selecting an altered source/candidate run; only pre-index63 proposals.
 core=types.ModuleType("core");exec(core_source,core.__dict__)
 prior=strategy.run(r3,core,sources,desc,kbraw,seed=3031,n=128)
 ck(arrival.dig(prior)=="1f54e91425e2bff442b8b2ef16fbc8f702d0cf9bf6e4d5f8b3d0c2c286bd14f5","fixed_v4_receipt")
 accepted=[p for p in prior["proposals"]["adaptive"] if p["accepted"] and p["origin"]<63][:3]
 ck(len(accepted)==3,"predecision_v4_proposals")
 expr=[p["ast"] for p in accepted]
 ck(all(r3.identity(p["ast"],route.entries,route.pr)==p["id"] for p in accepted),"actual_v4_typed_identity")
 out=[];locks={}
 for i in range(63,71):
  if i>63:ext(route,i+1)
  w=rows[i]; wall=w["commit_wall_ms"]+3;mono=w["commit_mono_ns"]+30
  if i>=65:
   p=locks[i-2];bad=copy.deepcopy(p);bad["target"]=not p["target"]
   reject(lambda:route.settle(bad,wall-1,mono-1),"tampered_lock_reject")
   result=route.settle(p,wall-1,mono-1);out.append(result)
   ck(result["reference_end"]==i and result["mature_mono_ns"]==mono-1 and result["source_outcome_commit_mono_ns"]<result["mature_mono_ns"],"later_reference_settled")
   reject(lambda:route.lock(i,expr,wall-2,mono-2,wall-1,mono-1),"late_settle_backdated_lock_reject")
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
 # Independent out-of-order settlement control uses two valid pending locks.
 other=arrival.Route(r3,strategy,build(64));w=rows[63]
 p0=other.lock(63,expr,w["commit_wall_ms"]+3,w["commit_mono_ns"]+30,w["commit_wall_ms"]+4,w["commit_mono_ns"]+31)
 ext(other,65);w=rows[64]
 p1=other.lock(64,expr,w["commit_wall_ms"]+3,w["commit_mono_ns"]+30,w["commit_wall_ms"]+4,w["commit_mono_ns"]+31)
 ext(other,67);w=rows[66]
 reject(lambda:other.settle(p1,w["commit_wall_ms"]+3,w["commit_mono_ns"]+30),"earliest_pending_required")
 ck(len(other.pending)==2 and not other.history,"out_of_order_rejected_atomic")
 return {"generated_v4_source_ids":[p["id"] for p in accepted],"scope":"synthetic_irregular_clock_only","checks":checks,"locks":len(locks),"settlements":len(out),"mature_candidates":len(route.history),
         "wealth_before_exit":route.wealth,"candidate_results":[len(x["candidate_results"]) for x in out],
         "native_persistence":"HOLD_NO_FILE_FSYNC_OR_WORKER_ON_ORIGINAL","real_orders":0,"actual_fills":0}
