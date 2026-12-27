"""Fixed two-stage compute using only already validated GP/FR040/FR032 kernels."""
import time,resource
from . import typed_rank_contract as C
from .contract import digest

def scenes():
    import numpy as np
    from . import typed_rank_fast_kernel as F
    out={}
    defs=(("generation",50203,0,None),("dev-reversal",50201,5,None),("dev-alternating",50202,-9,None),
          ("calibration-repeated-jump",50200,35,(24,52,80,-30,20,-10)),
          ("independent-repeated-jump",50300,25,(20,45,70,-45,10,-30)),("independent-pcg64",50303,0,None))
    for name,seed,offset,shock in defs:
        r=F.rows(seed,120).copy()
        if shock:
            a,b,e,v,w,z=shock;shift=np.array([0 if i<a else v if i<b else w if i<e else z for i in range(120)],dtype=np.int64)
            c=r[:,6]+offset+shift;o=np.r_[c[0],c[:-1]];r[:,3]=o;r[:,4]=np.maximum(o,c)+1;r[:,5]=np.minimum(o,c)-1;r[:,6]=c
        else:r[:,3:7]+=offset
        out[name]=r.tolist()
    return out

def sequence(ast,rows):
    import numpy as np
    from . import typed_rank_fast_kernel as F, typed_rank_generator as G
    a=np.asarray(rows,dtype=np.int64);v=F.signals(ast,a[:,6][None,:],a[:,3][None,:])[0].tolist()
    ff,_=G.features(rows);s=G.signals(ast,ff)
    C.need(v==[-1 if x is None else int(x) for x in s] and s==C.signals(ast,rows),"TYPED_SIGNAL_DIFFERENTIAL")
    return s

def fast(rows,s):
    import numpy as np
    from . import typed_rank_fast_kernel as F
    st=F.state(1);out=[]
    for r,v in zip(rows,s):
        out.append(F.step(st,np.array([r[6]],dtype=np.int64),np.array([-1 if v is None else int(v)],dtype=np.int8))[0].tolist())
    return out

def controls():
    import numpy as np
    from . import typed_rank_fast_kernel as F,typed_rank_generator as G
    C.pin()
    C.need(C.dependency(C.parse_obj(C.obj("prepare","0"*64))) is None,"TYPED_RANK_DEPENDENCY")
    ss=scenes();meta=C.scene_meta(ss)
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
        meta=controls();C.need(digest(meta)==spec.control_sha256,"TYPED_RANK_CONTROL_PIN")
        ss=scenes();g=G.execute(ss["generation"]);partial["generation"]=g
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

def native(spec):
    from .legacy import fr032_native as N
    t=time.monotonic();out=[]
    for x in spec.panel:
        try:
            r=N.run_case(x,x["rows"])
            if r["status"]!="PASS_SCOPED":out.append({"case_id":x["case_id"],"status":"HOLD_NATIVE_REPORTED","actual_native":r});continue
            v=C.ledger14(r["oracle"]);diff=[{"row":i,"fast":f,"native_oracle":z} for i,(f,z) in enumerate(zip(x["fast_ledger"],v)) if f!=z]
            out.append({"case_id":x["case_id"],"status":"HOLD_DIFFERENTIAL" if diff else "PASS_MATCHED","actual_native":r,"mismatches":diff})
        except Exception as e:out.append({"case_id":x["case_id"],"status":"HOLD_NATIVE_EXCEPTION","reason":type(e).__name__+":"+str(e)[:200]})
    status="NATIVE_TYPED_NO_NOMINEES" if not out else "NATIVE_TYPED_COMPLETE" if all(x["status"]=="PASS_MATCHED" for x in out) else "NATIVE_TYPED_HOLD"
    return {"status":status,"cases":out,"real_orders":0,"real_market_data":False,"no_frozen_oos_read":True,
            "resources":{"elapsed_seconds":time.monotonic()-t,"peak_RSS_KiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}}
