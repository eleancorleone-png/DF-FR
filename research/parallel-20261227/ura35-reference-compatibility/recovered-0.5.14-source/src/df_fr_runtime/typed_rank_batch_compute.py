"""Sealed batch profile; same numeric and native functions from v0.1."""
import random,time,resource
from . import typed_rank_batch_contract as C
from . import typed_rank_compute as V1
from .contract import digest
sequence,fast,native=V1.sequence,V1.fast,V1.native
def scenes(slot):
    import numpy as np
    from . import typed_rank_fast_kernel as F
    out={}
    defs=C.profile(slot)["scenes"]
    for name,seed,offset,shock in defs:
        r=F.rows(seed,120).copy()
        if shock:
            a,b,e,v,w,z=shock;shift=np.array([0 if i<a else v if i<b else w if i<e else z for i in range(120)],dtype=np.int64)
            c=r[:,6]+offset+shift;o=np.r_[c[0],c[:-1]];r[:,3]=o;r[:,4]=np.maximum(o,c)+1;r[:,5]=np.minimum(o,c)-1;r[:,6]=c
        else:r[:,3:7]+=offset
        out[name]=r.tolist()
    return out

def generate(G,rows,seed):
    old=G.SEED;state=random.getstate()
    try:
        G.SEED=seed
        return G.execute(rows)
    finally:
        G.SEED=old;random.setstate(state)

def controls(slot):
    import numpy as np
    from . import typed_rank_fast_kernel as F,typed_rank_generator as G
    C.pin()
    C.need(C.dependency(C.parse_obj(C.obj(slot,"prepare","0"*64))) is None,"TYPED_RANK_DEPENDENCY")
    ss=scenes(slot);meta=C.scene_meta(ss,slot)
    ast=['gt',['term','n','delta1'],['term','n','0']]
    for n in ("generation",*C.DEV,C.CAL):sequence(ast,ss[n])
    r=ss[C.DEV[0]]
    # fixed prefix control, no test-scene signal computation.
    alt=[x[:] for x in r]
    for x in alt[60:]:
        for i in range(3,7):x[i]+=1
    C.need(sequence(ast,r)[:60]==sequence(ast,alt)[:60],"TYPED_PREFIX")
    st=F.state(1);l=F.step(st,np.array([r[0][6]]),np.array([-1],dtype=np.int8))[0].tolist()
    C.need(l==[-1,0,0,10**13,0,0,0,0,0,0,0,0,10**13,0],"TYPED_WARMUP")
    try:G.validate_ast(["evil"])
    except ValueError:pass
    else:raise ValueError("TYPED_BAD_AST")
    return meta

def prepare(spec):
    t=time.monotonic();partial={}
    try:
        from . import typed_rank_generator as G
        meta=controls(spec.slot);C.need(digest(meta)==spec.control_sha256,"TYPED_RANK_CONTROL_PIN")
        ss=scenes(spec.slot);g=generate(G,ss["generation"],spec.seed);partial["generation"]=g
        outs=[];partial["outcomes"]=outs;seen={};asts={}
        for a in g["attempts"]:
            o={"attempt":a["attempt"],"generation_outcome":a["outcome"]}
            if a["outcome"]!="ACCEPTED":
                o["status"]="GENERATION_"+a["outcome"];outs.append(o);continue
            ast=a["ast"];id=a["id"];s=[sequence(ast,ss[n]) for n in C.DEV];key=digest(s)
            o.update(id=id,ast=ast,behavior_sha256=key)
            if key in seen:o.update(status="BEHAVIOR_DUPLICATE",representative=seen[key]);outs.append(o);continue
            seen[key]=id
            if not any(True in v and False in v for v in s):o["status"]="NON_DYNAMIC";outs.append(o);continue
            o["metrics"]={}
            for n in (*C.DEV,C.CAL):
                sig=sequence(ast,ss[n]);l=fast(ss[n],sig);o["metrics"][n]=C.metric(l,ss[n])
            o["ranking"]=C.rank_metrics([o["metrics"][n] for n in C.DEV],o["metrics"][C.CAL]);o["status"]="SCORED";outs.append(o);asts[id]=ast
        nom=C.select(outs);partial["nominations"]=nom
        # Selections have been locked; only now evaluate independent test signals/effects.
        ids=list(dict.fromkeys(v for v in nom.values() if v is not None));panel=[]
        for id in ids:
            ast=asts[id]
            for n in C.PRECISION:
                rows=ss[n];s=sequence(ast,rows);l=fast(rows,s)
                case={"candidate":id,"scene":n,"ast":ast,"rows":rows,"signals":s,"rows_sha":digest(rows),"signal_sha":digest(s),"fast_ledger":l,"fast_ledger_sha":digest(l)}
                case["case_id"]=digest({k:case[k] for k in ("scene","candidate","rows_sha","signal_sha")});panel.append(case)
        cash={n:C.metric(fast(ss[n],[None]*5+[False]*115),ss[n]) for n in (*C.DEV,C.CAL)}
        return {"status":"PREPARED_SYNTHETIC_RANK_ONLY","scenes":ss,"generation":g,"outcomes":outs,"nominations":nom,"panel":panel,"cash":cash,
                "real_orders":0,"real_market_data":False,"no_frozen_oos_read":True,
                "resources":{"elapsed_seconds":time.monotonic()-t,"peak_RSS_KiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}}
    except Exception as e:
        return {"status":"HOLD_TYPED_PREPARE","reason":type(e).__name__+":"+str(e)[:200],"partial":partial,"real_orders":0}

