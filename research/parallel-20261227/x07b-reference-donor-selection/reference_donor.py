"""Fixed X07b private historical reference donor evaluator.
Worker receives only a captured 16x4x4 distance panel. No raw IO or network.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import math
import json
from .contract import canonical, digest, _fields, ContractError
from .research_experiment import ExperimentSpec, ResearchExperimentError

SCHEMA="df-fr/fixed-reference-donor-selection-spec/v0.1"
SCOPE="FIXED_EXPOSED_REFERENCE_DONOR_SELECTION_RESEARCH_ONLY"
ADAPTER="fixed_reference_donor_selection_v1"
PROTOCOL_SHA="b1e6ef84c6e9163a1a83dbd39a7d2d8670bc707debd58c83e847afb6eb7a7307"
SOURCE={"commit":"f1a36afb962731c387bb03982758ab0103063da5",
        "BTC":"06495ff8e643432e6948b7b4686ce44fc106217287dabdc1b38351d9ddec46c3",
        "ETH":"46b18f3df967405374b1f6ee8a3d11ee1b7a5b176ac9fb4342caf6bf8648f2cc",
        "reader_sha256":"e0ec5e04a9e50b87d98674a63c51b89d80bb1d8da28a06169b27a71cd34516fc"}
BUDGET={"anchors":16,"candidates_each":4,"retained_each":1,"actual_pair_comparisons":128,
        "actual_distance_values":256,"arms":["W1_ONLY","TEMPORAL_ONLY","JOINT_RANK","RANDOM_NEGATIVE"]}
ARMS=tuple(BUDGET["arms"])
KEYS=tuple((y,a) for y in range(2018,2026) for a in ("BTC","ETH"))
SEED=2026122707
TOL=1e-12

def need(ok,why):
    if not ok: raise ResearchExperimentError(why)

def module_sha():
    return sha256(Path(__file__).read_bytes()).hexdigest()

def panel_valid(p):
    need(type(p) is list and len(p)==16,"DONOR_PANEL_SHAPE")
    for row,(y,a) in zip(p,KEYS):
        need(type(row) is dict and set(row)=={"year","asset","distances"} and
             type(row["year"]) is int and row["year"]==y and row["asset"]==a,"DONOR_PANEL_ID")
        ds=row["distances"]
        need(type(ds) is list and len(ds)==4,"DONOR_CANDIDATE_COUNT")
        for d in ds:
            need(type(d) is list and len(d)==4,"DONOR_DISTANCE_SHAPE")
            for i,v in enumerate(d):
                need(type(v) in (int,float) and math.isfinite(v) and 0<=v<=(2+TOL if i%2 else 1e9),
                     "DONOR_DISTANCE_RANGE")
    return p

def base_object(panel):
    panel_valid(panel)
    return {"schema":SCHEMA,"scope":SCOPE,"adapter":ADAPTER,"branch":"B",
            "experiment_id":"X07B_REFERENCE_DONOR_SELECTION","run_id":"x07b-reference-donor-001",
            "seed":SEED,"seed_version":"sha256-first8-mod4-v1","budget_version":"x07b-fixed-16x4-v1",
            "budget_sha256":digest(BUDGET),"protocol_sha256":PROTOCOL_SHA,"implementation_sha256":module_sha(),
            "source_pins":SOURCE,"panel_sha256":digest(panel),"panel":panel}

@dataclass(frozen=True)
class DonorSpec(ExperimentSpec):
    panel_sha256:str
    panel_bytes:bytes
    @property
    def source_sha256(self):return digest(SOURCE)
    @property
    def market_id(self):return "REFERENCE.COIN_METRICS.RESEARCH_ONLY"
    def captured_panel(self):return json.loads(self.panel_bytes)
    def plan(self):
        return {"schema":"df-fr/fixed-reference-donor-selection-plan/v0.1",
                "scope":SCOPE,"adapter":ADAPTER,"branch":self.branch,"experiment_id":self.experiment_id,
                "run_id":self.run_id,"spec_sha256":self.spec_sha256,"source_sha256":self.source_sha256,
                "source_pins":SOURCE,"protocol_sha256":self.protocol_sha256,
                "implementation_sha256":self.implementation_sha256,"panel_sha256":self.panel_sha256,
                "seed":self.seed,"seed_version":self.seed_version,"budget_version":self.budget_version,
                "budget_sha256":self.budget_sha256,"market_id":self.market_id,
                "historical_data_access":True,"raw_historical_data_access":False,
                "captured_aggregate_only":True,"scientific_result":True,"qualification":"NOT_EVALUATED",
                "esa_granted":False,"real_execution_authorized":False,"real_orders":0,"new_market_requests":0}

def parse_obj(o):
    _fields(o,("schema","scope","adapter","branch","experiment_id","run_id","seed","seed_version",
               "budget_version","budget_sha256","protocol_sha256","implementation_sha256","source_pins","panel_sha256","panel"),"DONOR_SPEC_FIELDS")
    expected=base_object(o["panel"])
    need(canonical(o)==canonical(expected),"DONOR_SPEC_BINDING")
    return DonorSpec(o["experiment_id"],o["run_id"],"B",o["protocol_sha256"],o["implementation_sha256"],
                     o["seed"],o["seed_version"],o["budget_version"],o["budget_sha256"],digest(o),
                     o["panel_sha256"],canonical(o["panel"]))

def capture(panel):
    o=base_object(panel)
    parse_obj(o)
    return canonical(o)

def validate_spec(spec):
    need(isinstance(spec,DonorSpec),"DONOR_SPEC_TYPE")
    p=spec.captured_panel()
    need(spec==parse_obj(base_object(p)),"DONOR_SPEC_MISMATCH")
    return p

def ranks2(xs):
    # Twice the specified midrank: pairwise difference tolerance; no transitive merging.
    out=[]
    for i,x in enumerate(xs):
        score=2
        for j,y in enumerate(xs):
            if i==j:continue
            if x-y>TOL:score+=2
            elif abs(x-y)<=TOL:score+=1
        out.append(score)
    need(sum(out)==20,"DONOR_RANK_INVARIANT")
    return out

def ranks2_oracle(xs):
    # Independent unordered pair accounting, no call to ranks2.
    r=[2]*4
    for i in range(4):
        for j in range(i+1,4):
            delta=xs[i]-xs[j]
            if delta>TOL:r[i]+=2
            elif delta<-TOL:r[j]+=2
            else:r[i]+=1;r[j]+=1
    need(sum(r)==20,"DONOR_ORACLE_RANK_INVARIANT")
    return r

def pick_visible(visible,year,asset,rank):
    w=rank([d[0] for d in visible]);t=rank([d[1] for d in visible])
    first=lambda values:min(range(4),key=lambda i:(values[i],i))
    random_id=int.from_bytes(sha256(f"{SEED}:{year}:{asset}".encode("ascii")).digest()[:8],"big")%4
    return [first(w),first(t),first([w[i]+t[i] for i in range(4)]),random_id]

def finish(sums,wl):
    totals={a:{"mean_review_w_rank":s[0]/32,"mean_review_t_rank":s[1]/32,
               "mean_review_joint_regret":s[2]/32,"evaluated_candidates":64,"retained_candidates":16}
            for a,s in zip(ARMS,sums)}
    # Compare in doubled-rank integers: mean regret gain >=.5, each rank deterioration <=.25.
    dr=sums[0][2]-sums[2][2];dw=sums[2][0]-sums[0][0];dt=sums[2][1]-sums[0][1]
    return {"status":"SUPPORT_SCOPED_DONOR_RANK_TRANSFER" if dr>=16 and dw<=8 and dt<=8
            else "NO_SUPPORT_SCOPED_DONOR_RANK_TRANSFER",
            "anchors":16,"arms":totals,"joint_vs_w1":{"mean_joint_regret_improvement":dr/32,
            "mean_w_rank_deterioration":dw/32,"mean_temporal_rank_deterioration":dt/32,
            "wins":wl[0],"ties":wl[1],"losses":wl[2]},
            "budget":BUDGET,"review_used_for_selection":False,"public_anchor_rows":0,
            "raw_rows_exported":0,"real_orders":0,"esa_granted":False,
            "scope":"Old exposed fixed reference history, dependent anchors; no independent OOS, p-value, market or strategy efficacy.",
            "attribution":"Coin Metrics, Inc., CC BY-NC 4.0; modified dates, scaled log returns, empirical distances and aggregate ranks. No endorsement."}

def calculate(panel):
    panel_valid(panel)
    sums=[[0,0,0] for _ in ARMS];wl=[0,0,0]
    for row in panel:
        ds=row["distances"]
        # Selection receives ONLY visible entries, not review entries.
        selected=pick_visible([d[:2] for d in ds],row["year"],row["asset"],ranks2)
        w=ranks2([d[2] for d in ds]); t=ranks2([d[3] for d in ds])
        best=min(w[i]+t[i] for i in range(4))
        regrets=[]
        for j,i in enumerate(selected):
            reg=w[i]+t[i]-best
            need(reg>=0,"DONOR_NEGATIVE_REGRET")
            regrets.append(reg)
            sums[j][0]+=w[i];sums[j][1]+=t[i];sums[j][2]+=reg
        wl[0 if regrets[2]<regrets[0] else 1 if regrets[2]==regrets[0] else 2]+=1
    return finish(sums,wl)

def independent_check(panel,result):
    # Different rank algorithm and arm selection reduction, finite arithmetic only.
    sums=[[0,0,0] for _ in ARMS];wl=[0,0,0]
    for row in panel_valid(panel):
        ds=row["distances"]
        vW=ranks2_oracle([d[0] for d in ds]);vT=ranks2_oracle([d[1] for d in ds])
        chosen=[sorted(range(4),key=lambda i:(vW[i],i))[0],
                sorted(range(4),key=lambda i:(vT[i],i))[0],
                sorted(range(4),key=lambda i:(vW[i]+vT[i],i))[0],
                int(sha256(f"{SEED}:{row['year']}:{row['asset']}".encode("ascii")).hexdigest()[:16],16)%4]
        w=ranks2_oracle([d[2] for d in ds]);t=ranks2_oracle([d[3] for d in ds])
        r=[w[i]+t[i] for i in range(4)];m=sorted(r)[0]
        for arm,index in enumerate(chosen):
            sums[arm][0]+=w[index];sums[arm][1]+=t[index];sums[arm][2]+=r[index]-m
        wl[0 if r[chosen[2]]<r[chosen[0]] else 1 if r[chosen[2]]==r[chosen[0]] else 2]+=1
    return canonical(result)==canonical(finish(sums,wl))

def wrap(spec,result):
    return {"status":"COMPLETED_FIXED_EXPOSED_REFERENCE_DONOR_EXPERIMENT",
            **spec.plan(),"result":result,"result_sha256":digest(result)}

def run(spec):
    panel=validate_spec(spec)
    result=calculate(panel)
    need(independent_check(panel,result),"DONOR_RESULT_ORACLE")
    validate_spec(spec)
    return wrap(spec,result)

def verified_receipt(spec,receipt):
    try:
        panel=validate_spec(spec)
        result=receipt["result"]
        return independent_check(panel,result) and canonical(receipt)==canonical(wrap(spec,result))
    except (ValueError,KeyError,TypeError,OSError,OverflowError,RecursionError):
        return False
