import pathlib, json, hashlib, csv, math, random, statistics, decimal, collections, datetime, os
import duckdb
from decimal import Decimal as D
decimal.getcontext().prec=50
root=pathlib.Path('/home/northstarlab/df-fr-fkd-openap-high52-20261229-private')
source=root
root=pathlib.Path('/home/northstarlab/df-fr-fkd-openap-liq-two-20261229-private')
def read(name):return ((source if name in ('source.parquet','capture-receipt.json','SignalDoc.csv') else root)/name).read_bytes()
def sha(name):return hashlib.sha256(read(name)).hexdigest()
def j(name):return json.loads(read(name))
checks=0
def eq(a,b):
 global checks
 checks+=1
 assert a==b,(a,b)
def num(a,b):
 global checks
 checks+=1
 assert math.isclose(float(a),float(b),rel_tol=2e-11,abs_tol=2e-12),(a,b)
S=('Illiquidity','BetaLiquidityPS'); G=('01','02','03','04','05')
H='1c3f424e8b5839226d88b856daed888567f7e5d760a47fc4849ebc65ecd04c93'
eq(sha('source.parquet'),H); eq(len(read('source.parquet')),13896457)
eq(j('capture-receipt.json')['sha256'],H); eq(j('capture-receipt.json')['status'],200)
for r in ('',):
 lock=j('prelock'+r+'.json')
 eq(lock['source_sha256_expected'],H)
 eq(lock['protocol_sha256'],sha('protocol'+r+'.md'))
 eq(lock['study_sha256'],sha('study'+r+'.py'))
eq(sha('SignalDoc.csv'),'0ceb11020c2138c2477b732948beaac2e67ccaad8428753e3a79af2bb5ea0178')
metadata={r['Acronym']:r for r in csv.DictReader(read('SignalDoc.csv').decode('utf-8-sig').splitlines()) if r['Acronym'] in S}
for s,frequency in zip(S,(12,12)):
 eq(float(metadata[s]['Sign']),1);eq(float(metadata[s]['Portfolio Period']),frequency)
prior=root.parent/'df-fr-fkd-openap-liq-20261229-private'
eq(json.loads((prior/'hold-receipt.json').read_bytes())['economic_kernel_executed'],False)
eq(json.loads((prior/'independent-hold.json').read_bytes())['status'],'CONFIRM_HOLD_ORIGINAL_THREE_PROXY_SOURCE_CONTRACT')
eq((prior/'economic-summary.json').exists(),False)
eq(hashlib.sha256((prior/'protocol.md').read_bytes()).hexdigest(),'6a83385a728828101e0a0bcefe2eb1cb2a7db6d8e271c7974adbb364ce223527')
eq(hashlib.sha256((prior/'hold-receipt.json').read_bytes()).hexdigest(),'7bdc5ccf798b96b6e711c834ec894bb939ddeb68d573315b32c34694eddaebd8')
eq([metadata[s]['Filter'] for s in S],['abs(prc)>5, exchcd==1','abs(prc)>5'])
eq([metadata[s]['Stock Weight'] for s in S],['EW','VW'])
even=json.loads(read('economic-summary.json'),parse_float=D)
eq(even['source_sha256'],H);eq(even['rows'],3600);eq(even['fixed_arms_risky'],12);eq(even['cash'],1)
con=duckdb.connect(':memory:',config={'threads':1,'memory_limit':'128MB','autoload_known_extensions':'false','autoinstall_known_extensions':'false'})
query="SELECT signalname,port,year(date),month(date),day(date),CAST(ret AS VARCHAR),CAST(signallag AS VARCHAR),Nlong,Nshort FROM read_parquet(?) WHERE year(date) BETWEEN 1990 AND 2019 AND signalname IN ('Illiquidity','BetaLiquidityPS') AND port IN ('01','02','03','04','05')"
rows=con.execute(query,[str(source/'source.parquet')]).fetchall()
con.close()
v={};days=collections.defaultdict(set)
for s,p,y,m,d,r,l,n,z in rows:
 key=(y,m,s,p)
 eq(key not in v,True)
 r,l=D(r),D(l)
 eq(r.is_finite() and l.is_finite() and r>D(-100),True);eq(n>0 and n==int(n) and z==0,True)
 eq(datetime.date(y,m,d).weekday()<5,True)
 v[key]=(r,l,n);days[y,m].add(d)
dates=[(y,m) for y in range(1990,2020) for m in range(1,13)]
eq(set(v),{(y,m,s,p) for y,m in dates for s in S for p in G})
eq(len(days),360)
for dayset in days.values():eq(len(dayset),1)
sc=even['signal_structure_checks']
crossings={}
for s,interval in zip(S,(12,12)):
 nom=[(y,m) for y,m in dates if m=={'Illiquidity':7,'BetaLiquidityPS':1}[s]]
 failed=[]
 for y,m in dates:
  ls=[v[y,m,s,p][1] for p in G]
  if ls!=sorted(ls):failed.append((y,m))
 f=len(set(nom)&set(failed)); h=len(set(failed)-set(nom))
 eq(sc['formation_months'][s],len(nom));eq(sc['formation_months_with_crossings'][s],f);eq(sc['held_months_with_crossings'][s],h)
 crossings[s]=[f,h]
def calc(path,w,fee):
 # explicit dollar book: target reallocation against prior normalized holdings;
 # charge whole portfolio once at gross absolute weight turnover, then apply next-month sleeve returns.
 wealth=D(1); high=wealth; dd=D(0); normalized=[D(0)]*5+[D(1)]; rs=[]; ts=[]
 for returns in path:
  drift=sum(abs(a-b) for a,b in zip(w,normalized))
  cash_after_fee=wealth*(1-D(fee)/10000*drift)
  next_values=[cash_after_fee*a*(1+b) for a,b in zip(w,returns)]
  new_wealth=sum(next_values)
  rs.append(new_wealth/wealth-1)
  ts.append(drift)
  wealth=new_wealth; high=max(high,wealth);dd=min(dd,wealth/high-1)
  normalized=[a/wealth for a in next_values]
 return {'wealth':wealth,'annualized_return':float(wealth)**(12/len(path))-1,'annualized_vol_sample':statistics.stdev(map(float,rs))*math.sqrt(12),'max_drawdown_monthly':dd,'mean_outer_l1':sum(ts)/len(ts),'cum_log_wealth':math.log(float(wealth))}
def audit_path(records,w,path):
 for fee in (0,25,50):
  got=calc(path,w,fee)
  for k,value in got.items():num(value,records[str(fee)][k])
def blockcheck(x,record):
 num(sum(x)/len(x),record['mean_monthly_percent'])
 rng=random.Random(129)
 means=[]
 for i in range(2000):
  total=D(0)
  for _ in range(len(x)//12):
   a=rng.randrange(len(x)); total+=sum(x[(a+j)%len(x)] for j in range(12))
  means.append(total/len(x))
 means.sort()
 num(means[49],record['circular_block_12m_descriptive_95'][0]);num(means[1949],record['circular_block_12m_descriptive_95'][1])
for phase,span in [('DEV',dates[:180]),('OBS',dates[180:])]:
 rec=even['phases'][phase];eq(rec['months'],180)
 for s in S:
  sub=rec['all_family_arms'][s]
  path=[tuple(v[y,m,s,p][0]/100 for p in G)+(D(0),) for y,m in span]
  for i,p in enumerate(G):
   num(sum(v[y,m,s,p][0] for y,m in span)/len(span),sub['source_means_monthly_percent'][p])
   num(sum(v[y,m,s,p][2] for y,m in span)/len(span),sub['nlong_mean'][p])
   audit_path(sub['paths_outer_cost_only'][p],[D(int(i==j)) for j in range(6)],path)
  audit_path(sub['paths_outer_cost_only']['EW5'],[D('0.2')]*5+[D(0)],path)
  blockcheck([v[y,m,s,'05'][0]-v[y,m,s,'01'][0] for y,m in span],rec['paired_gross_source_contrasts'][s+'_05_minus_01'])
 for s in S[1:]:
  blockcheck([v[y,m,'Illiquidity','05'][0]-v[y,m,s,'05'][0] for y,m in span],rec['paired_gross_source_contrasts']['Illiquidity_05_minus_'+s+'_05'])
 audit_path(rec['cash_artificial'],[D(0)]*5+[D(1)],[[D(0)]*6 for y,m in span])
receipt={'status':'PASS_LIMITED_COLD_ARITHMETIC_AND_SOURCE_CONTRACT','checks':checks,'source_sha256':H,'rows':len(rows),'study_sha256':sha('study.py'),'result_sha256':sha('economic-summary.json'),'signal_crossings_nominal_then_held':crossings,'paths':78,'block_contrasts':6,'limits':['NO GET','no original script import or execution','author historical portfolio sleeve returns and assumed outer turnover only','constituent identity overlap turnover execution costs and vintage availability unknown','not independent OOS or financial effectiveness']}
os.umask(0o077)
with (root/'independent-cold.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
print(json.dumps(receipt))

