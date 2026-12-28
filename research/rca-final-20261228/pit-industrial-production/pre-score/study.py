"""Scoped PIT economic evidence; no production or order operations."""
import argparse,csv,hashlib,importlib.util,io,json,math,random,re,statistics as st,zipfile
from pathlib import Path
from decimal import Decimal
from xml.etree import ElementTree as ET
PIN_IPT='8bb59c9c1632fe78f2c6910abe38295adba288ae6f7e0f074189c3da8996eaa4'
PIN_RET='1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f'
PIN_KERNEL='8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697'
NAMES=['nodur','durbl','manuf','enrgy','hitec','telcm','shops','hlth','utils','other']
ARMS=['PIT','STATIC','REVERSE','REVISED_LOOKAHEAD_DIAGNOSTIC','ALL_CASH']
COST=[0,.001,.0025,.005]
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def sha(x):return hashlib.sha256(x).hexdigest()
def shift(m,k):
 y,i=divmod(m,100); v=y*12+i-1+k;return (v//12)*100+v%12+1
DATES=[shift(197001,i) for i in range(600)]
def save(p,x):
 with p.open('x',encoding='utf8') as f:json.dump(x,f,allow_nan=False,indent=2);f.write('\n')
def parse_ipt(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  strings=[''.join(v.text or '' for v in t.iter('{'+NS['m']+'}t')) for t in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si',NS)]
  root=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
 def val(c):
  v=c.findtext('m:v',default='',namespaces=NS)
  return strings[int(v)] if c.attrib.get('t')=='s' and v else v
 def vmonth(v):
  m=re.fullmatch(r'IPT(\d\d)M(\d{1,2})',v)
  if not m:raise ValueError('vintage format')
  a,b=map(int,m.groups());return (1900+a if a>=62 else 2000+a)*100+b
 headers={}; values={}; known=set()
 for row in root.findall('m:sheetData/m:row',NS):
  cells={re.match(r'[A-Z]+',c.attrib['r'])[0]:val(c) for c in row.findall('m:c',NS) if c.find('m:v',NS) is not None}
  if not cells:continue
  if row.attrib['r']=='1':
   if cells.pop('A')!='DATE':raise ValueError('date header')
   headers={col:vmonth(v) for col,v in cells.items()}
   if len(headers)!=769 or len(set(headers.values()))!=769:raise ValueError('vintage headers')
   continue
  d=cells.pop('A')
  if not re.fullmatch(r'\d{4}:\d{2}',d):raise ValueError('observation date')
  k=int(d.replace(':',''))
  if k in known:raise ValueError('duplicate row')
  known.add(k)
  # Only parse the two date inputs specified for each fixed formation month.
  for col,v in cells.items():
   vin=headers[col]
   if vin>201912 or k>201911:continue
   if vin==201912 or (196912<=vin<=201911 and k in (shift(vin,-1),shift(vin,-13))):
    try:x=Decimal(v)
    except Exception:continue
    if x.is_finite() and x>0:values[(vin,k)]=x
 return values
def state(values,v,a,b):
 if (v,a) not in values or(v,b) not in values:return None
 return int(values[v,a]>values[v,b])
def weights(q):
 return [(1-q)/2,q/2,q/2,(1-q)/2,0.]
def target_schedule(values):
 out=[]
 for t in DATES:
  v=shift(t,-1);a=shift(t,-2);b=shift(t,-14)
  assert b<a<v<t
  pit=state(values,v,a,b);rev=state(values,201912,a,b)
  active=pit is not None and rev is not None
  q=.65 if pit==1 else .35
  qr=.65 if rev==1 else .35
  out.append({'t':t,'vintage':v,'obs':[a,b],'pit':pit,'revised':rev,'active':active,'targets':{'PIT':weights(q if active else .5),'STATIC':weights(.5),'REVERSE':weights(1-q if active else .5),'REVISED_LOOKAHEAD_DIAGNOSTIC':weights(qr if active else .5),'ALL_CASH':[0.,0.,0.,0.,1.]}})
 return out
def parse_returns(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  xs=z.infolist()
  if len(xs)!=1 or xs[0].file_size>10_000_000 or not xs[0].filename.lower().endswith('.csv'):raise ValueError('return archive')
  txt=z.read(xs[0]).decode('utf-8-sig')
 rows={}; marker=False;header=False
 for line in txt.splitlines():
  s=line.strip()
  if not marker:
   if re.search(r'average\s+value\s+weighted\s+returns\s*[-–]+\s*monthly',s,re.I):marker=True
   continue
  v=[x.strip() for x in next(csv.reader([line]))]
  if not header:
   if len(v)==11 and [x.lower() for x in v[1:]]==NAMES:header=True
   elif s and len(v)>1:raise ValueError('unexpected header')
   continue
  if len(v)!=11 or not re.fullmatch(r'\d{6}',v[0]):
   if rows:break
   continue
  t=int(v[0])
  if t>DATES[-1]:break
  if t<DATES[0]:continue
  if t in rows:raise ValueError('duplicate return')
  a=[Decimal(v[i]) for i in (1,2,3,9)]
  if any(not x.is_finite() or x in (Decimal('-99.99'),Decimal('-999')) or x<=-100 for x in a):raise ValueError('missing held return')
  rows[t]=[float(x/100) for x in a]+[0.]
 if list(rows)!=DATES:raise ValueError('incomplete common target window')
 return rows
def preflight(step):
 assert DATES[0]==197001 and DATES[-1]==201912 and shift(200001,-2)==199911
 assert state({(196912,196911):Decimal(2),(196912,196811):Decimal(1)},196912,196911,196811)==1
 assert state({(196912,196911):Decimal(2)},196912,196911,196811) is None
 assert target_schedule({})[0]['targets']['PIT']==weights(.5)
 assert all(abs(sum(weights(q))-1)<1e-15 for q in (.35,.5,.65))
 x,T,d=step([0.,0.,0.,0.,1.],[0.,0.,0.,0.,1.],[.1,.2,.3,.4,0.],.0025,False)
 assert (x,T,d)==(0.,0.,[0.,0.,0.,0.,1.])
 assert step(weights(.5),[0.,0.,0.,0.,1.],[0.]*5,.0025,False)[1]==2.
def calc(schedule,returns,step):
 rng=random.Random(20261228);draws=[[rng.randrange(600) for _ in range(50)] for _ in range(2000)]
 paths={}; stats={}
 for name in ARMS:
  for fee in COST:
   prev=[0.,0.,0.,0.,1.]; wealth=peak=1.;dd=0.;ln=[];grossln=[];turn=[];netseq=[]
   for rec in schedule:
    w=rec['targets'][name];r=returns[rec['t']]
    net,T,prev=step(w,prev,r,fee,False)
    gross=sum(x*y for x,y in zip(w,r));wealth*=1+net;peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
    ln.append(math.log1p(net));grossln.append(math.log1p(gross));turn.append(T);netseq.append(net)
   k=f'{name}:{fee}';paths[k]=ln
   stats[k]={'ann_net_log':12*st.mean(ln),'ann_gross_log':12*st.mean(grossln),'ann_cost_log':12*st.mean([x-y for x,y in zip(ln,grossln)]),'ann_vol':math.sqrt(12)*st.stdev(netseq),'max_month_end_dd':dd,'ann_L1':12*st.mean(turn),'terminal_wealth':wealth}
 def pair(a,b,fee):
  v=[x-y for x,y in zip(paths[f'{a}:{fee}'],paths[f'{b}:{fee}'])]
  blocks=[sum(v[(i+j)%600] for j in range(12)) for i in range(600)]
  boot=sorted(12*sum(blocks[i] for i in row)/600 for row in draws)
  def qt(q):
   k=(len(boot)-1)*q;i=int(k);return boot[i]+(boot[min(i+1,len(boot)-1)]-boot[i])*(k-i)
  return {'ann_delta':12*st.mean(v),'ci':[qt(.025),qt(.975)]}
 contrasts={f'{a}-{b}:{fee}':pair(a,b,fee) for a,b in [('PIT','STATIC'),('REVERSE','STATIC'),('REVISED_LOOKAHEAD_DIAGNOSTIC','PIT')] for fee in COST}
 c=contrasts['PIT-STATIC:0.0025']
 return {'months':len(schedule),'active':sum(r['active'] for r in schedule),'pit_up_active':sum(r['active'] and r['pit']==1 for r in schedule),'revised_pit_disagree_active':sum(r['active'] and r['pit']!=r['revised'] for r in schedule),'stats':stats,'contrasts':contrasts,'primary_status':'SUPPORTED_SCOPED_DESCRIPTIVE' if c['ann_delta']>=.005 and c['ci'][0]>0 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('ipt',type=Path);ap.add_argument('ret',type=Path);ap.add_argument('kernel',type=Path);ap.add_argument('output',type=Path);a=ap.parse_args()
 a.output.mkdir(mode=0o700,exist_ok=False)
 kb=a.kernel.read_bytes();assert sha(kb)==PIN_KERNEL
 spec=importlib.util.spec_from_file_location('fixed_kernel',a.kernel);k=importlib.util.module_from_spec(spec);spec.loader.exec_module(k)
 preflight(k.step)
 ip=a.ipt.read_bytes();assert sha(ip)==PIN_IPT
 sch=target_schedule(parse_ipt(ip))
 save(a.output/'targets-private.json',sch) # materialize before market input
 ret=a.ret.read_bytes();assert sha(ret)==PIN_RET
 out=calc(sch,parse_returns(ret),k.step)
 out.update({'targets_sha256':sha((a.output/'targets-private.json').read_bytes()),'source_sha256':PIN_IPT,'return_sha256':PIN_RET,'kernel_sha256':PIN_KERNEL,'scope':'historical exploratory; revised leakage diagnostic, later return vintage, no qualification'})
 save(a.output/'aggregate.json',out)
 print(json.dumps(out))
if __name__=='__main__':main()
