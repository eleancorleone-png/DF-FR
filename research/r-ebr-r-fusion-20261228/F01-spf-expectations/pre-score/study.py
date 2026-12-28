"""F01 survey expectations and fixed quarterly portfolio research. No model fitting or execution."""
import argparse,csv,datetime as dt,hashlib,importlib.util,io,json,math,random,re,statistics as st,zipfile
from decimal import Decimal as D
from pathlib import Path
from xml.etree import ElementTree as ET
IP='57492debe6cb742e9456a6b930f5a798a4ade7a58ffca7d68f19a865666abf16'
CP='b5dd7c4c4b9114e455c3cce4aa55f6d90283e10b6fd34d781e46f2533812f390'
RP='fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2'
KP='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697'
ARMS=('PIT','STATIC','REVERSE','RANDOM_SIGN','RF')
COSTS=(0,.001,.0025,.005)
SEED=20261228
Q0=1996*4;Q1=2023*4+3;QS=list(range(Q0,Q1+1))
N={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):
 if not p.is_file() or p.is_symlink():raise ValueError('input regular file')
 b=p.read_bytes()
 if sha(b)!=h:raise ValueError('pin mismatch')
 return b
def qstart(q):
 y,z=divmod(q,4);return dt.date(y,z*3+1,1)
def save(p,x):
 with p.open('x',encoding='utf8') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def parse_cal(b):
 out={};y=None
 for l in b.decode('ascii').splitlines():
  m=re.match(r'^\s*(?:(\d{4})\s+)?Q([1-4])\s+(\d{1,2}/\d{1,2}/\d{2,4})\**\s+(\d{1,2}/\d{1,2}/\d{2,4})\**\s*$',l)
  if not m:continue
  if m[1]:y=int(m[1])
  if y is None:raise ValueError('calendar year')
  q=y*4+int(m[2])-1
  if q<Q0-13 or q>Q1-1:continue
  if q in out:raise ValueError('duplicate calendar')
  def date(v):
   a,b,c=map(int,v.split('/'));return dt.date(c if c>=100 else 1900+c if c>=90 else 2000+c,a,b)
  release=date(m[4]);deadline=date(m[3])
  if release<deadline:raise ValueError('release precedes deadline')
  out[q]=release
 return out
def parse_spf(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  strings=[''.join(v.text or '' for v in x.iter('{'+N['m']+'}t')) for x in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',N)]
  t=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
 def get(c):
  v=c.findtext('m:v',default='',namespaces=N)
  return strings[int(v)] if c.attrib.get('t')=='s' and v else v
 out={};seen=set()
 for row in t.findall('m:sheetData/m:row',N):
  cells={re.match(r'[A-Z]+',c.attrib['r'])[0]:c for c in row.findall('m:c',N) if c.find('m:v',N) is not None}
  if not cells:continue
  if row.attrib['r']=='1':
   if [get(cells[k]) for k in 'ABCDEFG']!=['YEAR','QUARTER','RECESS1','RECESS2','RECESS3','RECESS4','RECESS5']:raise ValueError('SPF header')
   continue
  y,z=D(get(cells['A'])),D(get(cells['B']))
  if y!=int(y) or z!=int(z) or not 1<=z<=4:raise ValueError('SPF quarter')
  q=int(y)*4+int(z)-1
  if q<Q0-13 or q>Q1-1:continue
  if q in seen:raise ValueError('duplicate SPF')
  seen.add(q)
  if 'D' not in cells:continue
  try:v=D(get(cells['D']))
  except Exception:continue
  if not v.is_finite() or not 0<=v<=100:continue
  out[q]=v/100
 return out
def schedule(probs,cal):
 out=[];rng=random.Random(SEED)
 for q in QS:
  h=list(range(q-13,q-1));pred=q-1
  ok=pred in probs and pred in cal and cal[pred]<qstart(q) and all(i in probs and i in cal and cal[i]<cal[pred] for i in h)
  if ok:
   p=probs[pred];mu=sum((probs[i] for i in h),D(0))/12;d=-D('.4')*(p-mu)
  else:p=mu=None;d=D(0)
  sign=1 if rng.randrange(2) else -1
  a={'PIT':D('.6')+d,'STATIC':D('.6'),'REVERSE':D('.6')-d,'RANDOM_SIGN':D('.6')+sign*abs(d),'RF':D(0)}
  if not all(0<=x<=1 for x in a.values()):raise ValueError('weight boundary')
  out.append({'quarter':q,'survey_quarter':pred,'release':cal[pred].isoformat() if pred in cal else None,'active':ok,'p':str(p) if ok else None,'mu':str(mu) if ok else None,'d':str(d),'sign':sign,'targets':{k:[float(x),float(1-x)] for k,x in a.items()}})
 return out
def returns(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  xs=z.infolist()
  if len(xs)!=1 or xs[0].file_size>32*1024*1024:raise ValueError('return archive')
  txt=z.read(xs[0]).decode('ascii')
 rows={};header=False;started=False
 month_min=199601;month_max=202312
 for row in csv.reader(io.StringIO(txt)):
  r=[x.strip() for x in row]
  if r==['','Mkt-RF','SMB','HML','RF']:
   if header:break
   header=True;continue
  if not r or not re.fullmatch(r'\d{6}',r[0]):
   if started:break
   continue
  if not header or len(r)!=5:raise ValueError('market structure')
  started=True;m=int(r[0])
  if m>month_max:break
  if m<month_min:continue
  if m in rows:raise ValueError('duplicate market month')
  x,rf=D(r[1]),D(r[4])
  if any(not v.is_finite() or v in (D('-99.99'),D(-999)) for v in (x,rf)):raise ValueError('market missing')
  a,b=(x+rf)/100,rf/100
  if min(a,b)<=-1:raise ValueError('market bad return')
  rows[m]=(a,b)
 out={}
 for q in QS:
  y,z=divmod(q,4);m=[y*100+z*3+j for j in (1,2,3)]
  if any(i not in rows for i in m):raise ValueError('incomplete target quarter')
  out[q]=[float(math.prod(1+rows[i][j] for i in m)-1) for j in (0,1)]
 if len(rows)!=3*len(QS):raise ValueError('monthly count')
 return out
def preflight(step):
 assert len(QS)==112 and qstart(QS[0])==dt.date(1996,1,1) and qstart(QS[-1])==dt.date(2023,10,1)
 q=QS[0];h=list(range(q-13,q-1));p={i:D('.1') for i in h};p[q-1]=D('.6')
 cal={i:qstart(i)+dt.timedelta(days=45) for i in h+[q-1]}
 out=schedule(p,cal)[0];assert out['active'];assert out['targets']['PIT']==[.4,.6];assert out['targets']['REVERSE']==[.8,.2]
 assert out['targets']['STATIC']==[.6,.4] and abs(out['targets']['RANDOM_SIGN'][0]-.6)>.19
 cal[q-1]=qstart(q);assert not schedule(p,cal)[0]['active'];assert schedule(p,cal)[0]['targets']['PIT']==[.6,.4]
 net,T,dr=step([0.6,.4],[0.,1.],[.1,.0],.0025,False);assert abs(T-1.2)<1e-13 and abs(net-(1-.0025*1.2)*1.06+1)<1e-13 and abs(dr[0]-.66/1.06)<1e-13
 c=step([0.,1.],[0.,1.],[.3,.02],.0025,False);assert abs(c[0]-.02)<1e-13 and c[1]==0.
def calc(sch,rr,step):
 n=len(sch);rng=random.Random(SEED);draws=[[rng.randrange(n) for _ in range(n//4)] for _ in range(2000)]
 paths={};metrics={}
 for arm in ARMS:
  for fee in COSTS:
   prev=[0.,1.];wth=peak=1.;dd=0.;ln=[];gln=[];rs=[];ts=[];ws=[]
   for r in sch:
    w=r['targets'][arm];ret=rr[r['quarter']];net,T,prev=step(w,prev,ret,fee,False)
    gross=sum(x*y for x,y in zip(w,ret));wth*=1+net;peak=max(peak,wth);dd=min(dd,wth/peak-1)
    ln.append(math.log1p(net));gln.append(math.log1p(gross));rs.append(net);ts.append(T);ws.append(w[0])
   key=f'{arm}:{fee}';paths[key]=ln
   metrics[key]={'annual_net_log':4*st.mean(ln),'annual_gross_log':4*st.mean(gln),'annual_fee_log':4*st.mean([a-b for a,b in zip(ln,gln)]),'annual_vol':2*st.stdev(rs),'quarter_end_dd':dd,'annual_L1':4*st.mean(ts),'mean_equity':st.mean(ws),'annual_ceq_gamma3':4*(st.mean(rs)-1.5*st.variance(rs)),'terminal_wealth':wth,'worst_quarter':min(rs)}
 def pair(a,b,c):
  v=[x-y for x,y in zip(paths[f'{a}:{c}'],paths[f'{b}:{c}'])]
  blocks=[sum(v[(i+j)%n] for j in range(4)) for i in range(n)]
  boot=sorted(4*sum(blocks[i] for i in d)/n for d in draws)
  def q(q):k=(len(boot)-1)*q;i=int(k);return boot[i]+(boot[min(i+1,len(boot)-1)]-boot[i])*(k-i)
  return {'annual_log_delta':4*st.mean(v),'ci':[q(.025),q(.975)],'1996_2009_annual_log_delta':4*st.mean(v[:56]),'2010_2023_annual_log_delta':4*st.mean(v[56:])}
 contrasts={f'{a}-{b}:{c}':pair(a,b,c) for a,b in [('PIT','STATIC'),('REVERSE','STATIC'),('RANDOM_SIGN','STATIC'),('PIT','REVERSE'),('PIT','RANDOM_SIGN')] for c in COSTS}
 x=[rr[r['quarter']][0]-rr[r['quarter']][1] for r in sch]
 d=[r['targets']['PIT'][0]-.6 for r in sch];mu_d=st.mean(d);mu_x=st.mean(x)
 ex=4*mu_d*mu_x;cov=4*st.mean([(a-mu_d)*(b-mu_x) for a,b in zip(d,x)]);gross=4*st.mean([a*b for a,b in zip(d,x)])
 if not math.isclose(ex+cov,gross,abs_tol=1e-13):raise ValueError('exposure identity')
 pri=contrasts['PIT-STATIC:0.0025'];return {'quarters':n,'months':3*n,'active':sum(r['active'] for r in sch),'positive_tilt':sum(r['targets']['PIT'][0]>.6 for r in sch),'negative_tilt':sum(r['targets']['PIT'][0]<.6 for r in sch),'neutral_tilt':sum(r['targets']['PIT'][0]==.6 for r in sch),'metrics':metrics,'contrasts':contrasts,'gross_arithmetic_attribution':{'annual_diff':gross,'mean_exposure_term':ex,'covariance_term':cov},'primary_status':'SUPPORTED_SCOPED_DESCRIPTIVE' if pri['annual_log_delta']>=.005 and pri['ci'][0]>0 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'}
def main():
 p=argparse.ArgumentParser();p.add_argument('spf',type=Path);p.add_argument('cal',type=Path);p.add_argument('market',type=Path);p.add_argument('kernel',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 a.out.mkdir(mode=0o700,exist_ok=False)
 pin(a.kernel,KP);z=importlib.util.spec_from_file_location('k',a.kernel);k=importlib.util.module_from_spec(z);z.loader.exec_module(k);preflight(k.step)
 probs=parse_spf(pin(a.spf,IP));cal=parse_cal(pin(a.cal,CP));sch=schedule(probs,cal);save(a.out/'targets-private.json',sch)
 rr=returns(pin(a.market,RP));o=calc(sch,rr,k.step);o.update({'source_sha256':IP,'calendar_sha256':CP,'market_sha256':RP,'kernel_sha256':KP,'targets_sha256':sha((a.out/'targets-private.json').read_bytes()),'scope':'historical exploratory; archive forecast revision possible; returns exposed; no qualification'})
 save(a.out/'aggregate.json',o);print(json.dumps(o))
if __name__=='__main__':main()
