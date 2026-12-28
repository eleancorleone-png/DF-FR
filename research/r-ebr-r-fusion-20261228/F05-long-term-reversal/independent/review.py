import csv,io,zipfile,hashlib,json,math,re,sys,random,statistics
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D,getcontext
from collections import Counter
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
def unzip(raw,enc):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  ii=z.infolist();need(len(ii)==1 and not ii[0].is_dir() and ii[0].file_size<=32000000 and z.testzip() is None,'zip_crc')
  return csv.reader(io.StringIO(z.read(ii[0]).decode(enc)))
def fraction(s):
 x=F(s);need(x>-100 and x not in (F('-99.99'),F(-999)),'required_value');return x/100
TRAIN=list(range(index(196407),index(201306)+1));EVAL=list(range(index(201407),index(202406)+1))
COST=(0,.001,.0025,.005)
ARMS={'LOSER':[F(1,2),0,0,F(1,2),0,0,0,0],'NEUTRAL':[0,F(1,2),0,0,F(1,2),0,0,0],'WINNER':[0,0,F(1,2),0,0,F(1,2),0,0],'EW6':[F(1,6)]*6+[0,0],'MARKET':[0]*6+[1,0],'RF':[0]*7+[1]}
def solve(mat,vec):
 a=[list(r)+[v] for r,v in zip(mat,vec)]
 for i in range(len(a)):
  j=max(range(i,len(a)),key=lambda j:abs(a[j][i]));need(a[j][i]!=0,'normal_equation_rank')
  a[i],a[j]=a[j],a[i];pivot=a[i][i];a[i]=[x/pivot for x in a[i]]
  for j in range(i+1,len(a)):
   scale=a[j][i];a[j]=[x-scale*y for x,y in zip(a[j],a[i])]
 x=[F(0)]*len(a)
 for i in range(len(a)-1,-1,-1):x[i]=a[i][-1]-sum(a[i][j]*x[j] for j in range(i+1,len(a)))
 need(all(sum(a*b for a,b in zip(row,x))==v for row,v in zip(mat,vec)),'exact_normal_equations')
 return x
def spread(r,s,win=False):
 k=2 if win else 1
 if s==0:return r[0]-r[k]
 if s==1:return r[3]-r[3+k]
 return (r[0]-r[k]+r[3]-r[3+k])/2
def main(root,rfpath):
 src=read(root/'source.zip');rfb=read(rfpath);lock_b=read(root/'actual/training-beta-lock-private.json');agg_b=read(root/'actual/aggregate.json');attempt=read(root/'attempt.json')
 need(sha(src)=='2ff0d42b1002da38c5efebcbed35950dbc67501f02675371f5f84e595649735c' and sha(rfb)=='fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2','source_pins')
 lock=json.loads(lock_b);a=json.loads(agg_b);need(lock==a['train_beta'] and a['lock_sha256']==sha(lock_b) and a['source_sha256']==sha(src) and a['ff3_sha256']==sha(rfb) and a['kernel_sha256']=='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697','actual_binding')
 wanted=set(TRAIN+EVAL);marker=head=started=False;rows={}
 for r in unzip(src,'utf-8-sig'):
  r=[v.strip().lstrip('\ufeff') for v in r]
  if not marker:
   if len(r)==1 and re.search(r'average\s+value\s+weighted\s+returns\s*[-]+\s*monthly',r[0],re.I):marker=True
   continue
  if not head:
   if len(r)==7:need(r==['','SMALL LoPRIOR','ME1 PRIOR2','SMALL HiPRIOR','BIG LoPRIOR','ME2 PRIOR2','BIG HiPRIOR'],'reversal_header');head=True
   continue
  if len(r)!=7 or not re.fullmatch('[0-9]{6}',r[0]):
   if started:break
   continue
  started=True;m=index(r[0])
  if m not in wanted:continue
  need(m not in rows,'reversal_unique');rows[m]=[fraction(v) for v in r[1:]]
 ff={};head=started=False
 for r in unzip(rfb,'ascii'):
  r=[x.strip() for x in r]
  if r==['','Mkt-RF','SMB','HML','RF']:
   if head:break
   head=True;continue
  if not r or not re.fullmatch('[0-9]{6}',r[0]):
   if started:break
   continue
  need(head and len(r)==5,'ff_header');started=True;m=index(r[0])
  if m not in wanted:continue
  need(m not in ff,'ff_unique');ff[m]=[fraction(v) for v in r[1:]]
 need(set(rows)==set(ff)==wanted and len(TRAIN)==a['train_months']==588 and len(EVAL)==a['eval_months']==120,'window_clocks')
 X=[[F(1)]+ff[m][:3] for m in TRAIN]
 XX=[[sum(r[i]*r[j] for r in X) for j in range(4)] for i in range(4)]
 betas={}
 for s,name in enumerate(('SMALL','BIG','EQUAL_SIZE')):
  y=[spread(rows[m],s) for m in TRAIN];xy=[sum(r[i]*v for r,v in zip(X,y)) for i in range(4)]
  x=solve(XX,xy);betas[name]=x[1:]
  cmp(x[0],lock[name]['alpha_train'],'train_alpha');cmp(mean(y),lock[name]['train_mean'],'train_mean')
  for i,v in enumerate(x[1:]):cmp(v,lock[name]['beta'][i],'train_beta')
 paths={}
 for arm,w in ARMS.items():
  for cost in COST:
   w=list(map(F,w));p=[F(0)]*7+[F(1)];weight=peak=D(1);dd=D(0);ln=[];gl=[];ret=[];turn=[]
   for m in EVAL:
    r=rows[m]+[ff[m][0]+ff[m][3],ff[m][3]];need(min(r)>-1,'portfolio_domain')
    g=sum(v*x for v,x in zip(w,r));t=sum(abs(v-z) for v,z in zip(w,p));f=(1+g)*(1-F(str(cost))*t)
    p=[v*(1+x)/(1+g) for v,x in zip(w,r)];ck(sum(p)==1 and f>0 and 0<=t<=2,'drift_l1')
    v=dec(f);weight*=v;peak=max(peak,weight);dd=min(dd,weight/peak-1);ln.append(v.ln());gl.append(dec(1+g).ln());ret.append(float(f-1));turn.append(t)
   paths[arm,cost]=ln
   o={'annual_net_log':12*mean(ln),'annual_gross_log':12*mean(gl),'annual_fee_log':12*mean([a-b for a,b in zip(ln,gl)]),'annual_vol':math.sqrt(12)*statistics.stdev(ret),'max_month_end_dd':dd,'annual_L1':12*mean(turn),'terminal_wealth':weight}
   for k,x in o.items():cmp(x,a['policy_metrics'][f'{arm}:{cost}'][k],k)
 rng=random.Random(20261228);draws=[[rng.randrange(120) for _ in range(10)] for _ in range(2000)]
 def interval(v,act,k):
  v=[dec(x) if isinstance(x,F) else x for x in v];pref=[D(0)]
  for x in v+v[:11]:pref.append(pref[-1]+x)
  blocks=[pref[i+12]-pref[i] for i in range(120)]
  sims=sorted(sum(blocks[j] for j in d)/10 for d in draws)
  cmp(12*mean(v),act['annual_delta'],k+'_mean')
  for q,t in zip((D('.025'),D('.975')),act['ci']):
   f=1999*q;i=int(f);cmp(sims[i]*(1-(f-i))+sims[i+1]*(f-i),t,k+'_ci')
 for c in COST:
  for x,y in [('LOSER','NEUTRAL'),('WINNER','NEUTRAL'),('LOSER','WINNER'),('LOSER','EW6'),('LOSER','MARKET')]:
   v=[g-h for g,h in zip(paths[x,c],paths[y,c])];act=a['contrasts'][f'{x}-{y}:{c}'];interval(v,act,'contrast')
   cmp(sum(z for m,z in zip(EVAL,v) if ym(m)%100==1)/10,act['jan_contribution_ann'],'january')
   cmp(sum(z for m,z in zip(EVAL,v) if ym(m)%100!=1)/10,act['nonjan_contribution_ann'],'nonjanuary')
 for s,name in enumerate(('SMALL','BIG','EQUAL_SIZE')):
  d=[spread(rows[m],s) for m in EVAL];f=[sum(x*y for x,y in zip(betas[name],ff[m][:3])) for m in EVAL];r=[x-y for x,y in zip(d,f)];v=[spread(rows[m],s,True) for m in EVAL]
  act=a['risk_diagnostic'][name]
  interval(d,act['gross_simple'],'gross_simple');interval(r,act['residual_simple'],'residual');interval(v,act['loser_minus_winner_gross'],'loser_winner_gross')
  cmp(12*mean(f),act['factor_contribution_annual'],'factor_contribution')
  ck(mean(d)==mean(f)+mean(r),'exact_attribution')
 pri=a['contrasts']['LOSER-NEUTRAL:0.0025'];ck(a['primary_status']==('SUPPORTED_SCOPED_DESCRIPTIVE' if pri['annual_delta']>=.005 and pri['ci'][0]>0 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'),'primary')
 print(json.dumps({'status':'PASS' if not bad else 'HOLD_INDEPENDENT','checks':n,'mismatches':sum(bad.values()),'categories':dict(bad),'max_absolute_errors':dict(worst),'train_months':len(TRAIN),'eval_months':len(EVAL),'policy_cost_paths':len(paths),'factor_fits':3,'economic_intervals':20,'factor_intervals':9,'paired_endpoints':58,'source_sha256':sha(src),'rf_sha256':sha(rfb),'lock_sha256':sha(lock_b),'aggregate_sha256':sha(agg_b),'attempt_sha256':sha(attempt),'primary_status':a['primary_status'],'source_gets':0},sort_keys=True))
try:main(Path(sys.argv[1]),Path(sys.argv[2]))
except BaseException as e:print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'checks':n,'mismatches':sum(bad.values()),'categories':dict(bad)}));sys.exit(2)
