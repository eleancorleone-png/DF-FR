"""F07 author currency carry portfolio gross/net and universe contrast only."""
import argparse,datetime as dt,hashlib,io,json,math,random,statistics as st,zipfile,xml.etree.ElementTree as E
from decimal import Decimal as D
from pathlib import Path
PINS={'gross':'af27aedab66f2315eeb748e3ac61a6326048341b48422b36fc29ae4129e16823','net':'872cbbbfa265dcf994b395325919c34f8f855b8c5f6789882abe2fe98ff142af'}
UNIV=('All','Open','Floating','High','G20','G10')
NS={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,x):
 with p.open('x',encoding='utf8') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def pin(p,h):
 if not p.is_file() or p.is_symlink():raise ValueError('source identity')
 b=p.read_bytes()
 if sha(b)!=h:raise ValueError('source hash')
 return b
def get(c,ss):
 if c is None:return None
 if c.get('t')=='inlineStr':return ''.join(c.find('m:is',NS).itertext())
 v=c.find('m:v',NS)
 if v is None:return None
 return ss[int(v.text)] if c.get('t')=='s' else v.text
def dec(v):
 if v is None:raise ValueError('missing required return')
 x=D(v)
 if not x.is_finite():raise ValueError('nonfinite')
 return x
def expected_months():
 y,m=1976,2;out=[]
 while (y,m)<=(2026,9):
  out.append(y*100+m);m+=1
  if m==13:y+=1;m=1
 return out
def parse(p,kind):
 b=pin(p,PINS[kind]);out={}
 with zipfile.ZipFile(io.BytesIO(b)) as z:
  wb=E.fromstring(z.read('xl/workbook.xml'));names=tuple(x.get('name') for x in wb.findall('m:sheets/m:sheet',NS))
  if names!=UNIV:raise ValueError('universe identity')
  ss=[''.join(x.itertext()) for x in E.fromstring(z.read('xl/sharedStrings.xml'))] if 'xl/sharedStrings.xml' in z.namelist() else []
  for i,u in enumerate(UNIV,1):
   rows=E.fromstring(z.read(f'xl/worksheets/sheet{i}.xml')).findall('m:sheetData/m:row',NS)
   if len(rows)!=610:raise ValueError('row count')
   def cols(r):return {c.get('r').rstrip('0123456789'):c for c in r.findall('m:c',NS)}
   h=cols(rows[0])
   if [get(h.get(k),ss) for k in 'ABCDEFG']!=['date','P1','P2','P3','P4','P5','CAR']:raise ValueError('header')
   d={};label={}
   for row in rows[1:]:
    c=cols(row);date=dt.datetime.strptime(get(c.get('A'),ss),'%Y%m%d').date();m=date.year*100+date.month
    if m in label:raise ValueError('duplicate month')
    label[m]=date.isoformat()
    if m==197601:
     if any(get(c.get(k),ss) not in (None,'') for k in 'BCDEFG'):raise ValueError('initial row not empty')
     continue
    d[m]=[dec(get(c.get(k),ss)) for k in 'BCDEFG']
   if list(d)!=expected_months() or len(label)!=609 or list(label)[0]!=197601:raise ValueError('month coverage')
   out[u]=(label,d)
 return out
def qtile(x,p):
 i=(len(x)-1)*p;k=int(i);return x[k]+(x[min(k+1,len(x)-1)]-x[k])*(i-k)
def interval(x):
 v=list(map(float,x));n=len(v)
 rng=random.Random(20261228);q,r=divmod(n,12)
 # All arms use identical start indices on the same calendar.
 blocks=[sum(v[(j+k)%n] for k in range(12)) for j in range(n)]
 partial=[sum(v[(j+k)%n] for k in range(r)) for j in range(n)]
 boot=[]
 for _ in range(2000):
  s=sum(blocks[rng.randrange(n)] for _ in range(q))
  if r:s+=partial[rng.randrange(n)]
  boot.append(12*s/n)
 boot.sort()
 return {'annual_mean_raw_units':12*st.mean(v),'ci95_raw_units':[qtile(boot,.025),qtile(boot,.975)]}
def stats(v):
 v=list(map(float,v));sd=st.stdev(v)
 return {'annual_arithmetic_excess_mean_raw_units':12*st.mean(v),'annual_vol_raw_units':math.sqrt(12)*sd,'mean_over_vol':math.sqrt(12)*st.mean(v)/sd if sd else None,'negative_months':sum(x<0 for x in v),'positive_months':sum(x>0 for x in v)}
def one(g,n,months,all_universes):
 result={};vs={}
 for u in all_universes:
  a=[g[u][1][m][-1] for m in months];b=[n[u][1][m][-1] for m in months]
  delta=[x-y for x,y in zip(a,b)]
  ga=sum(a);nb=sum(b)
  result[u]={'gross':stats(a),'net':stats(b),'gross_minus_net':interval(delta),'cost_positive_months':sum(x>0 for x in delta),'cost_negative_months':sum(x<0 for x in delta),'net_retention_ratio':float(nb/ga) if ga>0 else None,'net_mean_ci':interval(b)}
  vs[u]=(a,b,delta)
 a,b,ca=vs['All'];x,y,cx=vs['G10'];gross=[i-j for i,j in zip(a,x)];net=[i-j for i,j in zip(b,y)];cost=[i-j for i,j in zip(ca,cx)]
 if any(i-j!=k for i,j,k in zip(gross,cost,net)):raise ValueError('paired decomposition')
 z=interval(net);w=result['G10']['net_mean_ci'];den=sum(b);atten=float(sum(net)/den) if den>0 else None
 return {'months':len(months),'from':months[0],'to':months[-1],'universes':result,'All_minus_G10':{'gross':interval(gross),'net':z,'cost_difference':interval(cost)},'G10_net_sign_status':'POSITIVE_MEAN_SUPPORTED_SCOPED_DESCRIPTIVE' if w['ci95_raw_units'][0]>0 else 'NEGATIVE_MEAN_SUPPORTED_SCOPED_DESCRIPTIVE' if w['ci95_raw_units'][1]<0 else 'UNRESOLVED_SCOPED_DESCRIPTIVE','relative_attenuation_of_All_net_mean':atten,'market_domain_difference_status':'MATERIAL_ATTENUATION_SUPPORTED_SCOPED_DESCRIPTIVE' if z['ci95_raw_units'][0]>0 and atten is not None and atten>=.25 else 'NOT_SUPPORTED_SCOPED_DESCRIPTIVE'}
def preflight():
 assert len(expected_months())==608
 q=interval([D('2')]*17)
 assert q['annual_mean_raw_units']==24 and q['ci95_raw_units']==[24,24]
 assert interval([D('0')]*12)['ci95_raw_units']==[0,0]
def main():
 a=argparse.ArgumentParser()
 for name in ('gross','net','out'):a.add_argument(name,type=Path)
 a.add_argument('--preflight',action='store_true');a=a.parse_args();preflight()
 if a.preflight:print('PREFLIGHT_PASS');return
 a.out.mkdir(mode=0o700,exist_ok=False)
 g=parse(a.gross,'gross');n=parse(a.net,'net');months=expected_months()
 ids=[g[u][0] for u in UNIV]+[n[u][0] for u in UNIV]
 if any(v!=ids[0] for v in ids):raise ValueError('paired date identity')
 identities={}
 for u in UNIV:
  q={}
  for label,book in [('gross',g),('net',n)]:
   e=[book[u][1][m][-1]-(book[u][1][m][4]-book[u][1][m][0]) for m in months]
   q[label]={'max_abs_raw_residual':float(max(map(abs,e))),'nonzero_count':sum(x!=0 for x in e),'within_1e_8_raw':sum(abs(x)<=D('1e-8') for x in e)}
  identities[u]=q
 o={'primary_1990_2019':one(g,n,[m for m in months if 199001<=m<=201912],UNIV),'full':one(g,n,months,('All','G10')),'post_2008':one(g,n,[m for m in months if m>=200901],('All','G10')),'author_spread_identity_diagnostic':identities,'source_pins':PINS,'row_pair_count':len(months)*6,'raw_unit':'AUTHOR_WORKBOOK_RAW_UNIT_UNCONFIRMED','scope':'Author published research CAR factor; gross/net estimated effective bid-ask; no individual reconstruction, actual executions, funded NAV, OOS or qualification. No return unit inference; arithmetic mean/CI in raw units and ratio scale-invariant.'}
 save(a.out/'aggregate.json',o);print(json.dumps(o,allow_nan=False))
if __name__=='__main__':main()

