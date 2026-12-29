"""Scoped Faber B1/B4 HOLD-to-synthetic adapter.

Consumes exact reviewed original knowledge components only in an explicitly synthetic
calendar publication contract. No actual market data, real PIT inference, execution,
qualification, persistence, arbitrary source loading, or mutation of HOLD assets.
Original scores/weights/step and Hold5 state policy are reused, not rewritten.
"""
from datetime import datetime,timezone,timedelta
from fractions import Fraction as F
import ast,math,json
from knowledge_pilot import canon,digest,sha,git_blob,parse,pairs,pure_functions

REF="6f767aece5fe0c38108c7c150bc4ac2c7a86a3f2"
BATCH_PINS={"B1":"f64794da553ef46459be1b9c7894dcc79176f42efb1302e7218e244609caaa7c",
            "B4":"dbb363c514572f4b085e55e6f8640fd612aad8e325f420599fdeade6c9d251c5"}
CIDS={"faber_rank_equal":"9d3594611dc137d169b7f9425277a107fcf34895bd875ad431ca2b833227f926",
      "faber_top3_hold5":"d58493cbad053e2c0f40769668fc5b502d1d637909c41ae47abde4c2a4f0ce3b"}
SOURCES={
 "study":("research/ebr-r-20261228/faber-industry10-rotation/study.py","c7bc6843cb51d39309ef3599b997ae1331e6f9c8b432e7afe60fb958e87d175f","1c56e9ed8eb85206dfef027a746e1619f90959d3"),
 "hold5":("research/ebr-r-20261228/faber-industry10-rotation/hold5/experiment.py","a3917a89056788e53d23a9842e1a67392358516177fb7a1668eb6b86a56dd3e3","61fd3dba2b9162dcde7fc0b06c9ce08006c96c25"),
 "kernel":("research/ebr-r-20261228/faber-industry10-rotation/worker-transfer-2020-24/pre-score/src/df_fr_runtime/faber_kernel.py","8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697","b814a8eb4b3d44dd3f12fc86e7d1fbf591141140"),
}
SCOPE="SYNTHETIC_CALENDAR_KNOWLEDGE_CONVERSION_ONLY"
SLEEVES=["SYNTHETIC_SLEEVE_%02d"%i for i in range(10)]
CLOCK={"calendar_axis":"YYYYMM_GREGORIAN_MONTH_NOT_FIXED_SECONDS","label_reference_start":"first day 03:00Z",
       "label_reference_end":"next first day 00:00Z","publication":"next first day 01:00Z",
       "target_decision":"first day 02:00Z","return_unit":"simple_return_fraction",
       "data_origin":"constructed integer basis-point returns; not market data",
       "cost":"hypothetical L1 in ten-risk-sleeve convention; initial entry L1=1, no cash sleeve",
       "terminal_liquidation":False,"risk_sleeves":SLEEVES}
class Hold(ValueError):pass
def need(v,m):
    if not v:raise Hold(m)
def month(t):
    need(type(t)is int and 200001<=t<=209912 and 1<=t%100<=12,"HOLD_INVALID_CALENDAR_MONTH")
    return datetime(t//100,t%100,1,tzinfo=timezone.utc)
def advance(t,n=1):
    m=month(t);k=m.year*12+(m.month-1)+n
    return k//12*100+k%12+1
def instant(t,h=0):return (month(t)+timedelta(hours=h)).isoformat()
def dates(t,n):return [advance(t,j) for j in range(n)]
def nodes(src,names):
    tree=ast.parse(src);out={x.name:x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in names}
    need(set(out)==set(names),"HOLD_SOURCE_AST")
    return out
def read_fixed_batches(raws):
    need(type(raws)is dict and set(raws)==set(BATCH_PINS),"HOLD_BATCH_SET")
    cs=[]
    for key,raw in raws.items():
        need(type(raw)is bytes and sha(raw)==BATCH_PINS[key],"HOLD_BATCH_PIN")
        obj=json.loads(raw,object_pairs_hook=pairs)
        cs.extend(c for c in obj["components"] if c["id"] in CIDS)
    z=parse(canon({"schema_version":1,"components":cs}))
    by={c["id"]:c for c in z["components"]}
    need(set(by)==set(CIDS),"HOLD_COMPONENT_SET")
    for k,c in by.items():
        need(c["status"]=="hold" and digest(c)==CIDS[k] and c["kind"]=="strategy","HOLD_COMPONENT_IDENTITY")
    return by
def bind(raws,sources):
    by=read_fixed_batches(raws)
    need(type(sources)is dict and set(sources)==set(SOURCES),"HOLD_SOURCE_SET")
    for k,b in sources.items():
        p,h,g=SOURCES[k];need(type(b)is bytes and sha(b)==h and git_blob(b)==g,"HOLD_SOURCE_PIN")
    # Bind primary fixed provenance to the exact bytes used, and independently
    # compare the kernel's selected portable AST with original published definitions.
    for cid,name in [("faber_rank_equal","study"),("faber_top3_hold5","hold5")]:
        p,h,g=SOURCES[name]
        need(any(q=={"path":p,"ref":REF,"blob":g} for q in by[cid]["provenance"]),"HOLD_PROVENANCE_BINDING")
    f=by["faber_rank_equal"];h=by["faber_top3_hold5"]
    need(h["dependencies"]==[{"id":f["id"],"version":f["version"]}],"HOLD_RANK_DEPENDENCY")
    k=f["parameters"]["k"]["default"]
    need(type(k)is int and k==3 and h["parameters"]=={},"HOLD_FIXED_K")
    def port(n,t,u):return {"name":n,"type":t,"unit":u,"timeframe_seconds":None,"available_at":"closed"}
    need(f["inputs"]==[port("returns","vector_series","return_fraction")] and f["outputs"]==[port("weights","vector_series","exposure_fraction")],"HOLD_FABER_SIGNATURE")
    need(h["inputs"]==[port("ranks","vector_series","ordinal_rank"),port("incumbents","vector_series","asset_identity")] and h["outputs"]==f["outputs"],"HOLD_HOLD5_SIGNATURE")
    n1=nodes(sources["study"],{"scores","weights","step"})
    n2=nodes(sources["hold5"],{"policy"})
    nk=nodes(sources["kernel"],{"scores","weights","step","policy"})
    for name,original in {**n1,**n2}.items():
        need(ast.dump(original,include_attributes=False)==ast.dump(nk[name],include_attributes=False),"HOLD_KERNEL_AST_MISMATCH")
    env=pure_functions("faber_rank_equal",sources["kernel"])
    # Exact known policy AST from exact pinned bytes, never component-authored code.
    penv={};exec(compile(ast.Module(body=[n2["policy"]],type_ignores=[]),SOURCES["hold5"][0],"exec"),penv)
    body={"scope":SCOPE,"original_components":[{"id":c["id"],"version":c["version"],"component_sha256":digest(c),"original_status":"hold"} for c in (f,h)],
          "source_pins":{n:{"relative_path":v[0],"sha256":v[1],"git_blob":v[2],"ref":REF} for n,v in SOURCES.items()},
          "clock":CLOCK,"k":k,"rank_method":"combo","historical_first_availability":"UNKNOWN","real_market_conversion":"HOLD",
          "formal_qualification":"NOT_EVALUATED","worker_admission":False}
    return {"conversion_id":digest(body),**body},env,penv["policy"]
def record(t,bps):
    need(type(bps)is list and len(bps)==10 and all(type(x)is int and -9999<x<=10000 for x in bps),"HOLD_RETURN_DOMAIN")
    return {"source":SCOPE,"month":t,"reference_start":instant(t,3),"reference_end":instant(advance(t)),
            "published_at":instant(advance(t),1),"unit":"simple_return_fraction","return_bps":bps}
def validate_record(r):
    need(type(r)is dict and set(r)=={"source","month","reference_start","reference_end","published_at","unit","return_bps"},"HOLD_RECORD_FIELDS")
    t=r["month"]
    need(r["source"]==SCOPE and r["unit"]=="simple_return_fraction","HOLD_SOURCE_OR_UNITS")
    month(t)
    need(r["reference_start"]==instant(t,3) and r["reference_end"]==instant(advance(t)),"HOLD_REFERENCE_CLOCK")
    need(r["published_at"]==instant(advance(t),1),"HOLD_PUBLICATION_CLOCK")
    v=r["return_bps"];need(type(v)is list and len(v)==10 and all(type(x)is int and -9999<x<=10000 for x in v),"HOLD_RETURN_DOMAIN")
    return t,[F(x,10000) for x in v]
def prior_returns(known,t,decision_at):
    need(decision_at==instant(t,2),"HOLD_DECISION_CLOCK")
    need(type(known)is list and len(known)==12,"HOLD_EXACT_TWELVE_PRIOR")
    rows={}
    for r in known:
        m,v=validate_record(r)
        need(m<t and r["published_at"]<=decision_at,"HOLD_NOT_AVAILABLE_BEFORE_DECISION")
        need(m not in rows,"HOLD_DUPLICATE_MONTH")
        rows[m]=v
    need(list(rows)==[advance(t,j) for j in range(-12,0)],"HOLD_PRIOR_CALENDAR_GAP")
    return rows
def rank_plan(conv,env,policy,known,t,incumbents,state_month):
    need(conv["scope"]==SCOPE,"HOLD_SCOPE")
    rows=prior_returns(known,t,instant(t,2))
    if state_month is None:need(incumbents==[],"HOLD_INITIAL_STATE")
    else:need(state_month==advance(t,-1) and type(incumbents)is list and len(incumbents)==3 and len(set(incumbents))==3 and all(type(x)is int and 0<=x<10 for x in incumbents),"HOLD_INCUMBENT_STATE")
    # Current label required by source API only; None cannot silently supply a value.
    supplied={m:list(map(float,v)) for m,v in rows.items()};supplied[t]=None
    sc=env["scores"](supplied,t,"combo");rank=sorted(range(10),key=lambda j:(-sc[j],j))
    exact=[]
    vals=list(rows.values())
    for j in range(10):exact.append(sum(math.prod(F(1)+r[j] for r in vals[-h:])-1 for h in (1,3,6,9,12))/5)
    need(all(math.isclose(a,float(b),rel_tol=1e-12,abs_tol=1e-12) for a,b in zip(sc,exact)),"HOLD_SCORE_ORACLE")
    need(rank==sorted(range(10),key=lambda j:(-exact[j],j)),"HOLD_RANK_ORACLE")
    k=conv["k"];strict_w=env["weights"](sc,k)
    strict=sorted(j for j,w in enumerate(strict_w) if w>0)
    need(strict==sorted(rank[:k]) and all(w==(1/k if j in strict else 0) for j,w in enumerate(strict_w)),"HOLD_WEIGHT_ORACLE")
    selected=sorted(policy(rank,set(incumbents)))
    retained=set(incumbents)&set(rank[:5]);expected=set(retained)
    for j in rank:
        if len(expected)==k:break
        expected.add(j)
    need(selected==sorted(expected),"HOLD_POLICY_ORACLE")
    weights={"TOP3":[str(F(1,k) if j in strict else F(0)) for j in range(10)],
             "HOLD5":[str(F(1,k) if j in selected else F(0)) for j in range(10)],
             "EQUAL10":[str(F(1,10)) for _ in range(10)]}
    body={"conversion_id":conv["conversion_id"],"target_month":t,"decision_at":instant(t,2),"reference_start":instant(t,3),
          "prior_months":list(rows),"visible_input_sha256":digest(known),"rank":rank,"score_exact":[str(x) for x in exact],
          "incumbents_before":incumbents,"state_month_before":state_month,"rank_source_component":CIDS["faber_rank_equal"],
          "hold_policy_component":CIDS["faber_top3_hold5"],"strict_members":strict,"hold5_members":selected,
          "retained_top5":sorted(retained),"weights":weights}
    return {"plan_sha256":digest(body),**body}
def settle(plan,r,policy,previous,fee,env):
    need(type(plan)is dict and plan.get("plan_sha256")==digest({k:v for k,v in plan.items() if k!="plan_sha256"}),"HOLD_PLAN_IDENTITY")
    t,returns=validate_record(r)
    need(t==plan["target_month"] and r["reference_start"]==plan["reference_start"] and r["published_at"]>plan["decision_at"],"HOLD_OUTCOME_CLOCK")
    w=list(map(F,plan["weights"][policy]));first=previous is None
    prev=[F(0)]*10 if first else previous
    turn=F(1) if first else sum(abs(x-y) for x,y in zip(w,prev))
    gross=sum(x*y for x,y in zip(w,returns));net=(1-fee*turn)*(1+gross)-1
    drift=[x*(1+y)/(1+gross) for x,y in zip(w,returns)]
    pn,pt,pd=env["step"](list(map(float,w)),list(map(float,prev)),list(map(float,returns)),float(fee),first)
    need(all(math.isclose(a,float(b),abs_tol=1e-12,rel_tol=1e-11) for a,b in [(pn,net),(pt,turn),*zip(pd,drift)]),"HOLD_KERNEL_STEP_ORACLE")
    need(sum(w)==sum(drift)==1 and min(w)>=0 and min(drift)>=0 and 0<=turn<=2,"HOLD_ECONOMIC_DOMAIN")
    return {"plan_sha256":plan["plan_sha256"],"target_month":t,"outcome_mature_at":r["published_at"],
            "gross":str(gross),"net":str(net),"gross_drift_l1":str(turn),"first_entry":first,
            "next_drift":[str(x) for x in drift]},drift
def fixture():
    # Deterministic construct, no historical returns or measured execution events.
    return [record(m,[10*(((i*17+j*13+i*j*3)%37)-18+(j%3)*3) for j in range(10)]) for i,m in enumerate(dates(203001,32))]
def run(raws,sources):
    conv,env,policy=bind(raws,sources);rows=fixture()
    fee=F(25,10000);incumbents=[];last=None;plans=[];ledgers={k:[] for k in ("TOP3","HOLD5","EQUAL10")}
    prior={k:None for k in ledgers}
    for i in range(12,len(rows)):
        t=rows[i]["month"];known=rows[i-12:i]
        # Commit candidate plan locally in memory before presenting outcome to settlement.
        plan=rank_plan(conv,env,policy,known,t,incumbents,last);plans.append(plan)
        for arm in ledgers:
            receipt,drift=settle(plan,rows[i],arm,prior[arm],fee,env)
            ledgers[arm].append(receipt);prior[arm]=drift
        incumbents=plan["hold5_members"];last=t
    dif=[p["target_month"] for p in plans if p["strict_members"]!=p["hold5_members"]]
    need(dif,"HOLD_FIXTURE_NOT_STATE_DISCRIMINATING")
    stats={}
    for k,ls in ledgers.items():
        stats[k]={"intervals":len(ls),"wealth":str(math.prod(F(1)+F(v["net"]) for v in ls)),
                  "total_turnover":str(sum(F(v["gross_drift_l1"]) for v in ls)),"total_gross_return_arithmetic":str(sum(F(v["gross"]) for v in ls))}
    return {"scope":SCOPE,"conversion":conv,"synthetic_fixture":rows,"plans":plans,"reference_economic_ledgers":ledgers,"summary":stats,
            "stateful_membership_difference_months":dif,"candidate_policy_count":3,"equal_interval_budget":len(set(len(v) for v in ledgers.values()))==1,
            "fee_bp":25,"source_pin_and_ast_equivalence_functions":4,"historical_data_reads":0,"market_requests":0,
            "economic_effect_claim":"NOT_ESTABLISHED_SYNTHETIC_ENGINEERING_ONLY","actual_market_components":0,"real_orders":0,"worker_admission":False}
