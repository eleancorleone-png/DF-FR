"""F06 historical policy-news timing contrast; no live data or execution."""
import argparse,collections,datetime as dt,hashlib,importlib.util,json,math,random,re,statistics as st,xml.etree.ElementTree as ET,zipfile
from decimal import Decimal as D
from pathlib import Path
PIN='5feac163a18b67d403b65007df31ee17d4e99c5d05d823f828908bb74b265bae'
RF='fc9e41cc3b66c62fa8f565a01fb4c8c0d7962c777303c46b8ab7102190b98ea2'
KP='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697'
HELP='4c8186b6e5f1c45c83e0f2b0b78faad752ec0d7c82e4d4ae342379e9d9c176c7'
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
COST=(0,.001,.0025,.005)
ARMS=('LAGGED','STATIC','REVERSE','RANDOM','CASH')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h):
 if not p.is_file() or p.is_symlink():raise ValueError('source file')
 b=p.read_bytes()
 if sha(b)!=h:raise ValueError('source pin')
 return b
def module(p,h,n):
 pin(p,h);q=importlib.util.spec_from_file_location(n,p);x=importlib.util.module_from_spec(q);q.loader.exec_module(x);return x
def save(p,x):
 with p.open('x',encoding='utf8') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def prev(m):
 y,z=divmod(m,100);return (y-1)*100+12 if z==1 else m-1
def ym(d):return d.year*100+d.month
def num(x):
 if x is None:return None
 try:v=D(x)
 except Exception:return None
 return v if v.is_finite() else None
def date(x):
 n=num(x)
 if n is None:raise ValueError('date metadata')
 return dt.datetime(1899,12,30)+dt.timedelta(days=float(n))
def val(c,ss):
 if c is None:return None
 v=c.find('m:v',NS)
 if c.get('t')=='s':return ss[int(v.text)]
 if c.get('t')=='inlineStr':return ''.join(c.find('m:is',NS).itertext())
 return v.text if v is not None else None
def workbook(p):
 pin(p,PIN)
 with zipfile.ZipFile(p) as z:
  wb=ET.fromstring(z.read('xl/workbook.xml'))
  names=[q.get('name') for q in wb.findall('m:sheets/m:sheet',NS)]
  if names!=['README','Statements','Press Conferences','Monetary Events','Minutes']:raise ValueError('sheet identity')
  ss=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
  root=ET.fromstring(z.read('xl/worksheets/sheet4.xml'))
 rows=root.findall('m:sheetData/m:row',NS)
 def cols(r):return {re.match('[A-Z]+',c.get('r')).group():c for c in r.findall('m:c',NS)}
 h=cols(rows[0]);expect={'A':'Date','B':'date_time','D':'Unscheduled','E':'PC','G':'MP2','AG':'SP500'}
 if any(val(h[k],ss)!=v for k,v in expect.items()):raise ValueError('field contract')
 out={};starts=[]
 for r in rows[1:]:
  c=cols(r);d=date(val(c.get('A'),ss)).date();starts.append(d)
  if d in out or d>dt.date(2026,12,9):raise ValueError('date uniqueness or cutoff')
  out[d]=c
 if len(out)!=281 or starts!=sorted(starts) or starts[0]!=dt.date(1994,2,4) or starts[-1]!=dt.date(2026,12,9):raise ValueError('date coverage')
 return out,ss
def extract_signals(rows,ss,months):
 b=collections.defaultdict(list)
 for d,c in rows.items():
  if ym(d) in months:
   b[ym(d)].append((d,c))
 out={}
 for m in months:
  if not b[m]:
   out[m]={'state':'NO_RECORDED_EVENT','sign':0,'events':0};continue
  v=[];fail=[]
  for d,c in b[m]:
   u=num(val(c.get('D'),ss));pc=num(val(c.get('E'),ss));x=num(val(c.get('G'),ss))
   if u!=0:fail.append('UNSCHEDULED_OR_UNKNOWN')
   if pc not in (0,1):fail.append('PC_UNKNOWN')
   try:
    start=date(val(c.get('B'),ss))
    if start.date()!=d or ym(start+dt.timedelta(minutes=120 if pc==1 else 20))!=m:fail.append('CLOCK_UNKNOWN')
   except ValueError:fail.append('CLOCK_UNKNOWN')
   if x is None:fail.append('MP2_MISSING')
   else:v.append(x)
  if fail:out[m]={'state':'REFUSE_'+','.join(sorted(set(fail))),'sign':0,'events':len(b[m])}
  else:
   s=sum(v,D(0));out[m]={'state':'ZERO' if s==0 else 'POS' if s>0 else 'NEG','sign':int(s>0)-int(s<0),'events':len(b[m])}
 return out
def targets(months,signal):
 rng=random.Random(20261228);out={}
 for m in months:
  s=signal[prev(m)]['sign'];r=rng.choice((-1,1))
  out[m]={'LAGGED':.6-.2*s,'STATIC':.6,'REVERSE':.6+.2*s,'RANDOM':.6+.2*r*abs(s),'CASH':0.}
 return out
def immediate(rows,ss,a,b):
 xs=[];ys=[];bad=0;excluded=0
 for d,c in rows.items():
  if a<=ym(d)<=b:
   if num(val(c.get('D'),ss))!=0:excluded+=1;continue
   x=num(val(c.get('G'),ss));y=num(val(c.get('AG'),ss))
   if x is None or y is None:bad+=1;continue
   xs.append(float(x));ys.append(float(y))
 if len(xs)<2 or st.variance(xs)==0:raise ValueError('immediate sample')
 slope=st.covariance(xs,ys)/st.variance(xs)
 return {'n':len(xs),'missing_pairs':bad,'unscheduled_excluded':excluded,'slope_SP500_percent_per_MP2_pp':slope,'cov':st.covariance(xs,ys),'positive_shocks':sum(x>0 for x in xs),'negative_shocks':sum(x<0 for x in xs)}
def path(months,w,ff,c,step):
 prior=[0.,1.];ls=[];g=[];rs=[];ts=[];wealth=peak=1.;dd=0.
 for m in months:
  mr,_,_,rf=ff[m];q=w[m];r=[mr+rf,rf]
  n,t,prior=step([q,1-q],prior,r,c,False);z=q*r[0]+(1-q)*r[1]
  ls.append(math.log1p(n));g.append(math.log1p(z));rs.append(n);ts.append(t);wealth*=1+n;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
 return ls,g,{'annual_net_log':12*st.mean(ls),'annual_gross_log':12*st.mean(g),'annual_fee_log':12*st.mean([a-b for a,b in zip(ls,g)]),'annual_vol':math.sqrt(12)*st.stdev(rs),'max_month_end_dd':dd,'annual_L1':12*st.mean(ts),'mean_stock_weight':st.mean(w.values()),'terminal_wealth':wealth}
def calc(months,t,ff,k,h):
 met={};paths={};deltas={}
 for arm in ARMS:
  for c in COST:
   l,g,z=path(months,{m:t[m][arm] for m in months},ff,c,k.step);paths[arm,c]=(l,g);met[f'{arm}:{c}']=z
 for c in COST:
  for arm in ('LAGGED','REVERSE','RANDOM'):
   l,g=paths[arm,c];bl,bg=paths['STATIC',c]
   d=h.interval([a-b for a,b in zip(l,bl)]);d['gross_annual_log_delta']=12*st.mean([a-b for a,b in zip(g,bg)]);d['outer_fee_log_delta']=d['annual_delta']-d['gross_annual_log_delta'];d['gross_simple_exposure_delta']=12*st.mean([(t[m][arm]-.6)*ff[m][0] for m in months]);deltas[f'{arm}-STATIC:{c}']=d
 pri=deltas['LAGGED-STATIC:0.0025']
 return {'metrics':met,'contrasts':deltas,'status':'SUPPORTED_SCOPED_DESCRIPTIVE' if pri['annual_delta']>=.005 and pri['ci'][0]>0 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'}
def preflight(k,h):
 assert prev(201401)==201312 and prev(201407)==201406
 sig={201406:{'sign':1},201407:{'sign':-1},201408:{'sign':0}}
 t=targets([201407,201408,201409],sig)
 assert abs(t[201407]['LAGGED']-.4)<1e-12 and t[201408]['LAGGED']==.8 and t[201409]['LAGGED']==.6
 l,g,z=path([201407,201408,201409],{m:.6 for m in t},{m:[0.,0.,0.,.01] for m in t},.0025,k.step)
 assert abs(l[0]-math.log(1.01*(1-.0025*1.2)))<1e-12
 assert abs(g[0]-math.log(1.01))<1e-12
def main():
 a=argparse.ArgumentParser()
 for n in ('source','factor','kernel','helper','out'):a.add_argument(n,type=Path)
 a.add_argument('--preflight',action='store_true');a=a.parse_args()
 h=module(a.helper,HELP,'fixed_f05_helper');k=module(a.kernel,KP,'fixed_faber_kernel');preflight(k,h)
 if a.preflight:print('PREFLIGHT_PASS');return
 a.out.mkdir(mode=0o700,exist_ok=False)
 train=h.months(199601,201306);evaluate=h.months(201407,202406)
 assert len(evaluate)==120 and len(train)==210
 rows,ss=workbook(a.source)
 sig=extract_signals(rows,ss,{prev(x) for x in train+evaluate})
 locked={m:targets(ms,sig) for m,ms in [('train',train),('evaluation',evaluate)]}
 save(a.out/'target-lock-private.json',{'targets':locked,'signal_states':sig})
 f=h.factors(pin(a.factor,RF),evaluate)
 # No monthly returns were accessed before the target lock.
 o=calc(evaluate,locked['evaluation'],f,k,h)
 states=collections.Counter(sig[prev(m)]['state'] for m in evaluate);counts=collections.Counter(sig[prev(m)]['state'] for m in train)
 o.update({'eval_months':len(evaluate),'train_months':len(train),'signal_states_eval':states,'signal_states_train':counts,'immediate_train':immediate(rows,ss,199601,201306),'immediate_eval':immediate(rows,ss,201407,202406),'target_lock_sha256':sha((a.out/'target-lock-private.json').read_bytes()),'source_sha256':PIN,'factor_sha256':RF,'kernel_sha256':KP,'helper_sha256':HELP,'scope':'historical reconstructed event-time source; later vintage; no original OOS or actual trade; only outer allocation cost proxy'})
 save(a.out/'aggregate.json',o);print(json.dumps(o,allow_nan=False))
if __name__=='__main__':main()

