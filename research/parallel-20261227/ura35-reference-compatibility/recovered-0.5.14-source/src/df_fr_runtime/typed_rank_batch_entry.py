"""Bounded admission/readout for the single sealed 16-slot synthetic study.
The existing worker owns all compute, claims and durable commits.
"""
from fractions import Fraction
from . import typed_rank_batch_contract as C,task_store,worker
from .contract import digest,canonical

def key(slot,role):
    return task_store.task_key(C.parse_obj(C.obj(slot,"prepare","0"*64))) if role=="prepare" else digest(["TYPED_PRESSURE_RANK_BATCH_V2","B",f"native-{slot:02d}"])

def control_readout():
    C.pin()
    from . import typed_rank_batch_compute as X
    C.need(C.dependency(C.parse_obj(C.obj(0,"prepare","0"*64))) is None,"TYPED_BATCH_PREPARE_DEPENDENCY")
    out=[]
    for s in C.manifest():
        i=s["slot"]
        try:
            r=X.controls(i)
            out.append({"slot":i,"status":"PASS","control_sha256":digest(r),"control":r})
        except (ValueError,TypeError,KeyError,OSError,ImportError) as exc:
            out.append({"slot":i,"status":"HOLD_PRECONTROL","reason":type(exc).__name__+":"+str(exc)[:150]})
    result={"status":"SEALED_BATCH_PRECONTROL","protocol_sha256":C.PROTOCOL,"slots":out,"actual_candidates":0,"native_cases":0,"real_orders":0}
    return {**result,"controls_sha256":digest(result)}

def admit_prepare(path,pin):
    actual=control_readout()
    C.need(actual["controls_sha256"]==C.checked_hash(pin),"TYPED_BATCH_CONTROLS_PIN_MISMATCH")
    out=[]
    for s in actual["slots"]:
        i=s["slot"]
        if s["status"]!="PASS":out.append({"slot":i,"status":"HOLD_PRECONTROL"});continue
        a=task_store.submit(path,C.freeze_prepare(i,s["control_sha256"]),_captured_experiment=True)
        out.append({"slot":i,**a})
    return {"status":"SEALED_BATCH_PREPARE_ADMISSION","controls_sha256":pin,"slots":out,"real_orders":0}

def lookup(db,i,role):
    k=key(i,role)
    if db.execute("SELECT 1 FROM tasks WHERE task_key=?",(k,)).fetchone() is None:return None,None,None
    s,state,r=task_store._load(db,k)
    C.need(isinstance(s,C.BatchRankSpec) and s.slot==i and s.role==role,"TYPED_BATCH_TASK_IDENTITY")
    return state,r,worker._claim(db,k)

def admit_native(path):
    C.pin()
    # Build only same-DB fixed slot projection, based on already-committed parent.
    out=[]
    for i in range(16):
        with task_store._open(path,'ro') as db:
            db.execute("BEGIN");state,r,claim=lookup(db,i,"prepare")
        if state!="COMPLETED" or claim is None or claim[2]!="COMMITTED":
            out.append({"slot":i,"status":"HOLD_PARENT_NOT_COMMITTED"});continue
        if r["result"]["status"]!="PREPARED_SYNTHETIC_RANK_ONLY":
            out.append({"slot":i,"status":"HOLD_PARENT_RESULT","parent_status":r["result"]["status"]});continue
        try:
            payload=C.freeze_child(path,key(i,"prepare"),digest(r))
            spec=C.parse_obj(__import__('json').loads(payload))
            C.need(C.dependency(spec) is None,"TYPED_BATCH_NATIVE_DEPENDENCY")
            a=task_store.submit(path,payload,_captured_experiment=True)
            out.append({"slot":i,**a,"spec_bytes":len(payload),"parent_receipt_sha256":digest(r)})
        except (ValueError,TypeError,KeyError,OSError) as exc:
            out.append({"slot":i,"status":"HOLD_CHILD_ADMISSION","reason":type(exc).__name__+":"+str(exc)[:150]})
    return {"status":"SEALED_BATCH_NATIVE_ADMISSION","slots":out,"real_orders":0}

def summary(path):
    C.pin();out=[]
    with task_store._open(path,'ro') as db:
        db.execute("BEGIN")
        for p in C.manifest():
            i=p["slot"];ps,pr,pc=lookup(db,i,"prepare");ns,nr,nc=lookup(db,i,"native")
            row={"slot":i,"gp_seed":p["gp_seed"],"mechanism_group":p["mechanism_group"],"prepare_state":ps or "MISSING","native_state":ns or "MISSING",
                 "prepare_claim":None if pc is None else [pc[0],pc[2]],"native_claim":None if nc is None else [nc[0],nc[2]],"status":"HOLD","paired_return":None}
            if pr is not None:
                r=pr["result"];row.update(prepare_receipt_sha256=digest(pr),prepare_status=r["status"],prepare_resources=r.get("resources"))
                if r["status"]=="PREPARED_SYNTHETIC_RANK_ONLY":
                    row.update(nominations=r["nominations"],generation_counts=r["generation"]["counts"],
                        outcome_counts={s:sum(o["status"]==s for o in r["outcomes"]) for s in sorted({o["status"] for o in r["outcomes"]})},
                        eligible=sum(o.get("ranking",{}).get("eligible") is True for o in r["outcomes"]))
            if nr is not None:
                n=nr["result"];row.update(native_receipt_sha256=digest(nr),native_status=n["status"],native_resources=n.get("resources"))
                if pr is not None and r["status"]=="PREPARED_SYNTHETIC_RANK_ONLY" and n["status"] in ("NATIVE_TYPED_COMPLETE","NATIVE_TYPED_NO_NOMINEES"):
                    nom=r["nominations"];metrics={}
                    for c in r["panel"]:
                        metrics[(c["candidate"],c["scene"])]=C.metric(c["fast_ledger"],c["rows"])
                    # No-nominee=both exact zero-order cash; no synthetic result imputation for HOLD.
                    def cash():return {"return_exact":"0","drawdown_exact":"0","residual_base_lot":0,"fee8":0,"order_count":0}
                    arms={a:{t:metrics[(k,t)] if k is not None else cash() for t in C.TEST} for a,k in nom.items()}
                    returns={a:[Fraction(v["return_exact"]) for v in m.values()] for a,m in arms.items()}
                    row.update(status="NO_ELIGIBLE_CASH" if nom["D"] is None else "SAME_NOMINEE" if nom["D"]==nom["P"] else "DIFFERENT_NOMINEES",arms=arms,
                        paired_return={**{t:str(returns["P"][j]-returns["D"][j]) for j,t in enumerate(C.TEST)},"worst_of_two":str(min(returns["P"])-min(returns["D"]))})
            out.append(row)
    statuses={s:sum(o["status"]==s for o in out) for s in ("HOLD","NO_ELIGIBLE_CASH","SAME_NOMINEE","DIFFERENT_NOMINEES")}
    complete=[o["paired_return"] for o in out if o["paired_return"] is not None]
    mean={k:str(sum((Fraction(r[k]) for r in complete),Fraction(0))/len(complete)) for k in (*C.TEST,"worst_of_two")} if complete else None
    return {"status":"SEALED_BATCH_READOUT_RESEARCH_ONLY","protocol_sha256":C.PROTOCOL,"implementation_sha256":C.IMPLEMENTATION,
            "fixed_slot_count":16,"status_counts":statuses,"complete_pairs":len(complete),"complete_pair_mean":mean,
            "all_slots_mean":mean if len(complete)==16 else None,"slots":out,"real_orders":0,"formal_qualification":0}
