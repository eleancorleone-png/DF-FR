"""Independent public aggregate arithmetic check only, no raw access or main replay."""
from fractions import Fraction as Q
from pathlib import Path
import hashlib,json,sys
r=json.loads(Path(sys.argv[1]).read_bytes())
checks=0
def need(x):
    global checks
    if not x:raise AssertionError("aggregate invariant")
    checks+=1
S=("sum_abs_parallel_bp","sum_abs_slope_bp","sum_improvement_bp","sum_signed_parallel_bp","sum_signed_slope_bp","sum_squared_parallel_bp2","sum_squared_slope_bp2")
I=("n","slope_wins","ties","slope_losses")
def check(s):
    n=s["n"]
    need(n>=0)
    need(sum(s[k] for k in I[1:])==n)
    a,b,c=(Q(s[k]) for k in S[:3])
    need(a-b==c)
    need(a>=0 and b>=0)
    need(Q(s[S[5]])>=0 and Q(s[S[6]])>=0)
    for k,v in zip(("mae_parallel_bp","mae_slope_bp","mean_improvement_bp"),(a,b,c)):
        need(s[k] is None if not n else Q(s[k])==v/n)
def partition(total,parts):
    for k in I:need(total[k]==sum(v[k] for v in parts))
    for k in S:need(Q(total[k])==sum((Q(v[k]) for v in parts),Q(0)))
def group(g):
    for k in ("all","twist","non_twist","gap_1","gap_2plus"):check(g[k])
    s=g["all"];n=s["n"];a=g["twist"]
    partition(s,[a,g["non_twist"]]);partition(s,[g["gap_1"],g["gap_2plus"]])
    need(sum(g["calendar_gap_histogram"].values())==n)
    need(g["calendar_gap_histogram"].get("1",0)==g["gap_1"]["n"])
    need(a["n"]==g["twist_direction_2y_minus_10y_positive"]+g["twist_direction_negative"])
    need(g["twist_fraction"] is None if not n else Q(g["twist_fraction"])==Q(a["n"],n))
for n,g in r["groups"].items():
    group(g);c=g["coverage"];need(c["source_entries"]==c["complete_dates"]+c["excluded_dates"]);need(g["all"]["n"]==c["complete_dates"]-1)
for k in ("2022_before_input_change","2022_after_input_change","2022_cross_input_change","2023_2024_pooled"):group(r[k])
partition(r["groups"]["2022"]["all"],[r[k]["all"] for k in ("2022_before_input_change","2022_after_input_change","2022_cross_input_change")])
partition(r["2023_2024_pooled"]["all"],[r["groups"][y]["all"] for y in ("2023","2024")])
need(r["primary"]==("SUPPORTED_SCOPED_DESCRIPTION" if Q(r["2023_2024_pooled"]["all"]["mean_improvement_bp"])>=Q(r["material_threshold_bp"]) else "NOT_SUPPORTED_AT_MATERIAL_THRESHOLD"))
print(json.dumps({"status":"PASS_PUBLIC_AGGREGATE_ARITHMETIC","checks":checks,"aggregate_sha256":hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest(),"raw_data_read":False,"scientific_main_rerun":False,"independent_seat_review":"PENDING"},sort_keys=True))
