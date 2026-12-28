#!/usr/bin/env python3
import csv,io,zipfile,hashlib,json,stat,sys,re,math,collections
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal,localcontext
n=0;errors=collections.Counter()
def ck(ok,k):
 global n
 n+=1
 if not ok:errors[k]+=1
def require(ok,k):
 ck(ok,k)
 if not ok:raise RuntimeError(k)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
 require(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'private_file')
 return p.read_bytes()
def norm(s):return ' '.join(s.upper().split())
def mindex(s):
 y,m=divmod(int(s),100)
 if not 1<=m<=12:raise ValueError()
 return 12*y+m-1
def mx(i):y,m=divmod(i,12);return 100*y+m+1
FIRST=mindex('196307');LAST=mindex('201912');END=mindex('202407')
D={'A':'F-F_Research_Data_5_Factors_2x3','BM':'6_Portfolios_2x3','OP':'6_Portfolios_ME_OP_2x3','INV':'6_Portfolios_ME_INV_2x3'}
PREFIX={'A':'pages/faculty/ken.french/Data_Library/Historical_Archives/08%202024%20Update/ftp/','BM':'pages/faculty/Ken.French/Data_Library/Historical_Archives/08%202024%20Update/ftp/','OP':'pages/faculty/Ken.French/Data_Library/Historical_Archives/08%202024%20Update/ftp/','INV':'Pages/Faculty/Ken.French/Data_Library/Historical_Archives/08%202024%20Update/ftp/'}
PIN={'A':'1fe2f152df67c30146bbf6ebcc9c81d09f67ce403f2e99dfd736817150e10b14','BM':'7623f260cb4719d660c4ab000fd83d7fe9bc06d5cbe30d28adf888ea54df2494','OP':'8f7e78b46c96bc025b453eb0de5bc69e756c4a16a8d9a4c8f826c7840e97ad5e','INV':'69270e7654fce737d3c137187f7806ec8f2ce1c91fe4c83cccce83b79f3b6843'}
def parse(k,data):
 rows=[[norm(x) for x in row] for row in csv.reader(io.StringIO(data.decode('cp1252')))]
 expected=['','MKT-RF','SMB','HML','RMW','CMA','RF'] if k=='A' else ['','SMALL LO'+k,'ME1 '+k+'2','SMALL HI'+k,'BIG LO'+k,'ME2 '+k+'2','BIG HI'+k]
 hdr=[i for i,x in enumerate(rows) if x==expected]
 require(bool(hdr),'header')
 h=hdr[0]
 if k!='A':
  marker=[i for i,x in enumerate(rows) if x==['AVERAGE VALUE WEIGHTED RETURNS -- MONTHLY']]
  require(len(marker)==1 and marker[0]<h and all(not any(v for v in row) for row in rows[marker[0]+1:h]),'vw_marker')
 require(not any(row and re.fullmatch('[0-9]{6}',row[0]) for row in rows[:h]),'no_previous_monthly')
 selected={};calendar=[];precision=collections.Counter()
 for row in rows[h+1:]:
  if not any(row):
   if calendar:break
   continue
  require(len(row)==7 and re.fullmatch('[0-9]{6}',row[0]) is not None,'row_shape')
  d=mindex(row[0]);calendar.append(d)
  if FIRST<=d<=LAST:
   require(d not in selected,'unique_sample')
   vals=[]
   for s in row[2:6] if k=='A' else row[1:]:
    require(re.fullmatch(r'[+-]?[0-9]+\.[0-9]{1,2}' if k=='A' else r'[+-]?[0-9]+\.[0-9]{1,4}',s) is not None,'precision')
    x=F(s);require(x not in [F(-99),F('-99.99'),F(-999),F('-999.99')] and (k=='A' or x>=-100),'sentinel')
    precision[len(s.split('.')[-1])]+=1;vals.append(x)
   selected[d]=vals
 require(calendar==list(range(calendar[0],END+1)),'vintage_contiguity')
 require(list(selected)==list(range(FIRST,LAST+1)),'sample_contiguity')
 return selected,precision
def stats(xs):
 m=len(xs);s=sum(xs,F(0));q=sum((x*x for x in xs),F(0))
 variance=(q-s*s/m)/(m-1)
 with localcontext() as c:
  c.prec=70;t=(Decimal(variance.numerator)/Decimal(variance.denominator)).sqrt()
 return {'n':m,'mean_pp':round(float(s/m),8),'sample_sd_pp':round(float(t),8),'positive_months':sum(v>0 for v in xs)}
def main(root):
 old=root/'actual';new=root/'resume-r1'/'actual'
 for p in (root,old,new):require(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,'private_dir')
 for f,h in [('ff5.py','8d3cceafb202d043de7a1ad182819b201ec6a3e78e0b7743d24b7ce96eb39e2e'),('protocol.md','8f4f2c2dc2f4c9130d9ef46dbacd43e3702dd00bb3ebedc7bfbcd627fc7473ec'),('resume-r1/ff5-r1.py','499e7cec9bc22d49304cd0b1b302909c2e84d573424dd3a89f55b7f78eb584a8'),('resume-r1/protocol-r1.md','16a64d1e4c69343c7aae6f10e05be7ae73685a8123438256127282e648f837b7')]:
  require(sha(read(root/f))==h,'candidate_pin')
 hold=read(old/'hold.json');require(len(hold)==100 and sha(hold)=='65ffcdc967791dc195b91a61feaba912f87694d853632ec98a5f4348383693da' and json.loads(hold)['reason']=='PRINT_PRECISION','old_hold')
 a=read(new/'aggregate.json');require(len(a)==8422 and sha(a)=='8f0b1d6d33c8b3fb690bf4bc3f6272e56ea42efd0378aa3a38d437f45e04f924','aggregate_pin')
 report=json.loads(a);tables={};prec={}
 for k in D:
  w=old if k in ('A','BM') else new
  other=new if w==old else old
  require(not any((other/(k+x)).exists() for x in ('.zip','.attempt.json','.receipt.json')),'no_duplicate_source')
  raw=read(w/(k+'.zip'));require(sha(raw)==PIN[k] and 0<len(raw)<=2000000,'zip_pin')
  receipt=json.loads(read(w/(k+'.receipt.json')));attempt=json.loads(read(w/(k+'.attempt.json')))
  require(receipt['status']==200 and receipt['bytes']==len(raw) and receipt['sha256']==sha(raw),'receipt')
  require(attempt['attempt']==1 and attempt['url']=='https://mba.tuck.dartmouth.edu/'+PREFIX[k]+D[k]+'_CSV.zip','attempt')
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   ii=z.infolist();require(len(ii)==1,'zip_one')
   i=ii[0];require(i.filename.lower()==(D[k]+'.csv').lower() and not i.is_dir() and not(i.flag_bits&1) and i.file_size<=8000000,'zip_member')
   data=z.read(i);require(len(data)==i.file_size and z.testzip() is None,'zip_crc')
  check={**receipt,'member_sha256':sha(data),'member_bytes':len(data),'reused':w==old}
  require(check==report['receipts'][k],'aggregate_receipt')
  tables[k],prec[k]=parse(k,data)
  if k=='A':require(prec[k]=={2:2712},'format_A')
  if k=='BM':require(prec[k]=={4:4068},'format_BM')
 mat=[([1,1,1,-1,-1,-1]*3,9),([-1,0,1,-1,0,1]+[0]*12,2),([0]*6+[-1,0,1,-1,0,1]+[0]*6,2),([0]*12+[1,0,-1,1,0,-1],2)]
 for row,den in mat:require(sum(map(abs,row))==2*den and sum(row)==0,'matrix_bound')
 result={};vcount=0
 for i,name in enumerate(('SMB','HML','RMW','CMA')):
  coef,den=mat[i];A=[];B=[]
  for d in range(FIRST,LAST+1):
   xx=tables['BM'][d]+tables['OP'][d]+tables['INV'][d]
   a=tables['A'][d][i];b=sum((x*c for c,x in zip(coef,xx)),F(0))/den
   A.append(a);B.append(b)
   vcount+=abs(a-b)>F(15,1000);ck(abs(a-b)<=F(15,1000),'factor_month_tolerance')
  dif=[abs(a-b) for a,b in zip(A,B)]
  z=report['checks'][name]
  ck(z['checks']==len(dif)==678,'factor_count')
  ck(z['violations']==sum(d>F(15,1000) for d in dif),'violations')
  ck(z['max_abs_pp']==round(float(max(dif)),9),'max_abs')
  ck(z['mae_pp']==round(float(sum(dif)/len(dif)),9),'mae')
  for label,l,h in [('full',0,678),('early',0,318),('middle',318,498),('late',498,678)]:
   for side,series in [('A',A),('B',B)]:
    for field,value in stats(series[l:h]).items():ck(z['periods'][label][side][field]==value,'period_stat')
  result[name]={'count':len(dif),'violations':sum(d>F(15,1000) for d in dif),'max_abs_pp':float(max(dif))}
 ck(report['status']==('PASS_SCOPED_PORTFOLIO_RECONSTRUCTION' if vcount==0 else 'NOT_SUPPORTED_ROUNDING_CONTRACT') and report['sample_months']==678 and report['factor_month_checks']==2712 and report['tolerance_pp']==.015 and report['market_factor']=='NOT_RECONSTRUCTED' and report['formal_qualification']=='NONE','scope_status')
 print(json.dumps({'status':'PASS' if not errors else 'HOLD','checks':n,'mismatches':sum(errors.values()),'categories':dict(errors),'factor_month_checks':2712,'factor_summary':result,'source_precision_counts':{k:dict(v) for k,v in prec.items()},'aggregate_sha256':sha(read(new/'aggregate.json')),'source_hashes':PIN,'old_hold_retained':True},sort_keys=True))
try:main(Path(sys.argv[1]))
except BaseException as e:print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'checks':n,'mismatches':sum(errors.values()),'categories':dict(errors)},sort_keys=True));sys.exit(2)
