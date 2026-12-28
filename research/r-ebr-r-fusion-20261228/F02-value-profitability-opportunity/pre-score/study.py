"""F02: exact two-offer slate mechanism and fixed conditional portfolio research."""
import argparse,csv,hashlib,importlib.util,io,itertools,json,math,random,re,statistics as st,zipfile
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path
PIN='a0ad1d0abd3a3db10ff315adfe03fcafaaf69f5d25b6005620a795862aed71d0'
RF='fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2'
KP='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697'
DOM=(1,4);OP=(1,2,3,4);SIZES=(1,2);COST=(0,.001,.0025,.005)
SLOTS=list(itertools.combinations(OP,2));MODE={'KNOWLEDGE':(1,2,4,8),'UNIFORM':(1,1,1,1),'REVERSE_PRIOR':(8,4,2,1)}
CELLS=list(itertools.product(SIZES,DOM,OP));N=len(CELLS)+1
HEADER=['']+[f'{("SMALL" if s==1 else "BIG")} {("LoBM" if b==1 else "HiBM")} {("LoOP" if o==1 else "HiOP")}' if b in (1,4) and o in (1,4) else f'ME{s} BM{b} OP{o}' for s,b,o in itertools.product(SIZES,OP,OP)]
FULL=list(itertools.product(SIZES,OP,OP))
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):
 if not p.is_file() or p.is_symlink():raise ValueError('source regular file')
 b=p.read_bytes()
 if sha(b)!=h:raise ValueError('source pin mismatch')
 return b
def save(p,x):
 with p.open('x',encoding='utf8') as f:json.dump(x,f,allow_nan=False,indent=2);f.write('\n')
def months(a,b):
 y,z=divmod(a,100);o=[]
 while y*100+z<=b:
  o.append(y*100+z);z+=1
  if z==13:y+=1;z=1
 return o
TRAIN=months(196407,201306);EVAL=months(201407,202406)
def invalid(x):
 try:v=D(x);return not v.is_finite() or v in (D('-99.99'),D(-999)) or v<=-100
 except Exception:return True
def txt(raw,encoding):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  i=z.infolist()
  if len(i)!=1 or i[0].is_dir() or i[0].file_size>32*1024*1024:raise ValueError('ZIP structure')
  return z.read(i[0]).decode(encoding)
def parse_joint(raw,dates):
 text=txt(raw,'utf-8-sig');want=set(dates);rows={};missing_unused=0;header=False;marker=False;seen=False
 selected=[FULL.index(c)+1 for c in CELLS]
 for l in text.splitlines():
  if not marker:
   if re.search(r'average\s+value\s+weighted\s+returns\s*[-–]+\s*monthly',l,re.I):marker=True
   continue
  r=[x.strip().lstrip('\ufeff') for x in next(csv.reader([l]))]
  if not header:
   if len(r)==33:
    if r!=HEADER:raise ValueError('joint header')
    header=True
   elif l.strip() and len(r)>1:raise ValueError('unexpected joint pre-header')
   continue
  if len(r)!=33 or not re.fullmatch(r'\d{6}',r[0]):
   if seen:break
   continue
  seen=True;m=int(r[0])
  if m not in want:continue
  if m in rows:raise ValueError('duplicate joint row')
  if any(invalid(r[i]) for i in selected):raise ValueError('missing required held return')
  missing_unused+=sum(invalid(r[i]) for i in range(1,33) if i not in selected)
  rows[m]=[float(D(r[i])/100) for i in selected]
 if list(rows)!=dates:raise ValueError('incomplete required joint dates')
 return rows,missing_unused
def parse_rf(raw,dates):
 text=txt(raw,'ascii');want=set(dates);out={};header=False;seen=False
 for row in csv.reader(io.StringIO(text)):
  r=[x.strip() for x in row]
  if r==['','Mkt-RF','SMB','HML','RF']:
   if header:break
   header=True;continue
  if not r or not re.fullmatch(r'\d{6}',r[0]):
   if seen:break
   continue
  if not header or len(r)!=5:raise ValueError('RF structure')
  seen=True;m=int(r[0])
  if m not in want:continue
  if m in out or invalid(r[4]):raise ValueError('RF bad row')
  out[m]=float(D(r[4])/100)
 if list(out)!=dates:raise ValueError('incomplete RF dates')
 return out
def weight(b,o):
 w=[0.]*N
 if o==0:w[-1]=1.
 elif o==5:
  for s in SIZES:
   for z in OP:w[CELLS.index((s,b,z))]=1/8
 else:
  for s in SIZES:w[CELLS.index((s,b,o))]=.5
 return w
def path(rows,rf,b,o,fee,step):
 p=[0.]*N;p[-1]=1.;target=weight(b,o);logs=[];grosslogs=[];returns=[];turn=[];wealth=peak=1.;dd=0.
 for m,r in rows.items():
  w=target if m%100==7 else p
  z=r+[rf[m]]
  net,T,p=step(w,p,z,fee,False)
  if m%100!=7 and abs(T)>1e-13:raise ValueError('intra-year rebalance')
  gross=sum(x*y for x,y in zip(w,z));wealth*=1+net;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
  logs.append(math.log1p(net));grosslogs.append(math.log1p(gross));returns.append(net);turn.append(T)
 stats={'annual_net_log':12*st.mean(logs),'annual_gross_log':12*st.mean(grosslogs),'annual_fee_log':12*st.mean([a-b for a,b in zip(logs,grosslogs)]),'annual_L1':12*st.mean(turn),'annual_vol':math.sqrt(12)*st.stdev(returns),'max_month_end_dd':dd,'terminal_wealth':wealth}
 return logs,stats
def prob(w,i,j):
 W=sum(w);a=w[i-1];b=w[j-1]
 return F(a,W)*F(b,W-a)+F(b,W)*F(a,W-b)
def winner(dev,i,j,rf):
 a,b=max([(dev[i],-i),(dev[j],-j)])
 return -b if a>rf else 0
def preflight(step):
 assert len(TRAIN)==588 and len(EVAL)==120 and TRAIN[-1]==201306 and EVAL[0]==201407
 for name,w in MODE.items():
  ps=[prob(w,*s) for s in SLOTS];assert sum(ps,F(0))==1 and min(ps)>0
 assert all(prob(MODE['UNIFORM'],*sl)==F(1,6) for sl in SLOTS)
 assert winner({1:1,2:1},1,2,0)==1 and winner({1:-1,2:0},1,2,0)==0
 assert all(sum(weight(b,o))==1 for b in DOM for o in range(6))
 rows={200007:[.1]*len(CELLS),200008:[.05]*len(CELLS)};rf={200007:.01,200008:.01}
 log,stats=path(rows,rf,1,4,.0025,step)
 assert abs(stats['annual_L1']-12)<1e-12 and abs(log[0]-math.log((1-.005)*1.1))<1e-13
def lock(train,rf,step):
 data={}
 for b in DOM:
  dev={o:path(train,rf,b,o,.0025,step)[1]['annual_net_log'] for o in range(6)}
  entries=[]
  for i,j in SLOTS:
   w=winner(dev,i,j,dev[0])
   entries.append({'slate':[i,j],'winner':w,'prob':{n:str(prob(wt,i,j)) for n,wt in MODE.items()}})
  data[str(b)]={'train_net_log':{str(k):v for k,v in dev.items()},'slates':entries}
 return data
def assess(rows,rf,locked,step):
 paths={};metrics={}
 for b in DOM:
  for o in range(6):
   for c in COST:
    l,m=path(rows,rf,b,o,c,step);paths[(b,o,c)]=l;metrics[f'{b}:{o}:{c}']=m
 expected={};diag={}
 for b in DOM:
  entries=locked[str(b)]['slates']
  for c in COST:
   a={o:metrics[f'{b}:{o}:{c}']['annual_net_log'] for o in range(6)}
   oa=max(a[o] for o in range(5))
   for name in MODE:
    v=[0.]*len(rows);g1=g2=pos=cover=0.;pickdist={str(o):F(0) for o in range(5)}
    for e in entries:
     i,j=e['slate'];w=e['winner'];p=F(e['prob'][name]);pf=float(p)
     pickdist[str(w)]+=p
     for t,x in enumerate(paths[(b,w,c)]):v[t]+=pf*x
     of=max(a[0],a[i],a[j])
     g1+=pf*(oa-of);g2+=pf*(of-a[w]);pos+=pf*int(a[w]>a[0]);cover+=pf*int(of>a[0])
    sel=12*st.mean(v)
    if not math.isclose(oa-sel,g1+g2,abs_tol=1e-12):raise ValueError('opportunity identity')
    key=f'{b}:{name}:{c}';expected[(b,name,c)]=v
    diag[key]={'expected_annual_net_log':sel,'oracle_all':oa,'oracle_minus_static':oa-a[5],'expected_offer_loss':g1,'expected_selection_loss':g2,'expected_positive_selected_probability':pos,'expected_positive_offer_probability':cover,'selection_distribution':{k:str(x) for k,x in pickdist.items()}}
 rng=random.Random(20261228);n=len(rows);draws=[[rng.randrange(n) for _ in range(n//12)] for _ in range(2000)]
 def interval(v):
  blocks=[sum(v[(i+j)%n] for j in range(12)) for i in range(n)]
  boot=sorted(12*sum(blocks[i] for i in d)/n for d in draws)
  def qt(q):k=(len(boot)-1)*q;i=int(k);return boot[i]+(boot[min(i+1,len(boot)-1)]-boot[i])*(k-i)
  return {'annual_delta':12*st.mean(v),'ci':[qt(.025),qt(.975)]}
 contrasts={}
 for c in COST:
  for name in ('KNOWLEDGE','REVERSE_PRIOR'):
   v={b:[x-y for x,y in zip(expected[(b,name,c)],expected[(b,'UNIFORM',c)])] for b in DOM}
   for b in DOM:contrasts[f'{b}:{name}-UNIFORM:{c}']=interval(v[b])
   contrasts[f'EQUAL_DOMAIN:{name}-UNIFORM:{c}']=interval([sum(x)/2 for x in zip(v[1],v[4])])
 # Size-specific fixed conditional gross simple spreads; no long/short NAV or fee claim.
 spreads={}
 for s in SIZES:
  v={b:[row[CELLS.index((s,b,4))]-row[CELLS.index((s,b,1))] for row in rows.values()] for b in DOM}
  for b in DOM:spreads[f'size{s}:bm{b}:highOP-lowOP']=interval(v[b])
  spreads[f'size{s}:conditional_interaction']=interval([x-y for x,y in zip(v[4],v[1])])
 primary=contrasts['EQUAL_DOMAIN:KNOWLEDGE-UNIFORM:0.0025']
 return {'candidate_cost_metrics':metrics,'budget_opportunity_diagnostics':diag,'knowledge_contrasts':contrasts,'conditional_gross_spreads':spreads,'primary_status':'SUPPORTED_SCOPED_DESCRIPTIVE' if primary['annual_delta']>=.005 and primary['ci'][0]>0 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'}
def main():
 a=argparse.ArgumentParser();a.add_argument('joint',type=Path);a.add_argument('rf',type=Path);a.add_argument('kernel',type=Path);a.add_argument('out',type=Path);a=a.parse_args()
 a.out.mkdir(mode=0o700,exist_ok=False);pin(a.kernel,KP)
 sp=importlib.util.spec_from_file_location('fixed_kernel',a.kernel);k=importlib.util.module_from_spec(sp);sp.loader.exec_module(k);preflight(k.step)
 train,mt=parse_joint(pin(a.joint,PIN),TRAIN);rf=parse_rf(pin(a.rf,RF),TRAIN)
 locked=lock(train,rf,k.step);save(a.out/'locked-slates-private.json',locked)
 test,me=parse_joint(pin(a.joint,PIN),EVAL);rfe=parse_rf(pin(a.rf,RF),EVAL)
 result=assess(test,rfe,locked,k.step);result.update({'train_months':len(train),'eval_months':len(test),'required_cell_count':len(CELLS),'unused_missing_train':mt,'unused_missing_eval':me,'source_sha256':PIN,'rf_sha256':RF,'kernel_sha256':KP,'selection_lock_sha256':sha((a.out/'locked-slates-private.json').read_bytes()),'training_lock_summary':locked,'scope':'expected two-offer search outcome; offline full finite pool diagnostic; no deployable NAV, genuine OOS, actual costs or qualification'})
 save(a.out/'aggregate.json',result);print(json.dumps(result))
if __name__=='__main__':main()
