"""Fixed-profile source-bound monthly full-risk research portfolio.
No optimizer, strategy generation, point-in-time or execution authority.
Shared economic kernel; reviewed source/panel/target/cost profiles only.
"""
import json,math,statistics
from dataclasses import dataclass
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from .contract import canonical,digest,_fields,LIMIT_BYTES
from .research_experiment import ExperimentSpec,ResearchExperimentError
from . import portfolio_target as P
SCHEMA="df-fr/source-bound-monthly-full-risk-research-spec/v0.1"
SCOPE="EXPOSED_HISTORICAL_FULL_RISK_ENGINEERING_ONLY"
ADAPTER="source_bound_monthly_full_risk_v1"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
PORTFOLIO_PARSER_SHA="f573168fa07d6c84f3dc3c7fc857510a81f295677744cab98d3ff7a83c0f3c71"
# Explicit reviewed profile: no caller-supplied new input identity or cost.
PROFILE_ID="FABER_STRICT_EXPOSED_2020_24_25BP"
PROFILE={"source_sha256":"1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f",
 "panel_sha256":"7fa562c804a89a16663177f9e65c65b236012535e5d9f127fedb94a3b9d60ab2",
 "target_file_sha256":"254b16db0b2ed07520dd5aae075aef2cf8127a2695a9b434223f8ab1947406b6",
 "target_expression_sha256":"7de0018db70ea0fff3be307e98d515f124524294e44ac7eeef1802fcd6e50c67",
 "asset_id":"URA-EBR-R-FABER-INDUSTRY10-ROTATION-20261228-1",
 "asset_content_hash":"4ea7c81720a14b4f4f2ec0085b1f2e32abd1c3da6acb2f59390ff022a8db7a70",
 "policy_id":"COMBO_TOP3","rule_protocol_sha256":"54eddf7713f8f5564eee317cbeb7c19721fbf8d2ebddb458e596866a31e3dab6",
 "target_scope":"EXPOSED_HISTORICAL_TARGET_ONLY_RESEARCH","panel_schema":"df-fr/faber-panel/v0.1","panel_kind":"FIXED_EXPOSED_HISTORICAL_ONLY",
 "panel_months":72,"evaluation_months":60,"risk_sleeves":10,"first_month":202001,"last_month":202412,
 "cost_bp":25,"cost_unit":"BP_PER_RISK_SLEEVE_DRIFT_L1_FIRST_ENTRY_ONE",
 "old_aggregate_sha256":"c8ca78b19f921b53a5cd78602baab2426ca901e74044d8a3b5207aa2ac68ffff",
 "old_target_receipt_sha256":"0495d55999da2ca98345ef48f62b9ec884734c00a4a96b87f4ed215038ada152"}
# Exact already archived strict 25bp metrics, not fitted thresholds.
PRIOR={"months":60,"cagr":0.20007276005817398,"ann_vol_sample":0.22842766072858292,"max_month_end_dd":-0.19800532043696306,"ann_total_mean_vol_ratio":0.9133778575167546,"paper_style_sharpe_3_81":0.7090768234527847,"annual_gross_drift_l1":4.579668660987222,"annual_membership_oneway":2.101694915254237}

PROFILES={PROFILE["policy_id"]:PROFILE}
PROFILE_IDS={PROFILE["policy_id"]:PROFILE_ID}
PRIORS={PROFILE["policy_id"]:PRIOR}
PROFILES['COMBO_TOP3_HOLD5']={**PROFILE,**{'target_file_sha256': 'dd10a742719bf84f3718ee8b254ec8daea949125492b0ff97cb82f05fe1bd188', 'target_expression_sha256': 'ba3a0d944633d00dee80c330eccf1ba2ef01b2f55c1eff156633826e7a675475', 'asset_id': 'URA-EBR-R-FABER-INDUSTRY10-HOLD5-20261228-1', 'asset_content_hash': 'fa41338b081001d073ced9f26c3f21aac8699087838dc32fe831376d68f896eb', 'policy_id': 'COMBO_TOP3_HOLD5'}}
PROFILE_IDS['COMBO_TOP3_HOLD5']='FABER_HOLD5_EXPOSED_2020_24_25BP'
PRIORS['COMBO_TOP3_HOLD5']={'ann_total_mean_vol_ratio': 0.8933855749023939, 'ann_vol_sample': 0.2043262674157686, 'annual_gross_drift_l1': 2.8500245095941095, 'annual_membership_oneway': 1.2203389830508475, 'cagr': 0.17492515365593375, 'max_month_end_dd': -0.19800532043696306, 'months': 60, 'paper_style_sharpe_3_81': 0.6696405478670946}
PROFILES['EQUAL10_COMPARATOR']={**PROFILE,**{'target_file_sha256': 'fd5f80824d181cd3b5077f88817214a863d3bd50fd11a42fa78fca7e394c24a3', 'target_expression_sha256': '3fb7ce53b7f6da4400171692d1ab512b9e3695c13da15382beb1922ea8b2fe4f', 'asset_id': 'URA-EBR-R-FABER-INDUSTRY10-ROTATION-20261228-1', 'asset_content_hash': '4ea7c81720a14b4f4f2ec0085b1f2e32abd1c3da6acb2f59390ff022a8db7a70', 'policy_id': 'EQUAL10_COMPARATOR'}}
PROFILE_IDS['EQUAL10_COMPARATOR']='FABER_EQUAL_EXPOSED_2020_24_25BP'
PRIORS['EQUAL10_COMPARATOR']={'ann_total_mean_vol_ratio': 0.7575633634447566, 'ann_vol_sample': 0.19392834640324683, 'annual_gross_drift_l1': 0.6028602787314852, 'annual_membership_oneway': 0, 'cagr': 0.1362988542536998, 'max_month_end_dd': -0.2311774605615592, 'months': 60, 'paper_style_sharpe_3_81': 0.506366686845816}
def select_profile(target):
 try:k=target["body"]["mechanism"]["policy_id"];p=PROFILES[k]
 except (KeyError,TypeError):raise ResearchExperimentError("UNREVIEWED_POLICY")
 return p

def need(ok,msg):
 if not ok:raise ResearchExperimentError(msg)
def pin():
 root=Path(__file__).resolve().parent
 for name,h in (("faber_kernel.py",KERNEL_SHA),("portfolio_target.py",PORTFOLIO_PARSER_SHA)):
  p=root/name;need(p.is_file() and not p.is_symlink() and sha256(p.read_bytes()).hexdigest()==h,"SOURCE_BOUND_KERNEL_PIN")
def module_sha():return sha256(Path(__file__).read_bytes()).hexdigest()
def prevmonth(x):
 need(type(x) is int and 1<=x%100<=12 and 1900<=x//100<=2100,"MONTH")
 return x-1 if x%100>1 else x-89
def semantic_inputs(target,panel):
 # Generic bounded monthly full-risk shape. Reviewed profile pins checked
 # separately and mandatory before admission. No cash return is assumed.
 _fields(target,("body","target_expression_sha256"),"TARGET_ENVELOPE")
 b=target["body"];_fields(b,("schema","scope","source","mechanism","calendar","units","risk_sleeves","cash_sleeve","rows","decision_eligible","real_execution_authorized"),"TARGET_FIELDS")
 need(target["target_expression_sha256"]==digest(b) and b["schema"]=="df-fr/source-bound-monthly-portfolio-targets/v0.1" and b["scope"]==PROFILE["target_scope"] and b["decision_eligible"] is False and b["real_execution_authorized"] is False,"TARGET_SCOPE")
 _fields(b["source"],("source_sha256","panel_sha256","source_kind","historical_vintage_availability"),"TARGET_SOURCE_FIELDS")
 need(b["source"]=={"source_sha256":PROFILE["source_sha256"],"panel_sha256":digest(panel),"source_kind":"EXPOSED_HISTORICAL_REFERENCE_TOTAL_RETURN","historical_vintage_availability":"UNKNOWN"},"TARGET_SOURCE_LINK")
 need(b["calendar"]=="MONTHLY_PRECEDING_OBSERVATION_LABEL_NOT_AVAILABLE_AT" and b["units"]=={"weights":"EXACT_RATIONAL_FRACTION_OF_TOTAL_RESEARCH_CAPITAL","input_returns":"MONTHLY_SIMPLE_TOTAL_RETURN_DECIMAL","cash_role":"RESIDUAL_TARGET_ONLY_NO_RETURN_ASSUMPTION"},"TARGET_UNITS")
 _fields(panel,("schema","kind","source_sha256","names","dates","ticks"),"PANEL_FIELDS")
 need(panel["schema"]==PROFILE["panel_schema"] and panel["kind"]==PROFILE["panel_kind"] and panel["source_sha256"]==PROFILE["source_sha256"],"PANEL_SCOPE")
 names=panel["names"];dates=panel["dates"];ticks=panel["ticks"];n=len(names)
 need(type(names) is list and 1<=n<=16 and all(type(x) is str and 0<len(x)<=64 for x in names) and len(set(names))==n and b["risk_sleeves"]==names and b["cash_sleeve"]=="RESIDUAL_CASH_TARGET" and b["cash_sleeve"] not in names,"SLEEVE_IDENTITY")
 need(type(dates) is list and type(ticks) is list and len(dates)==len(ticks) and 1<=len(dates)<=240,"PANEL_DIMENSION")
 need(all(type(x) is int for x in dates) and all(prevmonth(d)==q for q,d in zip(dates,dates[1:])),"PANEL_CLOCK")
 need(all(type(row) is list and len(row)==n and all(type(v) is int and -10000<v<=1000000 and v not in (-9999,-99900) for v in row) for row in ticks),"PANEL_RETURN_DOMAIN")
 rows=b["rows"];need(type(rows) is list and 1<=len(rows)<=240,"TARGET_COUNT")
 ix={d:i for i,d in enumerate(dates)};paths=[];last=None
 for row in rows:
  _fields(row,("effective_month","last_observation_month","available_at","risk_weights","cash_weight"),"TARGET_ROW_FIELDS")
  d=row["effective_month"];pr=prevmonth(d)
  need(d in ix and pr in ix and ix[pr]+1==ix[d] and row["last_observation_month"]==pr and row["available_at"] is None and (last is None or last==pr),"TARGET_CLOCK")
  w=row["risk_weights"];need(type(w) is list and len(w)==n,"TARGET_DIMENSION")
  w=list(map(P.q,w));need(P.q(row["cash_weight"])==0 and sum(w)==1,"FULL_RISK_ONLY")
  paths.append((d,w,[Q(v,10000) for v in ticks[ix[d]]]));last=d
 return paths
def validate_inputs(target,panel):
 pin();paths=semantic_inputs(target,panel)
 b=target["body"];m=b["mechanism"];profile=select_profile(target)
 need(digest(panel)==profile["panel_sha256"] and digest(target)==profile["target_file_sha256"] and target["target_expression_sha256"]==profile["target_expression_sha256"],"REVIEWED_PROFILE_PINS")
 need(m=={"asset_id":profile["asset_id"],"asset_content_hash":profile["asset_content_hash"],"policy_id":profile["policy_id"],"implementation_sha256":KERNEL_SHA,"protocol_sha256":profile["rule_protocol_sha256"]},"REVIEWED_MECHANISM")
 need(len(panel["dates"])==PROFILE["panel_months"] and len(paths)==PROFILE["evaluation_months"] and len(paths[0][1])==PROFILE["risk_sleeves"] and paths[0][0]==PROFILE["first_month"] and paths[-1][0]==PROFILE["last_month"],"REVIEWED_DIMENSION")
 return paths
def base_object(target,panel):
 validate_inputs(target,panel);profile=select_profile(target);pid=PROFILE_IDS[profile["policy_id"]]
 return {"schema":SCHEMA,"scope":SCOPE,"adapter":ADAPTER,"branch":"B","experiment_id":"SOURCE_BOUND_MONTHLY_FULL_RISK","run_id":"reviewed-pair-"+profile["policy_id"].lower().replace("_","-")+"-25bp-001","implementation_sha256":module_sha(),"protocol_sha256":digest(profile),"profile_id":pid,"profile_sha256":digest(profile),"kernel_sha256":KERNEL_SHA,"target":target,"panel":panel}
@dataclass(frozen=True)
class SourceBoundPortfolioSpec(ExperimentSpec):
 target_bytes:bytes
 panel_bytes:bytes
 @property
 def market_id(self):return "REFERENCE.MONTHLY_TOTAL_RETURN.RESEARCH_ONLY"
 @property
 def source_sha256(self):return PROFILE["source_sha256"]
 def target(self):return json.loads(self.target_bytes)
 def panel(self):return json.loads(self.panel_bytes)
 def profile(self):return select_profile(self.target())
 def plan(self):
  profile=self.profile();pid=PROFILE_IDS[profile["policy_id"]]
  return {**super().plan(),"schema":"df-fr/source-bound-monthly-full-risk-plan/v0.1","scope":SCOPE,"adapter":ADAPTER,"profile_id":pid,"profile_sha256":digest(profile),"source_sha256":self.source_sha256,"panel_sha256":PROFILE["panel_sha256"],"target_expression_sha256":profile["target_expression_sha256"],"target_file_sha256":profile["target_file_sha256"],"kernel_sha256":KERNEL_SHA,"cost_bp":PROFILE["cost_bp"],"cost_unit":PROFILE["cost_unit"],"historical_first_availability":"UNKNOWN","historical_data_access":True,"worker_raw_historical_data_access":False,"independent_oos":False,"decision_eligible":False,"new_scientific_result":False}
def parse_obj(o):
 _fields(o,("schema","scope","adapter","branch","experiment_id","run_id","implementation_sha256","protocol_sha256","profile_id","profile_sha256","kernel_sha256","target","panel"),"SOURCE_BOUND_SPEC_FIELDS")
 need(canonical(o)==canonical(base_object(o["target"],o["panel"])),"SOURCE_BOUND_SPEC_BINDING")
 return SourceBoundPortfolioSpec(o["experiment_id"],o["run_id"],"B",o["protocol_sha256"],o["implementation_sha256"],0,"NONE_FIXED","SOURCE_BOUND_FIXED_V1",o["profile_sha256"],digest(o),canonical(o["target"]),canonical(o["panel"]))
def capture(target_raw,panel_raw):
 need(type(target_raw) is bytes and type(panel_raw) is bytes and len(target_raw)<=LIMIT_BYTES and len(panel_raw)<=LIMIT_BYTES,"CAPTURE_BYTES")
 target=json.loads(target_raw);profile=select_profile(target)
 need(sha256(target_raw).hexdigest()==profile["target_file_sha256"] and sha256(panel_raw).hexdigest()==profile["panel_sha256"],"CAPTURE_EXACT_BYTES")
 o=base_object(json.loads(target_raw),json.loads(panel_raw));raw=canonical(o);need(len(raw)<=LIMIT_BYTES,"SPEC_LIMIT");parse_obj(o);return raw
def paths(s):
 need(type(s) is SourceBoundPortfolioSpec and s==parse_obj(base_object(s.target(),s.panel())),"SOURCE_BOUND_SPEC");return validate_inputs(s.target(),s.panel())
def actual(s):
 from .faber_kernel import step,summarize
 rows=paths(s);prev=[0.]*len(rows[0][1]);old=None;turn=[];net=[];member=[]
 for _,w,r in rows:
  w=list(map(float,w));r=list(map(float,r));gross,z,prev=step(w,prev,r,0,old is None)
  if old is not None:member.append(sum(abs(a-b) for a,b in zip(w,old))/2)
  net.append((1-PROFILE["cost_bp"]/10000*z)*(1+gross)-1);turn.append(z);old=w
 m=summarize(net,turn,member,[d for d,_,_ in rows]);m.pop("year_return");return m
def oracle(s):
 # Independent exact rational ledger: no Faber step, summarize, ranking or primary.
 rows=paths(s);prev=[Q(0)]*len(rows[0][1]);old=None;turn=[];net=[];member=[];wealth=peak=Q(1);dd=Q(0)
 for _,w,r in rows:
  gross=sum(a*b for a,b in zip(w,r));z=Q(1) if old is None else sum(abs(a-b) for a,b in zip(w,prev))
  if old is not None:member.append(sum(abs(a-b) for a,b in zip(w,old))/2)
  prev=[a*(1+b)/(1+gross) for a,b in zip(w,r)];v=(1-Q(PROFILE["cost_bp"],10000)*z)*(1+gross)-1
  wealth*=1+v;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
  net.append(float(v));turn.append(float(z));old=w
 n=len(rows);cagr=float(wealth)**(12/n)-1;vol=statistics.stdev(net)*math.sqrt(12)
 return {"months":n,"cagr":cagr,"ann_vol_sample":vol,"max_month_end_dd":float(dd),"ann_total_mean_vol_ratio":statistics.mean(net)*12/vol if vol else None,"paper_style_sharpe_3_81":(cagr-.0381)/vol if vol else None,"annual_gross_drift_l1":12*statistics.mean(turn),"annual_membership_oneway":float(sum(member)*12/(n-1))}
def close(a,b):
 return type(a) is dict and set(a)==set(b) and all(type(a[k]) in (int,float) and math.isfinite(a[k]) and math.isclose(a[k],b[k],rel_tol=2e-10,abs_tol=2e-11) for k in b)
def wrap(s,m):
 r={"status":"COMPLETED_SOURCE_BOUND_FULL_RISK_ENGINEERING_ONLY","months":PROFILE["evaluation_months"],"cost_bp":PROFILE["cost_bp"],"metrics":m,"new_scientific_result":False,"real_orders":0}
 return {"status":"COMPLETED_SOURCE_BOUND_RESEARCH_ONLY",**s.plan(),"result":r,"result_sha256":digest(r)}
def run(s):
 m=actual(s);need(close(m,oracle(s)) and close(m,PRIORS[s.profile()["policy_id"]]),"SOURCE_BOUND_ECONOMIC_PARITY");return wrap(s,m)
def verified_receipt(s,r):
 try:
  m=r["result"]["metrics"];return close(m,oracle(s)) and close(m,PRIORS[s.profile()["policy_id"]]) and canonical(r)==canonical(wrap(s,m))
 except (ValueError,TypeError,KeyError,ArithmeticError,OSError,RecursionError):return False
