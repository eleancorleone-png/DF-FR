"""Independent limited cold arithmetic. Aggregate-only output; no network."""
import csv,io,json,zipfile,hashlib,math,statistics
from fractions import Fraction as F
from decimal import Decimal
from pathlib import Path
root=Path.home()/"df-fr-ket-dp-20261229-private"
def sha(b):return hashlib.sha256(b).hexdigest()
def raw(name,pin):
 b=(root/name).read_bytes();assert sha(b)==pin;return b
zipraw=raw("private.zip","5aaaa49c29d5196672e6cac044b87d8116e00e6477e95d662bd157012a94068d")
lock=json.loads(raw("development-lock.json","023df452edea40016ce56c5a2c887c3f1ec8c7ce578969ed1d3c4be427eaa2ec"))
obs=json.loads(raw("observation-summary.json","2e72ec422e24a7d09d11d8203d951a20bfdba7797111d5d503ee4c7e77529a45"))
ck=0
def check(b):
 global ck;assert b;ck+=1
def eq(x,y):return math.isclose(x,y,rel_tol=1e-10,abs_tol=1e-11)
with zipfile.ZipFile(io.BytesIO(zipraw)) as z:
 check(z.testzip() is None);ns=z.namelist();check(len(ns)==1);member=z.read(ns[0]);check(sha(member)==lock["source"]["member_sha256"])
check(obs["source"]==lock["source"])
for k in ("code_sha256","protocol_sha256","selection"):check(obs[k]==lock[k])
check(lock["kernel_sha256"]=="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697")
dates=[y*100+m for y in range(1995,2025) for m in range(1,13)]
rows={};state=0
for row in csv.reader(io.StringIO(member.decode("utf-8-sig"))):
 if not row:continue
 lead=row[0].strip()
 if state==0:
  if lead=="Value Weight Returns -- Monthly":state=1
  continue
 if state==1:
  if not any(s.strip() for s in row):continue
  check([row[i].strip() for i in [1,5,6,7,8,9]]==["<= 0","Lo 20","Qnt 2","Qnt 3","Qnt 4","Hi 20"])
  state=2;continue
 if not (len(lead)==6 and lead.isdigit()):
  if not any(s.strip() for s in row):continue
  break
 m=int(lead)
 if m not in dates:continue
 check(m not in rows)
 rs=[Decimal(row[i].strip()) for i in [1,5,6,7,8,9]]
 check(all(v.is_finite() and v not in (Decimal("-99.99"),Decimal("-999")) and v>-100 for v in rs))
 rows[m]=[F(v)/100 for v in rs]
check(list(rows)==dates)
def calc(w):
 wealth=peak=F(1);dd=F(0);prev=None;logs=[];grosslogs=[];net=[];turn=[]
 for m in dates:
  r=rows[m];g=sum(a*b for a,b in zip(w,r))
  t=F(1) if prev is None else sum(abs(a-b) for a,b in zip(w,prev))
  n=(1-F(25,10000)*t)*(1+g)-1
  prev=[a*(1+b)/(1+g) for a,b in zip(w,r)]
  check(sum(prev)==1);check(0<=t<=2);check(1+n>0)
  wealth*=1+n;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
  logs.append(math.log1p(float(n)));grosslogs.append(math.log1p(float(g)));net.append(float(n));turn.append(float(t))
 return {"months":len(dates),"annual_net_log":12*math.fsum(logs)/len(dates),"annual_gross_log":12*math.fsum(grosslogs)/len(dates),"annual_log_cost":12*(math.fsum(grosslogs)-math.fsum(logs))/len(dates),"annual_vol":statistics.stdev(net)*math.sqrt(12),"max_month_end_dd":float(dd),"annual_l1":12*math.fsum(turn)/len(dates),"wealth_proxy":float(wealth)}
q=calc([F(0)]*5+[F(1)]);ew=calc([F(1,6)]*6)
for arm,ind in (("HIGH_DP",q),("EW6",ew)):
 for key,v in ind.items():check(eq(obs["metrics"][arm]["25"][key],v))
for a in ("RNG","ECON","KNOW","CULTIVATE"):
 check(lock["selection"]["selected"][a]=="Q5")
 for b in ("0","10","25","50"):
  check(obs["metrics"][a][b]==obs["metrics"]["HIGH_DP"][b])
for p in ("CULTIVATE-ECON","KNOW-ECON","ECON-RNG"):
 check(obs["paired_annual_net_log_difference"][p]==0);check(obs["paired_circular_12mo_interval"][p]==[0,0])
check(eq(q["annual_net_log"]-ew["annual_net_log"],obs["paired_annual_net_log_difference"]["CULTIVATE-EW6"]))
co=obs["observation_coverage"]
check(co["candidate_slots"]==16);check(co["nominee_slots_evaluated"]==4);check(co["unique_candidate_ids"]==7);check(co["unique_nominated_candidate_ids"]==1);check(co["unselected_slots_not_run_in_arm"]==12)
for a,offers in lock["selection"]["offers"].items():
 check(set(co["per_arm"][a])==set(offers))
 for x in offers:
  check(co["per_arm"][a][x]["label"]==("EVALUATED_THIS_ARM_NOMINEE" if x=="Q5" else "UNKNOWN_NOT_RUN_THIS_ARM"))
check(obs["status"]=="NOT_SUPPORTED_SCOPED_HISTORICAL")
print(json.dumps({"scope":"INDEPENDENT_LIMITED_25BP_FRACTION_RECALC_AGGREGATE_ONLY","checks":ck,"fail":0,"months":360,"unique_economic_paths_recalculated":2,"Q5":q,"EW6":ew,"difference":q["annual_net_log"]-ew["annual_net_log"],"original_reported_interval":obs["paired_circular_12mo_interval"]["CULTIVATE-EW6"],"not_recomputed":"bootstrap, development, other costs","formal_qualification":"NOT_EVALUATED","raw_redistribution":False,"new_GET":0},sort_keys=True))

