"""F05 fixed long-term reversal sleeves / locked factor-exposure diagnostic."""
import argparse,csv,hashlib,importlib.util,io,json,math,random,re,statistics as st,zipfile
from decimal import Decimal as D
from pathlib import Path
PIN='2ff0d42b1002da38c5efebcbed35950dbc67501f02675371f5f84e595649735c'
RF='fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2'
KP='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697'
HEADER=['','SMALL LoPRIOR','ME1 PRIOR2','SMALL HiPRIOR','BIG LoPRIOR','ME2 PRIOR2','BIG HiPRIOR']
ARMS={'LOSER':[.5,0,0,.5,0,0,0,0],'NEUTRAL':[0,.5,0,0,.5,0,0,0],'WINNER':[0,0,.5,0,0,.5,0,0],'EW6':[1/6]*6+[0,0],'MARKET':[0]*6+[1,0],'RF':[0]*7+[1]}
COST=(0,.001,.0025,.005)
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):
 if not p.is_file() or p.is_symlink():raise ValueError('source file')
 x=p.read_bytes()
 if sha(x)!=h:raise ValueError('source pin')
 return x
def save(p,x):
 with p.open('x',encoding='utf8') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def months(a,b):
 y,z=divmod(a,100);out=[]
 while y*100+z<=b:
  out.append(y*100+z);z+=1
  if z==13:y+=1;z=1
 return out
TRAIN=months(196407,201306);EVAL=months(201407,202406)
def value(x):
 v=D(x)
 if not v.is_finite() or v in (D('-99.99'),D(-999)) or v<=-100:raise ValueError('missing required return')
 return float(v/100)
def txt(b,enc):
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  i=z.infolist()
  if len(i)!=1 or i[0].is_dir() or i[0].file_size>32*1024*1024:raise ValueError('ZIP structure')
  return z.read(i[0]).decode(enc)
def reversal(b,dates):
 out={};want=set(dates);marker=header=seen=False
 for l in txt(b,'utf-8-sig').splitlines():
  if not marker:
   if re.search(r'average\s+value\s+weighted\s+returns\s*[-–]+\s*monthly',l,re.I):marker=True
   continue
  r=[x.strip().lstrip('\ufeff') for x in next(csv.reader([l]))]
  if not header:
   if len(r)==7:
    if r!=HEADER:raise ValueError('header')
    header=True
   elif l.strip() and len(r)>1:raise ValueError('unexpected header')
   continue
  if len(r)!=7 or not re.fullmatch(r'\d{6}',r[0]):
   if seen:break
   continue
  seen=True;m=int(r[0])
  if m not in want:continue
  if m in out:raise ValueError('dup')
  out[m]=[value(x) for x in r[1:]]
 if list(out)!=dates:raise ValueError('complete months')
 return out
def factors(b,dates):
 out={};want=set(dates);header=seen=False
 for row in csv.reader(io.StringIO(txt(b,'ascii'))):
  r=[x.strip() for x in row]
  if r==['','Mkt-RF','SMB','HML','RF']:
   if header:break
   header=True;continue
  if not r or not re.fullmatch(r'\d{6}',r[0]):
   if seen:break
   continue
  if not header or len(r)!=5:raise ValueError('factor structure')
  seen=True;m=int(r[0])
  if m not in want:continue
  if m in out:raise ValueError('factor dup')
  out[m]=[value(x) for x in r[1:]]
 if list(out)!=dates:raise ValueError('factor required months')
 return out
def spread(r,s):
 if s==0:return r[0]-r[1]
 if s==1:return r[3]-r[4]
 return ((r[0]-r[1])+(r[3]-r[4]))/2
def solve(a,b):
 t=[list(r)+[v] for r,v in zip(a,b)]
 for i in range(len(t)):
  j=max(range(i,len(t)),key=lambda j:abs(t[j][i]))
  if abs(t[j][i])<1e-14:raise ValueError('singular factor covariance')
  t[i],t[j]=t[j],t[i];p=t[i][i];t[i]=[x/p for x in t[i]]
  for j in range(len(t)):
   if j!=i:
    v=t[j][i];t[j]=[x-v*y for x,y in zip(t[j],t[i])]
 return [r[-1] for r in t]
def fit(rows,ff,s):
 x=[ff[m][:3] for m in rows];y=[spread(r,s) for r in rows.values()]
 a=[st.mean([r[i] for r in x]) for i in range(3)];b=st.mean(y)
 u=[[r[i]-a[i] for i in range(3)] for r in x];v=[z-b for z in y]
 cov=[[st.mean([r[i]*r[j] for r in u]) for j in range(3)] for i in range(3)]
 xy=[st.mean([r[i]*z for r,z in zip(u,v)]) for i in range(3)]
 beta=solve(cov,xy);alpha=b-sum(i*j for i,j in zip(beta,a))
 if any(abs(sum(cov[i][j]*beta[j] for j in range(3))-xy[i])>1e-11 for i in range(3)):raise ValueError('normal equation residual')
 return {'alpha_train':alpha,'beta':beta,'train_mean':b}
def path(rows,ff,w,c,step):
 prev=[0.]*7+[1.];ln=[];grossln=[];ret=[];turn=[];wealth=peak=1.;dd=0.
 for m,r in rows.items():
  f=ff[m];v=r+[f[0]+f[3],f[3]]
  if min(v)<=-1:raise ValueError('asset gross invalid')
  n,T,prev=step(w,prev,v,c,False);g=sum(a*b for a,b in zip(w,v));ln.append(math.log1p(n));grossln.append(math.log1p(g));ret.append(n);turn.append(T)
  wealth*=1+n;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
 return ln,{'annual_net_log':12*st.mean(ln),'annual_gross_log':12*st.mean(grossln),'annual_fee_log':12*st.mean([a-b for a,b in zip(ln,grossln)]),'annual_vol':math.sqrt(12)*st.stdev(ret),'max_month_end_dd':dd,'annual_L1':12*st.mean(turn),'terminal_wealth':wealth}
def interval(v):
 n=len(v);rng=random.Random(20261228);draws=[[rng.randrange(n) for _ in range(n//12)] for _ in range(2000)]
 blocks=[sum(v[(j+k)%n] for k in range(12)) for j in range(n)];boot=sorted(12*sum(blocks[j] for j in d)/n for d in draws)
 def qt(q):k=(len(boot)-1)*q;i=int(k);return boot[i]+(boot[min(i+1,len(boot)-1)]-boot[i])*(k-i)
 return {'annual_delta':12*st.mean(v),'ci':[qt(.025),qt(.975)]}
def preflight(step):
 assert len(TRAIN)==588 and len(EVAL)==120 and TRAIN[-1]==201306 and EVAL[0]==201407
 assert solve([[1.,0.,0.],[0.,2.,0.],[0.,0.,4.]],[1.,4.,12.])==[1.,2.,3.]
 x={i:[float(i==1),float(i==2),float(i==3),0.] for i in range(4)}
 y={i:[1+2*r[0]+3*r[1]+4*r[2],0,0,0,0,0] for i,r in x.items()}
 b=fit(y,x,0);assert abs(b['alpha_train']-1)<1e-12 and all(abs(a-z)<1e-12 for a,z in zip(b['beta'],[2,3,4]))
 assert all(abs(sum(w)-1)<1e-12 for w in ARMS.values())
 w=ARMS['LOSER'];r={1:[.1]*6,2:[.05]*6};ff={1:[0,0,0,.01],2:[0,0,0,.01]};l,m=path(r,ff,w,.0025,step)
 assert abs(l[0]-math.log((1-.005)*1.1))<1e-13 and abs(m['annual_L1']-12)<1e-12
def calc(rows,ff,locked,step):
 paths={};metrics={}
 for n,w in ARMS.items():
  for c in COST:
   l,z=path(rows,ff,w,c,step);paths[(n,c)]=l;metrics[f'{n}:{c}']=z
 contrasts={}
 for c in COST:
  for a,b in [('LOSER','NEUTRAL'),('WINNER','NEUTRAL'),('LOSER','WINNER'),('LOSER','EW6'),('LOSER','MARKET')]:
   v=[x-y for x,y in zip(paths[a,c],paths[b,c])]
   z=interval(v);z['jan_contribution_ann']=12*sum(x for m,x in zip(rows,v) if m%100==1)/len(v);z['nonjan_contribution_ann']=12*sum(x for m,x in zip(rows,v) if m%100!=1)/len(v)
   contrasts[f'{a}-{b}:{c}']=z
 risk={}
 for s,n in enumerate(('SMALL','BIG','EQUAL_SIZE')):
  d=[spread(r,s) for r in rows.values()];b=locked[n]['beta'];pred=[sum(i*j for i,j in zip(b,ff[m][:3])) for m in rows];res=[x-y for x,y in zip(d,pred)]
  risk[n]={'gross_simple':interval(d),'factor_contribution_annual':12*st.mean(pred),'residual_simple':interval(res),'loser_minus_winner_gross':interval([r[0]-r[2] if s==0 else r[3]-r[5] if s==1 else .5*(r[0]-r[2]+r[3]-r[5]) for r in rows.values()])}
  if not math.isclose(risk[n]['gross_simple']['annual_delta'],risk[n]['factor_contribution_annual']+risk[n]['residual_simple']['annual_delta'],abs_tol=1e-12):raise ValueError('risk decomposition')
 pri=contrasts['LOSER-NEUTRAL:0.0025']
 return {'policy_metrics':metrics,'contrasts':contrasts,'risk_diagnostic':risk,'primary_status':'SUPPORTED_SCOPED_DESCRIPTIVE' if pri['annual_delta']>=.005 and pri['ci'][0]>0 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'}
def main():
 a=argparse.ArgumentParser()
 for n in ('reversal','factor','kernel','out'):a.add_argument(n,type=Path)
 a=a.parse_args();a.out.mkdir(mode=0o700,exist_ok=False)
 pin(a.kernel,KP);z=importlib.util.spec_from_file_location('fixed_kernel',a.kernel);k=importlib.util.module_from_spec(z);z.loader.exec_module(k);preflight(k.step)
 train=reversal(pin(a.reversal,PIN),TRAIN);ff=factors(pin(a.factor,RF),TRAIN)
 locked={n:fit(train,ff,s) for s,n in enumerate(('SMALL','BIG','EQUAL_SIZE'))}
 save(a.out/'training-beta-lock-private.json',locked)
 test=reversal(pin(a.reversal,PIN),EVAL);ffe=factors(pin(a.factor,RF),EVAL)
 o=calc(test,ffe,locked,k.step);o.update({'train_months':len(train),'eval_months':len(test),'train_beta':locked,'lock_sha256':sha((a.out/'training-beta-lock-private.json').read_bytes()),'source_sha256':PIN,'ff3_sha256':RF,'kernel_sha256':KP,'scope':'author supplied value-weight sleeves; fixed monthly outer cost proxy; later historical not OOS or real alpha qualification'})
 save(a.out/'aggregate.json',o);print(json.dumps(o))
if __name__=='__main__':main()
