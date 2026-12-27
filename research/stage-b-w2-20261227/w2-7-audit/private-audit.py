"""Private exact data adapter readback; no raw market rows output."""
import csv,hashlib,io,json,os,sqlite3,subprocess,tempfile,zipfile
from pathlib import Path
from decimal import Decimal
ROOT=Path(__file__).resolve().parent
ZIP=ROOT/'private-restore/df-fr-fast-matched-cold-warm-private.zip';DB=ROOT/'private-catalog/january-development.sqlite';CLI=ROOT/'core-venv/bin/df-fr'
expected={'TRADE_KLINES':'klines-BTCUSDT-1m-2026-01.zip','MARK_PRICE_KLINES':'markPriceKlines-BTCUSDT-1m-2026-01.zip'}
sha=lambda b:hashlib.sha256(b).hexdigest()
checks=0;counts={}
with zipfile.ZipFile(ZIP) as outer,sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as db:
 for kind,name in expected.items():
  b=outer.read(name);n=0
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   data=z.read(z.namelist()[0]);reader=csv.DictReader(io.StringIO(data.decode(),newline=''))
   cur=db.execute('SELECT ordinal,open_ms,close_ms,open_us,end_exclusive_us,historical_available_us,raw_row,row_sha FROM historical_bars WHERE kind=? ORDER BY ordinal',(kind,))
   for raw,stored in zip(reader,cur,strict=True):
    idx,op,cl,ou,eu,avail,payload,h=stored;values=list(raw.values());decoded=json.loads(payload)
    assert idx==n and decoded==values and sha(payload)==h and op==int(raw['open_time']) and cl==int(raw['close_time']) and ou==op*1000 and eu==(cl+1)*1000 and avail is None
    n+=1;checks+=1
   assert n==44640
  counts[kind]=n
# Actual library catalog query uses installed package and returns raw only inside local process.
from df_fr_runtime.historical_archive import read_development_block,HistoricalError
for kind in expected:
 for start in (1767225600000,1769904000000-64*60000):
  rows=read_development_block(DB,kind,start,64)
  assert len(rows)==64 and all(x['historical_available_us'] is None and x['decision_eligible'] is False for x in rows)
  checks+=64
try:read_development_block(DB,'TRADE_KLINES',1795651200000,1);raise AssertionError('outside scope accepted')
except HistoricalError as ex:assert str(ex)=='DEVELOPMENT_WINDOW_UNSUPPORTED'

def call(*a):return subprocess.run([str(CLI),*map(str,a)],capture_output=True,timeout=20)
orig=sha(DB.read_bytes());view=call('historical-decision-view',DB);assert view.returncode==2 and json.loads(view.stderr)['reason']=='UNKNOWN_HISTORICAL_AVAILABILITY' and not view.stdout
same=call('historical-import-dev',ZIP,DB);assert same.returncode==2 and json.loads(same.stderr)['reason']=='HISTORICAL_DEST_EXISTS' and sha(DB.read_bytes())==orig
with tempfile.TemporaryDirectory(dir=ROOT/'private-catalog') as t:
 p=Path(t)/'bad.zip';b=bytearray(ZIP.read_bytes());b[-5]^=1;p.write_bytes(b);bad=Path(t)/'bad.sqlite';o=call('historical-import-dev',p,bad);assert o.returncode==2 and json.loads(o.stderr)['reason']=='OUTER_ARCHIVE_HASH_MISMATCH' and not bad.exists()
# Read-only reopen, exact inventory, no prices in output.
x=call('historical-inventory',DB);assert x.returncode==0 and x.stdout==(ROOT/'inventory.json').read_bytes() and sha(DB.read_bytes())==orig
print(json.dumps({'status':'PASS_SCOPED_PRIVATE_ACTUAL_DEVELOPMENT_ARCHIVE_READBACK','independent_source_rows_compared':counts,'total_exact_source_to_stored_rows':sum(counts.values()),'bounded_end_block_rows_verified':256,'combined_checks':checks,'decision_view_refusal':True,'outside_pinned_window_refused':True,'archive_hash_negative_refused':True,'no_overwrite':True,'inventory_reopen_exact':True,'database_sha256':orig,'database_bytes':DB.stat().st_size,'raw_rows_public':0,'real_market_requests':0,'real_orders':0,'new_strategy_search':False},sort_keys=True,indent=2))
