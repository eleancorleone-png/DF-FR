import argparse,csv,datetime as dt,decimal as dec,hashlib,importlib.util,io,json,math,os,pathlib,random,statistics,urllib.request,urllib.parse
from pathlib import Path
ROOT=Path('/home/northstarlab/df-fr-fkd-openap-high52-20261229-private')
URL='https://huggingface.co/datasets/OpenSourceAP/CrossSection/resolve/dd1054254c4501776432caa6d7ce5ecd9586f6a9/Portfolios/Full%20Sets%20Alt/PredictorAltPorts_QuintilesVW.parquet'
RAW_SHA='1c3f424e8b5839226d88b856daed888567f7e5d760a47fc4849ebc65ecd04c93'
META_SHA='0ceb11020c2138c2477b732948beaac2e67ccaad8428753e3a79af2bb5ea0178'
KERNEL=Path('/home/northstarlab/df-fr-ebr-r-faber-industry10-20261228-private/study.py')
KERNEL_SHA='c7bc6843cb51d39309ef3599b997ae1331e6f9c8b432e7afe60fb958e87d175f'
SIGNALS=('High52','Mom6m','Mom12m'); PORTS=tuple(f'{i:02d}' for i in range(1,6))
PERIODS=(('DEV',199001,200412),('OBS',200501,201912)); COST=(0,25,50)
D=dec.Decimal; dec.getcontext().prec=48
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(name,obj):
 p=ROOT/name
 with p.open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,allow_nan=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
def months(a,b):
 y,m=divmod(a,100);v=[]
 while y*100+m<=b:
  v.append(y*100+m); y,m=(y+1,1) if m==12 else (y,m+1)
 return v
def meta():
 b=(ROOT/'SignalDoc.csv').read_bytes(); assert sha(b)==META_SHA
 a={r['Acronym']:r for r in csv.DictReader(io.StringIO(b.decode('utf-8-sig'))) if r['Acronym'] in SIGNALS}
 assert set(a)==set(SIGNALS) and all(float(x['Sign'])==1 for x in a.values())
 assert [float(a[s]['Portfolio Period']) for s in SIGNALS]==[6,3,3]
def verify_lock():
 lock=json.loads((ROOT/'prelock-r2.json').read_text())
 assert lock['protocol_sha256']==sha((ROOT/'protocol-r2.md').read_bytes())
 assert lock['study_sha256']==sha(Path(__file__).read_bytes())
 assert lock['source_sha256_expected']==RAW_SHA
 meta()
def fetch():
 verify_lock()
 p=ROOT/'source.parquet'
 if p.exists() or (ROOT/'capture-attempt.json').exists(): raise RuntimeError('ONE GET ONLY')
 dump('capture-attempt.json',{'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'source':URL,'expected_sha256':RAW_SHA})
 class R(urllib.request.HTTPRedirectHandler):
  def redirect_request(self, req, fp, code, msg, headers, newurl):
   u=urllib.parse.urlparse(newurl)
   if u.scheme!='https' or not (u.hostname=='huggingface.co' or u.hostname.endswith('.xethub.hf.co') or u.hostname.endswith('.huggingface.co') or u.hostname.endswith('.hf.co')):raise RuntimeError('unexpected CDN')
   return super().redirect_request(req,fp,code,msg,headers,newurl)
 with urllib.request.build_opener(R).open(urllib.request.Request(URL,headers={'User-Agent':'DF-FR personal noncommercial research'}),timeout=60) as r:
  assert r.status==200
  b=r.read(16*1024*1024+1); assert len(b)<=16*1024*1024
  if sha(b)!=RAW_SHA or b[:4]!=b'PAR1' or b[-4:]!=b'PAR1':raise RuntimeError('FILE INTEGRITY HOLD')
  with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  receipt={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':r.status,'bytes':len(b),'sha256':sha(b),'fixed_release':'dd1054254c4501776432caa6d7ce5ecd9586f6a9','content_type':r.headers.get('Content-Type'),'final_host':urllib.parse.urlparse(r.url).hostname}
 dump('capture-receipt.json',receipt);print(json.dumps(receipt))
def main():
 verify_lock()
 import duckdb
 assert duckdb.__version__=='1.2.2'
 p=ROOT/'source.parquet'; assert sha(p.read_bytes())==RAW_SHA
 con=duckdb.connect(':memory:',config={'threads':1,'memory_limit':'256MB','enable_external_access':'true'})
 schema=con.execute('DESCRIBE SELECT * FROM read_parquet(?)',[str(p)]).fetchall()
 cols={x[0].lower():x[1] for x in schema}
 assert all(x in cols for x in ('signalname','port','date','ret','signallag','nlong','nshort')),cols
 sql="""SELECT signalname,port,cast(date as date),ret,signallag,Nlong,Nshort FROM read_parquet(?) WHERE signalname in ('High52','Mom6m','Mom12m') AND port in ('01','02','03','04','05') AND date>=date '1990-01-01' AND date<date '2020-01-01' ORDER BY signalname,date,port"""
 rows=con.execute(sql,[str(p)]).fetchall()
 vals={};nlong={};sign={};dates={}
 for s,g,d,r,l,n,z in rows:
  assert s in SIGNALS and g in PORTS and isinstance(d,dt.date) and all(isinstance(v,(float,int,dec.Decimal)) and math.isfinite(v) for v in (r,l,n,z))
  assert r>-100 and n>0 and n==int(n) and z==0
  m=d.year*100+d.month;k=s,m,g;assert k not in vals
  vals[k]=D(str(r))/100; nlong[k]=int(n);sign[k]=D(str(l));dates.setdefault(m,set()).add(d.isoformat())
 ms=months(199001,201912); assert len(ms)==360 and len(vals)==5400 and set(dates)==set(ms) and all(len(v)==1 for v in dates.values())
 assert all((s,m,g) in vals for s in SIGNALS for m in ms for g in PORTS)
 # Author formation months are June and increments of original holding interval; returns are assigned to next month.
 # During stale held assignments the lagged CURRENT signal (not the formation signal) may reorder.
 formed={'High52':{1,7},'Mom6m':{1,4,7,10},'Mom12m':{1,4,7,10}}
 def ordered(s,m):return all(sign[s,m,g]<=sign[s,m,h] for g,h in zip(PORTS,PORTS[1:]))
 # Even nominal formation-return month can carry stale prior assignments for absent source records; direction is an author-label contract, not a per-return-month rank test.
 signal_checks={'formation_months':{s:sum(m%100 in formed[s] for m in ms) for s in SIGNALS},'formation_months_with_crossings':{s:sum(m%100 in formed[s] and not ordered(s,m) for m in ms) for s in SIGNALS},'held_months_with_crossings':{s:sum(m%100 not in formed[s] and not ordered(s,m) for m in ms) for s in SIGNALS}}
 # Independent direct SQL aggregation, compare source values to separately selected grouped SQL.
 direct=con.execute("""SELECT signalname,port,extract(year from date)*100+extract(month from date) as ym,count(*),sum(ret),sum(Nlong),sum(Nshort) FROM read_parquet(?) WHERE signalname in ('High52','Mom6m','Mom12m') AND port in ('01','02','03','04','05') AND date>=date '1990-01-01' AND date<date '2020-01-01' GROUP BY ALL""",[str(p)]).fetchall()
 assert len(direct)==5400
 source_check=0
 for s,g,m,n,r,nl,ns in direct:
  k=s,int(m),g; assert n==1 and abs(float(vals[k]*100)-float(r))<1e-9 and nl==nlong[k] and ns==0;source_check+=4
 con.close()
 assert sha(KERNEL.read_bytes())==KERNEL_SHA
 spec=importlib.util.spec_from_file_location('faber_kernel',KERNEL);kernel=importlib.util.module_from_spec(spec);spec.loader.exec_module(kernel)
 def outer(w,rf,fee):
  weights=[D(str(x)) for x in w];prev=[D(0)]*5+[D(1)];pv=[float(x) for x in prev];wealth=D(1);fw=1.;peak=D(1);dd=D(0);ret=[];turn=[];checks=0
  for seq in rf:
   seq=list(seq)+[D(0)];cost=D(fee)/10000;T=sum(abs(x-y) for x,y in zip(weights,prev));gross=sum(x*y for x,y in zip(weights,seq));net=(1-cost*T)*(1+gross)-1
   prev=[x*(1+y)/(1+gross) for x,y in zip(weights,seq)];fr,ft,pv=kernel.step([float(x) for x in weights],pv,[float(x) for x in seq],fee/10000,False);fw*=1+fr;wealth*=1+net
   assert abs(fr-float(net))<1e-11 and abs(ft-float(T))<1e-11 and abs(fw/float(wealth)-1)<1e-10 and all(abs(x-float(y))<1e-11 for x,y in zip(pv,prev));checks+=9
   peak=max(peak,wealth);dd=min(dd,wealth/peak-1);ret.append(float(net));turn.append(float(T))
  return {'wealth':float(wealth),'annualized_return':float(wealth)**(12/len(rf))-1,'annualized_vol_sample':statistics.stdev(ret)*math.sqrt(12),'max_drawdown_monthly':float(dd),'mean_outer_l1':statistics.mean(turn),'cum_log_wealth':math.log(float(wealth))},checks
 def block(x):
  rng=random.Random(129);n=len(x);assert n%12==0
  a=[]
  for _ in range(2000):
   y=[x[(j+i)%n] for j in [rng.randrange(n) for _ in range(n//12)] for i in range(12)];a.append(statistics.mean(y))
  a.sort();return {'mean_monthly_percent':statistics.mean(x),'circular_block_12m_descriptive_95':[a[49],a[1949]]}
 out={};checks=source_check
 for phase,a,b in PERIODS:
  mm=months(a,b);arms={};contrast={}
  for s in SIGNALS:
   rf=[[vals[s,m,g] for g in PORTS] for m in mm]
   means={g:statistics.mean(float(vals[s,m,g]*100) for m in mm) for g in PORTS}
   w=[([D(1) if i==j else D(0) for i in range(5)]+[D(0)]) for j in range(5)]
   w.append([D('0.2')]*5+[D(0)])
   r={}
   for label,ww in zip(PORTS+('EW5',),w):
    rr={}
    for fee in COST:
     m,c=outer(ww,rf,fee);checks+=c;rr[str(fee)]=m
    r[label]=rr
   arms[s]={'source_means_monthly_percent':means,'nlong_mean':{g:statistics.mean(nlong[s,m,g] for m in mm) for g in PORTS},'paths_outer_cost_only':r}
   contrast[s+'_05_minus_01']=block([float((vals[s,m,'05']-vals[s,m,'01'])*100) for m in mm])
  for s in SIGNALS[1:]:
   contrast['High52_05_minus_'+s+'_05']=block([float((vals['High52',m,'05']-vals[s,m,'05'])*100) for m in mm])
  c={}
  for fee in COST:
   c[str(fee)],ck=outer([D(0)]*5+[D(1)],[[D(0)]*5 for _ in mm],fee);checks+=ck
  out[phase]={'months':len(mm),'all_family_arms':arms,'paired_gross_source_contrasts':contrast,'cash_artificial':c}
 receipt={'scope':'EXPOSED HISTORICAL AUTHOR VW QUINTILE SLEEVES; OUTER COST ONLY; NO INDEPENDENT OOS OR TRADABLE STRATEGY','source_sha256':RAW_SHA,'rows':len(rows),'columns':cols,'independent_arithmetic_checks':checks,'source_sql_checks':source_check,'signal_structure_checks':signal_checks,'fixed_arms_risky':18,'cash':1,'phases':out}
 dump('economic-summary.json',receipt)
 print(json.dumps({'rows':len(rows),'checks':checks,'scope':receipt['scope'],'phase_contrasts':{p:out[p]['paired_gross_source_contrasts'] for p in out},'top_path_25bp':{p:{s:out[p]['all_family_arms'][s]['paths_outer_cost_only']['05']['25'] for s in SIGNALS} for p in out}},allow_nan=False))
if __name__=='__main__':
 os.umask(0o077);q=argparse.ArgumentParser();q.add_argument('mode',choices=('fetch','score'));a=q.parse_args();fetch() if a.mode=='fetch' else main()
