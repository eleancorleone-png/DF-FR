import zipfile,io,hashlib,json,math,sys,random,statistics,datetime as dt,re
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D,getcontext
from collections import Counter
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
 if a is None or b is None:ck(a==b,k);return
 e=abs(float(a)-float(b));worst[k]=max(worst[k],e);ck(math.isclose(float(a),float(b),rel_tol=2e-10,abs_tol=2e-11),k)
def mean(x):return sum(x)/len(x)
def dec(x):return D(x.numerator)/D(x.denominator)
def index(s):y,m=divmod(int(s),100);need(1<=m<=12,'month_valid');return y*12+m-1
def ym(i):y,m=divmod(i,12);return y*100+m+1
NS='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
U=('All','Open','Floating','High','G20','G10')
PINS={'gross':'af27aedab66f2315eeb748e3ac61a6326048341b48422b36fc29ae4129e16823','net':'872cbbbfa265dcf994b395325919c34f8f855b8c5f6789882abe2fe98ff142af'}
FIRST=index(197601);LAST=index(202609)
MONTHS=list(range(FIRST+1,LAST+1))
def book(raw,kind):
 need(sha(raw)==PINS[kind] and len(raw)==(372627 if kind=='gross' else 372640),'source_pin')
 ret={};labels={}
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  need(z.testzip() is None,'xlsx_crc')
  wb=E.fromstring(z.read('xl/workbook.xml'));need(tuple(x.attrib['name'] for x in wb.find(NS+'sheets'))==U,'sheet_names')
  ss=[''.join(t.text or '' for t in x.iter(NS+'t')) for x in E.fromstring(z.read('xl/sharedStrings.xml')).findall(NS+'si')] if 'xl/sharedStrings.xml' in z.namelist() else []
  def get(c):
   if c is None:return None
   if c.attrib.get('t')=='inlineStr':return ''.join(x.text or '' for x in c.iter(NS+'t'))
   v=c.findtext(NS+'v');return ss[int(v)] if c.attrib.get('t')=='s' and v is not None else v
  for i,u in enumerate(U,1):
   tab=E.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'));rows=list(tab.find(NS+'sheetData'));need(len(rows)==610,'sheet_row_count')
   def columns(row):return {re.match('[A-Z]+',c.attrib['r'])[0]:get(c) for c in row if c.tag==NS+'c'}
   head=columns(rows[0]);need([head.get(k) for k in 'ABCDEFG']==['date','P1','P2','P3','P4','P5','CAR'],'headers')
   d={};l={}
   for row in rows[1:]:
    c=columns(row);v=dt.datetime.strptime(c['A'],'%Y%m%d').date();m=v.year*12+v.month-1
    need(m not in l and m==FIRST+len(l),'date_unique_clock');l[m]=v.isoformat()
    if m==FIRST:
     need(all(c.get(k) in ('',None) for k in 'BCDEFG'),'initial_label_only');continue
    vals=[]
    for k in 'BCDEFG':
     need(c.get(k) not in ('',None),'numeric_present')
     v=F(c[k]);vals.append(v);ck(True,'finite_fraction')
    d[m]=vals
   need(list(d)==MONTHS and len(l)==609,'608_return_months')
   ret[u]=d;labels[u]=l
 return ret,labels
def stats(v):
 m=mean(v);var=sum((x-m)**2 for x in v)/(len(v)-1);sd=math.sqrt(float(var))
 return {'annual_arithmetic_excess_mean_raw_units':12*m,'annual_vol_raw_units':math.sqrt(12)*sd,'mean_over_vol':math.sqrt(12)*float(m)/sd if sd else None,'negative_months':sum(x<0 for x in v),'positive_months':sum(x>0 for x in v)}
def interval(v):
 length=len(v);q,r=divmod(length,12);d=[dec(x) for x in v];p=[D(0)]
 for x in d+d[:11]:p.append(p[-1]+x)
 blocks=[p[i+12]-p[i] for i in range(length)];partial=[p[i+r]-p[i] for i in range(length)]
 rng=random.Random(20261228);draws=[]
 for _ in range(2000):
  x=sum(blocks[rng.randrange(length)] for j in range(q))
  if r:x+=partial[rng.randrange(length)]
  draws.append(12*x/length)
 draws.sort();ci=[]
 for q0 in (D('.025'),D('.975')):
  i0=1999*q0;i=int(i0);ci.append(draws[i]*(1-(i0-i))+draws[i+1]*(i0-i))
 return {'annual_mean_raw_units':12*mean(v),'ci95_raw_units':ci}
def cmp_interval(v,t,k):
 z=interval(v);cmp(z['annual_mean_raw_units'],t['annual_mean_raw_units'],k+'_mean')
 for x,y in zip(z['ci95_raw_units'],t['ci95_raw_units']):cmp(x,y,k+'_ci')
 return z
def main(root):
 gb=read(root/'gross.xlsx');nb=read(root/'net.xlsx');ab=read(root/'actual/aggregate.json');at=read(root/'attempt.json');a=json.loads(ab)
 g,gl=book(gb,'gross');v,vl=book(nb,'net')
 ck(all(l==gl['All'] for l in list(gl.values())+list(vl.values())),'paired_labels')
 ck(a['source_pins']==PINS and a['row_pair_count']==608*6 and a['raw_unit']=='AUTHOR_WORKBOOK_RAW_UNIT_UNCONFIRMED','actual_binding')
 for u in U:
  for name,b in [('gross',g),('net',v)]:
   residual=[b[u][m][5]-b[u][m][4]+b[u][m][0] for m in MONTHS]
   q=a['author_spread_identity_diagnostic'][u][name]
   cmp(max(map(abs,residual)),q['max_abs_raw_residual'],'spread_residual_max')
   ck(sum(bool(x) for x in residual)==q['nonzero_count'] and sum(abs(x)<=F('1e-8') for x in residual)==q['within_1e_8_raw'],'spread_residual_counts')
 windows={'primary_1990_2019':([m for m in MONTHS if 199001<=ym(m)<=201912],U),'full':(MONTHS,('All','G10')),'post_2008':([m for m in MONTHS if ym(m)>=200901],('All','G10'))}
 summaries={}
 for label,(months,universes) in windows.items():
  act=a[label];need(act['months']==len(months) and act['from']==ym(months[0]) and act['to']==ym(months[-1]) and set(act['universes'])==set(universes),'window_identity')
  series={}
  for u in universes:
   gross=[g[u][m][5] for m in months];net=[v[u][m][5] for m in months];cost=[x-y for x,y in zip(gross,net)]
   assert len(gross)==len(net)==len(months)
   ru=act['universes'][u]
   for arm,ret in [('gross',gross),('net',net)]:
    for k,x in stats(ret).items():cmp(x,ru[arm][k],label+'_'+k)
   cmp_interval(cost,ru['gross_minus_net'],label+'_cost');cmp_interval(net,ru['net_mean_ci'],label+'_net')
   ck(sum(x>0 for x in cost)==ru['cost_positive_months'] and sum(x<0 for x in cost)==ru['cost_negative_months'],'cost_counts')
   cmp(sum(net)/sum(gross) if sum(gross)>0 else None,ru['net_retention_ratio'],label+'_retention')
   series[u]=(gross,net,cost)
  aa,bb,cc=series['All'];xx,yy,zz=series['G10'];gross=[i-j for i,j in zip(aa,xx)];net=[i-j for i,j in zip(bb,yy)];cost=[i-j for i,j in zip(cc,zz)]
  for i,j,k in zip(gross,cost,net):ck(i-j==k,'exact_paired_decomposition')
  for k,x in [('gross',gross),('net',net),('cost_difference',cost)]:cmp_interval(x,act['All_minus_G10'][k],label+'_contrast_'+k)
  atten=sum(net)/sum(bb) if sum(bb)>0 else None;cmp(atten,act['relative_attenuation_of_All_net_mean'],label+'_attenuation')
  c1=act['All_minus_G10']['net']['ci95_raw_units'];c2=act['universes']['G10']['net_mean_ci']['ci95_raw_units']
  status='MATERIAL_ATTENUATION_SUPPORTED_SCOPED_DESCRIPTIVE' if atten is not None and atten>=F(1,4) and c1[0]>0 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'
  sign='POSITIVE_MEAN_SUPPORTED_SCOPED_DESCRIPTIVE' if c2[0]>0 else 'NEGATIVE_MEAN_SUPPORTED_SCOPED_DESCRIPTIVE' if c2[1]<0 else 'UNRESOLVED_SCOPED_DESCRIPTIVE'
  ck(act['market_domain_difference_status']==status and act['G10_net_sign_status']==sign,'window_status')
  summaries[label]={'months':len(months),'relative_attenuation':float(atten) if atten is not None else None,'attenuation_status':status,'G10_net_sign':sign}
 print(json.dumps({'status':'PASS' if not bad else 'HOLD_INDEPENDENT','checks':n,'mismatches':sum(bad.values()),'categories':dict(bad),'max_absolute_errors':dict(worst),'source_pins':PINS,'aggregate_sha256':sha(ab),'attempt_sha256':sha(at),'sheets':12,'date_labels_per_sheet':609,'return_months_per_sheet':608,'row_pairs':3648,'windows':summaries,'raw_unit':'AUTHOR_WORKBOOK_RAW_UNIT_UNCONFIRMED','source_gets':0},sort_keys=True))
try:main(Path(sys.argv[1]))
except BaseException as e:print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'checks':n,'mismatches':sum(bad.values()),'categories':dict(bad)}));sys.exit(2)
