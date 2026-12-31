"""Author controls, not independent review, over fixed synthetic artifacts."""
import json,math,copy,statistics
import distribution_policy as d
p=d.plan()
m=d.read("models.json")
l=d.read("forecast-lock.json.gz",True)
r=d.read("results.json")
count=0
def ck(x):
    global count
    assert x
    count+=1
def rejects(fn,reason):
    try:fn()
    except ValueError as e:ck(str(e)==reason)
    else:raise AssertionError(reason)
ck(m["identity"]==l["identity"]==r["identity"]==d.pin_identity(p))
ck(d.h(d.ROOT/"models.json")==l["model_sha"])
ck(d.h(d.ROOT/"forecast-lock.json.gz")==r["forecast_sha"])
ck(d.h(d.ROOT/"settlement-raw.json.gz")==r["settlement_sha"])
dev=d.read("dev-raw.json.gz",True)
raw=d.read("settlement-raw.json.gz",True)
ck(d.h(d.ROOT/"dev-raw.json.gz")==m["dev_raw_sha"])
ck(len(dev)==len(raw)==len(l["paths"])==len(m["models"])==36)
mod={(v["scene"],v["path"]):v["model"] for v in m["models"]}
scenes={v["id"]:v for v in p["scenes"]}
res={(v["scene"],v["path"]):v["result"] for v in r["path_results"]}
for z in dev:
    md=mod[(z["scene"],z["path"])]
    # Reconstruct counts independently.
    ck(md["counts"]==[[sum(v["context"]==s and v["outcome"]==k for v in z["rows"]) for k in range(4)] for s in range(3)])
    ck(max(v["label_available"] for v in z["rows"])<md["cut"])
for v,w in zip(l["paths"],raw):
    k=(v["scene"],v["path"]);m1=mod[k]
    ck(k==(w["scene"],w["path"]))
    c=scenes[k[0]]["fee_per_l1_bp"]/10000.
    ck(len(v["rows"])==len(w["rows"])==p["validation_n"])
    net={a:[] for a in p["arms"]}
    for f,s in zip(v["rows"],w["rows"]):
        ct=f["feature"];ck(ct["index"]==s["index"] and ct["decision"]<s["label_available"])
        ck(m1["cut"]<ct["decision"] and "outcome" not in ct)
        a=f["probabilities"]["conditional_distribution"];b=f["probabilities"]["conditional_sign_global_severity"]
        ck(abs(sum(a[2:])-sum(b[2:]))<1e-14)
        for arm,act in f["actions"].items():
            n=s["settled"][arm]["net_bp"]
            val=((1-2*c)**2*(1+s["return_bp"]/10000.)-1)*10000 if act else 0.
            ck(abs(val-n)<1e-8)
            ck(s["settled"][arm]["turnover_l1"]==4*act)
            net[arm].append(n)
        for a,pro in f["probabilities"].items():
            ev=sum(pr*((1-2*c)**2*(1+x/10000.)-1) for pr,x in zip(pro,p["support_bp"]))
            ck(f["actions"][a]==int(ev>0))
    for arm,series in net.items():ck(abs(statistics.fmean(series)-res[k][arm]["mean_net_bp"])<1e-8)
v=l["paths"][0];f=v["rows"][0];m1=mod[(v["scene"],v["path"])]
row=f["feature"];cost=p["scenes"][0]["fee_per_l1_bp"]/10000.
rejects(lambda:d.forecast(m1,{**row,"outcome":0},cost,p["support_bp"]),"FUTURE_OUTCOME")
rejects(lambda:d.forecast(m1,{**row,"context":3},cost,p["support_bp"]),"CONTEXT")
rejects(lambda:d.forecast(m1,{**row,"feature_available":row["decision"]},cost,p["support_bp"]),"CLOCK")
rejects(lambda:d.fit([{**row,"outcome":1}],m1["cut"],1),"LABEL_NOT_MATURE")
bad=copy.deepcopy(v);bad["rows"][0]["actions"]["conditional_distribution"]^=1
rejects(lambda:d.score_path(p,p["scenes"][0],bad,m1),"LOCKED_FORECAST_OR_ACTION_CHANGED")
bad=copy.deepcopy(v);bad["model_hash"]="0"*64
rejects(lambda:d.score_path(p,p["scenes"][0],bad,m1),"MODEL_LOCK")
rejects(lambda:d.fit([dev[0]["rows"][0],dev[0]["rows"][0]],4*p["dev_n"],1),"DUPLICATE_OR_OUT_OF_ORDER")
# Algebra: same direction mass but different conditional magnitudes imply opposite actions.
A=[.18,.04,.77,.01];B=[.01,.64,.02,.33]
ck(sum(A[2:])>.5 and sum(B[2:])<.5)
ck(d.expected(A,p["support_bp"],cost)<0<d.expected(B,p["support_bp"],cost))
# Cost stress must not improve expected net on any positive gross-support outcome.
for x in p["support_bp"]:ck(d.wealth_net(1,x/10000.,.0003)[0]<d.wealth_net(1,x/10000.,cost)[0])
agg=r["aggregate"]
ck(agg["asymmetric_signal"]["conditional_distribution"]["mean_net_bp"]>0)
ck(agg["asymmetric_signal"]["conditional_sign_global_severity"]["mean_net_bp"]<0)
ck(agg["null"]["conditional_distribution"]["mean_net_bp"]<0)
ck(agg["adverse_cost"]["conditional_distribution"]["active"]==0)
print(json.dumps({"schema":"PFR01_AUTHOR_CONTROL_V1","status":"GO_SCOPED_SYNTHETIC","checks":count,"real_data_reads":0,"market_requests":0,"real_orders":0,"financial_effectiveness":"NOT_RUN","controls":["hash provenance","independent count reconstruction","causal and prelock","sign parity","scalar two-leg cost","every payoff/turnover/action","duplicate/nonmature/unknown/late/future/lock tamper negatives","asymmetry","null loss","high-cost abstention"]},sort_keys=True))
