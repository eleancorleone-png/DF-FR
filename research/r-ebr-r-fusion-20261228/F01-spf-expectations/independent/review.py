import csv,io,zipfile,hashlib,json,math,re,sys,stat,random,statistics,datetime
from pathlib import Path
from collections import Counter
from fractions import Fraction as F
from decimal import Decimal as D,getcontext
from xml.etree import ElementTree as E
getcontext().prec=45
n=0;bad=Counter();worst=Counter()
def ck(v,k):
 global n
 n+=1
 if not v:bad[k]+=1
def need(v,k):
 ck(v,k)
 if not v:raise ValueError(k)
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
 need(p.is_file() and not p.is_symlink(),'regular_file')
 return p.read_bytes()
def cmp(a,b,k):
 e=abs(float(a)-float(b));worst[k]=max(worst[k],e);ck(math.isclose(float(a),float(b),rel_tol=2e-10,abs_tol=2e-11),k)
def mean(x):return sum(x)/len(x)
def dec(x):return D(x.numerator)/D(x.denominator)
Q0=1996*4;Q1=2023*4+3;NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
def qstart(q):
 y,i=divmod(q,4);return datetime.date(y,3*i+1,1)
def parse_date(s):
 x,y,z=map(int,s.rstrip('*').split('/'));return datetime.date(z if z>=100 else 1900+z if z>=90 else 2000+z,x,y)
def main(root,retfile):
 source=read(root/'spf.xlsx');cal_b=read(root/'release-dates.txt');target_b=read(root/'actual/targets-private.json');actual_b=read(root/'actual/aggregate.json');attempt_b=read(root/'attempt.json')
 need(sha(source)=='57492debe6cb742e9456a6b930f5a798a4ade7a58ffca7d68f19a865666abf16' and sha(cal_b)=='b5dd7c4c4b9114e455c3cce4aa55f6d90283e10b6fd34d781e46f2533812f390','source_pins')
 a=json.loads(actual_b);targets=json.loads(target_b);need(a['source_sha256']==sha(source) and a['calendar_sha256']==sha(cal_b) and a['targets_sha256']==sha(target_b) and a['kernel_sha256']=='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697','actual_binding')
 cal={};year=None
 for line in cal_b.decode('ascii').splitlines():
  tok=line.split()
  if len(tok)==4 and re.fullmatch('[0-9]{4}',tok[0]) and re.fullmatch('Q[1-4]',tok[1]):year=int(tok.pop(0))
  if len(tok)!=3 or not re.fullmatch('Q[1-4]',tok[0]) or not all(re.fullmatch(r'[0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4}\**',v) for v in tok[1:]):continue
  need(year is not None,'calendar_year');q=year*4+int(tok[0][1])-1
  if not Q0-13<=q<=Q1-1:continue
  due,rel=map(parse_date,tok[1:]);need(q not in cal and rel>=due,'release_clock');cal[q]=rel
 with zipfile.ZipFile(io.BytesIO(source)) as z:
  need(z.testzip() is None,'spf_crc')
  shared=[''.join(t.text or '' for t in x.iter(NS+'t')) for x in E.fromstring(z.read('xl/sharedStrings.xml')).findall(NS+'si')]
  rootxml=E.fromstring(z.read('xl/worksheets/sheet1.xml'))
 def val(c):
  x=c.findtext(NS+'v',default='');return shared[int(x)] if c.attrib.get('t')=='s' and x else x
 probs={};seen=set();header=False
 for row in rootxml.findall(NS+'sheetData/'+NS+'row'):
  c={re.match('[A-Z]+',v.attrib['r'])[0]:v for v in row if v.find(NS+'v') is not None}
  if not c:continue
  if row.attrib['r']=='1':
   need([val(c[k]) for k in 'ABCDEFG']==['YEAR','QUARTER','RECESS1','RECESS2','RECESS3','RECESS4','RECESS5'],'spf_header');header=True;continue
  yy,qq=F(val(c['A'])),F(val(c['B']));need(header and yy.denominator==qq.denominator==1 and 1<=qq<=4,'spf_quarter')
  q=int(yy)*4+int(qq)-1
  if not Q0-13<=q<=Q1-1:continue
  need(q not in seen,'spf_unique');seen.add(q)
  if 'D' not in c:continue
  try:v=F(val(c['D']))
  except (ValueError,ZeroDivisionError):continue
  if 0<=v<=100:probs[q]=v/100
 schedule=[];rng=random.Random(20261228);active=up=down=neutral=0
 arms=['PIT','STATIC','REVERSE','RANDOM_SIGN','RF']
 for q,record in zip(range(Q0,Q1+1),targets):
  pred=q-1;hist=range(q-13,q-1)
  ok=pred in probs and pred in cal and cal[pred]<qstart(q) and all(v in probs and v in cal and cal[v]<cal[pred] for v in hist)
  sign=1 if rng.randrange(2) else -1
  p=probs[pred] if ok else None;mu=mean([probs[v] for v in hist]) if ok else None;d=-F(2,5)*(p-mu) if ok else F(0)
  ck(record['quarter']==q and record['survey_quarter']==pred and record['release']==(cal[pred].isoformat() if pred in cal else None) and record['active']==ok and record['sign']==sign,'quarter_release_binding')
  for key,x in [('p',p),('mu',mu),('d',d)]:
   w=record[key];ck(w is None if x is None else w is not None and abs(x-F(w))<=F('1e-25'),'forecast_math')
  eq={'PIT':F(3,5)+d,'STATIC':F(3,5),'REVERSE':F(3,5)-d,'RANDOM_SIGN':F(3,5)+sign*abs(d),'RF':F(0)}
  weights={arm:[x,1-x] for arm,x in eq.items()}
  for arm,x in weights.items():ck(all(math.isclose(float(v),w,rel_tol=1e-15,abs_tol=1e-15) for v,w in zip(x,record['targets'][arm])),'target_weights')
  schedule.append(weights);active+=ok;up+=d>0;down+=d<0;neutral+=d==0
 need(len(schedule)==len(targets)==112,'quarter_count');ck(a['active']==active and a['positive_tilt']==up and a['negative_tilt']==down and a['neutral_tilt']==neutral,'signal_counts')
 rb=read(retfile);need(sha(rb)=='fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2' and a['market_sha256']==sha(rb),'market_pin')
 with zipfile.ZipFile(io.BytesIO(rb)) as z:
  ii=z.infolist();need(len(ii)==1 and not ii[0].is_dir() and z.testzip() is None,'market_zip');data=z.read(ii[0])
 rows=csv.reader(io.StringIO(data.decode('ascii')));header=False;started=False;monthly={}
 for row in rows:
  r=[x.strip() for x in row]
  if r==['','Mkt-RF','SMB','HML','RF']:
   if header:break
   header=True;continue
  if not r or not re.fullmatch('[0-9]{6}',r[0]):
   if started:break
   continue
  need(header and len(r)==5,'market_header');started=True;m=int(r[0])
  if m>202312:break
  if m<199601:continue
  need(m not in monthly,'market_unique')
  x,rf=F(r[1]),F(r[4]);need(x not in (F('-99.99'),F(-999)) and rf not in (F('-99.99'),F(-999)),'market_missing')
  v=[(x+rf)/100,rf/100];need(min(v)>-1,'market_domain');monthly[m]=v
 need(len(monthly)==336,'month_count')
 rr=[]
 for q in range(Q0,Q1+1):
  y,i=divmod(q,4);v=[F(1),F(1)]
  for month in range(1+i*3,4+i*3):
   for j in range(2):v[j]*=1+monthly[y*100+month][j]
  rr.append([x-1 for x in v])
 paths={};costs=(0,.001,.0025,.005)
 for arm in arms:
  for cost in costs:
   c=F(str(cost));prev=[F(0),F(1)];ln=[];gln=[];turn=[];net=[];wealth=peak=D(1);dd=D(0);eq=[]
   for ws,r in zip(schedule,rr):
    w=ws[arm];t=sum(abs(x-y) for x,y in zip(w,prev));g=sum(x*y for x,y in zip(w,r));m=(1+g)*(1-c*t);prev=[x*(1+y)/(1+g) for x,y in zip(w,r)]
    ck(m>0 and sum(prev)==1 and 0<=t<=2,'cash_drift_fee')
    z=dec(m);wealth*=z;peak=max(peak,wealth);dd=min(dd,wealth/peak-1);ln.append(z.ln());gln.append(dec(1+g).ln());turn.append(t);net.append(float(m-1));eq.append(w[0])
   key=f'{arm}:{cost}';paths[key]=ln
   res={'annual_net_log':4*mean(ln),'annual_gross_log':4*mean(gln),'annual_fee_log':4*mean([x-y for x,y in zip(ln,gln)]),'annual_vol':2*statistics.stdev(net),'quarter_end_dd':dd,'annual_L1':4*mean(turn),'mean_equity':mean(eq),'annual_ceq_gamma3':4*(statistics.mean(net)-1.5*statistics.variance(net)),'terminal_wealth':wealth,'worst_quarter':min(net)}
   for k,x in res.items():cmp(x,a['metrics'][key][k],k)
 rng=random.Random(20261228);draws=[[rng.randrange(112) for _ in range(28)] for _ in range(2000)]
 for x,y in [('PIT','STATIC'),('REVERSE','STATIC'),('RANDOM_SIGN','STATIC'),('PIT','REVERSE'),('PIT','RANDOM_SIGN')]:
  for cost in costs:
   v=[u-w for u,w in zip(paths[f'{x}:{cost}'],paths[f'{y}:{cost}'])]
   pref=[D(0)]
   for q in v+v[:3]:pref.append(pref[-1]+q)
   blocks=[pref[i+4]-pref[i] for i in range(112)]
   sims=sorted(sum(blocks[j] for j in row)/28 for row in draws)
   rec=a['contrasts'][f'{x}-{y}:{cost}'];cmp(4*mean(v),rec['annual_log_delta'],'paired_delta')
   cmp(4*mean(v[:56]),rec['1996_2009_annual_log_delta'],'subperiod');cmp(4*mean(v[56:]),rec['2010_2023_annual_log_delta'],'subperiod')
   for q,x0 in zip((D('.025'),D('.975')),rec['ci']):
    i0=1999*q;i=int(i0);cmp(sims[i]*(1-(i0-i))+sims[i+1]*(i0-i),x0,'paired_ci')
 x=[v[0]-v[1] for v in rr];d=[s['PIT'][0]-F(3,5) for s in schedule];mux,mud=mean(x),mean(d);ex=4*mux*mud;cov=4*mean([(a-mud)*(b-mux) for a,b in zip(d,x)]);gross=4*mean([a*b for a,b in zip(d,x)])
 ck(gross==ex+cov,'exact_attribution')
 for k,v in [('annual_diff',gross),('mean_exposure_term',ex),('covariance_term',cov)]:cmp(v,a['gross_arithmetic_attribution'][k],'attribution')
 pri=a['contrasts']['PIT-STATIC:0.0025'];ck(a['primary_status']==('SUPPORTED_SCOPED_DESCRIPTIVE' if pri['annual_log_delta']>=.005 and pri['ci'][0]>0 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'),'primary')
 print(json.dumps({'status':'PASS' if not bad else 'HOLD_INDEPENDENT','checks':n,'mismatches':sum(bad.values()),'categories':dict(bad),'max_absolute_errors':dict(worst),'quarters':112,'months':336,'active':active,'positive_tilt':up,'negative_tilt':down,'neutral_tilt':neutral,'source_sha256':sha(source),'calendar_sha256':sha(cal_b),'return_sha256':sha(rb),'targets_sha256':sha(target_b),'aggregate_sha256':sha(actual_b),'attempt_sha256':sha(attempt_b),'policy_cost_paths':20,'paired_intervals':20,'paired_endpoints':40,'primary_status':a['primary_status'],'source_gets':0},sort_keys=True))
try:main(Path(sys.argv[1]),Path(sys.argv[2]))
except BaseException as e:print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'checks':n,'mismatches':sum(bad.values()),'categories':dict(bad)}));sys.exit(2)
