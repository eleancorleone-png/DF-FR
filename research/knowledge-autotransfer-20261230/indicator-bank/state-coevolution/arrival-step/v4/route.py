"""Two-stage pure decision/settlement seam for exact source-bound state receipt.
Synthetic irregular-clock integration only; persistence and native source trust are external HOLD.
No future row in lock, no exchange, no scheduler or real/virtual fills."""
import hashlib,json,copy,math
from decimal import Decimal
def need(ok,msg):
    if not ok:raise ValueError(msg)
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def dig(v):return hashlib.sha256(canon(v)).hexdigest()
class Route:
    def __init__(self,r3,strategy,session):
        self.r3=r3;self.strategy=strategy;self.session=session
        self.entries=session.entries; self.scope=copy.deepcopy(session.scope)
        self.step=session.env["economic"]["step"];self.pr=session.env["ast"]["PRIM"]
        self.pending={};self.history=[];self.route_weights=[0.,1.];self.prior_target=False;self.candidate_weights={}
        self.wealth=1.;self.last_locked=None;self.last_settled=None;self.last_op_wall=None;self.last_op_mono=None
    def extend(self,intake,r3_source,core_source,sources,desc,receipt,expected_digest,expected_binding):
        # Atomic replacement only after existing source prefix and all prior lock commits agree.
        new=intake.extend_verified_receipt(self.session,r3_source,core_source,sources,desc,receipt,expected_digest,expected_binding)
        need(new.scope==self.scope,"EXTENSION_SCOPE")
        for i,p in self.pending.items():
            if i+1<new.n:
                w=new.witness(i+1);d=p["lock"]
                need(d["commit_mono_ns"]<w["received_mono_ns"] and d["commit_wall_ms"]<w["received_wall_ms"],"LOCK_COMMIT_BEFORE_NEXT")
        self.session=new
    def _signal(self,expr,snap):
        typ,_,_,used=self.r3.validate_expression(expr,self.entries,self.pr)
        need(typ=="b","BOOLEAN_REQUIRED")
        values={}
        for k in used:
            d=self.entries[k]
            if d["kind"]=="constant":values[k]=Decimal(str(d["value"]));continue
            f=snap["features"].get(k)
            if f is None or f["value"] is None:return None
            need(f["unit"]==d["unit"] and f["available_ms"]<snap["decision_ms"],"FEATURE_CLOCK_UNIT")
            values[k]=Decimal(str(f["value"]))
        out=self.session.env["ast"]["evaluate"](expr,values)
        need(type(out)is bool,"BOOL_RESULT")
        return out
    def lock(self,i,expressions,decision_wall_ms,decision_mono_ns,commit_wall_ms,commit_mono_ns):
        # Only currently validated witness and state snapshot, never i+1 or i+2.
        need(i==self.session.n-1,"LOCK_ONLY_AT_RECEIPT_TAIL")
        row=self.session.witness(i)
        need(row["commit_mono_ns"]<decision_mono_ns<commit_mono_ns and row["commit_wall_ms"]<decision_wall_ms<=commit_wall_ms<row["end_exclusive_ms"]+86400000,"LOCK_CLOCK")
        need(self.last_locked is None or i==self.last_locked+1,"LOCK_SEQUENCE")
        need(i not in self.pending,"DUP_LOCK")
        need(self.last_op_mono is None or (self.last_op_mono<decision_mono_ns and self.last_op_wall<=decision_wall_ms),"OPERATION_CLOCK")
        snap=self.session.snapshot(i,decision_wall_ms,decision_mono_ns)
        need(snap["scope"]==self.scope,"STATE_SCOPE")
        plans={};ranks=[]
        for expr in expressions:
            synthetic_id=self.r3.identity(expr,self.entries,self.pr)
            cid=dig({"scope":self.scope,"typed_grammar_identity":synthetic_id,"expr":expr})
            need(cid not in plans,"DUP_CANDIDATE")
            signal=self._signal(expr,snap)
            p={"candidate_id":cid,"expr":copy.deepcopy(expr),"signal":signal,"suitability":"INSUFFICIENT_CONTEXT_UNKNOWN","score":None,"mature_context_support":None}
            plans[cid]=p
            if signal is None or snap["status"]!="VALID":continue
            x=[]
            for e in self.history:
                if e["candidate_id"]!=cid or e["target"]!=signal:continue
                need(e["available_mono_ns"]<decision_mono_ns and e["available_wall_ms"]<decision_wall_ms,"UNMATURED_FEEDBACK")
                prior=e["snapshot"]
                if prior["recipe_id"]!=snap["recipe_id"] or prior["scope"]!=snap["scope"]:continue
                d=self.session.distance(snap,prior)
                if d is not None and math.isfinite(d) and d<=2.:x.append(e["movement"])
            score=self.strategy.estimate(self.step,[float(self.prior_target),float(not self.prior_target)],signal,x)
            if score is not None:
                p["score"]=score[0];p["mature_context_support"]=score[1]
                p["suitability"]="POSITIVE_RANK_HEURISTIC" if score[0]>0 else "NONPOSITIVE_RANK_HEURISTIC"
                if score[0]>0:ranks.append((score[0],cid))
        chosen=max(ranks,default=None)
        target=plans[chosen[1]]["signal"] if chosen else False
        rec={"scope":self.scope,"origin_index":i,"snapshot_id":snap["identity"],"recipe_id":snap["recipe_id"],
             "decision_wall_ms":decision_wall_ms,"decision_mono_ns":decision_mono_ns,"commit_wall_ms":commit_wall_ms,"commit_mono_ns":commit_mono_ns,
             "selected":chosen[1] if chosen else None,"target":target,"plans":plans,
             "mature_history_count":len(self.history),"native_persistence":"HOLD_PURE_MEMORY_ONLY"}
        rec["id"]=dig(rec)
        self.pending[i]={"lock":copy.deepcopy(rec),"snapshot":copy.deepcopy(snap)};self.last_locked=i;self.prior_target=target
        self.last_op_wall=commit_wall_ms;self.last_op_mono=commit_mono_ns
        return copy.deepcopy(rec)
    def settle(self,lock,now_wall_ms,now_mono_ns):
        i=lock["origin_index"];need(i in self.pending and canon(lock)==canon(self.pending[i]["lock"]),"LOCK_BIND")
        need(i==min(self.pending) and (self.last_settled is None or i==self.last_settled+1),"SETTLE_SEQUENCE")
        need(self.last_op_mono is None or (self.last_op_mono<now_mono_ns and self.last_op_wall<=now_wall_ms),"OPERATION_CLOCK")
        a=self.session.witness(i+1);b=self.session.witness(i+2)
        need(lock["commit_mono_ns"]<a["received_mono_ns"]<a["commit_mono_ns"]<b["received_mono_ns"]<b["commit_mono_ns"]<now_mono_ns,"FUTURE_RECEIPT_CLOCK")
        need(b["end_exclusive_ms"]-a["end_exclusive_ms"]==86400000 and lock["commit_wall_ms"]<a["received_wall_ms"]<=a["commit_wall_ms"]<b["received_wall_ms"]<=b["commit_wall_ms"]<now_wall_ms,"OUTCOME_CLOCK")
        # Decimal exact source text, same close-to-close reference convention as existing arrival engine.
        movement=float(Decimal(b["ohlc"][3])/Decimal(a["ohlc"][3])-1)
        need(math.isfinite(movement) and movement>-1,"REFERENCE_MOVE")
        def step(w,target):return self.step([float(target),float(not target)],w,[movement,0.],self.strategy.COST,first=False)
        results=[];new_weights=copy.deepcopy(self.candidate_weights);new_history=[]
        for cid,p in lock["plans"].items():
            if p["signal"] is None:continue
            net,turn,w=step(new_weights.get(cid,[0.,1.]),p["signal"]);new_weights[cid]=w
            e={"candidate_id":cid,"target":p["signal"],"movement":movement,"net":net,"snapshot":self.pending[i]["snapshot"],
               "available_wall_ms":now_wall_ms,"available_mono_ns":now_mono_ns,"source_outcome_commit_wall_ms":b["commit_wall_ms"],"source_outcome_commit_mono_ns":b["commit_mono_ns"],"origin_index":i}
            new_history.append(e);results.append({"candidate_id":cid,"net":net,"turn":turn})
        net,turn,new_route=step(self.route_weights,lock["target"])
        need(math.isfinite(net) and net>-1,"ROUTE_NET");self.route_weights=new_route;self.wealth*=1+net
        self.candidate_weights=new_weights;self.history.extend(new_history)
        del self.pending[i];self.last_settled=i;self.last_op_wall=now_wall_ms;self.last_op_mono=now_mono_ns
        return {"lock_id":lock["id"],"origin_index":i,"reference_start":i+1,"reference_end":i+2,"net":net,"turn":turn,"candidate_results":results,
                "mature_wall_ms":now_wall_ms,"mature_mono_ns":now_mono_ns,"source_outcome_commit_wall_ms":b["commit_wall_ms"],"source_outcome_commit_mono_ns":b["commit_mono_ns"],"scope":"REFERENCE_ONLY","real_orders":0,"actual_fills":0}
