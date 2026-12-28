"""X06c fixed pure synthetic active mechanism probes. No IO of data or network."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import itertools, math, random, statistics, json
from .contract import canonical,digest,_fields
from .research_experiment import ExperimentSpec,ResearchExperimentError

SCHEMA="df-fr/fixed-active-mechanism-probe-spec/v0.1"
SCOPE="FIXED_SYNTHETIC_ACTIVE_MECHANISM_PROBE_RESEARCH_ONLY"
ADAPTER="fixed_active_mechanism_probe_v1"
PROTOCOL_SHA="e92eda0f4ead7bab48d1c83027c706452b670102b31ed9d1c1db2c15f61292c0"
SEED=2026122708
N=64; B=12; T=256
WORLD={
 "ALIGNED":((.7,.2,.1),(.7,.2,.1),(.2,.7,.1)),
 "MISMATCH":((.2,.7,.1),(.7,.2,.1),(.2,.7,.1)),
 "COMMON_ONLY":((0.,0.,1.),(0.,0.,1.),(.7,.2,.1)),
 "NULL":((.7,.2,.1),(.7,.2,.1),(.2,.7,.1))}
ARMS=("UNIFORM","MAX_ENTROPY","TARGET_AWARE","REVERSED_SUPPORT")
GRID=tuple(itertools.product(range(-2,3),repeat=3))
REGION=tuple(0 if x[1]==2 else 1 if x[1]==-2 else 2 for x in GRID)
BUDGET={"worlds":list(WORLD),"replicas_each":N,"arms":list(ARMS),"queries_per_arm":B,
        "audit_points_per_arm":T,"deterministic_candidates":9,"null_candidates":1,
        "total_query_labels":12288,"total_audit_predictions":262144}
# Explicit X06a-compatible typed Bool mathematical subset; no eval/compile.
N_TERMS=("body","delta1","delta5","0","1","-1")
def need(ok,why):
    if not ok:raise ResearchExperimentError(why)
def term(s):return ["term","n",s]
def compare(op,l,r):return [op,term(l),term(r)]
BASE=compare("gt","body","0")
GATES=[["and",compare(op,"delta1",c),compare(op2,"delta5","0")]
       for op,c in (("gt","1"),("lt","-1")) for op2 in ("gt","lt")]
CANDIDATES=[BASE]+[x for g in GATES for x in (["or",BASE,g],["and",BASE,["not",g]])]
def validate(x,t="b",depth=0):
    need(type(x) is list and bool(x) and depth<=4,"PROBE_AST_DEPTH")
    if x[0]=="term":
        need(len(x)==3 and x[1]=="n" and t=="n" and x[2] in N_TERMS,"PROBE_AST_TERM")
        return 1
    p={"gt":("n","n"),"lt":("n","n"),"and":("b","b"),"or":("b","b"),"not":("b",)}
    need(t=="b" and x[0] in p and len(x)==len(p[x[0]])+1,"PROBE_AST_TYPE")
    n=1+sum(validate(y,ty,depth+1) for y,ty in zip(x[1:],p[x[0]]))
    need(n<=31,"PROBE_AST_SIZE")
    return n
def interpret(x,g):
    op=x[0]
    if op=="term":return g[("body","delta1","delta5").index(x[2])] if x[2] in ("body","delta1","delta5") else int(x[2])
    a=[interpret(y,g) for y in x[1:]]
    if op=="gt":return a[0]>a[1]
    if op=="lt":return a[0]<a[1]
    if op=="and":return a[0] and a[1]
    if op=="or":return a[0] or a[1]
    if op=="not":return not a[0]
    raise ResearchExperimentError("PROBE_AST_OPERATOR")
def geometry():
    for x in CANDIDATES:validate(x)
    table=[tuple(interpret(x,g) for g in GRID) for x in CANDIDATES]
    need(len(set(table))==9 and all(type(v) is bool for x in table for v in x),"PROBE_TRUE_DISTINCT")
    need(all(x[i]==table[0][i] for x in table for i in range(125) if REGION[i]==2),"PROBE_COMMON_CLONE")
    prob=tuple(tuple(.8 if table[h][i] else .2 for h in range(9))+(.5,) for i in range(125))
    signatures=tuple(sorted(set(prob)))
    ids=tuple(signatures.index(p) for p in prob)
    return signatures,ids
def weights(region_mass,ids,L):
    size=(25,25,75)
    w=[0.]*L
    for i,k in enumerate(ids):w[k]+=region_mass[REGION[i]]/size[REGION[i]]
    need(abs(math.fsum(w)-1)<1e-12,"PROBE_WEIGHT_MASS")
    return w
def dot(a,b):return math.fsum(x*y for x,y in zip(a,b))
def update(post,p,y):
    r=[v*(q if y else 1-q) for v,q in zip(post,p)]
    s=math.fsum(r);need(s>0,"PROBE_POSTERIOR_ZERO")
    r=[v/s for v in r]
    need(abs(math.fsum(r)-1)<1e-12 and all(v>=0 and math.isfinite(v) for v in r),"PROBE_POSTERIOR")
    return r
def score_panel(post,sigs,w1,w2):
    means=[dot(post,s) for s in sigs]
    vars=[q*(1-q) for q in means]
    centered=[tuple(v-m for v in s) for s,m in zip(sigs,means)]
    # Covariance for every signature pair, including exhausted signatures.
    cov=[[math.fsum(post[h]*x[h]*y[h] for h in range(10)) for y in centered] for x in centered]
    gains1=[];gains2=[]
    for q,var in enumerate(vars):
        sq=[cov[x][q]**2/var for x in range(len(sigs))]
        gains1.append(dot(w1,sq));gains2.append(dot(w2,sq))
    return vars,gains1,gains2
def explicit_gain(post,sigs,w,q):
    # Independent law-of-total-variance control, not used by primary selection.
    def integrated_var(p):
        return math.fsum(a*(dot(p,[v*v for v in x])-dot(p,x)**2) for a,x in zip(w,sigs))
    mu=dot(post,sigs[q])
    return integrated_var(post)-mu*integrated_var(update(post,sigs[q],1))-(1-mu)*integrated_var(update(post,sigs[q],0))
def rng(world,rep,channel):
    k=f"{SEED}:{world}:{rep}:{channel}".encode("ascii")
    return random.Random(int.from_bytes(sha256(k).digest(),"big"))
def query_run(arm,sigs,ids,w1,w2,labels,permutations):
    post=[.1]*10;seen=set();used_signatures=set();counts=[0,0,0]
    for perm in permutations:
        scores=score_panel(post,sigs,w1,w2)
        available=[i for i in perm if i not in seen]
        need(bool(available),"PROBE_QUERY_EXHAUSTED")
        if arm==0:q=available[0]
        else:
            panel=scores[arm-1];m=max(panel[ids[i]] for i in available)
            q=next(i for i in available if m-panel[ids[i]]<=1e-14)
        need(q not in seen,"PROBE_DUPLICATE_QUERY")
        seen.add(q);used_signatures.add(ids[q]);counts[REGION[q]]+=1
        # Access only the selected query label. Neither audit nor hidden ID provided.
        post=update(post,sigs[ids[q]],labels[q])
    need(len(seen)==B and sum(counts)==B,"PROBE_BUDGET")
    return post,counts,len(used_signatures)
def audit_row(post,counts,n_sigs,sigs,ids,audit,truth,mass):
    p=[dot(post,s) for s in sigs]
    common=[];rare=[]
    for i,y in audit:
        loss=(p[ids[i]]-y)**2
        (common if REGION[i]==2 else rare).append(loss)
    expected=math.fsum(mass[REGION[i]]/(25,25,75)[REGION[i]]*
                       (sigs[ids[i]][truth]*(1-p[ids[i]])**2+
                        (1-sigs[ids[i]][truth])*p[ids[i]]**2) for i in range(125))
    # [Brier sum, expected Brier, common n/sum, rare n/sum, query P/N/common, signature count, MAP match]
    return [math.fsum(common)+math.fsum(rare),expected,len(common),math.fsum(common),len(rare),math.fsum(rare),
            *counts,n_sigs,int(max(range(10),key=lambda h:(post[h],-h))==truth)]
def close(a,b):return abs(a-b)<=1e-10
def summarize(rows):
    out={}
    for w in WORLD:
        a=rows[w];summary={}
        for j,arm in enumerate(ARMS):
            rs=[z[j] for z in a];cn=sum(z[2] for z in rs);rn=sum(z[4] for z in rs)
            summary[arm]={"mean_audit_brier":math.fsum(z[0] for z in rs)/(N*T),
                          "mean_exact_expected_brier":math.fsum(z[1] for z in rs)/N,
                          "common_audit_count":cn,"common_brier":math.fsum(z[3] for z in rs)/cn if cn else None,
                          "rare_audit_count":rn,"rare_brier":math.fsum(z[5] for z in rs)/rn if rn else None,
                          "query_regions":[sum(z[i] for z in rs) for i in (6,7,8)],
                          "mean_distinct_query_signatures":math.fsum(z[9] for z in rs)/N,
                          "MAP_matches":sum(z[10] for z in rs)}
        def contrast(j):
            d=[(z[0][0]-z[j][0])/T for z in a]
            m=statistics.mean(d);se=statistics.stdev(d)/math.sqrt(N)
            return {"mean_improvement":m,"standard_error":se,"paired_95_approx":[m-1.998340542*se,m+1.998340542*se]}
        out[w]={"arms":summary,"versus_uniform":{ARMS[j]:contrast(j) for j in (1,2,3)}}
    primary=out["ALIGNED"]["versus_uniform"]["TARGET_AWARE"]
    L=len(geometry()[0])
    rounds=4*N*4*B
    return {"status":"SUPPORT_SCOPED_ACTIVE_PROBE" if primary["paired_95_approx"][0]>=.01 else "NO_SUPPORT_SCOPED_ACTIVE_PROBE",
            "worlds":out,"budget":BUDGET,"signature_count":L,"candidate_truth_distinct":9,
            "common_clone_points":75,"all_signature_scores_per_round":3*L,
            "score_rounds":rounds,"signature_score_evaluations":rounds*3*L,
            "covariance_cells":rounds*L*L,"posterior_hypothesis_terms_in_covariance":rounds*L*L*10,
            "candidate_truth_values":9*125,"constant_half_brier":.25,"raw_rows_exported":0,"real_orders":0,
            "esa_granted":False,"scope":"Synthetic mechanism-probe evidence only; no real data, strategy efficacy, qualification or financial inference."}
def calculate():
    sigs,ids=geometry();L=len(sigs);rows={}
    for world,(mass,m1,m2) in WORLD.items():
        w1=weights(m1,ids,L);w2=weights(m2,ids,L);rs=[]
        for rep in range(N):
            truth=9 if world=="NULL" else rng(world,rep,"truth").randrange(9)
            qr=rng(world,rep,"query_labels")
            labels=[int(qr.random()<sigs[ids[i]][truth]) for i in range(125)]
            ax=rng(world,rep,"audit_x");ay=rng(world,rep,"audit_labels")
            groups=[[i for i in range(125) if REGION[i]==v] for v in range(3)]
            audit=[]
            for _ in range(T):
                u=ax.random();k=0 if u<mass[0] else 1 if u<mass[0]+mass[1] else 2
                i=ax.choice(groups[k]);audit.append((i,int(ay.random()<sigs[ids[i]][truth])))
            tr=rng(world,rep,"per_round_ties")
            permutations=[tr.sample(range(125),125) for _ in range(B)]
            row=[]
            for arm in range(4):
                post,counts,ns=query_run(arm,sigs,ids,w1,w2,labels,permutations)
                row.append(audit_row(post,counts,ns,sigs,ids,audit,truth,mass))
            rs.append(row)
        rows[world]=rs
    return {"summary":summarize(rows),"replica_rows":rows}
def check_result(result):
    try:
        need(type(result) is dict and set(result)=={"summary","replica_rows"},"PROBE_RESULT_FIELDS")
        rows=result["replica_rows"];need(set(rows)==set(WORLD),"PROBE_RESULT_WORLD")
        L=len(geometry()[0])
        for w in WORLD:
            need(len(rows[w])==N,"PROBE_REPLICA_COUNT")
            for rr in rows[w]:
                need(len(rr)==4,"PROBE_ARM_COUNT")
                for z in rr:
                    need(len(z)==11 and all(type(v) in (int,float) and math.isfinite(v) for v in z),"PROBE_ROW_FIELDS")
                    need(all(type(z[i]) is int for i in (2,4,6,7,8,9,10)),"PROBE_ROW_INTEGER")
                    need(z[2]>=0 and z[4]>=0 and z[2]+z[4]==T and z[2]==rr[0][2] and z[4]==rr[0][4],"PROBE_AUDIT_COUNTS")
                    need(0<=z[0]<=T and 0<=z[1]<=1 and 0<=z[3]<=z[2] and 0<=z[5]<=z[4] and close(z[0],z[3]+z[5]),"PROBE_LOSS_RANGE")
                    need(min(z[6:9])>=0 and sum(z[6:9])==B and 1<=z[9]<=min(B,L) and z[10] in (0,1),"PROBE_QUERY_RANGE")
        return canonical(result["summary"])==canonical(summarize(rows))
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):return False

def file_sha():return sha256(Path(__file__).read_bytes()).hexdigest()
def base_obj():
    return {"schema":SCHEMA,"scope":SCOPE,"adapter":ADAPTER,"branch":"B",
            "experiment_id":"X06C_ACTIVE_MECHANISM_PROBE","run_id":"x06c-active-probe-001",
            "protocol_sha256":PROTOCOL_SHA,"implementation_sha256":file_sha(),"seed":SEED,
            "seed_version":"sha256-domain-random-v1","budget_version":"x06c-64x4x4x12-v1","budget_sha256":digest(BUDGET)}
@dataclass(frozen=True)
class ProbeSpec(ExperimentSpec):
    @property
    def market_id(self):return "SYNTHETIC.ACTIVE_MECHANISM_PROBE_RESEARCH_ONLY"
    def plan(self):
        return {**super().plan(),"schema":"df-fr/fixed-active-mechanism-probe-plan/v0.1","scope":SCOPE,
                "adapter":ADAPTER,"scientific_result":True,"historical_data_access":False}
def parse_obj(o):
    _fields(o,tuple(base_obj()),"PROBE_SPEC_FIELDS")
    need(canonical(o)==canonical(base_obj()),"PROBE_SPEC_PIN")
    return ProbeSpec(o["experiment_id"],o["run_id"],"B",o["protocol_sha256"],o["implementation_sha256"],o["seed"],
                     o["seed_version"],o["budget_version"],o["budget_sha256"],digest(o))
def capture():
    o=base_obj();parse_obj(o);return canonical(o)
def wrap(spec,result):
    return {"status":"COMPLETED_FIXED_SYNTHETIC_ACTIVE_MECHANISM_PROBE",**spec.plan(),"result":result,"result_sha256":digest(result)}
def run(spec):
    need(spec==parse_obj(base_obj()),"PROBE_SPEC_MISMATCH")
    result=calculate()
    need(check_result(result),"PROBE_RESULT_CONTRACT")
    return wrap(spec,result)
def verified_receipt(spec,receipt):
    try:
        return spec==parse_obj(base_obj()) and check_result(receipt["result"]) and canonical(receipt)==canonical(wrap(spec,receipt["result"]))
    except (ValueError,TypeError,KeyError,OSError,OverflowError,RecursionError):return False
