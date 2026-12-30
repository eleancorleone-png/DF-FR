"""Prepared decision/finalize seam for exact V4 Route + Online V3.
A prepared decision contains no asserted commit clock, cannot settle or append.
Finalization is deterministic metadata only, requiring an independently observed
post-commit wall+monotonic witness from the durable TaskStore read.
"""
import json,hashlib,copy,types
from pathlib import Path
ROUTE_SHA="63861ec0476569f6b336aabaf35e843bac93a77661680c9cebd1b876747b94eb"
def need(v,e):
 if not v:raise ValueError(e)
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def dig(v):return hashlib.sha256(canon(v)).hexdigest()
def once(s,a,b):need(s.count(a)==1,"PATCH_ANCHOR");return s.replace(a,b,1)
def build_prepare_route(raw):
 need(hashlib.sha256(raw.encode()).hexdigest()==ROUTE_SHA,"ROUTE_PIN")
 s=once(raw,'row["commit_mono_ns"]<decision_mono_ns<commit_mono_ns and row["commit_wall_ms"]<decision_wall_ms<=commit_wall_ms<row["end_exclusive_ms"]+86400000','commit_wall_ms is None and commit_mono_ns is None and row["commit_mono_ns"]<decision_mono_ns and row["commit_wall_ms"]<decision_wall_ms and (self.scope.get("clock_state")!="QUALIFIED_SAME_BOOT" or decision_wall_ms<row["end_exclusive_ms"]+86400000)')
 s=once(s,'"decision_wall_ms":decision_wall_ms,"decision_mono_ns":decision_mono_ns,"commit_wall_ms":commit_wall_ms,"commit_mono_ns":commit_mono_ns,','"decision_wall_ms":decision_wall_ms,"decision_mono_ns":decision_mono_ns,')
 s=once(s,'"native_persistence":"HOLD_PURE_MEMORY_ONLY"','"native_persistence":"PREPARED_NO_COMMIT_CLOCK"')
 s=once(s,'self.last_op_wall=commit_wall_ms;self.last_op_mono=commit_mono_ns','self.last_op_wall=decision_wall_ms;self.last_op_mono=decision_mono_ns')
 s=once(s,'        new=intake.extend_verified_receipt','        need(not any(p["lock"]["native_persistence"]=="PREPARED_NO_COMMIT_CLOCK" for p in self.pending.values()),"UNFINALIZED_PREPARED_LOCK")\n        new=intake.extend_verified_receipt')
 s=once(s,'        i=lock["origin_index"];need','        need(lock["native_persistence"]!="PREPARED_NO_COMMIT_CLOCK","UNFINALIZED_PREPARED_LOCK")\n        i=lock["origin_index"];need')
 m=types.ModuleType("native_prepare_route");exec(compile(s,"pinned-V4-prepare-seam","exec"),m.__dict__);return m
def prepare(owner,i,decision_wall_ms,decision_mono_ns):
 # Actual decision clocks are supplied by native callback immediately before compute.
 # No proposed/future/guessed commit timestamp passed to the engine.
 return owner.propose_and_lock(i,decision_wall_ms,decision_mono_ns,None,None)
def finalize_checkpoint(checkpoint,witness):
 # Caller is the same trusted native task reader. No external arbitrary witness input.
 # actual witness authenticity is established by the native bridge, not this pure function.
 p=copy.deepcopy(checkpoint)
 need(witness["status"]=="POST_DURABLE_PREPARE_READ" and witness["checkpoint_sha256"]==dig(checkpoint),"PREPARE_BIND")
 w,m=witness["witness_wall_ms"],witness["witness_mono_ns"]
 need(type(w)is int and type(m)is int,"CLOCK_TYPE")
 lock=p["operation"]["decision"]["lock"];i=lock["origin_index"]
 need(lock["native_persistence"]=="PREPARED_NO_COMMIT_CLOCK" and "commit_wall_ms" not in lock and "commit_mono_ns" not in lock,"PREPARED_LOCK")
 need(w>=lock["decision_wall_ms"] and m>lock["decision_mono_ns"],"POSTCOMMIT_ORDER")
 if p["scope"]["clock_state"]=="QUALIFIED_SAME_BOOT":need(w<p["receipt"]["live"][-1]["end_exclusive_ms"]+86400000,"POSTCOMMIT_QUALIFIED_DEADLINE")
 k,rem=None,None
 for j,x in p["pending"]:
  if j==i:k=j;rem=x
 need(k==i and rem["lock"]==lock,"PREPARED_LOCK_PENDING")
 old_id=lock.pop("id");lock["commit_wall_ms"]=w;lock["commit_mono_ns"]=m
 lock["native_persistence"]="DURABLY_PREPARED_POSTCOMMIT_WITNESSED"
 lock["prepared_draft_id"]=old_id;lock["prepared_checkpoint_sha256"]=witness["checkpoint_sha256"];lock["prepared_task_receipt_sha256"]=witness["task_receipt_sha256"]
 lock["id"]=dig(lock);rem["lock"]=copy.deepcopy(lock)
 p["route"]["last_op_wall"]=w;p["route"]["last_op_mono"]=m
 return p
