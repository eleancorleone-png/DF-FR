import copy,json,sys,os,hashlib
from pathlib import Path
import dual
OLD=Path('/home/northstarlab/df-fr-online-durable-20261230-private')
sys.path.insert(0,str(OLD))
import checkpoint as cp
raw=(OLD/'intake.py').read_text();ar=(OLD/'arrival.py').read_text()
b=list(cp.bundle());old_intake=b[2];b[2]=dual.build_module(raw);b[4]=dual.build_route(ar);b=tuple(b)
_,rows=cp.fixture(b)
common={"index","open_ms","end_exclusive_ms","closed","ohlc","base_qty"}
B={"source_id":"SYNTHETIC_DUAL_SOURCE","venue":"SYNTHETIC","instrument":"SYNTHETIC.DAILY2","product":"SPOT","timeframe_seconds":86400,"base_unit":"base_qty","boot_id":"SYNTHETIC_BOOT","source_epoch":"SYNTHETIC_EPOCH","clock_state":"ARTIFICIAL_ARRIVAL_ONLY","source_lock_sha256":"a"*64}
# Entire history committed once before first closed live frame; intentionally local wall offset before source close.
H={"schema":"HISTORY_SINGLE_BATCH_WARMUP_ONLY",**{k:B[k] for k in ("source_id","venue","instrument","product","timeframe_seconds","base_unit","boot_id","source_epoch")},"source_batch_id":"ARTIFICIAL_HISTORICAL_BATCH","source_batch_sha256":"b"*64,"received_wall_ms":rows[63]["received_wall_ms"]-10000,"commit_wall_ms":rows[63]["received_wall_ms"]-9999,"received_mono_ns":rows[63]["received_mono_ns"]-10000,"commit_mono_ns":rows[63]["received_mono_ns"]-9999,"rows":[{k:r[k] for k in common} for r in rows[:63]]}
B["history_batch_sha256"]=dual.dig(H)
L=[]
for row in rows[63:82]:
 r=copy.deepcopy(row);r["received_wall_ms"]-=1000;r["commit_wall_ms"]-=1000
 r.update({k:B[k] for k in ("source_id","boot_id","source_epoch")});L.append(r)
def receipt(n):return {"schema":dual.SCHEMA,"binding":copy.deepcopy(B),"history":copy.deepcopy(H),"live":copy.deepcopy(L[:n])}
def build(r):return b[2].build_from_receipt(b[11],b[12],b[8],b[9],r,dual.dig(r),r["binding"])
checks={}
def ck(v,k):
 assert v,k;checks[k]=checks.get(k,0)+1
def reject(fn,tag):
 try:fn()
 except ValueError:ck(True,tag);return
 raise AssertionError(tag)
def fresh(n):return cp.restore(b,receipt(n))
honly=fresh(0);ck(honly.route.session.n==63 and not honly.route.session._records,"history_only_bank")
reject(lambda:honly.route.session.snapshot(62,H["commit_wall_ms"]+1,H["commit_mono_ns"]+1),"historical_snapshot_refused")
reject(lambda:honly.propose_and_lock(62,H["commit_wall_ms"]+1,H["commit_mono_ns"]+1,H["commit_wall_ms"]+2,H["commit_mono_ns"]+2),"historical_lock_refused")
r=receipt(1);s=build(r);ck(all(x["available_ms"]==H["commit_wall_ms"] for x in s._rows[:63]),"one_batch_availability")
ck(s.witness(63)["received_wall_ms"]<s.witness(63)["end_exclusive_ms"],"cross_clock_not_rewritten")
# Same values, pinned R1 mathematical bank, differing receipt chronology.
base_binding={"source_id":"base","venue":"SYNTHETIC","instrument":"BASE","product":"SPOT","timeframe_seconds":86400,"base_unit":"base_qty","boot_id":"ARTIFICIAL_BOOT","clock_state":"ARTIFICIAL_SAME_BOOT","source_lock_sha256":"b"*64}
z={"schema":old_intake.SCHEMA,"binding":base_binding,"rows":rows[:64]}
old=old_intake.build_from_receipt(b[11],b[12],b[8],b[9],z,old_intake.dig(z),base_binding)
ck(s.bank==old.bank,"exact_existing_math")
for change,tag in [
 (lambda z:z["history"]["rows"][0].update({"received_mono_ns":1}),"fabricated_history_clock"),
 (lambda z:z["live"][0].update({"boot_id":"OTHER"}),"reboot_hold"),
 (lambda z:z["live"][0].update({"source_epoch":"OTHER"}),"epoch_hold"),
 (lambda z:z["live"][0].update({"source_id":"OTHER"}),"source_hold"),
 (lambda z:z["live"][0].update({"open_ms":z["live"][0]["open_ms"]+dual.DAY,"end_exclusive_ms":z["live"][0]["end_exclusive_ms"]+dual.DAY}),"gap_hold"),
 (lambda z:z["live"][0].update({"closed":False}),"unclosed_hold"),
 (lambda z:z["live"][0].update({"base_qty":"NaN"}),"quantity_hold"),
 (lambda z:z["live"][0].update({"received_mono_ns":H["commit_mono_ns"]}),"same_boot_overlap_hold"),
 (lambda z:z["live"][0].update({"received_wall_ms":H["commit_wall_ms"]}),"local_wall_reset_hold"),
 (lambda z:z["binding"].update({"clock_state":"UNKNOWN"}),"unknown_clock_hold"),
 (lambda z:z["binding"].update({"clock_state":"QUALIFIED_SAME_BOOT"}),"qualified_must_not_accept_crossclock")
]:
 z=receipt(1);change(z)
 if tag=="fabricated_history_clock":z["binding"]["history_batch_sha256"]=dual.dig(z["history"])
 reject(lambda:build(z),tag)
reject(lambda:b[2].build_from_receipt(b[11],b[12],b[8],b[9],r,"c"*64,B),"expected_digest_hold")
reject(lambda:b[2].build_from_receipt(b[11],b[12],b[8],b[9],r,dual.dig(r),dict(B,venue="OTHER")),"expected_binding_hold")
o=fresh(1);wall=L[0]["commit_wall_ms"]+5;mono=L[0]["commit_mono_ns"]+50
out=o.propose_and_lock(63,wall,mono,wall+1,mono+1)
ck(len(o.route.history)==0 and list(o.route.session._records)==[63],"first_live_no_historical_feedback")
reject(lambda:o.settle(out["lock"],wall+2,mono+2),"no_future_settlement")
def extend(owner,n):
 z=receipt(n);owner.extend(b[2],b[11],b[12],b[8],b[9],z,dual.dig(z),B)
def advance(owner,i):
 if i>63:extend(owner,i-62)
 w=L[i-63];wall=w["commit_wall_ms"]+5;mono=w["commit_mono_ns"]+50
 op={}
 if i>=65:op["settlement"]=owner.settle(owner.route.pending[i-2]["lock"],wall-(i<80),mono-(i<80))
 if i<80:op["decision"]=owner.propose_and_lock(i,wall,mono,wall+1,mono+1)
 return json.loads(cp.canon(cp.pack(owner,i-63,op)))
# Fresh uninterrupted vs actual JSON rehydration path, exact source/order retained.
a=fresh(1);cold=fresh(1);previous=None
for i in range(63,82):
 if previous is not None:cold=cp.restore(b,previous["receipt"],previous)
 ac=advance(a,i);bc=advance(cold,i)
 ck(cp.canon(ac)==cp.canon(bc),"cold_checkpoint_step")
 ck(all(j>=63 for j in a.route.session._records),"historical_never_snapshot")
 ck(all(e["origin_index"]>=63 for e in a.route.history),"historical_never_economic_feedback")
 previous=bc
ck(a.route.last_locked==79 and a.route.last_settled==79 and not a.route.pending,"all_future_settled")
# Extend guards with already-clocked live prefix, no history rewrites or skipping live frames.
x=fresh(1)
reject(lambda:extend(x,3),"no_skipped_increment")
z=receipt(2);z["history"]["rows"][0]["base_qty"]="99";z["binding"]["history_batch_sha256"]=dual.dig(z["history"])
reject(lambda:x.extend(b[2],b[11],b[12],b[8],b[9],z,dual.dig(z),z["binding"]),"no_warmup_rewrite")
out={"scope":"SYNTHETIC_DUAL_PHASE_ARRIVAL_ONLY_REFERENCE","history_rows":63,"historical_receipts":1,"live_rows":19,"locks":17,"settlements":17,"candidate_feedback":len(a.route.history),"accepted_population":len(a.population),"knowledge_candidates":sum(bool(p["knowledge"]) for p in a.population.values()),"state_mutations":len(a.route.session._lineage),"checks":checks,"final_checkpoint_sha256":cp.dig(previous),"real_market_requests":0,"real_orders":0,"actual_source_authority":"HOLD_NOT_IMPLEMENTED","native_live_admission":"HOLD_NOT_IMPLEMENTED","absolute_clock":"HOLD","economic_effect":"NOT_EVALUATED"}
print(json.dumps(out,sort_keys=True))
