"""Restore only original Dec2025 warmup/Jan-Mar2026 development scope; no old or future holdout read."""
import json,pathlib,hashlib,urllib.request,urllib.parse,urllib.error,zipfile,csv,io,sqlite3,datetime as dt
from decimal import Decimal as D
P=pathlib.Path(__file__).resolve().parent
LO=int(dt.datetime(2026,1,1,tzinfo=dt.timezone.utc).timestamp()*1000);HI=int(dt.datetime(2026,4,1,tzinfo=dt.timezone.utc).timestamp()*1000)
logs=[]
def get(url,f,limit,expected=None):
 try:
  with urllib.request.urlopen(url,timeout=25) as r:
   assert r.status==200 and r.geturl()==url
   raw=r.read(limit+1)
  assert len(raw)<=limit
  h=hashlib.sha256(raw).hexdigest()
  if expected:assert h==expected
  with (P/f).open('xb') as x:x.write(raw)
  logs.append(dict(status='VERIFIED_BYTES' if expected else 'HTTP_200',name=f,sha256=h,bytes=len(raw)))
  return raw
 except urllib.error.HTTPError as e:
  logs.append(dict(status='HOLD',name=f,http=e.code));raise
def rows(raw):
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert z.testzip() is None and len(z.namelist())==1
  return list(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]))))
try:
 # Official constrained settlement query only, no old yearwide or holdout ingestion.
 u='https://fapi.binance.com/fapi/v1/fundingRate?'+urllib.parse.urlencode(dict(symbol='BTCUSDT',startTime=LO,endTime=HI-1,limit=1000))
 fraw=get(u,'btc-funding-dev-jan-mar.json',400000)
 official={}
 for r in json.loads(fraw):
  t=int(r['fundingTime']);assert r['symbol']=='BTCUSDT' and LO<=t<HI and t not in official and D(r['markPrice'])>0 and D(r['fundingRate']).is_finite()
  official[t]=(D(r['fundingRate']),D(r['markPrice']))
 assert len(official)==270
 base='https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT'
 rates={}
 for month in ['2026-01','2026-02','2026-03']:
  fname=f'BTCUSDT-fundingRate-{month}.zip';url=base+'/'+fname
  ck=get(url+'.CHECKSUM',fname+'.CHECKSUM',2048)
  raw=get(url,fname,500000,ck.decode().split()[0])
  for r in rows(raw):
   t=int(r['calc_time']);assert LO<=t<HI and t not in rates;rates[t]=D(r['last_funding_rate'])
 assert set(official)==set(rates) and all(rates[t]==official[t][0] for t in rates)
 db=sqlite3.connect(P/'btc-year-funding-private.sqlite'); db.execute('create table settlement(ts_ms integer,rate text,associated_mark text,primary key(ts_ms))')
 with db:db.executemany('insert into settlement values(?,?,?)',[(t,str(r),str(m)) for t,(r,m) in sorted(official.items())])
 assert db.execute('pragma integrity_check').fetchone()==('ok',);db.close()
 hourly=json.loads((P/'fixed-hour-manifest.json').read_text())
 db=sqlite3.connect(P/'year-private.sqlite');db.execute('create table bar(symbol text,ts_ms integer,close text,primary key(symbol,ts_ms))')
 with db:
  for x in hourly:
   fname=f'BTCUSDT-1h-{x["month"]}.zip';raw=get(x['source'],fname,1000000,x['sha256'])
   rr=rows(raw);assert len(rr)==x['actual']
   db.executemany('insert into bar values(?,?,?)',[('BTCUSDT',int(r['open_time']),r['close']) for r in rr])
 assert db.execute('pragma integrity_check').fetchone()==('ok',);db.close()
 minute=json.loads((P/'fixed-minute-manifest.json').read_text())
 for x in minute:
  fname=x['kind']+f'-BTCUSDT-1m-{x["month"]}.zip'
  raw=get(x['source'],fname,12000000,x['sha256']);assert len(rows(raw))==x['rows']
 (P/'minute-panel-private-manifest.json').write_text(json.dumps(minute,sort_keys=True,indent=2))
 logs.append(dict(status='RESTORED_DEVELOPMENT_SCOPE',associated_funding_events=len(official),exact_funding_archive_matches=len(rates),hour_archives=len(hourly),minute_archives=len(minute),old_or_future_oos_read=False))
except Exception as e:
 logs.append(dict(status='RESTORE_HOLD_NO_RETRY',exception=type(e).__name__))
finally:
 (P/'restore-development-private-log.json').write_text(json.dumps(logs,sort_keys=True,indent=2))
 print(json.dumps(logs[-1],sort_keys=True))
