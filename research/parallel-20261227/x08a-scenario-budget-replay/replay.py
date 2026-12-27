"""X08a logical scenario-budget replay, previously exposed synthetic X06F summaries."""
import argparse,base64,gzip,hashlib,json,random,re
from fractions import Fraction as Q
from pathlib import Path
PROTOCOL="ae98c3e8286db46fca23fc98c36d7e8c8b788be524c4f24b4dd8ed961f572183"
PARTS=((80000,"817ebd9cc6ac8a330f2901fb4e3faeaaf38f3bed7e4bf20f6ab5431fed1d2923"),(57924,"0693b065d67d1f7f4c4ddd13760965437a4dd9f955f2d4c5a1744f177859b6cc"))
GZIP="43d57361e62212c4c4e0f8cdd93e858da0c1a72f9e97d1b7f933f36aee9645d8"
RAW="4f28954e1b741f9eb8430168d9653f07f7709ccebb3fac34f12bb4ad51803495"
ARMS=("MEMORYLESS","LATCH","EXPIRING");SEEDS=list(range(202612278000,202612278016))
class Hold(Exception):pass
def need(o,m):
    if not o:raise Hold(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x):return sha(enc(x))
def pin(p,h,n=None):
    need(p.is_file() and not p.is_symlink(),"FILE");b=p.read_bytes()
    need(sha(b)==h and (n is None or len(b)==n),"PIN");return b
def load(paths):
    parts=[pin(p,h,n) for p,(n,h) in zip(paths,PARTS)]
    need(len(parts)==2,"PARTS")
    z=base64.b64decode(b"".join(parts),validate=True);need(len(z)==103441 and sha(z)==GZIP,"GZIP")
    raw=gzip.decompress(z);need(len(raw)==1055640 and sha(raw)==RAW,"RAW")
    return json.loads(raw)
def stats(rows):
    ret=[Q(z["return"]) for z in rows]
    return {"mean":str(sum(ret,Q(0))/len(ret)),"worst":str(min(ret)),"max_dd":str(max(Q(z["dd"]) for z in rows)),"orders":sum(z["orders"] for z in rows),"fees8":sum(z["fee8"] for z in rows),"fills":sum(z["fills"] for z in rows),"zero_fills":sum(z["zero_fills"] for z in rows),"partials":sum(z["partial"] for z in rows),"residual_paths":sum(z["residual_lot"]!=0 for z in rows)}
def disposition(s):
    return "RISK_FAIL" if Q(s["max_dd"])>Q(1,50) else ("NONPOSITIVE" if Q(s["mean"])<=0 else "ELIGIBLE")
def rank(k,s):
    return (Q(s["max_dd"])>Q(1,50),-Q(s["mean"]),Q(s["max_dd"]),s["orders"],k)
def winner(rows):
    ids=[k for k,s in rows.items() if disposition(s)=="ELIGIBLE"]
    return min(ids,key=lambda k:rank(k,rows[k])) if ids else None
def valid(h):return isinstance(h,str) and re.fullmatch("[0-9a-f]{64}",h) is not None
def selector(early):
    # Only four-path summaries are supplied; no remaining-path/full-score argument.
    ids=sorted(early);ranked=sorted(ids,key=lambda k:rank(k,early[k]))
    need(len(ids)==144,"COHORT")
    top9=ranked[:9];remainder=sorted(set(ids)-set(top9))
    audit=random.Random(202612278611).sample(remainder,3)
    quota=[k for a in ARMS for k in [k for k in ranked if k[0]==a][:4]]
    uniform=random.Random(202612278613).sample(ids,12)
    return {"TOP12":ranked[:12],"MECHANISM_QUOTA":quota,"TOP9_AUDIT3":top9+audit,"RANDOM12":uniform},ranked
def clone_diag(rows):
    groups={}
    for k,p in rows.items():groups.setdefault(tuple(z["intent_sha"] for z in p[:4]),[]).append(k)
    details=[]
    for g,ks in sorted(groups.items()):
        if len(ks)<2:continue
        later={tuple(z["intent_sha"] for z in rows[k][4:]) for k in ks}
        details.append({"early_group_sha":digest(list(g)),"size":len(ks),"member_ids":[list(k) for k in sorted(ks)],"later_distinct_intent_vectors":len(later),"split":len(later)>1})
    return {"early_unique_intent_vectors":len(groups),"early_clone_groups":len(details),"clone_members":sum(x["size"] for x in details),"clone_groups_split_later":sum(x["split"] for x in details),"clone_details":details,"policy":"diagnostic only, no clone suppression"}
def run(obj):
    source=obj["rows"];need(set(source)==set(ARMS),"ARMS")
    rows={};old={};path_pins=[]
    for a in ARMS:
        need(len(source[a])==48,"PAIR_COUNT")
        for z in source[a]:
            pair=tuple(z["pair"]);need(len(pair)==2 and pair[0]!=pair[1] and all(valid(x) for x in pair),"PAIR")
            k=(a,*pair);need(k not in rows,"DUPLICATE_KEY");p=z["paths"]
            need([q["seed"] for q in p]==SEEDS and all(valid(q["intent_sha"]) and valid(q["ledger_sha"]) for q in p),"PATH_PINS")
            rows[k]=p;old[k]=(z["stats"],z["disposition"])
            path_pins.append({"id":list(k),"paths_sha256":digest(p)})
    need(len(rows)==144 and len({(k[1],k[2]) for k in rows})==48,"SHARED_PAIRS")
    need(all([k[1:] for k in rows if k[0]==a]==[k[1:] for k in rows if k[0]==ARMS[0]] for a in ARMS),"PAIR_ORDER")
    early={k:stats(v[:4]) for k,v in rows.items()}
    selected,ranked=selector(early)
    for ids in selected.values():need(len(ids)==len(set(ids))==12,"BUDGET")
    # Continuation sees only selected identities, original full oracle is evaluated after selections.
    continued={arm:{k:stats(rows[k]) for k in ids} for arm,ids in selected.items()}
    full={k:stats(p) for k,p in rows.items()}
    need(all(full[k]==old[k][0] and disposition(full[k])==old[k][1] for k in full),"OLD_STATS_DISPOSITION")
    eligible={k for k in full if disposition(full[k])=="ELIGIBLE"}
    counts={a:sum(k[0]==a for k in eligible) for a in ARMS};need(counts=={"MEMORYLESS":5,"LATCH":4,"EXPIRING":2},"FULL_ORACLE")
    need(all(obj["dispositions"][a]["RISK_FAIL"]==0 for a in ARMS),"ORIGINAL_RISK")
    bw=winner(full);oracle_value=Q(full[bw]["mean"]) if bw is not None else Q(0)
    result={}
    for arm,ids in selected.items():
        s=continued[arm];w=winner(s);wv=Q(s[w]["mean"]) if w is not None else Q(0)
        detail=[]
        for j,k in enumerate(ids):
            role=("TOP" if j<9 else "AUDIT") if arm=="TOP9_AUDIT3" else arm
            pi=("1" if j<9 else "1/45") if arm=="TOP9_AUDIT3" else ("1/12" if arm=="RANDOM12" else "DETERMINISTIC_SELECTED")
            detail.append({"id":list(k),"role":role,"pi":pi,"early":early[k],"early_disposition":disposition(early[k]),"full":s[k],"full_disposition":disposition(s[k])})
        captured=set(ids)&eligible
        result[arm]={"early_slots":576,"continuation_slots":144,"unique_candidate_path_slots":720,"continued_count":12,"selected_detail":detail,"early_selected_counts":{z:sum(disposition(early[k])==z for k in ids) for z in ("ELIGIBLE","NONPOSITIVE","RISK_FAIL")},"full_selected_counts":{z:sum(disposition(s[k])==z for k in ids) for z in ("ELIGIBLE","NONPOSITIVE","RISK_FAIL")},"captured":len(captured),"missed":len(eligible-captured),"miss_fraction":str(Q(len(eligible-captured),len(eligible))),"by_family":{a:{"continued":sum(k[0]==a for k in ids),"eligible_denominator":counts[a],"captured":sum(k[0]==a for k in captured),"missed":counts[a]-sum(k[0]==a for k in captured)} for a in ARMS},"winner":list(w) if w else None,"winner_mean_exact":str(wv),"cash":w is None,"full_oracle_regret_exact":str(oracle_value-wv)}
    return {"status":"COMPLETE_SCOPED_POSTHOC_LOGICAL_REPLAY","source_raw_sha256":RAW,"source_gzip_sha256":GZIP,"source_part_sha256":[h for _,h in PARTS],"path_summary_count":sum(map(len,rows.values())),"identity_count":len(rows),"source_paths_bindings_sha256":digest(path_pins),"source_path_bindings":path_pins,"full_original_stats_checks":144,"full_original_disposition_checks":144,"early_seeds":SEEDS[:4],"continuation_seeds":SEEDS[4:],"early_ranking_sha256":digest([list(k) for k in ranked]),"fixed_random_seeds":[202612278611,202612278613],"full_oracle":{"winner":list(bw) if bw else None,"mean_exact":str(oracle_value),"eligible":len(eligible),"eligible_by_family":counts,"eligible_ids":[list(k) for k in sorted(eligible)]},"policies":result,"clone_diagnostic":clone_diag(rows),"new_engines_run":0,"new_DGP":0,"new_market_data":0,"real_orders":0,"esa_granted":False,"scope":"Previously exposed purely synthetic X06F development summaries; logical query budgets only; no independent inference or real CPU savings."}
def main():
    p=argparse.ArgumentParser();p.add_argument("--protocol",type=Path,required=True);p.add_argument("--parts",nargs=2,type=Path,required=True);a=p.parse_args()
    try:
        pin(a.protocol,PROTOCOL);r=run(load(a.parts));r["protocol_sha256"]=PROTOCOL;r["source_sha256"]=sha(Path(__file__).read_bytes());print(json.dumps(r,sort_keys=True,indent=2,allow_nan=False));return 0
    except Exception as e:print(json.dumps({"status":"HOLD","reason":str(e) if isinstance(e,Hold) else type(e).__name__}));return 2
if __name__=="__main__":raise SystemExit(main())
