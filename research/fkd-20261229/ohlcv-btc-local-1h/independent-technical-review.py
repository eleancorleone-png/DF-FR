"""Independent technical check of bounded owner-local BTC 1h capture.
No network, original driver import, output of prices, values or derived hashes.
Pass two private roots as arguments. Prints only non-economic counters.
"""
import calendar,csv,datetime as dt,hashlib,io,json,re,stat,sys,zipfile
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
UTC=dt.timezone.utc
H=3600000
def ck(ok,label):
 if not ok:raise ValueError(label)
def private(p,mode=0o600):
 ck(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==mode,'FILE_PRIVACY')
 return p.read_bytes()
def rootcheck(p):
 ck(p.is_dir() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o700,'DIR_PRIVACY')
def month(y,m):return f'{y:04d}-{m:02d}'
def filename(s):return 'BTCUSDT-1h-'+s+'.zip'
def sha(b):return hashlib.sha256(b).hexdigest()
def jsonlines(p):return [json.loads(x) for x in private(p).splitlines()]
def one(root,s,source):
 raw=private(root/'raw'/filename(s));chk=private(root/'raw'/(filename(s)+'.CHECKSUM'))
 parts=chk.decode('ascii').split()
 ck(len(parts)==2 and parts[1].lstrip('*')==filename(s) and re.fullmatch(r'[0-9a-fA-F]{64}',parts[0]) and parts[0].lower()==sha(raw),'CHECKSUM')
 ck(source['checksum_verified'] is True and source['zip_bytes']==len(raw) and source['zip_sha256']==sha(raw),'SOURCE_RECEIPT')
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  mem=filename(s)[:-4]+'.csv'
  ck(z.namelist()==[mem] and z.getinfo(mem).file_size<=500000 and z.testzip() is None,'ZIP_MEMBER')
  rr=list(csv.reader(io.StringIO(z.read(mem).decode('ascii'))))
 y,m=map(int,s.split('-')); start=int(dt.datetime(y,m,1,tzinfo=UTC).timestamp()*1000)
 n=calendar.monthrange(y,m)[1]*24
 opens=[];bad=0; by_hour={}
 for r in rr:
  ck(len(r)==12 and r[0].isdigit() and r[6].isdigit() and len(r[0])==len(r[6])==13 and r[8].isdigit(),'ROW')
  t,e=int(r[0]),int(r[6])
  ck(start<=t<start+n*H and (t-start)%H==0 and (not opens or t>opens[-1]),'TIME')
  opens.append(t)
  v={i:D(r[i]) for i in (1,2,3,4,5,7,9,10)}
  ck(all(w.is_finite() for w in v.values()) and 0<v[3]<=min(v[1],v[4])<=max(v[1],v[4])<=v[2] and 0<=v[9]<=v[5] and 0<=v[10]<=v[7],'DOMAIN')
  if e!=t+H-1:
   bad+=1
   continue
  by_hour[(t-start)//H]=r
 ck(source['rows']==len(by_hour),'SOURCE_ROWS')
 derived=private(root/('BTCUSDT-4h-'+s+'.private.csv'))
 got=list(csv.reader(io.StringIO(derived.decode('ascii'))))
 g=0; checks=0
 for j in range(0,n,4):
  if any(k not in by_hour for k in range(j,j+4)):continue
  ck(g<len(got),'DERIVED_COUNT')
  raw4=[by_hour[k] for k in range(j,j+4)]
  # Derive each field directly from raw 1h table by independent column index.
  exp=[D(start+j*H),D(raw4[0][1]),max(D(r[2]) for r in raw4),min(D(r[3]) for r in raw4),D(raw4[3][4]),
       sum(D(r[5]) for r in raw4),D(start+(j+4)*H-1),sum(D(r[7]) for r in raw4),sum(D(r[8]) for r in raw4),
       sum(D(r[9]) for r in raw4),sum(D(r[10]) for r in raw4),D(0)]
  ck(len(got[g])==12,'DERIVED_LAYOUT')
  for actual,expect in zip(got[g],exp):
   ck(D(actual)==expect,'DERIVED_FIELD');checks+=1
  g+=1
 ck(g==len(got),'EXTRA_DERIVED')
 return {'valid_hours':len(by_hour),'missing_hours':n-len(by_hour),'bad_close_rows':bad,'absent_open_hours':n-len(opens),'complete_four_hour_buckets':g,'incomplete_four_hour_buckets':n//4-g,'private_numeric_field_checks':checks}
def examine(root,valid,requested):
 rootcheck(root);rootcheck(root/'raw')
 sources=jsonlines(root/'sources.private.jsonl');journal=jsonlines(root/'requests.private.jsonl')
 slots={z['slot']:z for z in sources}
 ck(len(slots)==len(sources)==len(valid) and set(slots)=={filename(s) for s in valid},'SOURCE_JOURNAL')
 expect_raw={filename(s)+suffix for s in valid for suffix in ('','.CHECKSUM')}
 ck({p.name for p in (root/'raw').iterdir()}==expect_raw,'RAW_SCOPE')
 ck({p.name for p in root.glob('BTCUSDT-4h-*.private.csv')}=={'BTCUSDT-4h-'+s+'.private.csv' for s in valid},'DERIVED_SCOPE')
 expected_req={filename(s)+suffix for s in requested for suffix in ('','.CHECKSUM')}
 attempt=Counter(z['name'] for z in journal if 'attempt_utc' in z);result=Counter(z['name'] for z in journal if z.get('http')==200)
 ck(set(attempt)==set(result)==expected_req and all(x==1 for x in attempt.values()) and attempt==result and len(journal)==2*sum(attempt.values()),'REQUEST_COUNT_SCOPE')
 bymonth={s:one(root,s,slots[filename(s)]) for s in valid}
 if not bymonth:raise ValueError('EMPTY')
 totals={k:sum(v[k] for v in bymonth.values()) for k in next(iter(bymonth.values()))}
 totals.update({'month_pairs':len(valid),'recorded_attempts':sum(attempt.values()),'recorded_http200':sum(result.values())})
 return totals,bymonth
def main():
 a,b=map(Path,sys.argv[1:3])
 jan,_=examine(a,['2020-01'],['2020-01','2020-02'])
 slots=[month(y,m) for y in range(2020,2023) for m in range(1,13) if (y,m)>=(2020,3)]
 rest,per=examine(b,slots,slots)
 ck((jan['valid_hours'],jan['missing_hours'],jan['complete_four_hour_buckets'],jan['incomplete_four_hour_buckets'])==(744,0,186,0),'JAN_RECEIPT')
 ck((rest['valid_hours'],rest['missing_hours'],rest['complete_four_hour_buckets'],rest['incomplete_four_hour_buckets'])==(24834,30,6198,18),'REST_RECEIPT')
 ck(rest['bad_close_rows']+rest['absent_open_hours']==rest['missing_hours'],'ABSENCE_BREAKDOWN')
 print(json.dumps({'status':'PASS_TECHNICAL_ONLY','jan':jan,'mar2020_dec2022':rest,'march2020':per['2020-03'],
  'feb2020':'HOLD_NO_RAW_OR_DERIVED_RETAINED','source_pairs_total':35,'request_attempts_total':jan['recorded_attempts']+rest['recorded_attempts'],
  'new_requests':0,'raw_values_output':0,'derived_values_output':0,'derived_hashes_output':0,'main_program_calls':0,
  'freeze_exclusion':'only_Jan2020_and_Mar2020_Dec2022_as_prelocked','economic_validity':'NOT_EVALUATED'},sort_keys=True))
if __name__=='__main__':
 try:main()
 except Exception as e:
  # Fixed reason labels only; never print exception payload with a source row.
  print(json.dumps({'status':'HOLD','reason_class':type(e).__name__,'reason':str(e) if type(e) is ValueError and re.fullmatch('[A-Z_]+',str(e)) else 'UNSPECIFIED'}))
  raise SystemExit(2) from None
