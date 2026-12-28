import csv,io,zipfile,hashlib,json,math,re,sys,stat,random,statistics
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
def index(s):
 y,m=divmod(int(s),100);need(1<=m<=12,'month_valid')
 return 12*y+m-1
def ym(i):y,m=divmod(i,12);return y*100+m+1
def cmp(a,b,k):
 e=abs(float(a)-float(b));worst[k]=max(worst[k],e);ck(math.isclose(float(a),float(b),rel_tol=2e-10,abs_tol=2e-11),k)
def mean(x):return sum(x)/len(x)
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
first=index(197001);last=index(201912);rev=last
def main(root,retfile):
 raw=read(root/'source.xlsx');need(sha(raw)=='8bb59c9c1632fe78f2c6910abe38295adba288ae6f7e0f074189c3da8996eaa4','ipt_pin')
 targets_b=read(root/'actual/targets-private.json');actual_b=read(root/'actual/aggregate.json')
 target=json.loads(targets_b);a=json.loads(actual_b);attempt=read(root/'attempt.json')
 need(a['source_sha256']==sha(raw) and a['targets_sha256']==sha(targets_b) and a['kernel_sha256']=='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697','actual_binding')
 wanted={(v,k) for t in range(first,last+1) for v in (t-1,rev) for k in (t-2,t-14)}
 values={};heads={};obs=set()
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  need(z.testzip() is None,'xlsx_crc')
  shared=[''.join(v.text or '' for v in item.iter(NS+'t')) for item in E.fromstring(z.read('xl/sharedStrings.xml')).findall(NS+'si')]
  def v(c):
   val=c.findtext(NS+'v',default='')
   return shared[int(val)] if c.attrib.get('t')=='s' and val else val
  def col(c):return re.match('[A-Z]+',c.attrib['r'])[0]
  with z.open('xl/worksheets/sheet1.xml') as source:
   for event,row in E.iterparse(source,events=('end',)):
    if row.tag!=NS+'row':continue
    cs=[c for c in row if c.find(NS+'v') is not None]
    if not cs:row.clear();continue
    if row.attrib['r']=='1':
     need(v(cs[0])=='DATE' and col(cs[0])=='A','date_header')
     for c in cs[1:]:
      m=re.fullmatch(r'IPT(\d\d)M(\d{1,2})',v(c));need(m is not None,'vintage_format')
      y,mo=map(int,m.groups());yy=1900+y if y>=62 else 2000+y
      heads[col(c)]=index(yy*100+mo)
     need(len(heads)==769 and len(set(heads.values()))==769,'vintage_count')
    else:
     need(col(cs[0])=='A','obs_col');k=v(cs[0]);need(re.fullmatch(r'\d{4}:\d{2}',k) is not None,'obs_format');ix=index(k.replace(':',''))
     need(ix not in obs,'obs_unique');obs.add(ix)
     for c in cs[1:]:
      vi=heads[col(c)]
      if (vi,ix) not in wanted:continue
      try:q=F(v(c))
      except (ValueError,ZeroDivisionError):continue
      if q>0:values[vi,ix]=q
    row.clear()
 def signal(v,a,b):
  x=values.get((v,a));y=values.get((v,b))
  return None if x is None or y is None else int(x>y)
 arms=['PIT','STATIC','REVERSE','REVISED_LOOKAHEAD_DIAGNOSTIC','ALL_CASH'];schedule=[];active=up=disagree=0
 def w(q):return [(1-q)/2,q/2,q/2,(1-q)/2,F(0)]
 for t,s in zip(range(first,last+1),target):
  v=t-1;k=t-2;l=t-14;pit=signal(v,k,l);rv=signal(rev,k,l);ok=pit is not None and rv is not None
  ck(s['t']==ym(t) and s['vintage']==ym(v) and s['obs']==[ym(k),ym(l)] and s['pit']==pit and s['revised']==rv and s['active']==ok,'target_clock_signal')
  q=F(65,100) if pit==1 else F(35,100);q2=F(65,100) if rv==1 else F(35,100)
  ws={'PIT':w(q if ok else F(1,2)),'STATIC':w(F(1,2)),'REVERSE':w(1-q if ok else F(1,2)),'REVISED_LOOKAHEAD_DIAGNOSTIC':w(q2 if ok else F(1,2)),'ALL_CASH':[F(0)]*4+[F(1)]}
  for name,x in ws.items():
   ck(sum(x)==1 and len(x)==5 and all(v>=0 for v in x),'weight_domain')
   ck(all(math.isclose(float(v),w0,abs_tol=1e-15,rel_tol=1e-15) for v,w0 in zip(x,s['targets'][name])),'target_weights')
  schedule.append(ws);active+=ok;up+=ok and pit==1;disagree+=ok and pit!=rv
 need(len(target)==len(schedule)==600,'target_count');ck(active==a['active'] and up==a['pit_up_active'] and disagree==a['revised_pit_disagree_active'],'signal_counts')
 rb=read(retfile);need(sha(rb)=='1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f' and a['return_sha256']==sha(rb),'ret_pin')
 with zipfile.ZipFile(io.BytesIO(rb)) as z:
  ii=z.infolist();need(len(ii)==1 and not ii[0].is_dir() and ii[0].filename.lower().endswith('.csv') and z.testzip() is None,'ret_zip')
  data=z.read(ii[0])
 rows=csv.reader(io.StringIO(data.decode('utf-8-sig')));marker=header=started=False;ret=[];names=['nodur','durbl','manuf','enrgy','hitec','telcm','shops','hlth','utils','other']
 for row in rows:
  row=[x.strip() for x in row]
  if not marker:
   if len(row)==1 and re.search(r'average\s+value\s+weighted\s+returns\s*[-]+\s*monthly',row[0],re.I):marker=True
   continue
  if not header:
   if len(row)==11 and [v.lower() for v in row[1:]]==names:header=True
   continue
  if len(row)!=11 or not re.fullmatch('[0-9]{6}',row[0]):
   if started:break
   continue
  started=True;t=index(row[0])
  if t>last:break
  if t<first:continue
  need(t==first+len(ret),'return_calendar')
  v=[F(row[k]) for k in (1,2,3,9)]
  need(all(x not in (F('-99.99'),F(-999)) and x>-100 for x in v),'return_domain')
  ret.append([x/100 for x in v]+[F(0)])
 need(len(ret)==600,'return_count')
 costs=(0,.001,.0025,.005);paths={}
 def dec(q):return D(q.numerator)/D(q.denominator)
 for name in arms:
  for cost in costs:
   c=F(str(cost));prev=[F(0)]*4+[F(1)];lognet=[];loggross=[];turn=[];net=[];wealth=D(1);peak=D(1);dd=D(0)
   for ws,rs in zip(schedule,ret):
    w=ws[name];t=sum(abs(x-y) for x,y in zip(w,prev));g=sum(x*y for x,y in zip(w,rs));v=(1+g)*(1-c*t);prev=[x*(1+y)/(1+g) for x,y in zip(w,rs)]
    ck(v>0 and sum(prev)==1 and 0<=t<=2,'cash_drift_fee')
    vn=dec(v);gg=dec(1+g);wealth*=vn;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
    lognet.append(vn.ln());loggross.append(gg.ln());turn.append(t);net.append(float(v-1))
   key=f'{name}:{cost}';paths[key]=lognet
   res={'ann_net_log':12*mean(lognet),'ann_gross_log':12*mean(loggross),'ann_cost_log':12*mean([x-y for x,y in zip(lognet,loggross)]),'ann_vol':statistics.stdev(net)*math.sqrt(12),'max_month_end_dd':dd,'ann_L1':12*mean(turn),'terminal_wealth':wealth}
   for k,x in res.items():cmp(x,a['stats'][key][k],k)
 rng=random.Random(20261228);draws=[[rng.randrange(600) for _ in range(50)] for _ in range(2000)]
 for x,y in [('PIT','STATIC'),('REVERSE','STATIC'),('REVISED_LOOKAHEAD_DIAGNOSTIC','PIT')]:
  for cost in costs:
   v=[u-w for u,w in zip(paths[f'{x}:{cost}'],paths[f'{y}:{cost}'])]
   pref=[D(0)]
   for q in v+v[:11]:pref.append(pref[-1]+q)
   blocks=[pref[i+12]-pref[i] for i in range(600)]
   sims=sorted(sum(blocks[j] for j in row)/50 for row in draws)
   rr=a['contrasts'][f'{x}-{y}:{cost}'];cmp(12*mean(v),rr['ann_delta'],'paired_delta')
   for q,x0 in zip((D('.025'),D('.975')),rr['ci']):
    v0=1999*q;i=int(v0);cmp(sims[i]*(1-(v0-i))+sims[i+1]*(v0-i),x0,'paired_ci')
 pri=a['contrasts']['PIT-STATIC:0.0025'];ck(a['primary_status']==('SUPPORTED_SCOPED_DESCRIPTIVE' if pri['ann_delta']>=.005 and pri['ci'][0]>0 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'),'primary')
 print(json.dumps({'status':'PASS' if not bad else 'HOLD_INDEPENDENT','checks':n,'mismatches':sum(bad.values()),'categories':dict(bad),'max_absolute_errors':dict(worst),'months':len(schedule),'active':active,'up':up,'revision_disagreements':disagree,'input_sha256':sha(raw),'return_sha256':sha(rb),'targets_sha256':sha(targets_b),'aggregate_sha256':sha(actual_b),'attempt_sha256':sha(attempt),'policy_cost_paths':20,'paired_intervals':12,'paired_endpoints':24,'primary_status':a['primary_status'],'source_gets':0},sort_keys=True))
try:main(Path(sys.argv[1]),Path(sys.argv[2]))
except BaseException as e:print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'checks':n,'mismatches':sum(bad.values()),'categories':dict(bad)}));sys.exit(2)
