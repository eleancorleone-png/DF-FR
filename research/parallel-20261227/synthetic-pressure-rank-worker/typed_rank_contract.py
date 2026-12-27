"""Fixed isolated typed synthetic parent/child contract, stdlib-only verification.
No market data, user-provided code, interpreter/path, or arbitrary source.
"""
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json,sys
from importlib.metadata import version,PackageNotFoundError
from .contract import canonical,digest,ContractError,LIMIT_BYTES
from .research_experiment import ExperimentSpec,checked_hash
from .legacy import fr032_native as N
PROTOCOL="8b221436900de866ff61bee9d330d858801dbc324f6db1c4905e832046454e73"
BASE_PINS={'typed_rank_protocol.json':PROTOCOL,'typed_rank_fast_kernel.py':'9fc4fa6323b68107b3f6843309183bfb8e4657f1395808e8bd2da8923e08b9d3','typed_rank_generator.py':'6f407641fe2fb2108a8ee7e3dc4abb977dd82281f7dd0ac212a798e4fef734ed','legacy/fr032_native.py':'c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61', 'typed_rank_compute.py':'7ff5443d7c628fc6e39b5a748e1d4d2698a3a53bfbe7f83630ab845357569878'}
IMPLEMENTATION=digest({**BASE_PINS,'typed_rank_contract.py':sha256(Path(__file__).read_bytes()).hexdigest()})
PREP="df-fr/typed-pressure-rank-prepare-spec/v0.1";CHILD="df-fr/typed-pressure-rank-native-child-spec/v0.1"
SCOPE="FIXED_SYNTHETIC_PRESSURE_RANK_EXPLORATORY_ONLY"
BUDGET={"attempts":48,"bars":120,"dev":2,"calibration":1,"independent":2,"max_native":6}
NAMES=("generation","dev-reversal","dev-alternating","calibration-repeated-jump","independent-repeated-jump","independent-pcg64")
DEV=NAMES[1:3];CAL=NAMES[3];TEST=NAMES[4:];PRECISION=(CAL,*TEST)
REASONS=('WARMUP','HOLD_POSITION','FLAT','ZERO_SIZE','MIN_NOTIONAL','CASH_BUDGET','INVENTORY','OK')
def need(ok,msg="TYPED_RANK_CONTRACT"):
    if not ok:raise ContractError(msg)
def pin():
    p=Path(__file__).resolve().parent
    for n,h in BASE_PINS.items():need(sha256((p/n).read_bytes()).hexdigest()==h,"TYPED_RANK_SOURCE_PIN")
def exact_fields(d,keys):need(type(d) is dict and set(d)==set(keys))
def dependency(spec):
    if not isinstance(spec,TypedRankSpec):return None
    expected=(3,12) if spec.role=="prepare" else (3,13)
    if sys.version_info[:2]!=expected:return "TYPED_RANK_WRONG_INTERPRETER"
    packages=(("numpy","2.3.5"),("deap","1.4.3")) if spec.role=="prepare" else (("nautilus-trader","2.0.0rc11"),)
    for n,w in packages:
        try:a=version(n)
        except PackageNotFoundError:return n+":NOT_INSTALLED"
        if a!=w:return n+":VERSION_MISMATCH"
    return None
@dataclass(frozen=True)
class TypedRankSpec(ExperimentSpec):
    role:str
    control_sha256:str
    parent:dict|None
    panel:tuple
    nominations:dict|None
    @property
    def market_id(self):return "SYNTHETIC.TYPED_PRESSURE_RANK_ONLY"
    def plan(self):
        return {**super().plan(),"schema":"df-fr/typed-pressure-rank-plan/v0.1","scope":SCOPE,
                "adapter":"typed_pressure_rank_"+self.role,"role":self.role,"control_sha256":self.control_sha256,
                "parent":self.parent,"panel_sha256":digest(list(self.panel)),"nominations":self.nominations}
def obj(role,control,parent=None,panel=None,nominations=None):
    return {"schema":PREP if role=="prepare" else CHILD,"experiment_id":"TYPED_PRESSURE_RANK_V1",
            "run_id":"prepare-001" if role=="prepare" else "native-child-001","branch":"B","role":role,
            "scope":SCOPE,"protocol_sha256":PROTOCOL,"implementation_sha256":IMPLEMENTATION,
            "seed":7331,"seed_version":"TYPED_RANK_FIXED_SEED_V1","budget_version":"TYPED_RANK_FIXED_BUDGET_V1",
            "budget_sha256":digest(BUDGET),"control_sha256":control,"parent":parent,"panel":panel or [],"nominations":nominations}
def parse_obj(o):
    need(type(o) is dict and o.get("role") in ("prepare","native"))
    role=o["role"];control=checked_hash(o["control_sha256"]);par=o["parent"];panel=o["panel"];nom=o["nominations"]
    need(o==obj(role,control,par,panel,nom),"TYPED_RANK_SPEC_MISMATCH")
    if role=="prepare":need(par is None and panel==[] and nom is None)
    else:
        exact_fields(par,("task_key","spec_sha256","result_sha256","receipt_sha256","generation"))
        for k in ("task_key","spec_sha256","result_sha256","receipt_sha256"):checked_hash(par[k])
        need(type(par["generation"]) is int and par["generation"]>=1)
        exact_fields(nom,("D","P"))
        for v in nom.values():
            if v is not None:checked_hash(v)
        validate_panel(panel,nom)
    need(len(canonical(o))<=LIMIT_BYTES,"TYPED_RANK_CHILD_TOO_LARGE")
    return TypedRankSpec(o["experiment_id"],o["run_id"],"B",PROTOCOL,IMPLEMENTATION,7331,o["seed_version"],o["budget_version"],o["budget_sha256"],digest(o),role,control,par,tuple(panel),nom)
def freeze_prepare(control):
    pin();o=obj("prepare",checked_hash(control));parse_obj(o);return canonical(o)
def parent_projection(db,parent_key,receipt_sha):
    # Same task transaction and original generation fencing, never open another DB.
    from . import task_store,worker
    spec,state,r=task_store._load(db,parent_key)
    need(isinstance(spec,TypedRankSpec) and spec.role=="prepare" and state=="COMPLETED" and r is not None,"TYPED_PARENT_NOT_COMPLETED")
    claim=worker._claim(db,parent_key)
    need(claim is not None and claim[2]=="COMMITTED","TYPED_PARENT_NOT_COMMITTED")
    need(digest(r)==receipt_sha,"TYPED_PARENT_RECEIPT_PIN")
    v=r["result"];need(v["status"]=="PREPARED_SYNTHETIC_RANK_ONLY","TYPED_PARENT_HOLD")
    return obj("native",spec.control_sha256,{"task_key":parent_key,"spec_sha256":spec.spec_sha256,"result_sha256":r["result_sha256"],"receipt_sha256":receipt_sha,"generation":claim[0]},v["panel"],v["nominations"])
def freeze_child(path,parent_key,receipt_sha):
    from . import task_store
    pin();checked_hash(parent_key);checked_hash(receipt_sha)
    with task_store._open(path,"ro") as db:
        db.execute("BEGIN");o=parent_projection(db,parent_key,receipt_sha);parse_obj(o)
    return canonical(o)
def verify_parent(db,spec):
    if spec.role=="native":
        p=spec.parent;need(parse_obj(parent_projection(db,p["task_key"],p["receipt_sha256"]))==spec,"TYPED_PARENT_PROJECTION_MISMATCH")
def domain(rows):
    need(type(rows) is list and len(rows)==120)
    for i,r in enumerate(rows):
        need(type(r) is list and len(r)==8 and all(type(v) is int for v in r))
        t=1735862400000+i*60000
        need(r[:3]==[t,t+59999,t+60000] and 900<=r[3]<=1100 and 900<=r[6]<=1100 and r[5]<=min(r[3],r[6])<=max(r[3],r[6])<=r[4] and r[7]==3125)
        if i:need(r[3]==rows[i-1][6])
def scene_meta(scenes):
    need(tuple(scenes)==NAMES or set(scenes)==set(NAMES))
    out={}
    for n in NAMES:
        r=scenes[n];domain(r);out[n]={'rows_sha256':digest(r),'open_close_min':min(min(x[3],x[6]) for x in r),'open_close_max':max(max(x[3],x[6]) for x in r)}
    need(len({x["rows_sha256"] for x in out.values()})==6)
    return {"status":"PASS_TYPED_RANK_PRECONTROL","scenes":out,"source_protocol":PROTOCOL,"actual_candidates":0,"native_cases":0}
def ast_count(a,t="b",d=0):
    need(type(a) is list and a and d<=4)
    op=a[0]
    if op=="term":
        need(len(a)==3 and a[1]==t and ((t=="b" and type(a[2]) is bool) or (t=="n" and type(a[2]) is str and a[2] in ("body","delta1","delta5","0","1","-1"))));return 1
    ops={"add":("n","nn"),"sub":("n","nn"),"abs":("n","n"),"lt":("b","nn"),"gt":("b","nn"),"and":("b","bb"),"or":("b","bb"),"not":("b","b")}
    need(op in ops);out,ins=ops[op];need(t==out and len(a)==len(ins)+1)
    z=1+sum(ast_count(x,v,d+1) for x,v in zip(a[1:],ins));need(z<=31);return z
def astid(a):
    ast_count(a);return digest({"grammar":"M12_S0_TYPED_BOOL_V1","decision_ms":60000,"ast":a})
def signals(ast,rows):
    ast_count(ast);out=[None]*5
    for i,r in enumerate(rows[5:],5):
        f={"body":r[6]-r[3],"delta1":r[6]-rows[i-1][6],"delta5":r[6]-rows[i-5][6]}
        def ev(a):
            op=a[0]
            if op=="term":return a[2] if a[1]=="b" else f[a[2]] if a[2] in f else int(a[2])
            q=[ev(v) for v in a[1:]]
            return {"add":lambda:q[0]+q[1],"sub":lambda:q[0]-q[1],"abs":lambda:abs(q[0]),"gt":lambda:q[0]>q[1],"lt":lambda:q[0]<q[1],"and":lambda:q[0] and q[1],"or":lambda:q[0] or q[1],"not":lambda:not q[0]}[op]()
        v=ev(ast);need(type(v) is bool);out.append(v)
    return out
def ledger14(oracle):
    return [[{"WARMUP":-1,"FLAT":0,"LONG":1}[o["signal"]],REASONS.index(o["reason"]),{"NONE":0,"BUY":1,"SELL":-1}[o["action"]],
      o["cash_before8"],o["base_before_lot"],o["requested_lot"],o["filled_lot"],o["price_cents"],o["fee8"],o["remaining_lot"],
      o.get("consumed_before_lot",0),o.get("available_lot",0),o["cash_after8"],o["base_after_lot"]] for o in oracle]
def expected_ledger(rows,seq):return ledger14(N.expected(100000,2,"proportional",rows,seq))
def metric(ledger,rows):
    peak=10**13;dd=Fraction(0)
    for l,r in zip(ledger,rows):
        eq=l[12]+l[13]*r[6]*100000;peak=max(peak,eq);dd=max(dd,Fraction(peak-eq,peak))
    l=ledger[-1];eq=l[12]+l[13]*rows[-1][6]*100000
    return {"rows":120,"ledger_sha256":digest(ledger),"return_exact":str(Fraction(eq-10**13,10**13)),"drawdown_exact":str(dd),
            "residual_base_lot":l[13],"fee8":sum(x[8] for x in ledger),"order_count":sum(x[2]!=0 for x in ledger)}
def rank_metrics(dev,cal):
    d=[Fraction(x["return_exact"]) for x in dev];dd=[Fraction(x["drawdown_exact"]) for x in dev]
    D=min(d)-max(dd);P=min(d+[Fraction(cal["return_exact"])])-max(dd+[Fraction(cal["drawdown_exact"])])
    return {"D":str(D),"P":str(P),"eligible":min(d)>0 and D>0}
def select(outcomes):
    eligible=[r for r in outcomes if r.get("ranking",{}).get("eligible") is True]
    return {a:max(eligible,key=lambda r:(Fraction(r["ranking"][a]),-r["attempt"]))["id"] if eligible else None for a in ("D","P")}
def validate_panel(panel,nom):
    need(type(panel) is list and len(panel)<=6)
    ids=list(dict.fromkeys(v for v in nom.values() if v is not None))
    need([(x["candidate"],x["scene"]) for x in panel]==[(i,n) for i in ids for n in PRECISION])
    for x in panel:
        exact_fields(x,("case_id","candidate","scene","ast","rows","signals","rows_sha","signal_sha","fast_ledger","fast_ledger_sha"))
        rows=x["rows"];domain(rows);need(x["candidate"]==astid(x["ast"]) and x["signals"]==signals(x["ast"],rows))
        need(x["rows_sha"]==digest(rows) and x["signal_sha"]==digest(x["signals"]) and x["fast_ledger_sha"]==digest(x["fast_ledger"]))
        need(x["case_id"]==digest({k:x[k] for k in ("scene","candidate","rows_sha","signal_sha")}))
        need(x["fast_ledger"]==expected_ledger(rows,x["signals"]),"TYPED_FAST_ORACLE_DIFFERENCE")
def verify_generation(r,rows):
    need(r["seed"]==7331 and r["fixture"]==digest(rows) and len(r["attempts"])==48)
    ids=set();accepted={};counts={"ACCEPTED":0,"DUPLICATE":0,"REJECTED":0}
    for i,a in enumerate(r["attempts"],1):
        need(a["attempt"]==i and a["seed"]==7331 and all(j in accepted and j<i for j in a["parents"]))
        status=a["outcome"];need(status in counts);counts[status]+=1
        if status in ("ACCEPTED","DUPLICATE"):
            id=astid(a["ast"]);need(id==a["id"])
            if status=="ACCEPTED":
                need(id not in ids);ids.add(id);accepted[i]=a
                s=signals(a["ast"],rows);need(a["behavior_sha"]==digest(s) and a["true_count"]==sum(v is True for v in s))
            else:need(id in ids)
    need(counts==r["counts"] and all(v in accepted for v in r["selection"]))
def verify_prepare(spec,r):
    if r.get("status")=="HOLD_TYPED_PREPARE":
        return type(r.get("reason")) is str and type(r.get("partial")) is dict and set(r["partial"])<={"generation","outcomes","nominations"} and r.get("real_orders")==0
    need(r["status"]=="PREPARED_SYNTHETIC_RANK_ONLY" and r["real_orders"]==0 and r["real_market_data"] is False and r["no_frozen_oos_read"] is True)
    scenes=r["scenes"];need(digest(scene_meta(scenes))==spec.control_sha256)
    verify_generation(r["generation"],scenes["generation"])
    seen={};outs=r["outcomes"];need(len(outs)==48)
    for a,o in zip(r["generation"]["attempts"],outs):
        need(o["attempt"]==a["attempt"] and o["generation_outcome"]==a["outcome"])
        if a["outcome"]!="ACCEPTED":need(o["status"]=="GENERATION_"+a["outcome"]);continue
        ast=a["ast"];need(o["id"]==a["id"] and o["ast"]==ast)
        seq=[signals(ast,scenes[n]) for n in DEV];key=digest(seq)
        need(o["behavior_sha256"]==key)
        if key in seen:need(o["status"]=="BEHAVIOR_DUPLICATE" and o["representative"]==seen[key]);continue
        seen[key]=a["id"]
        if not any(True in v and False in v for v in seq):need(o["status"]=="NON_DYNAMIC");continue
        need(o["status"]=="SCORED")
        mets=[]
        for n in (*DEV,CAL):
            s=signals(ast,scenes[n]);m=metric(expected_ledger(scenes[n],s),scenes[n]);need(o["metrics"][n]==m);mets.append(m)
        need(o["ranking"]==rank_metrics(mets[:2],mets[2]))
    nom=select(outs);need(nom==r["nominations"])
    validate_panel(r["panel"],nom)
    for x in r["panel"]:need(x["rows"]==scenes[x["scene"]])
    need(r["cash"]=={n:metric(expected_ledger(scenes[n],[None]*5+[False]*115),scenes[n]) for n in (*DEV,CAL)})
    return True
def verify_native(spec,r):
    need(r["status"] in ("NATIVE_TYPED_COMPLETE","NATIVE_TYPED_HOLD","NATIVE_TYPED_NO_NOMINEES") and r["real_orders"]==0 and r["real_market_data"] is False and r["no_frozen_oos_read"] is True)
    cases=r["cases"];need(len(cases)==len(spec.panel))
    for x,o in zip(spec.panel,cases):
        need(o["case_id"]==x["case_id"])
        if o["status"]=="HOLD_NATIVE_EXCEPTION":need(type(o["reason"]) is str);continue
        raw=o["actual_native"]
        need(all(raw.get(k)==x[k] for k in ("case_id","candidate","scene","rows_sha","signal_sha")))
        if raw["status"]!="PASS_SCOPED":need(o["status"]=="HOLD_NATIVE_REPORTED");continue
        oracle=N.expected(100000,2,"proportional",x["rows"],x["signals"]);need(raw["oracle"]==oracle)
        actual=dict(raw["rows"]);actual["reveals"]=[tuple(v) for v in actual["reveals"]];actual["events"]=[tuple(v) for v in actual["events"]]
        need(N.verify(actual,oracle,x["rows"],x["signals"])==raw["metrics"])
        diff=[{"row":i,"fast":f,"native_oracle":z} for i,(f,z) in enumerate(zip(x["fast_ledger"],ledger14(oracle))) if f!=z]
        need(o["mismatches"]==diff and o["status"]==("HOLD_DIFFERENTIAL" if diff else "PASS_MATCHED"))
    expected="NATIVE_TYPED_NO_NOMINEES" if not cases else "NATIVE_TYPED_COMPLETE" if all(c["status"]=="PASS_MATCHED" for c in cases) else "NATIVE_TYPED_HOLD"
    return r["status"]==expected
def wrap(spec,result):
    return {"status":"COMPLETED_FIXED_TYPED_RANK_"+("PREPARE" if spec.role=="prepare" else "NATIVE"),**spec.plan(),"result":result,"result_sha256":digest(result)}
def valid_result(spec,r):
    try:return verify_prepare(spec,r) if spec.role=="prepare" else verify_native(spec,r)
    except (ValueError,TypeError,KeyError,OSError,RecursionError,OverflowError,AttributeError):return False
def verified_receipt(spec,receipt):
    try:
        pin();r=receipt["result"]
        if r.get("status")=="HOLD_TYPED_RESULT_VALIDATION":
            ok=(set(r)=={"status","reason","observed_result","real_orders"} and r["reason"]=="INDEPENDENT_RESULT_VALIDATION_REFUSED" and
                r["real_orders"]==0 and type(r["observed_result"]) is dict and r["observed_result"].get("status")!="HOLD_TYPED_RESULT_VALIDATION" and
                not valid_result(spec,r["observed_result"]))
        else:ok=valid_result(spec,r)
        return ok and canonical(receipt)==canonical(wrap(spec,r))
    except (ValueError,TypeError,KeyError,OSError,RecursionError,OverflowError,AttributeError):return False
def run(spec):
    pin();need(dependency(spec) is None,"TYPED_RANK_DEPENDENCY")
    from . import typed_rank_compute as C
    r=C.prepare(spec) if spec.role=="prepare" else C.native(spec)
    if not valid_result(spec,r):r={"status":"HOLD_TYPED_RESULT_VALIDATION","reason":"INDEPENDENT_RESULT_VALIDATION_REFUSED","observed_result":r,"real_orders":0}
    out=wrap(spec,r);need(verified_receipt(spec,out),"TYPED_RANK_RECEIPT_ORACLE");return out
