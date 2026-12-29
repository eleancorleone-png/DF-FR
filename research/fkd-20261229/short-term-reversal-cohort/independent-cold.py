"""Independent cold recomputation; no reference implementation imported."""
from pathlib import Path
from fractions import Fraction
import csv,hashlib,io,json,re,stat,zipfile
ROOT=Path.home()/'df-fr-fkd-str-cohort-20261229-private'
PINS={
 '6_Portfolios_ME_Prior_1_0_CSV.zip':'b6dd5cce77ceb4256f57d5b12846d3238595b8391e5605fe60435a8a0821ae89',
 'source.json':'3f3b16d0f57a3b11d74a9469caa04fe44915bb6c15f57334897295ac7f9ae37f',
 'DEV.json':'3d367bc8ed555e73879397752a1362aa560732dfdf27846380ddd41b34935a57',
 'OBS.json':'f3091193fc67e6b17dc5396a89d75be5a03a5a0035dbb974e99b1c987a663201'}
HEAD=['','SMALL LoPRIOR','ME1 PRIOR2','SMALL HiPRIOR','BIG LoPRIOR','ME2 PRIOR2','BIG HiPRIOR']
NAMES=['SL','SM','SH','BL','BM','BH','EW6','CASH0','LOW_MINUS_HIGH','SL_MINUS_SH','BL_MINUS_BH','LOW_MINUS_EW6']
def check(z,why):
 if not z:raise RuntimeError(why)
def months(first,last):
 out=[];y,m=divmod(first,100)
 while 100*y+m<=last:
  out.append(100*y+m)
  if m==12:y,m=y+1,1
  else:m+=1
 return out
WINDOWS={'DEV':months(199307,200806),'OBS':months(200907,202406)}
def value(x):
 x=x.strip()
 check(re.fullmatch(r'[+-]?\d+\.\d{2}',x) is not None,'LEXICAL')
 check(x not in ('-99.99','-999.00'),'MISSING')
 return Fraction(int(x.replace('.','')),100)
def calculate(rows):
 cols=[[] for _ in NAMES]
 for s,m,h,b,n,j in rows:
  ew=(s+m+h+b+n+j)/6;low=(s+b)/2
  vals=(s,m,h,b,n,j,ew,Fraction(0),low-(h+j)/2,s-h,b-j,low-ew)
  for col,v in zip(cols,vals):col.append(v)
 means={name:sum(col)/len(col) for name,col in zip(NAMES,cols)}
 pos={name:sum(v>0 for v in col) for name,col in zip(NAMES,cols)}
 neg={name:sum(v<0 for v in col) for name,col in zip(NAMES,cols)}
 rank=sorted(NAMES[:8],key=lambda k:means[k],reverse=True)
 check(len(set(means[k] for k in NAMES[:8]))==8,'RANK_TIE')
 return means,pos,neg,rank
def main():
 check(stat.S_IMODE(ROOT.stat().st_mode)==0o700,'ROOT_MODE')
 blobs={}
 for name,h in PINS.items():
  p=ROOT/name
  check(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'FILE_MODE')
  raw=p.read_bytes();check(hashlib.sha256(raw).hexdigest()==h,'SHA')
  blobs[name]=raw
 source=json.loads(blobs['source.json'])
 zr=blobs['6_Portfolios_ME_Prior_1_0_CSV.zip']
 check(source['http']==200 and source['bytes']==len(zr)==117230 and source['sha256']==PINS['6_Portfolios_ME_Prior_1_0_CSV.zip'],'SOURCE_RECEIPT')
 with zipfile.ZipFile(io.BytesIO(zr)) as z:
  check(z.namelist()==['6_Portfolios_ME_Prior_1_0.CSV'],'MEMBER')
  payload=z.read(z.namelist()[0]).decode('utf-8-sig')
 r=csv.reader(io.StringIO(payload))
 state=0;seen_titles=0;dates=[];selected={}
 wanted=set(WINDOWS['DEV']+WINDOWS['OBS'])
 for raw in r:
  row=[v.strip() for v in raw]
  if state==0:
   if row==['Average Value Weighted Returns -- Monthly']:state=1;seen_titles+=1
   continue
  if state==1:
   if not row or not any(row):continue
   check(row==HEAD,'HEADER');state=2;continue
  if not row or not any(row):break
  check(len(row)==7 and re.fullmatch(r'\d{6}',row[0]) is not None,'MONTHLY_ROW')
  y=int(row[0]);check(1<=y%100<=12,'MONTH')
  dates.append(y)
  if y in wanted:
   check(y not in selected,'DUP')
   selected[y]=[value(x) for x in row[1:]]
 check(state==2 and seen_titles==1 and dates==months(dates[0],dates[-1]),'SECTION')
 check(set(selected)==wanted and len(selected)==360,'SELECTED')
 checked=0
 for phase,window in WINDOWS.items():
  main=json.loads(blobs[phase+'.json']);check(main['phase']==phase and main['months']==180 and main['source_unit_only'] is True,'PHASE')
  means,pos,neg,rank=calculate([selected[x] for x in window])
  for k in NAMES:
   check(Fraction(main['means_exact'][k])==means[k],'MEAN');checked+=1
   check(main['positive_counts'][k]==pos[k],'POS');checked+=1
   check(main['negative_counts'][k]==neg[k],'NEG');checked+=1
  for a,b in zip(main['arithmetic_rank_all_fixed_arms'],rank):
   check(a==b,'RANK');checked+=1
  check(len(main['arithmetic_rank_all_fixed_arms'])==8,'RANK_LENGTH')
 print(json.dumps({'status':'LIMITED_PASS_SOURCE_UNIT_ONLY','raw_sha256':PINS['6_Portfolios_ME_Prior_1_0_CSV.zip'],'source_sha256':PINS['source.json'],'dev_sha256':PINS['DEV.json'],'obs_sha256':PINS['OBS.json'],'selected_months':360,'numeric_cells':2160,'mean_sign_rank_explicit_checks':checked,'mean_sign_rank_differences':0,'section_months':len(dates),'section_first':dates[0],'section_last':dates[-1],'no_main_import':True,'no_get':True,'no_raw_export':True,'no_formal_oos_claim':True},sort_keys=True))
if __name__=='__main__':main()
