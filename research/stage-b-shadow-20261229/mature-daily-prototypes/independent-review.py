#!/usr/bin/env python3
"""Read-only independent synthetic prototype review; no Worker, market, or full economic replay."""
import ast,hashlib,json,sqlite3,zipfile
from pathlib import Path
from fractions import Fraction as Q
ROOT=Path("/home/northstarlab/df-fr-mature-daily-prototypes-20261229-private")
BASE=Path("/home/northstarlab/df-fr-wide-shadow-synthetic-20261229-private/readside-r1/candidate")
ORIGINAL=Path("/home/northstarlab/df-fr-fkd-supertrend-daily-20261229-private/daily-reference-r2.py")
SITE=ROOT/"venv/lib/python3.12/site-packages";SRC=ROOT/"candidate/src/df_fr_runtime"
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):return sha(p.read_bytes())
def load(p):return json.loads(p.read_bytes())
def dig(x):return sha(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii"))
counts={}
def ck(cat,name,v):
 if not v:raise AssertionError(cat+":"+name)
 counts[cat]=counts.get(cat,0)+1
# Only source-code and synthetic evidence files; no frozen input, no original data.
files=[ROOT/n for n in ("task.sqlite","snapshot/snapshot.sqlite","reopened.sqlite","source-map.json","lock.json","run.py","runspec.json","task-status.json","synthetic-prototype-result.json","technical-receipt.json","worker-receipt.json","repeat-drain.json","snapshot/manifest.json","daily_signal.py","mature_daily_prototype.py","prototype-manifest.json")]
pins={str(p.relative_to(ROOT)):fsha(p) for p in files}
tr=load(ROOT/"technical-receipt.json");m=load(ROOT/"source-map.json");l=load(ROOT/"lock.json");spec=load(ROOT/"runspec.json")
ck("source","lock",l["source_map_sha256"]==pins["source-map.json"]==tr["source_map_sha256"] and l["run_sha256"]==pins["run.py"])
ck("source","no removals",set(m["base"])<=set(m["new"]))
ck("source","changes exact",set(m["changed"])=={n for n,v in m["new"].items() if m["base"].get(n)!=v})
for n,v in m["base"].items():ck("source","base",fsha(BASE/n)==v)
for n,v in m["new"].items():ck("source","candidate",fsha(ROOT/"candidate"/n)==v)
pkg={n[4:]:v for n,v in m["new"].items() if n.startswith("src/df_fr_runtime/")}
ck("source","installed count",len(pkg)==79==tr["installed_source_files"])
w,=ROOT.joinpath("dist").glob("*.whl")
ck("source","wheel pin",fsha(w)==tr["wheel_sha256"]=="c8ded6f0f05c63aa4f650ee13efdfaa7a2b80d6a879f0592c526d9c01f3b4a48")
with zipfile.ZipFile(w) as z:
 ck("source","wheel package whitelist",{n for n in z.namelist() if n.startswith("df_fr_runtime/") and not n.endswith("/")}==set(pkg))
 for n,v in pkg.items():
  ck("source","wheel member",sha(z.read(n))==v)
  ck("source","installed bytes",fsha(SITE/n)==v)
manifest=load(ROOT/"prototype-manifest.json");mh=pins["prototype-manifest.json"]
ck("source","manifest pin",fsha(SRC/"prototype-manifest.json")==mh=="c9f7d1884229d503b93e28558e3d8976dc98590e124fa4b0be56987340c25337")
ck("source","extract pin",fsha(SRC/"daily_signal.py")==pins["daily_signal.py"]=="fe7007afb2009bbe8f23dbb622d764544b55b229647ee7aab8403854458c1783")
ck("source","kernel pin",fsha(SRC/"faber_kernel.py")=="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697")
ck("source","family pin",fsha(SRC/"mature_daily_prototype.py")==pins["mature_daily_prototype.py"]==spec["implementation_sha256"])
ck("source","original code",fsha(ORIGINAL)==manifest["source"]["local_original_code_sha256"]=="184fc436fd85bec4df2f558c044f74a6bb92cc24be43b41f11bfa4ee46727314")
def fn(p):
 t=ast.parse(p.read_bytes())
 a=[x for x in t.body if isinstance(x,ast.FunctionDef) and x.name=="signal"];assert len(a)==1
 return ast.dump(a[0],include_attributes=False)
ck("source","function extraction identical",fn(ORIGINAL)==fn(ROOT/"daily_signal.py"))
ck("source","TV not venue parity","not exact Binance parity" in manifest["prototypes"][0]["definition"])
ck("source","time semantic",manifest["clock"]["signal"]=="closed day i only and prior data; signal i-2 for reference mark at open i" and manifest["clock"]["reference"]=="open-to-next-open mark, not fill")
ck("source","family pin dispatch",spec["implementation_sha256"] in (SRC/"research_experiment.py").read_text() and "DailyPrototypeSpec" in (SRC/"batch_worker.py").read_text())
ck("source","registry code refuses", "RESEARCH_EXPERIMENT_NOT_ASSET_ADMISSION" in (SRC/"registry.py").read_text())
z=load(ROOT/"synthetic-prototype-result.json");s=load(ROOT/"task-status.json");r=s["receipt"]
ck("db","status exact",s["state"]=="COMPLETED" and r["result"]==z and r["result_sha256"]==dig(z) and s["spec_sha256"]==dig(spec))
key=dig([spec["experiment_id"],spec["branch"],spec["run_id"]]);ck("db","task key",key==s["task_key"])
batch=load(ROOT/"worker-receipt.json");rep=load(ROOT/"repeat-drain.json")
ck("db","worker",batch["attempted"]==1 and batch["outcomes"]==[{"generation":1,"result_sha256":dig(z),"status":"COMMITTED","task_key":key}])
ck("db","repeat",rep["attempted"]==0 and rep["scanned"]==0 and rep["outcomes"]==[])
expected=None
for n in ("task.sqlite","snapshot/snapshot.sqlite","reopened.sqlite"):
 p=ROOT/n
 with sqlite3.connect(p.as_uri()+"?mode=ro&immutable=1",uri=True) as db:
  ck("db","integrity",db.execute("pragma integrity_check").fetchall()==[("ok",)])
  ck("db","counts",[db.execute("select count(*) from "+t).fetchone()[0] for t in ("tasks","receipts","fixture_worker_claims","research_assets")]==[1,1,1,0])
  task=db.execute("select task_key,spec_sha,payload,state from tasks").fetchone()
  rec=db.execute("select task_key,result,result_sha from receipts").fetchone()
  claim=db.execute("select task_key,generation,worker_id,claim_state from fixture_worker_claims").fetchone()
  ck("db","task",task[0]==key and task[1]==dig(spec) and json.loads(task[2])==spec and task[3]=="COMPLETED")
  ck("db","receipt",rec[0]==key and json.loads(rec[1])==r and rec[2]==dig(r))
  ck("db","claim",claim==(key,1,"mature-prototype","COMMITTED"))
  pair=(task,rec,claim)
  if expected is None:expected=pair
  else:
   ck("db","exact restoration equality",pair==expected)
   ck("db","snapshot role",db.execute("select role from fixture_snapshot_role").fetchall()==[("VERIFICATION_ONLY",)])
sm=load(ROOT/"snapshot/manifest.json")
ck("db","manifest pin",sm["sha256"]==pins["snapshot/snapshot.sqlite"] and sm["bytes"]==(ROOT/"snapshot/snapshot.sqlite").stat().st_size and sm["role"]=="VERIFICATION_ONLY")
ck("db","no formal decision",r["decision_eligible"] is False and r["real_execution_authorized"] is False and r["esa_granted"] is False and r["qualification"]=="NOT_EVALUATED" and r["historical_data_access"] is False)
ck("db","no finance claim",z["scientific_result"] is False and z["independent_financial_evidence"]=="NOT_ESTABLISHED" and z["formal_qualification"]=="NOT_EVALUATED" and z["frozen_reads"]==0 and z["new_market_requests"]==0 and z["real_orders"]==0)
ck("db","author checks specific",z["prefix_checks"]==128 and z["economic_kernel_checks"]==3840 and tr["registry_refused"] is True and tr["snapshot_reopened_equal"] is True)
# Independently reconstruct exact identities and source-linked parent identity. Not evolutionary events.
cs=z["candidates"];ck("id","counts",len(cs)==6 and len({c["candidate_id"] for c in cs})==6)
parent_map={};byid={}
for c in cs:
 d={k:v for k,v in c.items() if k!="candidate_id"}
 ck("id","canonical",dig(d)==c["candidate_id"])
 ck("id","scope",c["manifest_sha256"]==mh and c["timeframe_seconds"]==86400 and c["scope"]=="RESEARCH_ONLY_RETAINED" and c["qualification"]=="NOT_EVALUATED")
 if c["role"]=="PARENT_RETAINED":
  ck("id","parent retained",c["target_risk_fraction"]=="1/4" and c["parent_id"] is None);parent_map[c["mechanism"]]=c["candidate_id"]
 elif c["role"]=="CHILD_FIXED_RISK_VARIATION":
  ck("id","child exact",c["target_risk_fraction"]=="1/8" and c["parent_id"]==parent_map[c["mechanism"]])
 else:
  ck("id","control",c["role"]=="CONTROL" and c["parent_id"] is None and (c["mechanism"],c["target_risk_fraction"]) in {("CASH","0"),("RISK_QUARTER_LONG","1/4")})
 byid[c["candidate_id"]]=c
ck("id","parent set",set(parent_map)=={"TV_ST10_3","DONCHIAN20"})
# Independent mathematical signal reconstruction only (two distinct deterministic fixtures, not independent samples).
scenes={}
for a in z["scenes"]:
 name=a["scene"];rows=a["rows"];signal=a["signals"]
 ck("signal","fixture length",len(rows)==len(signal)==64 and name in {"trend_reversal","range_choppy"})
 highs=[];lows=[];closes=[];tr=[];atr=None;prev_u=None;prev_l=None;down=True;breakout=False
 for i,(op,hi,lo,cl) in enumerate(rows):
  op,hi,lo,cl=map(Q,(op,hi,lo,cl));ck("signal","OHLC",0<lo<=min(op,cl)<=max(op,cl)<=hi)
  prev=closes[-1] if closes else None
  tr.append(hi-lo if prev is None else max(hi-lo,abs(hi-prev),abs(lo-prev)))
  st=None
  if i>=9:
   prev_atr=atr
   atr=sum(tr[:10])/10 if i==9 else prev_atr+(tr[-1]-prev_atr)/10
   u=(hi+lo)/2+3*atr; l=(hi+lo)/2-3*atr
   if i>9:
    u=min(u,prev_u) if prev<=prev_u else u
    l=max(l,prev_l) if prev>=prev_l else l
    if down and cl>u:down=False
    elif not down and cl<l:down=True
   st=int(not down);prev_u,prev_l=u,l
  br=None
  if i>=20:
   if cl>max(highs[-20:]):breakout=True
   elif cl<min(lows[-20:]):breakout=False
   br=int(breakout)
  highs.append(hi);lows.append(lo);closes.append(cl)
  sma=None if i<19 else int(cl>sum(closes[-20:])/20)
  ck("signal","independent signal",signal[i]==[st,sma,br,1,0])
 scenes[name]=(rows,signal)
ck("signal","distinct fixtures",len(scenes)==2 and scenes["trend_reversal"][0]!=scenes["range_choppy"][0])
paths=z["paths"];ck("path","cartesian coverage",len(paths)==24 and len({(p["scene"],p["candidate_id"],p["hypothetical_fee_bp"]) for p in paths})==24)
ck("path","full design",set((p["scene"],p["candidate_id"],p["hypothetical_fee_bp"]) for p in paths)==set((n,c,f) for n in scenes for c in byid for f in (0,25)))
idx={"TV_ST10_3":0,"DONCHIAN20":2,"RISK_QUARTER_LONG":3,"CASH":4}
for path in paths:
 rows,sig=scenes[path["scene"]];c=byid[path["candidate_id"]];f=Q(path["hypothetical_fee_bp"],10000);steps=path["steps"]
 ck("path","length",len(steps)==40)
 for k,t in enumerate(steps):
  j=k+23; target=Q(c["target_risk_fraction"])*sig[j-2][idx[c["mechanism"]]]
  ck("path","causal identity and risk target",(t["signal_index"],t["start_mark_index"],t["end_mark_index"])==(j-2,j,j+1) and Q(t["target"])==target and 0<=target<=Q(1,4))
  ck("path","reference weights and accounting domains",sum(map(Q,t["next_weights"]))==1 and min(map(Q,t["next_weights"]))>=0 and Q(t["reference_wealth"])>0 and 0<=Q(t["gross_l1"])<=2)
  # Sample only three fixed transitions per path, without replaying complete path or Faber kernel.
  if k in (0,20,39):
   old=Q(0) if k==0 else Q(steps[k-1]["next_weights"][0]);wealth=Q(1) if k==0 else Q(steps[k-1]["reference_wealth"])
   gross=target*(Q(rows[j+1][0],rows[j][0])-1)
   turn=2*abs(target-old);factor=(1-f*turn)*(1+gross)
   drift=target*Q(rows[j+1][0],rows[j][0])/(1+gross)
   ck("sample","fixed step arithmetic",Q(t["reference_net"])==factor-1 and Q(t["gross_l1"])==turn and Q(t["reference_wealth"])==wealth*factor and list(map(Q,t["next_weights"]))==[drift,1-drift])
for p in files:ck("custody","unchanged",fsha(p)==pins[str(p.relative_to(ROOT))])
out={"status":"PASS_SCOPED_INDEPENDENT_COLD","checks":sum(counts.values()),"check_groups":counts,"source_files_verified":len(pkg),"wheel_sha256":fsha(w),"previous_original_source_sha256":fsha(ORIGINAL),"synthetic_scenes":2,"signal_labels":128,"paths":24,"clock_target_rows":960,"sampled_economic_steps":72,"full_economic_replay":0,"primary_worker_replay":0,"source_db_unchanged":True,"restored_db_exact":True,"registry_assets":0,"real_orders":0,"market_requests":0,"frozen_reads":0,"scope":"Ticker unitless synthetic distinct deterministic paths; fixed prototype feature transfer/risk variation only. No market efficacy, data qualification, exact venue parity, general generator consumption, independent financial sample, real cost or production deployment. Actual refusal event relied on author driver assertion and technical receipt, independent code boundary and DB zero assets; no separate stored stderr."}
print(json.dumps(out,sort_keys=True))

