"""Scoped formalized Chan sealed-pivot HOLD-to-synthetic conversion.

Only exact local MIT three-effective-bar inclusion/fractal primitives and prior R1
material supply are reused. No full Chan, no retrospective trading pivot, no real
market feed, no economic scoring, no arbitrary source loader, no Worker admission.
"""
import ast,copy,json,math,types,sys,inspect,hashlib
from dataclasses import dataclass
from typing import Generic,Iterable,List,Optional,Self,TypeVar,Union,overload,Literal
from enum import Enum,auto,IntEnum
from pathlib import Path
from datetime import datetime,timezone,timedelta
from fractions import Fraction
from knowledge_pilot import canon,digest,sha,git_blob,parse,pairs
REF="6f767aece5fe0c38108c7c150bc4ac2c7a86a3f2"
SCOPE="SYNTHETIC_CHAN_SEALED_PIVOT_KNOWLEDGE_CONVERSION_ONLY"
B1_SHA="f64794da553ef46459be1b9c7894dcc79176f42efb1302e7218e244609caaa7c"
CID="39e6f8df54f1d3b543be3b0a99088f00e7e6d6cfad534871321c4ca6f7e0e43f"
SOURCES={
 "trial":("research/fkd-20261229/chan-local-daily/trial.py","daf3709b5ce34fe547d2b74a518d803441a11d99cc3a94b089b5644e99783848","02e21336a877f71ff40df886fafee2bd7b1c5a0f"),
 "daily":("research/fkd-20261229/chan-local-daily/daily.py","17468e5b8d371f33746913eb23f09699027f5f07bf1d98c86ac24b4fee5b2d19","dac4fd16c68260d1019d8f65ae73836c9cb70055"),
 "supply":("research/stage-b-shadow-20261229/chan-material-supply/r1/supply.py","29d52f93480f788835e7c0664f35a694b557b2ba501897bd76673a74160aae92","f4d242692476222219c66cb4764b7c98fca51433"),
 "material":("research/stage-b-shadow-20261229/chan-material-supply/r1/material.json","2a0699bbf375cf428780a4e7cdf59a895d71d3c3ecded7138c4840313dac066f","f384efa01c10729d84cfab540469601856e4491a"),
}
UPSTREAM={
 "Combiner/KLine_Combiner.py":("260b1ca210a81fbd0cf1acd9cbbf3eb14be7972652bbfe0c19a4eda3e0895bbb","41aee703c1e4c3b69e0555910650d9b9bc090ff0"),
 "Common/CEnum.py":("f08c6a321c6b52b9156761f7aac59b287f800a5094b32a416f1d50ad419afbab","98c18418780c4c4803790127ca29b48929b4f53b"),
 "Common/ChanException.py":("a135bf74a795ca59f342f5793771dab3abe977c2ada9ef56c0b3c1fa0dad59bd","a4036d0a76c8615e5c920c2cae305699222ca3c8"),
 "Common/cache.py":("608e151adfebaa5a6c75439be0d0a0f169100c72b7ee4aebfefb2e68666431bf","f1f0a7b1daa37f7a92a8456aeb7cc5b600c3e0f5"),
 "LICENSE":("ed21bb9ca6585d448f8327c2c2b3b308f7174b2a9c20d316e32a282a22b156d7","325b9224b5a8b6b91e4f059120d006476c1f834d"),
}
EXPECTED_IDS=["7d778c41432ba543e4fd4cc0765ee2282dec8368e6037e71cc8f1cf4fb117d55","1ec5de1ebfbe3decdd071b422c3f4ad70a9212326abdc8a209e46d0ced9dd8d5"]
CONTEXT={"purpose":"SYNTHETIC_ENGINEERING","timeframe_seconds":86400,"market_domain":"SPOT_STYLE_LONG_CASH_REFERENCE_ONLY","same_symbol_source":True,"contiguous_warmup_proved":True}
CLOCK={"frame":"synthetic complete daily OHLC", "event_close":"fixed daily timestamp",
       "arrival":"close+5 seconds","target_decision":"arrival+1 second after event seal","reference_arrival":"two later complete closed frames; no fill or historical open execution reconstructed"}
SYMBOL="SYNTHETIC_CHAN_LOCAL"
BASE=datetime(2033,1,1,tzinfo=timezone.utc)
class Hold(ValueError):pass
def need(v,m):
    if not v:raise Hold(m)
def selected(src,names):
    t=ast.parse(src)
    ns=[n for n in t.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
    need({n.name for n in ns}==set(names) and len(ns)==len(names),"HOLD_PINNED_SOURCE_AST")
    return ns
def load_trial(src,upstream):
    # Byte-pinned approved local source and MIT class extraction only; no source
    # filesystem access, main(), selftest(), imports from external upstream packages.
    need(set(upstream)==set(UPSTREAM),"HOLD_UPSTREAM_SET")
    for n,b in upstream.items():
        h,g=UPSTREAM[n];need(type(b)is bytes and sha(b)==h and git_blob(b)==g,"HOLD_UPSTREAM_PIN")
    m=types.ModuleType("chan_pinned_trial_synthetic");sys.modules[m.__name__]=m
    scope={k:globals()[k] for k in ("ast","math","inspect","types","hashlib","dataclass","Generic","Iterable","List","Optional","Self","TypeVar","Union","overload","Literal","Enum","auto","IntEnum")}
    m.__dict__.update(scope)
    def source(n):
        need(n in UPSTREAM,"HOLD_UPSTREAM_PATH")
        return upstream[n]
    m.__dict__["source"]=source
    ns=selected(src,{"need","classes","Bar","checkbar","CCombine_Item","geom","describe","baseline","replay"})
    exec(compile(ast.Module(body=ns,type_ignores=[]),SOURCES["trial"][0],"exec"),m.__dict__)
    m.T=TypeVar("T");m.CKLine_Unit=m.Bar
    e=m.__dict__.copy()
    m.classes("Common/CEnum.py",{"KLINE_DIR","FX_TYPE"},e)
    m.classes("Common/ChanException.py",{"ErrCode","CChanException"},e)
    m.classes("Common/cache.py",{"make_cache"},e)
    m.classes("Combiner/KLine_Combiner.py",{"CKLine_Combiner"},e)
    source("LICENSE")
    m.Comb=e["CKLine_Combiner"];m.D=e["KLINE_DIR"];m.FX=e["FX_TYPE"]
    return m
def load_daily(src,trial):
    m=types.ModuleType("chan_pinned_daily_synthetic");sys.modules[m.__name__]=m;m.T=trial
    exec(compile(ast.Module(body=selected(src,{"states"}),type_ignores=[]),SOURCES["daily"][0],"exec"),m.__dict__)
    return m
def load_supply(src,material,daily):
    m=types.ModuleType("chan_pinned_r1_supply_synthetic");sys.modules[m.__name__]=m
    obj=json.loads(material,object_pairs_hook=pairs)
    # Manifest is already fixed by exact raw hash. Inject a read-only exact
    # immutable material byte interface, not old home directory / path loader.
    marker=Path("immutable_pinned_chan_material")
    def read_manifest():return copy.deepcopy(obj)
    def material_sha(p):
        need(p==marker/"material.json","HOLD_MATERIAL_PATH")
        return sha(material)
    def source(o):
        need(canon(o)==canon(obj),"HOLD_MATERIAL_BINDING")
        return daily
    def canonical(o):return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
    def native_digest(o):return sha(canonical(o))
    m.__dict__.update({"read_manifest":read_manifest,"sha":material_sha,"source":source,"R":marker,"canonical":canonical,"digest":native_digest})
    ns=selected(src,{"need","candidates","targets"})
    exec(compile(ast.Module(body=ns,type_ignores=[]),SOURCES["supply"][0],"exec"),m.__dict__)
    return m,obj
def bind(b1,sources,upstream):
    need(type(b1)is bytes and sha(b1)==B1_SHA,"HOLD_BATCH_PIN")
    o=json.loads(b1,object_pairs_hook=pairs)
    bs=[c for c in o["components"] if c["id"]=="chan_sealed_pivot"]
    need(len(bs)==1,"HOLD_COMPONENT_SET");c=parse(canon({"schema_version":1,"components":bs}))["components"][0]
    need(c["status"]=="hold" and c["kind"]=="indicator" and digest(c)==CID and c["dependencies"]==[],"HOLD_COMPONENT_IDENTITY")
    def p(n,t,u):return {"name":n,"type":t,"unit":u,"timeframe_seconds":86400,"available_at":"closed"}
    need(c["inputs"]==[p("ohlc","vector_series","price")] and c["outputs"]==[p("sealed_pivot","series","event_label")] and c["parameters"]=={},"HOLD_COMPONENT_SIGNATURE")
    need(type(sources)is dict and set(sources)==set(SOURCES),"HOLD_SOURCE_SET")
    for k,b in sources.items():
        path,h,g=SOURCES[k];need(type(b)is bytes and sha(b)==h and git_blob(b)==g,"HOLD_SOURCE_PIN")
        if k!="material":need(any(x=={"path":path,"ref":REF,"blob":g} for x in c["provenance"]),"HOLD_PROVENANCE_BINDING")
    trial=load_trial(sources["trial"],upstream);daily=load_daily(sources["daily"],trial);supply,material=load_supply(sources["supply"],sources["material"],daily)
    need(material["source"]["trial_sha256"]==SOURCES["trial"][1] and material["source"]["daily_sha256"]==SOURCES["daily"][1] and material["source"]["upstream_LICENSE_blob"]==UPSTREAM["LICENSE"][1],"HOLD_MATERIAL_SOURCE_LINK")
    need(material["context"]["timeframe_seconds"]==c["inputs"][0]["timeframe_seconds"] and material["context"]["warmup"]==23,"HOLD_CONTEXT_BINDING")
    candidates=supply.candidates(material,CONTEXT)
    need([x["candidate_id"] for x in candidates]==EXPECTED_IDS,"HOLD_EXISTING_MATERIAL_IDENTITY")
    body={"scope":SCOPE,"original_component":{"id":c["id"],"version":c["version"],"component_sha256":digest(c),"original_status":"hold"},
          "source_pins":{k:{"path":x[0],"sha256":x[1],"git_blob":x[2],"ref":REF} for k,x in SOURCES.items()},
          "upstream_pins":{k:{"sha256":x[0],"git_blob":x[1]} for k,x in UPSTREAM.items()},
          "clock":CLOCK,"context":CONTEXT,"material_ids":EXPECTED_IDS,"material_lineage":material["lineage"],
          "synthetic_warmup":material["context"]["warmup"],"real_market_conversion":"HOLD",
          "financial_validity":"NOT_ESTABLISHED","worker_admission":False,"formal_qualification":"NOT_EVALUATED"}
    return {"conversion_id":digest(body),**body},supply,material,candidates
def close_at(i):
    need(type(i)is int and 1<=i<=128,"HOLD_FRAME_INDEX")
    return BASE+timedelta(days=i)
def frame(i,r):
    return {"source":SCOPE,"symbol":SYMBOL,"timeframe_seconds":86400,"index":i,"event_close":close_at(i).isoformat(),
            "available_at":(close_at(i)+timedelta(seconds=5)).isoformat(),"closed":True,"ohlc":r}
def fixture():
    # New deterministic distinct/contained bars; no copied study prices or prior fixture.
    intervals=[(100,106),(105,113),(106,111),(98,104),(97,102),(101,108),(105,112),(103,111),(99,106),(96,102),(100,107)]
    out=[]
    for j in range(44):
        lo,hi=intervals[j%len(intervals)];offset=(j//len(intervals))*2
        lo+=offset;hi+=offset;p=(lo+hi)//2
        out.append(frame(j+1,[p,hi,lo,p]))
    return out
def validate_frame(f,index):
    need(type(f)is dict and set(f)=={"source","symbol","timeframe_seconds","index","event_close","available_at","closed","ohlc"},"HOLD_FRAME_FIELDS")
    need(f["source"]==SCOPE and f["symbol"]==SYMBOL and type(f["timeframe_seconds"])is int and f["timeframe_seconds"]==86400,"HOLD_SOURCE_CONTEXT")
    need(type(f["index"])is int and f["index"]==index,"HOLD_NONCONTIGUOUS_FRAME")
    need(f["closed"] is True and f["event_close"]==close_at(index).isoformat() and f["available_at"]==(close_at(index)+timedelta(seconds=5)).isoformat(),"HOLD_FRAME_CLOCK")
    x=f["ohlc"];need(type(x)is list and len(x)==4 and all(type(v)is int and v>0 for v in x),"HOLD_FRAME_DOMAIN")
    o,h,l,c=x;need(l<=min(o,c)<=max(o,c)<=h,"HOLD_OHLC")
    return x
def target_after_arrival(conv,supply,material,prefix):
    n=len(prefix);need(n>=conv["synthetic_warmup"],"HOLD_WARMUP")
    values=[validate_frame(f,i+1) for i,f in enumerate(prefix)]
    cs,sig,ev=supply.targets(material,CONTEXT,values)
    need([x["candidate_id"] for x in cs]==EXPECTED_IDS,"HOLD_CANDIDATE_IDENTITY")
    sealed=[e for e in ev if e["kind"]=="RIGHT_BAR_SEALED"]
    need(all(e["at"]<=n and e["at"]>e["center"][1] and e["type"] in ("TOP","BOTTOM") for e in sealed),"HOLD_SEAL_CLOCK")
    current=[e for e in sealed if e["at"]==n];need(len(current)<=1,"HOLD_MULTIPLE_SEAL")
    state=0 if not sealed else int(sealed[-1]["type"]=="BOTTOM")
    need(sig[EXPECTED_IDS[1]][-1]==state,"HOLD_SEALED_TARGET_ORACLE")
    body={"conversion_id":conv["conversion_id"],"source":SCOPE,"symbol":SYMBOL,"signal_frame":n,
          "prefix_sha256":digest(prefix),"closed_frame_sha256":digest(prefix[-1]),
          "signal_arrival":prefix[-1]["available_at"],"decision_at":(close_at(n)+timedelta(seconds=6)).isoformat(),
          "new_sealed_event":current[0] if current else None,"last_sealed_event":sealed[-1] if sealed else None,
          "new_event_label":current[0]["type"] if current else "NO_NEW_SEALED_EVENT",
          "target_fractions":{x["candidate_id"]:str(Fraction(x["target_risk_fraction"])*sig[x["candidate_id"]][-1]) for x in cs},
          "reference_not_before_frame":n+2,"reference_semantics":"future observed closed frame only; no order/fill/economic scoring"}
    return {"intent_sha256":digest(body),**body},sig,ev
def reference_after_later_arrival(intent,f):
    # Internal fixed-run integrity check only, not authentic external admission.
    need(type(intent)is dict and intent.get("intent_sha256")==digest({k:v for k,v in intent.items() if k!="intent_sha256"}),"HOLD_INTENT_IDENTITY")
    n=intent["reference_not_before_frame"]
    validate_frame(f,n)
    need(n==intent["signal_frame"]+2 and f["available_at"]>intent["decision_at"],"HOLD_LATER_REFERENCE")
    return {"intent_sha256":intent["intent_sha256"],"signal_frame":intent["signal_frame"],"reference_closed_frame":n,
            "reference_observed_at":f["available_at"],"reference_frame_sha256":digest(f),
            "target_fractions":intent["target_fractions"],"market_fill":False,"economic_scoring":False,
            "scope":"SYNTHETIC_REFERENCE_MATERIAL_NO_FILL"}
def run(b1,sources,upstream):
    conv,supply,material,candidates=bind(b1,sources,upstream);rows=fixture()
    intents=[];references=[];prev=None
    for n in range(conv["synthetic_warmup"],len(rows)+1):
        intent,sig,ev=target_after_arrival(conv,supply,material,rows[:n])
        if prev is not None:
            old,osig,oev=prev
            need(all(sig[k][:-1]==osig[k] for k in osig) and [e for e in ev if e["at"]<n]==oev,"HOLD_PREFIX_CAUSALITY")
            if intent["new_sealed_event"] is None:
                need(intent["target_fractions"][EXPECTED_IDS[1]]==old["target_fractions"][EXPECTED_IDS[1]],"HOLD_PROVISIONAL_CHANGED_TARGET")
        intents.append(intent);prev=intent,sig,ev
        prior=[i for i in intents if i["reference_not_before_frame"]==n]
        for it in prior:references.append(reference_after_later_arrival(it,rows[n-1]))
    new_seals=[i["new_sealed_event"] for i in intents if i["new_sealed_event"] is not None]
    need({e["type"] for e in new_seals}=={"TOP","BOTTOM"},"HOLD_FIXTURE_NO_SEALED_DIRECTIONS")
    pending=[i["intent_sha256"] for i in intents if i["reference_not_before_frame"]>len(rows)]
    need(len(pending)==2,"HOLD_PENDING_TERMINAL")
    return {"scope":SCOPE,"conversion":conv,"synthetic_frames":rows,"existing_candidate_material":candidates,
            "intents":intents,"later_reference_materials":references,"pending_intents":pending,
            "all_final_prefix_events":prev[2],"post_warmup_sealed_event_count":len(new_seals),
            "original_component_still_hold":True,"economic_runs":0,"market_requests":0,"actual_market_components":0,
            "real_orders":0,"worker_admission":False,"formal_qualification":"NOT_EVALUATED"}
