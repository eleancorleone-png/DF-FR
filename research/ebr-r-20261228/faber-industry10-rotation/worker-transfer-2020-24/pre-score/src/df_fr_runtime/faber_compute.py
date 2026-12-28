"""Fixed Faber monthly historical transfer and invariant-only receipt verifier."""
import math,random,statistics
from .faber_kernel import scores,weights,step,summarize,policy,circular_boot
from .contract import digest
NAMES=["nodur","durbl","manuf","enrgy","hitec","telcm","shops","hlth","utils","other"]
DATES=[y*100+m for y in range(2019,2025) for m in range(1,13)]
SOURCE_SHA="1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f"
COSTS=[0,10,25,50]
ARMS=["strict","hold5","equal"]
PAIRS=[("hold5","strict"),("strict","equal"),("hold5","equal")]
SEED=2026122821
def need(x,r):
 if not x:raise ValueError(r)
def fixture():
 return {"schema":"df-fr/faber-panel/v0.1","kind":"SYNTHETIC_FIXTURE_ONLY","source_sha256":None,"names":NAMES,"dates":DATES,"ticks":[[((i*7+j*11)%31-15)*17 for j in range(10)] for i in range(72)]}
def validate_panel(p):
 need(type(p) is dict and set(p)=={"schema","kind","source_sha256","names","dates","ticks"},"FABER_PANEL_FIELDS")
 need(p["schema"]=="df-fr/faber-panel/v0.1" and p["names"]==NAMES and p["dates"]==DATES,"FABER_PANEL_GRID")
 need(type(p["ticks"]) is list and len(p["ticks"])==72 and all(type(row) is list and len(row)==10 and all(type(v) is int and -10000<v<=1000000 and v not in (-9999,-99900) for v in row) for row in p["ticks"]),"FABER_PANEL_TICKS")
 if p["kind"]=="SYNTHETIC_FIXTURE_ONLY":need(p==fixture(),"FABER_FIXTURE_FIXED")
 else:need(p["kind"]=="FIXED_EXPOSED_HISTORICAL_ONLY" and p["source_sha256"]==SOURCE_SHA and p["ticks"]!=fixture()["ticks"],"FABER_SOURCE_KIND")
 return digest(p)
def compute(panel):
 validate_panel(panel)
 rows={d:[v/10000 for v in r] for d,r in zip(panel["dates"],panel["ticks"])}
 dates=DATES[12:];paths={k:[] for k in ARMS};state=set();checks=0
 for t in dates:
  sc=scores(rows,t,"combo");rank=sorted(range(10),key=lambda j:(-sc[j],j));state=policy(rank,state)
  for k,w in [("strict",weights(sc,3)),("hold5",[1/3 if j in state else 0. for j in range(10)]),("equal",[.1]*10)]:
   need(abs(sum(w)-1)<1e-12 and sum(v>0 for v in w)==(10 if k=="equal" else 3),"FABER_WEIGHT")
   paths[k].append(w);checks+=2
 stats={};series={};grosses={};turns={}
 for k,ws in paths.items():
  prev=[0.]*10;old=None;g=[];turn=[];member=[]
  for t,w in zip(dates,ws):
   gross,z,prev=step(w,prev,rows[t],0,old is None)
   if old is not None:member.append(sum(abs(a-b) for a,b in zip(w,old))/2)
   g.append(gross);turn.append(z);old=w;checks+=3
  stats[k]={};series[k]={};grosses[k]=g;turns[k]=turn
  for cost in COSTS:
   c=cost/10000;seq=[(1-c*z)*(1+v)-1 for z,v in zip(turn,g)]
   need(all(1+x>0 for x in seq),"FABER_RETURN_DOMAIN")
   r=summarize(seq,turn,member,dates);r.pop("year_return");stats[k][str(cost)]=r;series[k][str(cost)]=seq
 rng=random.Random(SEED);draws=[[rng.randrange(60) for _ in range(5)] for _ in range(2000)]
 pairs={}
 for a,b in PAIRS:
  pair=a+"_minus_"+b;pairs[pair]={}
  g=[math.log1p(x)-math.log1p(y) for x,y in zip(grosses[a],grosses[b])]
  for cost in COSTS:
   c=cost/10000;fee=[math.log1p(-c*x)-math.log1p(-c*y) for x,y in zip(turns[a],turns[b])]
   d=[math.log1p(x)-math.log1p(y) for x,y in zip(series[a][str(cost)],series[b][str(cost)])]
   err=max(abs(x-y-z) for x,y,z in zip(d,g,fee));need(err<1e-12,"FABER_LOG_DECOMPOSITION");checks+=60
   pairs[pair][str(cost)]={"net_log_monthly_mean_bps":1e4*statistics.mean(d),"gross_log_monthly_mean_bps":1e4*statistics.mean(g),"fee_log_monthly_mean_bps":1e4*statistics.mean(fee),"paired_12m_2000_percentile_ci_bp":[1e4*x for x in circular_boot(d,draws,60)],"cagr_delta":stats[a][str(cost)]["cagr"]-stats[b][str(cost)]["cagr"]}
 return {"status":"FIXED_FABER_SYNTHETIC_FIXTURE_RESULT" if panel["kind"]=="SYNTHETIC_FIXTURE_ONLY" else "FIXED_FABER_EXPOSED_HISTORICAL_TRANSFER_RESULT","panel_sha256":digest(panel),"panel_months":72,"evaluation_months":60,"investment_sleeves":10,"arms":stats,"paired_differences":pairs,"checks":checks,"all_full_exposure_months":180,"bootstrap_draws":2000,"bootstrap_block_months":12,"bootstrap_seed":SEED,"independent_oos":False,"source_currentness":"UNKNOWN","cost_proxy":"TARGET_DRIFT_L1_NOT_ACTUAL_TRADES","real_orders":0}
def validate_result(panel,r):
 # Bounded invariant check. Never call compute/scores/step/bootstrap on read or replay.
 try:
  validate_panel(panel);keys={"status","panel_sha256","panel_months","evaluation_months","investment_sleeves","arms","paired_differences","checks","all_full_exposure_months","bootstrap_draws","bootstrap_block_months","bootstrap_seed","independent_oos","source_currentness","cost_proxy","real_orders"}
  need(type(r) is dict and set(r)==keys,"FABER_RESULT_FIELDS")
  expected={"status":"FIXED_FABER_SYNTHETIC_FIXTURE_RESULT" if panel["kind"]=="SYNTHETIC_FIXTURE_ONLY" else "FIXED_FABER_EXPOSED_HISTORICAL_TRANSFER_RESULT","panel_sha256":digest(panel),"panel_months":72,"evaluation_months":60,"investment_sleeves":10,"checks":1620,"all_full_exposure_months":180,"bootstrap_draws":2000,"bootstrap_block_months":12,"bootstrap_seed":SEED,"independent_oos":False,"source_currentness":"UNKNOWN","cost_proxy":"TARGET_DRIFT_L1_NOT_ACTUAL_TRADES","real_orders":0}
  need(all(r[k]==v and type(r[k]) is type(v) for k,v in expected.items()),"FABER_RESULT_IDENTITY")
  need(set(r["arms"])==set(ARMS) and set(r["paired_differences"])=={a+"_minus_"+b for a,b in PAIRS},"FABER_RESULT_ARMS")
  def number(x):return type(x) in (int,float) and math.isfinite(x)
  for k in ARMS:
   ar=r["arms"][k];need(set(ar)==set(map(str,COSTS)),"FABER_COSTS")
   prev=None
   for cost in COSTS:
    x=ar[str(cost)];need(set(x)=={"months","cagr","ann_vol_sample","max_month_end_dd","ann_total_mean_vol_ratio","paper_style_sharpe_3_81","annual_gross_drift_l1","annual_membership_oneway"},"FABER_METRIC_FIELDS")
    need(x["months"]==60 and all(number(x[q]) for q in ("cagr","ann_vol_sample","max_month_end_dd","annual_gross_drift_l1","annual_membership_oneway")),"FABER_METRICS")
    need(x["cagr"]>-1 and x["ann_vol_sample"]>=0 and -1<=x["max_month_end_dd"]<=0 and 0<=x["annual_gross_drift_l1"]<=24 and 0<=x["annual_membership_oneway"]<=12,"FABER_METRIC_BOUNDS")
    for q in ("ann_total_mean_vol_ratio","paper_style_sharpe_3_81"):need(number(x[q]) if x["ann_vol_sample"]>0 else x[q] is None,"FABER_SHARPE")
    if prev:need(x["cagr"]<=prev["cagr"]+1e-12 and x["annual_gross_drift_l1"]==prev["annual_gross_drift_l1"] and x["annual_membership_oneway"]==prev["annual_membership_oneway"],"FABER_COST_MONOTONIC")
    prev=x
  for a,b in PAIRS:
   p=r["paired_differences"][a+"_minus_"+b];need(set(p)==set(map(str,COSTS)),"FABER_PAIR_COSTS")
   for cost in COSTS:
    x=p[str(cost)];need(set(x)=={"net_log_monthly_mean_bps","gross_log_monthly_mean_bps","fee_log_monthly_mean_bps","paired_12m_2000_percentile_ci_bp","cagr_delta"},"FABER_PAIR_FIELDS")
    need(all(number(x[k]) for k in ("net_log_monthly_mean_bps","gross_log_monthly_mean_bps","fee_log_monthly_mean_bps","cagr_delta")),"FABER_PAIR_NUMBERS")
    ar=r["arms"][a][str(cost)];br=r["arms"][b][str(cost)]
    net=1e4*(math.log1p(ar["cagr"])-math.log1p(br["cagr"]))/12
    need(math.isclose(net,x["net_log_monthly_mean_bps"],abs_tol=1e-8) and math.isclose(ar["cagr"]-br["cagr"],x["cagr_delta"],abs_tol=1e-12),"FABER_PAIR_CAGR")
    need(math.isclose(x["gross_log_monthly_mean_bps"],p["0"]["net_log_monthly_mean_bps"],abs_tol=1e-8) and math.isclose(x["net_log_monthly_mean_bps"],x["gross_log_monthly_mean_bps"]+x["fee_log_monthly_mean_bps"],abs_tol=1e-8),"FABER_PAIR_LOG")
    ci=x["paired_12m_2000_percentile_ci_bp"];need(type(ci) is list and len(ci)==2 and all(number(v) for v in ci) and ci[0]<=ci[1],"FABER_CI_SHAPE")
  return True
 except (ValueError,TypeError,KeyError,OverflowError,AttributeError):return False
