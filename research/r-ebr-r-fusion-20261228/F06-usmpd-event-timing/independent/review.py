import csv,io,zipfile,hashlib,json,math,re,sys,random,statistics,datetime as dt
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D,getcontext
from collections import Counter,defaultdict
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
def index(s):y,m=divmod(int(s),100);need(1<=m<=12,'month_valid');return y*12+m-1
def ym(i):y,m=divmod(i,12);return y*100+m+1
def mi(d):return d.year*12+d.month-1
def frac(s):
 try:return F(s)
 except (ValueError,TypeError,ZeroDivisionError):return None
def timestamp(s):
 x=frac(s)
 if x is None:raise ValueError()
 micros=round(x*86400*1000000)
 return dt.datetime(1899,12,30)+dt.timedelta(microseconds=micros)
TRAIN=list(range(index(199601),index(201306)+1));EVAL=list(range(index(201407),index(202406)+1));NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
COST=(0,.001,.0025,.005);ARMS=('LAGGED','STATIC','REVERSE','RANDOM','CASH')
def main(root,rfpath):
 src=read(root/'USMPD.xlsx');rfb=read(rfpath);lock_b=read(root/'actual/target-lock-private.json');agg_b=read(root/'actual/aggregate.json');attempt=read(root/'attempt.json')
 need(sha(src)=='5feac163a18b67d403b65007df31ee17d4e99c5d05d823f828908bb74b265bae' and sha(rfb)=='fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2','source_pins')
 a=json.loads(agg_b);lock=json.loads(lock_b)
 need(a['target_lock_sha256']==sha(lock_b) and a['source_sha256']==sha(src) and a['factor_sha256']==sha(rfb) and a['kernel_sha256']=='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697' and a['helper_sha256']=='4c8186b6e5f1c45c83e0f2b0b78faad752ec0d7c82e4d4ae342379e9d9c176c7','actual_binding')
 requested={i-1 for i in TRAIN+EVAL};wanted=requested|set(TRAIN+EVAL)
 with zipfile.ZipFile(io.BytesIO(src)) as z:
  need(z.testzip() is None,'xlsx_crc');wb=E.fromstring(z.read('xl/workbook.xml'))
  need([r.attrib['name'] for r in wb.find(NS+'sheets')]==['README','Statements','Press Conferences','Monetary Events','Minutes'],'sheet_identity')
  ss=[''.join(t.text or '' for t in s.iter(NS+'t')) for s in E.fromstring(z.read('xl/sharedStrings.xml')).findall(NS+'si')] if 'xl/sharedStrings.xml' in z.namelist() else []
  sheet=E.fromstring(z.read('xl/worksheets/sheet4.xml'))
 def val(c):
  if c is None:return None
  if c.attrib.get('t')=='inlineStr':return ''.join(v.text or '' for v in c.iter(NS+'t'))
  x=c.findtext(NS+'v')
  return ss[int(x)] if c.attrib.get('t')=='s' and x is not None else x
 seen=[];events=defaultdict(list);header=False
 for row in sheet.find(NS+'sheetData'):
  cells={re.match('[A-Z]+',c.attrib['r'])[0]:c for c in row}
  if not header:
   need(all(val(cells.get(k))==v for k,v in {'A':'Date','B':'date_time','D':'Unscheduled','E':'PC','G':'MP2','AG':'SP500'}.items()),'field_contract');header=True;continue
  d=timestamp(val(cells.get('A'))).date();need(d not in seen and d<=dt.date(2026,12,9),'event_date');seen.append(d)
  if mi(d) not in wanted:continue
  u=frac(val(cells.get('D')));pc=frac(val(cells.get('E')));shock=frac(val(cells.get('G')));response=frac(val(cells.get('AG')))
  try:clock=timestamp(val(cells.get('B')))
  except (ValueError,OverflowError):clock=None
  events[mi(d)].append((d,u,pc,shock,response,clock))
 need(len(seen)==281 and seen==sorted(seen) and seen[0]==dt.date(1994,2,4) and seen[-1]==dt.date(2026,12,9),'date_coverage')
 sig={}
 for i in requested:
  ev=events[i]
  if not ev:state='NO_RECORDED_EVENT';sign=0
  else:
   fails=set();s=F(0)
   for d,u,pc,x,y,clock in ev:
    if u!=0:fails.add('UNSCHEDULED_OR_UNKNOWN')
    if pc not in (0,1):fails.add('PC_UNKNOWN')
    if clock is None or clock.date()!=d or mi(clock+dt.timedelta(minutes=120 if pc==1 else 20))!=i:fails.add('CLOCK_UNKNOWN')
    if x is None:fails.add('MP2_MISSING')
    else:s+=x
   if fails:state='REFUSE_'+','.join(sorted(fails));sign=0
   else:sign=(s>0)-(s<0);state='POS' if sign>0 else 'NEG' if sign<0 else 'ZERO'
  sig[i]={'state':state,'sign':sign,'events':len(ev)}
  ck(sig[i]==lock['signal_states'][str(ym(i))],'signal_state')
 schedule={}
 for label,dates in [('train',TRAIN),('evaluation',EVAL)]:
  rng=random.Random(20261228);counts=Counter()
  for i in dates:
   info=sig[i-1];s=info['sign'];r=rng.choice((-1,1))
   ws={'LAGGED':F(3,5)-F(1,5)*s,'STATIC':F(3,5),'REVERSE':F(3,5)+F(1,5)*s,'RANDOM':F(3,5)+F(1,5)*r*abs(s),'CASH':F(0)}
   schedule[label,i]=ws;counts[info['state']]+=1
   for arm,x in ws.items():ck(abs(float(x)-lock['targets'][label][str(ym(i))][arm])<=1e-15,'target_weight')
  ck(dict(counts)==a['signal_states_train' if label=='train' else 'signal_states_eval'],'state_count')
  x=[];y=[];missing=excluded=0
  for m in dates:
   for d,u,pc,mp,sp,clock in events[m]:
    if u!=0:excluded+=1;continue
    if mp is None or sp is None:missing+=1;continue
    x.append(mp);y.append(sp)
  need(len(x)>1,'immediate_n');mx,my=mean(x),mean(y);xx=sum((v-mx)**2 for v in x);xy=sum((v-mx)*(w-my) for v,w in zip(x,y))
  out={'n':len(x),'missing_pairs':missing,'unscheduled_excluded':excluded,'slope_SP500_percent_per_MP2_pp':xy/xx,'cov':xy/(len(x)-1),'positive_shocks':sum(v>0 for v in x),'negative_shocks':sum(v<0 for v in x)}
  for k,v in out.items():cmp(v,a['immediate_train' if label=='train' else 'immediate_eval'][k],'immediate_'+k)
 with zipfile.ZipFile(io.BytesIO(rfb)) as z:
  ii=z.infolist();need(len(ii)==1 and not ii[0].is_dir() and z.testzip() is None,'rf_zip');txt=z.read(ii[0]).decode('ascii')
 ff={};header=started=False
 for row in csv.reader(io.StringIO(txt)):
  r=[x.strip() for x in row]
  if r==['','Mkt-RF','SMB','HML','RF']:
   if header:break
   header=True;continue
  if not r or not re.fullmatch('[0-9]{6}',r[0]):
   if started:break
   continue
  need(header and len(r)==5,'rf_header');started=True;m=index(r[0])
  if m not in EVAL:continue
  need(m not in ff,'rf_unique')
  f=[frac(x) for x in r[1:]];need(all(x is not None and x>-100 and x not in (F('-99.99'),F(-999)) for x in f),'ff_domain')
  ff[m]=[x/100 for x in f]
 need(set(ff)==set(EVAL) and len(TRAIN)==a['train_months']==210 and len(EVAL)==a['eval_months']==120,'window_clocks')
 paths={}
 for arm in ARMS:
  for cost in COST:
   prev=[F(0),F(1)];wealth=peak=D(1);dd=D(0);ln=[];gl=[];ret=[];turn=[];ws=[]
   for m in EVAL:
    f=ff[m];r=[f[0]+f[3],f[3]];q=schedule['evaluation',m][arm];w=[q,1-q];g=sum(x*y for x,y in zip(w,r));t=sum(abs(x-y) for x,y in zip(w,prev));v=(1+g)*(1-F(str(cost))*t)
    prev=[x*(1+y)/(1+g) for x,y in zip(w,r)];ck(sum(prev)==1 and v>0 and 0<=t<=2,'drift_l1')
    vd=dec(v);wealth*=vd;peak=max(peak,wealth);dd=min(dd,wealth/peak-1);ln.append(vd.ln());gl.append(dec(1+g).ln());ret.append(float(v-1));turn.append(t);ws.append(q)
   paths[arm,cost]=(ln,gl)
   o={'annual_net_log':12*mean(ln),'annual_gross_log':12*mean(gl),'annual_fee_log':12*mean([a-b for a,b in zip(ln,gl)]),'annual_vol':math.sqrt(12)*statistics.stdev(ret),'max_month_end_dd':dd,'annual_L1':12*mean(turn),'mean_stock_weight':mean(ws),'terminal_wealth':wealth}
   for k,x in o.items():cmp(x,a['metrics'][f'{arm}:{cost}'][k],k)
 rng=random.Random(20261228);draws=[[rng.randrange(120) for _ in range(10)] for _ in range(2000)]
 for c in COST:
  for arm in ('LAGGED','REVERSE','RANDOM'):
   ln,gl=paths[arm,c];bl,bg=paths['STATIC',c];v=[x-y for x,y in zip(ln,bl)];gross=12*mean([x-y for x,y in zip(gl,bg)]);net=12*mean(v);act=a['contrasts'][f'{arm}-STATIC:{c}']
   for k,x in [('annual_delta',net),('gross_annual_log_delta',gross),('outer_fee_log_delta',net-gross),('gross_simple_exposure_delta',12*mean([(schedule['evaluation',m][arm]-F(3,5))*ff[m][0] for m in EVAL]))]:cmp(x,act[k],k)
   pref=[D(0)]
   for x in v+v[:11]:pref.append(pref[-1]+x)
   blocks=[pref[i+12]-pref[i] for i in range(120)]
   sims=sorted(sum(blocks[j] for j in d)/10 for d in draws)
   for q,t in zip((D('.025'),D('.975')),act['ci']):
    f=1999*q;i=int(f);cmp(sims[i]*(1-(f-i))+sims[i+1]*(f-i),t,'contrast_ci')
 pri=a['contrasts']['LAGGED-STATIC:0.0025'];ck(a['status']==('SUPPORTED_SCOPED_DESCRIPTIVE' if pri['annual_delta']>=.005 and pri['ci'][0]>0 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'),'primary')
 print(json.dumps({'status':'PASS' if not bad else 'HOLD_INDEPENDENT','checks':n,'mismatches':sum(bad.values()),'categories':dict(bad),'max_absolute_errors':dict(worst),'event_calendar_dates':len(seen),'train_months':len(TRAIN),'eval_months':len(EVAL),'policy_cost_paths':len(paths),'paired_intervals':12,'paired_endpoints':24,'source_sha256':sha(src),'rf_sha256':sha(rfb),'lock_sha256':sha(lock_b),'aggregate_sha256':sha(agg_b),'attempt_sha256':sha(attempt),'primary_status':a['status'],'source_gets':0},sort_keys=True))
try:main(Path(sys.argv[1]),Path(sys.argv[2]))
except BaseException as e:print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'checks':n,'mismatches':sum(bad.values()),'categories':dict(bad)}));sys.exit(2)
