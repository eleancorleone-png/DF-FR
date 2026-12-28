"""F01 single sealed PIT 25bp historical engineering migration, not new science."""
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from hashlib import sha256
from fractions import Fraction as F
from decimal import Decimal as D,localcontext
import math,json,statistics as st
from .contract import canonical,digest,_fields,LIMIT_BYTES
from .research_experiment import ExperimentSpec,ResearchExperimentError
SCHEMA="df-fr/f01-fixed-pit25-transfer-spec/v0.1"
SCOPE="FIXED_EXPOSED_F01_PIT25_ENGINEERING_REPLAY_ONLY"
FIXTURE_SCOPE="SYNTHETIC_F01_PIT25_TRANSFER_FIXTURE_ONLY"
ADAPTER="f01_fixed_pit25_transfer_v1"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
CAPTURE_SHA="d6f1146f450fbf8b682e6336c167090c81f19c514a08a3ad1df161eece459960"
SOURCE={"spf_sha256":"57492debe6cb742e9456a6b930f5a798a4ade7a58ffca7d68f19a865666abf16","calendar_sha256":"b5dd7c4c4b9114e455c3cce4aa55f6d90283e10b6fd34d781e46f2533812f390","market_sha256":"fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2","targets_sha256":"f91af80d207dd04d48f28b4f6c9d9d5392f4eb3062c075a1e69beed85e78f649","prior_aggregate_sha256":"d95a963bc1ef16cc802f6a88b780d26f5480c50ec09c4529c5ebf7fca2654c40"}
PRIOR={"annual_net_log":0.06760110970213423,"annual_gross_log":0.06822520065470943,"annual_fee_log":-0.0006240909525751981,"annual_vol":0.1034933894384967,"quarter_end_dd":-0.26144042433826453,"annual_L1":0.24954712132962079,"mean_equity":0.5947876220238095,"annual_ceq_gamma3":0.057430664958376614,"terminal_wealth":6.638135140182406,"worst_quarter":-0.11408263470162072}
BUDGET={"arm":"PIT","cost_bp":25,"quarters":112,"months":336,"paths":1,"bootstrap":0}
Q0=1996*4;Q1=2023*4+3;QS=list(range(Q0,Q1+1))
CLOCK="ORIGINAL_TARGET_LOCK_BEFORE_RETURN_OPEN_RELEASE_DATE_KNOWN_VINTAGE_UNKNOWN"
def need(ok,msg):
    if not ok:raise ResearchExperimentError(msg)
def qstart(q):
    y,i=divmod(q,4);return date(y,i*3+1,1)
def pin():
    p=Path(__file__).resolve().with_name("faber_kernel.py")
    need(p.is_file() and not p.is_symlink() and sha256(p.read_bytes()).hexdigest()==KERNEL_SHA,"F01_KERNEL_PIN")
    c=p.with_name("f01_capture.py");need(c.is_file() and not c.is_symlink() and sha256(c.read_bytes()).hexdigest()==CAPTURE_SHA,"F01_CAPTURE_PIN")
def module_sha():return sha256(Path(__file__).read_bytes()).hexdigest()
def fixture():
    return {"kind":FIXTURE_SCOPE,"source":None,"target_projection_sha256":None,"rows":[
      {"quarter":Q0,"survey_quarter":Q0-1,"release":"1995-11-15","w":[.6,.4],"r":[.1,.01]},
      {"quarter":Q0+1,"survey_quarter":Q0,"release":"1996-02-15","w":[.4,.6],"r":[-.05,.02]}]}
def number(x):return type(x) in (int,float) and math.isfinite(x)
def target_row(x,q):
    _fields(x,("quarter","survey_quarter","release","w"),"F01_TARGET_FIELDS")
    need(type(x["quarter"]) is int and x["quarter"]==q and type(x["survey_quarter"]) is int and x["survey_quarter"]==q-1,"F01_TARGET_QUARTER")
    need(type(x["release"]) is str and qstart(q-1)<=date.fromisoformat(x["release"])<qstart(q),"F01_RELEASE_CLOCK")
    w=x["w"];need(type(w) is list and len(w)==2 and all(number(v) and 0<=v<=1 for v in w) and abs(sum(w)-1)<1e-12,"F01_SIMPLEX")
def project_targets(p):
    return [{k:r[k] for k in ("quarter","survey_quarter","release","w")} for r in p["rows"]]
def validate_panel(p):
    _fields(p,("kind","source","target_projection_sha256","rows"),"F01_PANEL_FIELDS")
    rows=p["rows"];need(type(rows) is list,"F01_ROWS")
    if p["kind"]==FIXTURE_SCOPE:need(p==fixture(),"F01_FIXED_FIXTURE")
    else:
        need(p["kind"]==SCOPE and p["source"]==SOURCE and len(rows)==112,"F01_PANEL_SCOPE")
        need(p["target_projection_sha256"]==digest(project_targets(p)),"F01_TARGET_PROJECTION_PIN")
    qs=QS[:2] if p["kind"]==FIXTURE_SCOPE else QS
    for q,r in zip(qs,rows):
        _fields(r,("quarter","survey_quarter","release","w","r"),"F01_ROW_FIELDS");target_row({k:r[k] for k in ("quarter","survey_quarter","release","w")},q)
        ret=r["r"];need(type(ret) is list and len(ret)==2 and all(number(v) and -1<v<=10 for v in ret),"F01_RETURNS_DOMAIN")
    return digest(p)
def base_object(p):
    pin();h=validate_panel(p);fix=p["kind"]==FIXTURE_SCOPE
    protocol=digest({"schema":SCHEMA,"source":SOURCE,"kernel":KERNEL_SHA,"capture":CAPTURE_SHA,"clock":CLOCK,"budget":BUDGET,"prior":PRIOR})
    return {"schema":SCHEMA,"scope":p["kind"],"adapter":ADAPTER,"branch":"B","experiment_id":"F01_PIT25_FIXTURE" if fix else "F01_PIT25_TRANSFER","run_id":"f01-pit25-fixture-001" if fix else "f01-pit25-transfer-001",
            "protocol_sha256":protocol,"implementation_sha256":module_sha(),"budget_sha256":digest(BUDGET),"panel_sha256":h,"panel":p}
@dataclass(frozen=True)
class F01Spec(ExperimentSpec):
    panel_bytes:bytes
    panel_sha256:str
    @property
    def fixture(self):return self.experiment_id=="F01_PIT25_FIXTURE"
    @property
    def source_sha256(self):return self.panel_sha256
    @property
    def market_id(self):return "SYNTHETIC.F01.FIXTURE" if self.fixture else "REFERENCE.FIZ.F01.PIT25.RESEARCH_ONLY"
    def panel(self):return json.loads(self.panel_bytes)
    def plan(self):
        p=self.panel()
        return {**super().plan(),"schema":"df-fr/f01-fixed-pit25-transfer-plan/v0.1","scope":p["kind"],"adapter":ADAPTER,
                "source_sha256":self.source_sha256,"panel_sha256":self.panel_sha256,"source_pins":p["source"],"target_projection_sha256":p["target_projection_sha256"],
                "kernel_sha256":KERNEL_SHA,"capture_sha256":CAPTURE_SHA,"clock":CLOCK,"historical_data_access":not self.fixture,"independent_oos":False,"decision_eligible":False,"new_scientific_result":False}
def parse_obj(o):
    _fields(o,("schema","scope","adapter","branch","experiment_id","run_id","protocol_sha256","implementation_sha256","budget_sha256","panel_sha256","panel"),"F01_SPEC_FIELDS")
    need(canonical(o)==canonical(base_object(o["panel"])),"F01_SPEC_BINDING")
    return F01Spec(o["experiment_id"],o["run_id"],"B",o["protocol_sha256"],o["implementation_sha256"],0,"NONE_FIXED","F01_PIT25_FIXED",o["budget_sha256"],digest(o),canonical(o["panel"]),o["panel_sha256"])
def capture(p):
    raw=canonical(base_object(p));need(len(raw)<=LIMIT_BYTES,"F01_SPEC_LIMIT");parse_obj(json.loads(raw));return raw
def spec_panel(s):
    need(type(s) is F01Spec and s==parse_obj(base_object(s.panel())),"F01_SPEC_TYPE");return s.panel()
def aggregate(net,gross,turn,eq,wealth,dd):
    ln=[math.log1p(v) for v in net];gln=[math.log1p(v) for v in gross]
    return {"annual_net_log":4*st.mean(ln),"annual_gross_log":4*st.mean(gln),"annual_fee_log":4*st.mean([a-b for a,b in zip(ln,gln)]),
        "annual_vol":2*st.stdev(net),"quarter_end_dd":dd,"annual_L1":4*st.mean(turn),"mean_equity":st.mean(eq),
        "annual_ceq_gamma3":4*(st.mean(net)-1.5*st.variance(net)),"terminal_wealth":wealth,"worst_quarter":min(net)}
def actual(s):
    p=spec_panel(s)
    from .faber_kernel import step
    prev=[0.,1.];wealth=peak=1.;dd=0.;net=[];gross=[];turn=[];eq=[]
    for r in p["rows"]:
        w,ret=r["w"],r["r"];need(len(prev)==len(w)==len(ret)==2,"F01_DIMENSION")
        n,t,prev=step(w,prev,ret,.0025,False);g=sum(a*b for a,b in zip(w,ret))
        net.append(n);gross.append(g);turn.append(t);eq.append(w[0]);wealth*=1+n;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
    return {"status":"COMPLETED_F01_PIT25_TRANSFER","quarters":len(p["rows"]),"metrics":aggregate(net,gross,turn,eq,wealth,dd),"new_scientific_result":False,"real_orders":0}
def oracle(p):
    """Independent exact Fraction cash, L1, drift; Decimal45 log/wealth."""
    prev=[F(0),F(1)];net=[];gross=[];turn=[];eq=[]
    with localcontext() as ctx:
        ctx.prec=45
        dec=lambda f:D(f.numerator)/D(f.denominator)
        wealth=peak=D(1);dd=D(0);ln=[];gln=[]
        for r in p["rows"]:
            w=[F(str(x)) for x in r["w"]];ret=[F(str(x)) for x in r["r"]]
            t=sum(abs(w[j]-prev[j]) for j in range(2));g=sum(w[j]*ret[j] for j in range(2));n=(1-F(25,10000)*t)*(1+g)-1
            prev=[w[j]*(1+ret[j])/(1+g) for j in range(2)]
            net.append(float(n));gross.append(float(g));turn.append(float(t));eq.append(float(w[0]));m=dec(1+n);wealth*=m;peak=max(peak,wealth);dd=min(dd,wealth/peak-1);ln.append(m.ln());gln.append(dec(1+g).ln())
        return {"annual_net_log":float(4*sum(ln)/len(ln)),"annual_gross_log":float(4*sum(gln)/len(gln)),"annual_fee_log":float(4*sum(a-b for a,b in zip(ln,gln))/len(ln)),
            "annual_vol":2*st.stdev(net),"quarter_end_dd":float(dd),"annual_L1":4*st.mean(turn),"mean_equity":st.mean(eq),
            "annual_ceq_gamma3":4*(st.mean(net)-1.5*st.variance(net)),"terminal_wealth":float(wealth),"worst_quarter":min(net)}
def metrics_equal(x,y):
    return type(x) is dict and set(x)==set(y) and all(number(x[k]) and math.isclose(x[k],y[k],rel_tol=2e-10,abs_tol=2e-11) for k in y)
def valid_result(s,r):
    try:
        p=spec_panel(s);_fields(r,("status","quarters","metrics","new_scientific_result","real_orders"),"F01_RESULT_FIELDS")
        return (r["status"]=="COMPLETED_F01_PIT25_TRANSFER" and type(r["quarters"]) is int and r["quarters"]==len(p["rows"]) and r["new_scientific_result"] is False and type(r["real_orders"]) is int and r["real_orders"]==0
                and metrics_equal(r["metrics"],oracle(p)) and (s.fixture or metrics_equal(r["metrics"],PRIOR)))
    except (ValueError,TypeError,KeyError,OSError,OverflowError,ArithmeticError,RecursionError):return False
def wrap(s,r):return {"status":"COMPLETED_F01_RESEARCH_TRANSFER_ONLY",**s.plan(),"result":r,"result_sha256":digest(r)}
def run(s):
    r=actual(s);need(valid_result(s,r),"F01_AGGREGATE_PARITY");return wrap(s,r)
def verified_receipt(s,r):
    try:return valid_result(s,r["result"]) and canonical(r)==canonical(wrap(s,r["result"]))
    except (ValueError,TypeError,KeyError,OSError,OverflowError,RecursionError):return False
