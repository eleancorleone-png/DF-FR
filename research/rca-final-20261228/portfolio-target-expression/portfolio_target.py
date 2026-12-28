"""Bounded declarative portfolio targets -> existing Faber step kernel.
Artificial fixed returns only; no data input, model, signals or real execution.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import json,math,re
from .contract import canonical,digest,_fields,_id,LIMIT_BYTES
from .research_experiment import ExperimentSpec,ResearchExperimentError
SCHEMA="df-fr/synthetic-portfolio-target-expression/v0.1"
SCOPE="SYNTHETIC_PORTFOLIO_TARGET_EXPRESSION_RESEARCH_ONLY"
ADAPTER="bounded_portfolio_target_expression_v1"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
CLOCK="SYNTHETIC_TARGET_FIXED_BEFORE_FOLLOWING_MONTH_RETURN"
BUDGET={"sleeves":3,"periods":3,"fee_bp_per_l1_including_cash":10}
MONTHS=(202001,202002,202003)
KNOWN=(201912,202001,202002)
SLEEVES=("SYNTHETIC.RISK_A","SYNTHETIC.RISK_B","SYNTHETIC.CASH_ZERO")
def fixture():
    return {"clock":CLOCK,"months":list(MONTHS),"known":list(KNOWN),"sleeves":list(SLEEVES),
            "ticks":[[1000,-1000,0],[-500,300,0],[200,400,0]],"unit":"SIMPLE_RETURN_1E4"}
def profile(mixed):
    # two predeclared profiles, no outcome-driven selection
    return {"policy":"DECLARED_RISK_WEIGHTS_RESIDUAL_CASH_V1","cadence":"MONTHLY",
            "targets":[{"month":m,"known":k,"risk_weights":(["1/2","1/4"] if mixed and i==0 else ["0/1","0/1"])}
                       for i,(m,k) in enumerate(zip(MONTHS,KNOWN))]}
def need(ok,msg):
    if not ok:raise ResearchExperimentError(msg)
def pin():
    p=Path(__file__).resolve().with_name("faber_kernel.py")
    need(p.is_file() and not p.is_symlink() and sha256(p.read_bytes()).hexdigest()==KERNEL_SHA,"PORTFOLIO_KERNEL_PIN")
def module_sha():return sha256(Path(__file__).read_bytes()).hexdigest()
def q(x):
    need(type(x) is str and re.fullmatch(r"(0|[1-9]\d?)/([1-9]\d?)",x) is not None,"PORTFOLIO_RATIONAL")
    a,b=map(int,x.split("/"));v=F(a,b)
    need(b<=16 and 0<=v<=1 and x==f"{v.numerator}/{v.denominator}","PORTFOLIO_WEIGHT")
    return v
def expression(x):
    _fields(x,("policy","cadence","targets"),"PORTFOLIO_EXPRESSION_FIELDS")
    need(x["policy"]=="DECLARED_RISK_WEIGHTS_RESIDUAL_CASH_V1" and x["cadence"]=="MONTHLY","PORTFOLIO_POLICY")
    need(type(x["targets"]) is list and len(x["targets"])==3,"PORTFOLIO_TARGET_COUNT")
    for row,m,k in zip(x["targets"],MONTHS,KNOWN):
        _fields(row,("month","known","risk_weights"),"PORTFOLIO_TARGET_FIELDS")
        need(type(row["month"]) is int and row["month"]==m and type(row["known"]) is int and row["known"]==k and k<m,"PORTFOLIO_CLOCK")
        w=row["risk_weights"];need(type(w) is list and len(w)==2,"PORTFOLIO_DIMENSION")
        need(q(w[0])+q(w[1])<=1,"PORTFOLIO_SIMPLEX")
    return x
def base_object(exp,run_id):
    pin();exp=expression(exp);_id(run_id,"PORTFOLIO_RUN_ID");f=fixture()
    protocol=digest({"schema":SCHEMA,"clock":CLOCK,"budget":BUDGET,"kernel_sha256":KERNEL_SHA,"fixture_sha256":digest(f)})
    return {"schema":SCHEMA,"branch":"B","scope":SCOPE,"adapter":ADAPTER,"experiment_id":"PORTFOLIO_EXPRESSION_FIXTURE",
            "run_id":run_id,"protocol_sha256":protocol,"implementation_sha256":module_sha(),"budget_sha256":digest(BUDGET),
            "expression":exp,"expression_sha256":digest(exp),"fixture_sha256":digest(f),"kernel_sha256":KERNEL_SHA}
@dataclass(frozen=True)
class PortfolioSpec(ExperimentSpec):
    expression_bytes:bytes
    fixture_sha256:str
    @property
    def source_sha256(self):return self.fixture_sha256
    @property
    def market_id(self):return "SYNTHETIC.PORTFOLIO_TARGET_ONLY"
    def expression(self):return json.loads(self.expression_bytes)
    def plan(self):
        return {**super().plan(),"schema":"df-fr/synthetic-portfolio-target-plan/v0.1","scope":SCOPE,"adapter":ADAPTER,
                "expression":self.expression(),"expression_sha256":digest(self.expression()),"fixture_sha256":self.fixture_sha256,
                "kernel_sha256":KERNEL_SHA,"clock":CLOCK,"decision_eligible":False,"formal_acceptance":"NOT_ESTABLISHED"}
def parse_obj(o):
    _fields(o,("schema","branch","scope","adapter","experiment_id","run_id","protocol_sha256","implementation_sha256","budget_sha256","expression","expression_sha256","fixture_sha256","kernel_sha256"),"PORTFOLIO_SPEC_FIELDS")
    need(canonical(o)==canonical(base_object(o["expression"],o["run_id"])),"PORTFOLIO_SPEC_BINDING")
    return PortfolioSpec(o["experiment_id"],o["run_id"],"B",o["protocol_sha256"],o["implementation_sha256"],0,"NONE_DETERMINISTIC","PORTFOLIO_FIXTURE_V1",o["budget_sha256"],digest(o),canonical(o["expression"]),o["fixture_sha256"])
def capture(exp,run_id):
    raw=canonical(base_object(exp,run_id));need(len(raw)<=LIMIT_BYTES,"PORTFOLIO_SPEC_LIMIT");parse_obj(json.loads(raw));return raw
def validate(spec):
    need(type(spec) is PortfolioSpec and spec==parse_obj(base_object(spec.expression(),spec.run_id)),"PORTFOLIO_SPEC_TYPE")
def targets(exp):
    """Pure target production sees no returns: risky weights plus residual cash."""
    return [[a,b,1-a-b] for a,b in ([q(v) for v in row["risk_weights"]] for row in expression(exp)["targets"])]
def expected(exp):
    """Independent Fraction ledger, no mature kernel import or float path."""
    x=expression(exp);f=fixture();prev=[F(0),F(0),F(1)];wealth=F(1);ans=[]
    for i,(r,returns) in enumerate(zip(x["targets"],f["ticks"])):
        a,b=[F(v) for v in r["risk_weights"]];w=[a,b,1-a-b];rr=[F(v,10000) for v in returns]
        gross=sum(w[j]*rr[j] for j in range(3))
        turn=sum(abs(w[j]-prev[j]) for j in range(3))
        net=(1-F(1,1000)*turn)*(1+gross)-1
        drift=[w[j]*(1+rr[j])/(1+gross) for j in range(3)]
        wealth*=1+net
        ans.append({"month":r["month"],"known":r["known"],"target":[str(a) for a in w],"gross":str(gross),
                    "l1_including_cash":str(turn),"fee_rate":str(F(1,1000)*turn),"net":str(net),"drift":[str(a) for a in drift],"wealth":str(wealth)})
        prev=drift
    return ans
def actual(spec):
    validate(spec)
    from .faber_kernel import step
    f=fixture();x=spec.expression();ws=targets(x);prev=[0.,0.,1.];wealth=1.;ans=[]
    # Target producer never receives fixture returns. No first=True override:
    # initial capital is 100% synthetic cash; L1 explicitly includes cash.
    for i,(m,w,ticks) in enumerate(zip(f["months"],ws,f["ticks"])):
        w=list(map(float,w));rr=[v/10000 for v in ticks]
        need(len(w)==len(prev)==len(rr)==3 and rr[2]==0.,"PORTFOLIO_DIMENSION")
        gross=sum(a*b for a,b in zip(w,rr));net,turn,drift=step(w,prev,rr,.001,False)
        wealth*=1+net
        ans.append({"month":m,"known":f["known"][i],"target":w,"gross":gross,"l1_including_cash":turn,
                    "fee_rate":.001*turn,"net":net,"drift":drift,"wealth":wealth})
        prev=drift
    return {"status":"COMPLETED_SYNTHETIC_PORTFOLIO_TARGET_EXPRESSION","rows":ans,"cost_scope":"L1_INCLUDES_CASH_NOT_ACTUAL_FEE",
            "real_orders":0,"scientific_result":False}
def valid_result(spec,r):
    try:
        validate(spec);_fields(r,("status","rows","cost_scope","real_orders","scientific_result"),"PORTFOLIO_RESULT_FIELDS")
        need(r["status"]=="COMPLETED_SYNTHETIC_PORTFOLIO_TARGET_EXPRESSION" and r["cost_scope"]=="L1_INCLUDES_CASH_NOT_ACTUAL_FEE" and type(r["real_orders"]) is int and r["real_orders"]==0 and r["scientific_result"] is False,"PORTFOLIO_RESULT_SCOPE")
        oracle=expected(spec.expression());need(type(r["rows"]) is list and len(r["rows"])==3,"PORTFOLIO_ROW_COUNT")
        def close(a,b):return type(a) in (float,int) and math.isfinite(a) and abs(a-float(F(b)))<1e-12
        for a,b in zip(r["rows"],oracle):
            need(set(a)==set(b),"PORTFOLIO_ROW_FIELDS")
            for k in ("month","known"):need(type(a[k]) is int and a[k]==b[k],"PORTFOLIO_CLOCK")
            for k in ("gross","l1_including_cash","fee_rate","net","wealth"):need(close(a[k],b[k]),"PORTFOLIO_ORACLE")
            for k in ("target","drift"):need(type(a[k]) is list and len(a[k])==3 and all(close(v,w) for v,w in zip(a[k],b[k])),"PORTFOLIO_VECTOR_ORACLE")
        return True
    except (ValueError,TypeError,KeyError,OverflowError,OSError,AttributeError,RecursionError):return False
def wrap(spec,r):return {"status":"COMPLETED_FIXED_PORTFOLIO_TARGET_RESEARCH",**spec.plan(),"result":r,"result_sha256":digest(r)}
def run(spec):
    r=actual(spec);need(valid_result(spec,r),"PORTFOLIO_ORACLE");return wrap(spec,r)
def verified_receipt(spec,r):
    try:return valid_result(spec,r["result"]) and canonical(r)==canonical(wrap(spec,r["result"]))
    except (ValueError,TypeError,KeyError,OverflowError,OSError,RecursionError):return False
