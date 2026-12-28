"""SD-RCA-E2 fixed synthetic feature/task package × conditional ranking.
No market IO, old experiment replay, native execution or qualification.
"""
import argparse,copy,hashlib,inspect,json,os,random,resource,time
from collections import Counter
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from importlib.metadata import version
from df_fr_runtime import typed_rank_generator as G, typed_rank_fast_kernel as F, typed_rank_contract as C, typed_rank_compute as V
from df_fr_runtime.legacy import fr032_native as N
WORLD=("ALIGNED","WRONG_OBS","NULL")
SEG=("GEN","DEV1","DEV2","TEST1","TEST2")
CELLS=("G0E0","G0E1","G1E0","G1E1")
PROFILE={"G0":"M12_S0_TYPED_BOOL_V1","G1":"SD_RCA_E2_WICK_DELTA_TYPED_BOOL_V1"}
WICK_SOURCE="SYNTHETIC_OHLC_SYMMETRIC_WICK_PROXY_V1"
NSEED=32;BARS=120;ATTEMPTS=48;START=G.START;CASH8=10**13
PINS={"typed_rank_generator.py":"6f407641fe2fb2108a8ee7e3dc4abb977dd82281f7dd0ac212a798e4fef734ed","typed_rank_fast_kernel.py":"9fc4fa6323b68107b3f6843309183bfb8e4657f1395808e8bd2da8923e08b9d3","typed_rank_contract.py":"8e3400b1da165da973e1484edb79cac87fa8112c0f1619a77c6f9eafeef06baa","typed_rank_compute.py":"7ff5443d7c628fc6e39b5a748e1d4d2698a3a53bfbe7f83630ab845357569878","legacy/fr032_native.py":"c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61"}
def need(ok,why):
    if not ok:raise ValueError(why)
def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(enc(x))
def put(path,x):
    with path.open("xb") as f:f.write(enc(x)+b"\n");f.flush();os.fsync(f.fileno())
def pins():
    need(version("df-fr-runtime")=="0.5.14.post3" and version("numpy")=="2.3.5" and version("deap")=="1.4.3","DEPENDENCIES")
    p=Path(G.__file__).resolve().parent
    for n,h in PINS.items():need(sha((p/n).read_bytes())==h,"SOURCE_PIN:"+n)
    need(all(Path(m.__file__).resolve().parent==p for m in (F,C,V)) and Path(N.__file__).resolve().parent==p/"legacy","SOURCE_ORIGIN")
def seed_pair(world,slot,seg):
    off=slot*10+SEG.index(seg)
    return (2026125100+off,2026126100+off) if world=="NULL" else (2026123100+off,2026124100+off)
def gpseed(slot):return 9500+slot
def observation(r):
    # Observed logical bar close; only available on its final availability edge.
    if type(r) is not list or len(r)!=8 or not all(type(v) is int for v in r):
        return {"source":WICK_SOURCE,"observed_at":None,"available_at":None,"status":"UNKNOWN","z":None}
    upper=r[4]-max(r[3],r[6]);lower=min(r[3],r[6])-r[5]
    ok=r[1]==r[0]+59999 and r[2]==r[1]+1 and upper==lower and upper in (1,3)
    return {"source":WICK_SOURCE,"observed_at":r[1],"available_at":r[2],"status":"OBSERVED_SCOPED" if ok else "UNKNOWN","z":upper-2 if ok else None}
def pack_rows(closes,wicks):
    rows=[]
    for i,(c,w) in enumerate(zip(closes,wicks)):
        o=closes[max(0,i-1)];t=START+i*60000
        rows.append([t,t+59999,t+60000,o,max(o,c)+w,min(o,c)-w,c,3125])
    return rows
def dgp(world,slot,seg):
    price_seed,noise_seed=seed_pair(world,slot,seg);pr=random.Random(price_seed);nr=random.Random(noise_seed)
    if world=="NULL":
        pos=set(pr.sample(range(1,120),50))
        inc=[pr.choice((-1,1)) if i in pos else 0 for i in range(1,120)]
        latent=["NULL"]*120;wicks=[nr.choice((1,3)) for _ in range(120)];blocks=[]
    else:
        nt=8 if seg.startswith("TEST") else 5
        blocks=["T"]*nt+["R"]*(10-nt);pr.shuffle(blocks);inc=[];latent_inc=[]
        for mode in blocks:
            s=pr.choice((-1,1));a=pr.choice((2,3));q=s*a
            pattern=[q]*6+[-q]*6 if mode=="T" else [q,q,-q,-q]*3
            need(sum(pattern)==0,"BLOCK_BALANCE");inc.extend(pattern);latent_inc.extend([mode]*12)
        inc=inc[:119];latent=[latent_inc[0]]+latent_inc[:119]
        wicks=[]
        for label in latent:
            z=1 if label=="T" else -1
            if world=="WRONG_OBS":z=-z
            if nr.randrange(8)==0:z=-z
            wicks.append(z+2)
    closes=[1000]
    for v in inc:closes.append(closes[-1]+v)
    rows=pack_rows(closes,wicks);C.domain(rows)
    obs=[observation(r) for r in rows];need(all(v["status"]=="OBSERVED_SCOPED" for v in obs),"MAIN_WICK_UNKNOWN")
    # Only rows/observations passed into generators/evaluators; latent reserved for diagnostic oracle.
    return {"rows":rows,"observations":obs,"latent":latent,"blocks":blocks,"price_seed":price_seed,"noise_seed":noise_seed}
def cid(profile,ast):
    return G.contentid(ast) if profile=="G0" else digest({"grammar":PROFILE[profile],"feature_profile":WICK_SOURCE,"decision_ms":60000,"ast":ast})
def term(x):return ["term","n",x]
def cmp(op,x,y="0"):return [op,term(x),term(y)]
def both(x,y):return ["and",x,y]
def either(x,y):return ["or",x,y]
TEMPLATE=(both(cmp("gt","wick"),cmp("gt","delta1")),both(cmp("lt","wick"),cmp("lt","delta1")),
          either(both(cmp("gt","wick"),cmp("gt","delta1")),both(cmp("lt","wick"),cmp("lt","delta1"))),
          either(both(cmp("gt","wick"),cmp("gt","delta5")),both(cmp("lt","wick"),cmp("lt","delta1"))))
def template_text(a):
    if a[0]=="term":return a[2]+".0" if a[2] in ("0","1","-1") else a[2]
    return a[0]+"("+",".join(template_text(x) for x in a[1:])+")"
def feature_g1(rows):
    out=[];max_seen=-1
    for i,r in enumerate(rows):
        if i<5:out.append(None);continue
        o=observation(r)
        if o["status"]!="OBSERVED_SCOPED" or o["available_at"]>r[2]:out.append(None);continue
        max_seen=max(max_seen,i)
        out.append({"wick":Decimal(o["z"]),"delta1":Decimal(r[6]-rows[i-1][6]),"delta5":Decimal(r[6]-rows[i-5][6])})
    return out,max_seen
def interp(ast,f):
    # Independent pure integer/Boolean interpreter, separate from G.evaluate.
    if ast[0]=="term":
        if ast[1]=="b":return ast[2]
        return f[ast[2]] if ast[2] in f else int(ast[2])
    a=[interp(x,f) for x in ast[1:]]
    op=ast[0]
    if op=="add":return a[0]+a[1]
    if op=="sub":return a[0]-a[1]
    if op=="abs":return abs(a[0])
    if op=="gt":return a[0]>a[1]
    if op=="lt":return a[0]<a[1]
    if op=="and":return a[0] and a[1]
    if op=="or":return a[0] or a[1]
    if op=="not":return not a[0]
    raise ValueError("INDEPENDENT_AST")
def g1_namespace(seed):
    namespace=dict(G.__dict__,SEED=seed,GRAMMAR=PROFILE["G1"])
    ps=copy.deepcopy(G.pset);ps.renameArguments(body="wick");namespace["pset"]=ps
    terms=dict(G.TERMS);del terms["body"];terms["wick"]=("n","wick");namespace["TERMS"]=terms
    namespace["features"]=feature_g1;namespace["contentid"]=lambda ast:cid("G1",ast)
    for func in (G.ast_tree,G.validate_ast,G.signals,G.audit):
        src=inspect.getsource(func)
        if func is G.validate_ast:
            need(src.count("'body'")==1,"WICK_AST_SPLICE");src=src.replace("'body'","'wick'",1)
        exec(compile(src,"<sealed-g1-"+func.__name__+">","exec"),namespace)
    # Same typed grammar/operators, replacing only the redundant port and first four proposed trees.
    templates=[]
    for ast in TEMPLATE:
        t=G.Individual(G.gp.PrimitiveTree.from_string(template_text(ast),ps))
        need(namespace["ast_tree"](t)==ast,"TEMPLATE_EXACT");namespace["validate_ast"](ast);templates.append(t)
    draw_log=[]
    def replace_initial(i,tree):
        if i<4:
            draw_log.append({"attempt":i+1,"discarded_draw":str(tree),"fixed_template":TEMPLATE[i],"profile":PROFILE["G1"]})
            return copy.deepcopy(templates[i])
        return tree
    namespace["_replace_initial"]=replace_initial
    src=inspect.getsource(G.execute)
    old="t=Individual(gp.genHalfAndHalf(pset,min_=1,max_=2));x=add(t,0,'GENERATE',[])"
    need(src.count(old)==1,"G1_GENERATOR_SPLICE")
    src=src.replace(old,"t=Individual(gp.genHalfAndHalf(pset,min_=1,max_=2));t=_replace_initial(i,t);x=add(t,0,'GENERATE',[])",1)
    exec(compile(src,"<sealed-g1-execute-splice>","exec"),namespace)
    return namespace,draw_log,sha(src.encode())
def gen(profile,rows,slot):
    if profile=="G0":
        ns=dict(G.__dict__,SEED=gpseed(slot));src=inspect.getsource(G.execute)
        exec(compile(src,"<sealed-g0-unchanged-execute>","exec"),ns)
        return ns["execute"](rows),[],sha(src.encode())
    ns,drawlog,source_sha=g1_namespace(gpseed(slot));r=ns["execute"](rows)
    need(len(drawlog)==4 and all(x["attempt"]==i+1 for i,x in enumerate(drawlog)),"TEMPLATE_DRAW_CONTROL")
    return r,drawlog,source_sha
_EVAL_NS=None
def raw_sequence(profile,ast,rows):
    global _EVAL_NS
    if profile=="G0":
        # Existing three-way evaluator consistency for the unmodified representation.
        s=V.sequence(ast,rows);ind=[]
        for i,r in enumerate(rows):
            ind.append(None if i<5 else interp(ast,{"body":r[6]-r[3],"delta1":r[6]-rows[i-1][6],"delta5":r[6]-rows[i-5][6]}))
    else:
        if _EVAL_NS is None:_EVAL_NS,_,_=g1_namespace(0)
        ff,_=feature_g1(rows);s=_EVAL_NS["signals"](ast,ff);ind=[]
        for i,r in enumerate(rows):
            o=observation(r)
            ind.append(None if i<5 or o["status"]!="OBSERVED_SCOPED" else interp(ast,{"wick":o["z"],"delta1":r[6]-rows[i-1][6],"delta5":r[6]-rows[i-5][6]}))
    need(s==ind,"INDEPENDENT_INTERPRETATION");return s
def delayed(profile,ast,rows):return [None]+raw_sequence(profile,ast,rows)[:-1]
def state_score(deltas,z):
    n=len(deltas);need(len(z)==n,"STATE_SHAPE")
    total=sum(deltas);neg=[d for d,v in zip(deltas,z) if v==-1];pos=[d for d,v in zip(deltas,z) if v==1];unknown=n-len(neg)-len(pos)
    R=Fraction(total,CASH8)
    if unknown or not neg or not pos:
        return R,{"status":"HOLD_CONDITIONAL_SCORE_FALLBACK","counts":{"negative":len(neg),"positive":len(pos),"unknown":unknown},"sum_delta_equity8":total,"R_exact":str(R)}
    B=Fraction(n,2*CASH8)*(Fraction(sum(neg),len(neg))+Fraction(sum(pos),len(pos)))
    return B,{"status":"OBSERVED_CONDITIONAL_SCORE_RESEARCH_ONLY","counts":{"negative":len(neg),"positive":len(pos),"unknown":0},"sum_negative_equity8":sum(neg),"sum_positive_equity8":sum(pos),"sum_delta_equity8":total,"R_exact":str(R),"B_exact":str(B)}
def metric(rows,seq):
    need(len(rows)==len(seq)==BARS and seq[:6]==[None]*6,"DELAY_WARMUP")
    ledger=V.fast(rows,seq);m=C.metric(ledger,rows)
    eq=[x[12]+x[13]*r[6]*100000 for x,r in zip(ledger,rows)]
    need(all(v==CASH8 for v in eq[:6]),"WARMUP_NO_EFFECT")
    ds=[eq[i]-eq[i-1] for i in range(6,BARS)]
    z=[observation(rows[i-1])["z"] for i in range(6,BARS)]
    b,state=state_score(ds,z);ret=Fraction(m["return_exact"])
    need(Fraction(sum(ds),CASH8)==ret and state["R_exact"]==str(ret),"FULL_CALENDAR_EQUITY_IDENTITY")
    fee=m["fee8"];spread=sum(abs(x[7]-r[6]*100)*x[6]*1000 for x,r in zip(ledger,rows))
    gross=ret+Fraction(fee+spread,CASH8);orders=[x for x in ledger if x[2]!=0]
    m.update({"B_exact":str(b),"conditional_state":state,"gross_mid_return_exact":str(gross),"spread8":spread,
              "fee_spread_return_exact":str(Fraction(fee+spread,CASH8)),"filled_order_count":sum(x[6]>0 for x in orders),
              "zero_fill_count":sum(x[6]==0 for x in orders),"partial_fill_count":sum(x[6]>0 and x[9]>0 for x in orders),
              "requested_lot":sum(x[5] for x in orders),"filled_lot":sum(x[6] for x in orders),
              "exposure_rows":sum(x[13]>0 for x in ledger),"intent_true_count":sum(x is True for x in seq),
              "intent_inventory_mismatch_rows":sum(v is not None and v!=(x[13]>0) for v,x in zip(seq,ledger))})
    need(m["order_count"]==m["filled_order_count"]+m["zero_fill_count"],"ORDER_COUNT")
    return m
def rank(metrics):
    r=[Fraction(x["return_exact"]) for x in metrics];dd=max(Fraction(x["drawdown_exact"]) for x in metrics)
    b=[Fraction(x["B_exact"]) for x in metrics];old=C.rank_metrics(metrics,metrics[0]);D=Fraction(old["D"]);Q=min(b)-dd
    need(D==min(r)-dd and old["eligible"]==(min(r)>0 and D>0),"OLD_RANK_GATE_EXACT")
    return {"D":str(D),"E1_rank":str(Q),"eligible":old["eligible"],
            "conditional_score_status":"HOLD_CONDITIONAL_SCORE_FALLBACK" if any(x["conditional_state"]["status"]=="HOLD_CONDITIONAL_SCORE_FALLBACK" for x in metrics) else "OBSERVED_CONDITIONAL_SCORE_RESEARCH_ONLY"}
def choose(outcomes,field):
    el=[o for o in outcomes if o.get("ranking",{}).get("eligible") is True]
    q=max(el,key=lambda o:(Fraction(o["ranking"][field]),-o["attempt"])) if el else None
    return None if q is None else {"id":q["id"],"ast":q["ast"],"rank_exact":q["ranking"][field],"attempt":q["attempt"]}
def prepare(world,slot,profile):
    t=time.monotonic();cpu=time.process_time();paths={k:dgp(world,slot,k) for k in ("GEN","DEV1","DEV2")}
    # Causal ledger is explicit; no latent labels enter candidate/fitness/eval.
    g,drawlog,gsha=gen(profile,paths["GEN"]["rows"],slot);need(len(g["attempts"])==ATTEMPTS,"ATTEMPTS")
    out=[];seen={};calls=0
    for a in g["attempts"]:
        o={"attempt":a["attempt"],"generation_outcome":a["outcome"]}
        if a["outcome"]!="ACCEPTED":o["status"]="GENERATION_"+a["outcome"];out.append(o);continue
        ast=a["ast"];id=a["id"];need(cid(profile,ast)==id,"AST_ID")
        need(digest(raw_sequence(profile,ast,paths["GEN"]["rows"]))==a["behavior_sha"],"GEN_SIGNAL_INDEPENDENT")
        s=[delayed(profile,ast,paths[k]["rows"]) for k in ("DEV1","DEV2")];key=digest(s);o.update(id=id,ast=ast,behavior_sha256=key)
        if key in seen:o.update(status="BEHAVIOR_DUPLICATE",representative=seen[key]);out.append(o);continue
        seen[key]=id
        if not any(True in x and False in x for x in s):o["status"]="NON_DYNAMIC";out.append(o);continue
        m=[metric(paths[k]["rows"],v) for k,v in zip(("DEV1","DEV2"),s)];calls+=2;o["metrics"]={k:v for k,v in zip(("DEV1","DEV2"),m)}
        o["ranking"]=rank(m);o["status"]="SCORED";out.append(o)
    return {"world":world,"slot":slot,"profile":profile,"feature_profile":PROFILE[profile],"gp_seed":gpseed(slot),"generator_splice_sha256":gsha,"template_draw_log":drawlog,
            "paths":{k:{"rows":v["rows"],"rows_sha256":digest(v["rows"]),"feature_ledger":v["observations"],"feature_ledger_sha256":digest(v["observations"]),"price_seed":v["price_seed"],"noise_seed":v["noise_seed"],"blocks":v["blocks"]}for k,v in paths.items()},
            "generator":g,"outcomes":out,"counts":dict(Counter(x["status"] for x in out)),"development_ledger_calls":calls,
            "locked":{"E0":choose(out,"D"),"E1":choose(out,"E1_rank")},"wall_seconds":time.monotonic()-t,"cpu_seconds":time.process_time()-cpu}
def policy_intent(kind,path):
    rows=path["rows"]
    if kind=="cash":return [None]*6+[False]*114
    if kind=="static":return [None]*6+[True]*114
    if kind=="visible":return delayed("G1",TEMPLATE[2],rows)
    latent=path["latent"];raw=[None]*5
    for i in range(5,BARS):
        d=rows[i][6]-rows[i-1][6]
        raw.append((d>0 if latent[i]=="T" else d<0) if latent[i]!="NULL" else False)
    return [None]+raw[:-1]
def validate_block(world,slot,locked):
    a={"world":world,"slot":slot,"segments":[]}
    for seg in ("TEST1","TEST2"):
        p=dgp(world,slot,seg);rows=p["rows"];cells={}
        for name in CELLS:
            q=locked[name];s=policy_intent("cash",p) if q is None else delayed(name[:2],q["ast"],rows)
            cells[name]=metric(rows,s)
        baselines={k:metric(rows,policy_intent(k,p))for k in ("cash","static","visible","latent")}
        a["segments"].append({"segment":seg,"rows":rows,"observations":p["observations"],"latent_oracle_only":p["latent"],"blocks":p["blocks"],"rows_sha256":digest(rows),"cells":cells,"controls":baselines})
    a["locked"]=locked;return a
def worst(v,kind,name):return min(Fraction(x[kind][name]["return_exact"]) for x in v["segments"])
def interval(values,s):
    rng=random.Random(s);n=len(values);q=sorted(sum(rng.choice(values) for _ in range(n))/n for _ in range(2000));return [str(q[49]),str(q[1949])]
def summary(preps,vals):
    out={};fields={"V11_minus_V00":(0,0,0,0),"G_effect_E0":(0,0,0,0),"G_effect_E1":(0,0,0,0),"E_effect_G0":(0,0,0,0),"E_effect_G1":(0,0,0,0),"interaction":(0,0,0,0)}
    coeff={"V11_minus_V00":(-1,0,0,1),"G_effect_E0":(-1,0,1,0),"G_effect_E1":(0,-1,0,1),"E_effect_G0":(-1,1,0,0),"E_effect_G1":(0,0,-1,1),"interaction":(1,-1,-1,1)}
    for wi,w in enumerate(WORLD):
        vs=[v for v in vals if v["world"]==w];need(len(vs)==NSEED,"COMPLETE_WORLD")
        means={};comparisons={};controls={}
        for c in CELLS:
            rr=[worst(v,"cells",c) for v in vs];metrics=[s["cells"][c] for v in vs for s in v["segments"]]
            means[c]={"noncash":sum(v["locked"][c] is not None for v in vs),"mean_worst_net_exact":str(sum(rr)/NSEED),"negative_worst_count":sum(x<0 for x in rr),
                      "max_DD_exact":str(max(Fraction(m["drawdown_exact"]) for m in metrics)),"total_fee8":sum(m["fee8"] for m in metrics),"total_spread8":sum(m["spread8"] for m in metrics),
                      "order_count":sum(m["order_count"] for m in metrics),"filled_order_count":sum(m["filled_order_count"] for m in metrics),"zero_fill_count":sum(m["zero_fill_count"] for m in metrics),"partial_fill_count":sum(m["partial_fill_count"] for m in metrics),"exposure_rows":sum(m["exposure_rows"] for m in metrics)}
        for j,(name,co) in enumerate(coeff.items()):
            q=[sum(k*worst(v,"cells",c) for k,c in zip(co,CELLS)) for v in vs]
            comparisons[name]={"mean_exact":str(sum(q)/NSEED),"interval95_exact":interval(q,2026129900+wi*100+j),"positive":sum(x>0 for x in q),"zero":sum(x==0 for x in q),"negative":sum(x<0 for x in q)}
        for k in ("cash","static","visible","latent"):
            r=[worst(v,"controls",k) for v in vs];controls[k]={"mean_worst_exact":str(sum(r)/NSEED),"positive_worst_count":sum(x>0 for x in r)}
        g={}
        for profile in ("G0","G1"):
            ps=[p for p in preps if p["world"]==w and p["profile"]==profile];cnt=Counter()
            for p in ps:cnt.update(p["counts"])
            g[profile]={"attempts":sum(len(p["generator"]["attempts"]) for p in ps),"dispositions":dict(cnt),"dev_ledger_calls":sum(p["development_ledger_calls"] for p in ps),
                        "eligible":sum(o.get("ranking",{}).get("eligible") is True for p in ps for o in p["outcomes"]),"conditional_fallback_count":sum(o.get("ranking",{}).get("conditional_score_status")=="HOLD_CONDITIONAL_SCORE_FALLBACK" for p in ps for o in p["outcomes"]),"wall_seconds":sum(p["wall_seconds"] for p in ps),"cpu_seconds":sum(p["cpu_seconds"] for p in ps)}
        out[w]={"cells":means,"paired":comparisons,"controls":controls,"generators":g}
    o=out["ALIGNED"]["controls"]["visible"];available=o["positive_worst_count"]>=16 and Fraction(o["mean_worst_exact"])>0
    lower=Fraction(out["ALIGNED"]["paired"]["V11_minus_V00"]["interval95_exact"][0])
    return out,{"aligned_visible_oracle_opportunity":available,"threshold_exact":"1/1000","status":"NO_IDENTIFIABLE_OPPORTUNITY" if not available else "SUPPORTED_SCOPED_SYNTHETIC_ONLY" if lower>Fraction(1,1000) else "NOT_SUPPORTED_SCOPED_SYNTHETIC","lower_exact":str(lower),"formal_qualification":False}
def control():
    pins();ns,_,gsha=g1_namespace(0);need(len(TEMPLATE)==4,"TEMPLATES")
    # Small handcrafted synthetic logical-clock fixture; not one of main paths.
    rows=pack_rows([1000,1001,1002,1001,1000,1002,1003,1001,1002],[1,3,1,3,1,3,1,3,1])
    unknown=rows[5][:];unknown[4]+=1;need(observation(unknown)["status"]=="UNKNOWN" and observation(unknown)["z"] is None,"UNKNOWN_NOT_LOW")
    unknown2=rows[5][:];unknown2[2]+=1;need(observation(unknown2)["z"] is None,"AVAILABLE_EDGE")
    ff,_=feature_g1(rows);s=ns["signals"](TEMPLATE[2],ff);need(s[:5]==[None]*5 and s[5] is True,"TEMPLATE_LITERAL")
    independent=[None if f is None else interp(TEMPLATE[2],{k:int(v) for k,v in f.items()}) for f in ff];need(s==independent,"CONTROL_INDEPENDENT")
    changed=[r[:] for r in rows];changed[-1][4]+=2;changed[-1][5]-=2
    altered=ns["signals"](TEMPLATE[2],feature_g1(changed)[0]);need(s[-1]!=altered[-1] and ([None]+s[:-1])==([None]+altered[:-1]),"PREFIX_LAG")
    q,a=state_score([3,1,2,-4],[1,1,1,-1]);q2,_=state_score([3,1,2,-4],[-1,1,1,1]);need(q==Fraction(-4,CASH8) and q2==Fraction(16,3*CASH8) and a["R_exact"]==str(Fraction(2,CASH8)),"BALANCED_LITERAL")
    for z in ([1,1,1,1],[1,1,None,-1]):
        q,a=state_score([3,1,2,-4],z);need(q==Fraction(2,CASH8) and a["status"]=="HOLD_CONDITIONAL_SCORE_FALLBACK","FALLBACK_LITERAL")
    hand=rank([{"return_exact":"1/10","drawdown_exact":"1/100","B_exact":"1/20","conditional_state":{"status":"OBSERVED_CONDITIONAL_SCORE_RESEARCH_ONLY"}},{"return_exact":"1/8","drawdown_exact":"1/50","B_exact":"1/5","conditional_state":{"status":"OBSERVED_CONDITIONAL_SCORE_RESEARCH_ONLY"}}])
    need(hand["D"]=="2/25" and hand["E1_rank"]=="3/100" and hand["eligible"],"OLD_RANK_GATE_LITERAL")
    # Two handmade fills only, no candidate or main financial scoring.
    toy=pack_rows([1000,1003],[1,3]);ledger=V.fast(toy,[True,False]);fee=sum(x[8] for x in ledger);spread=sum(abs(x[7]-r[6]*100)*x[6]*1000 for x,r in zip(ledger,toy));eq=ledger[-1][12]+ledger[-1][13]*toy[-1][6]*100000
    need(eq-CASH8==2*3*10**8-fee-spread,"HAND_COST_IDENTITY")
    return {"status":"PASS_PRE_OUTCOME_HAND_CONTROLS","source_pins":PINS,"template_ids":[cid("G1",x)for x in TEMPLATE],"template_source_sha256":gsha,"unknown_not_low":True,"available_edge_refusal":True,"prefix_control":True,"state_reorder_control":True,"state_fallback_control":True,"old_rank_gate_literal":True,"hand_cost_identity":True,"main_paths":0,"main_candidates":0,"main_scores":0,"native_runs":0}
def main():
    parser=argparse.ArgumentParser();parser.add_argument("action",choices=("control","main"));parser.add_argument("--out",type=Path,required=True);parser.add_argument("--control-sha256");a=parser.parse_args()
    need(not a.out.exists(),"EXCLUSIVE_OUTPUT")
    if a.action=="control":put(a.out,control());return
    need(a.control_sha256 and digest(control())==a.control_sha256,"CONTROL_PIN")
    resource.setrlimit(resource.RLIMIT_CPU,(900,910));os.umask(0o077);a.out.mkdir();t=time.monotonic();cpu=time.process_time();preps=[];vals=[]
    try:
        locks=[]
        for w in WORLD:
            for slot in range(NSEED):
                need(time.monotonic()-t<1800,"WALL_CAP")
                pair={}
                for profile in ("G0","G1"):
                    p=prepare(w,slot,profile);put(a.out/f"prepare-{w}-{slot:02d}-{profile}.json",p);preps.append(p)
                    for e in ("E0","E1"):pair[profile+e]=p["locked"][e]
                locks.append({"world":w,"slot":slot,"cells":pair})
        need(len(locks)*4==384,"LOCK_COUNT");put(a.out/"locked.json",locks)
        for lock in locks:
            need(time.monotonic()-t<1800,"WALL_CAP")
            v=validate_block(lock["world"],lock["slot"],lock["cells"]);put(a.out/f"validate-{lock['world']}-{lock['slot']:02d}.json",v);vals.append(v)
        result,diagnostic=summary(preps,vals)
        prepmap={(p["world"],p["slot"],p["profile"]):p for p in preps};valmap={(v["world"],v["slot"]):v for v in vals}
        def check_pair(a,b):
            need(all(x[:4]==y[:4] and x[6:]==y[6:] for x,y in zip(a["rows"],b["rows"])),"PAIR_PRICE_MISMATCH")
            need(all(x["z"]==-y["z"] and x["available_at"]==y["available_at"] for x,y in zip(a.get("feature_ledger",a.get("observations")),b.get("feature_ledger",b.get("observations")))),"PAIR_PROXY_MISMATCH")
        for slot in range(NSEED):
            for profile in ("G0","G1"):
                for seg in ("GEN","DEV1","DEV2"):check_pair(prepmap["ALIGNED",slot,profile]["paths"][seg],prepmap["WRONG_OBS",slot,profile]["paths"][seg])
            for a0,b0 in zip(valmap["ALIGNED",slot]["segments"],valmap["WRONG_OBS",slot]["segments"]):check_pair(a0,b0)
        r={"status":"COMPLETE_EXPLORATORY_SYNTHETIC_ONLY","control_sha256":a.control_sha256,"lock_sha256":digest(locks),"summary":result,"primary_diagnostic":diagnostic,
           "aligned_wrong_pair_checks":256,"prepares":len(preps),"validation_blocks":len(vals),"attempt_slots":len(preps)*ATTEMPTS,"locked_cells":len(locks)*4,"dev_ledger_calls":sum(p["development_ledger_calls"] for p in preps),"validation_cell_ledgers":len(vals)*8,"validation_shared_control_ledgers":len(vals)*8,
           "wall_seconds":time.monotonic()-t,"cpu_seconds":time.process_time()-cpu,"peak_RSS_KiB":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"formal_qualification":0,"esa_granted":False,"real_orders":0,"native_runs":0,"frozen_reads":0}
    except Exception as e:r={"status":"HOLD_TERMINAL_NO_RETRY","reason":type(e).__name__+":"+str(e),"prepares":len(preps),"validation_blocks":len(vals),"wall_seconds":time.monotonic()-t,"cpu_seconds":time.process_time()-cpu,"formal_qualification":0,"esa_granted":False,"real_orders":0}
    put(a.out/"summary.json",r);print(json.dumps(r,sort_keys=True),flush=True)
    if r["status"].startswith("HOLD"):raise SystemExit(2)
if __name__=="__main__":main()
