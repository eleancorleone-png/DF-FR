"""Read-only actual development data status projection, no raw rows output."""
import json,hashlib,subprocess,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent;CLI=ROOT/'core-venv-overlay/bin/df-fr';db=ROOT/'private-catalog/january-development.sqlite';pin=json.loads((ROOT/'inventory-r1.json').read_text())['database_sha256']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def call(*a):
 r=subprocess.run([str(CLI),*map(str,a)],capture_output=True,timeout=20)
 if r.returncode:raise RuntimeError(r.stderr.decode())
 return json.loads(r.stdout)
def refused(why,*a):
 r=subprocess.run([str(CLI),*map(str,a)],capture_output=True,timeout=20);assert r.returncode==2 and not r.stdout and json.loads(r.stderr)['reason']==why
assert sha(db)==pin
with tempfile.TemporaryDirectory(dir=ROOT) as t:
 q=Path(t)/'runtime.sqlite';call('task-init',q);base=call('runtime-status',q);assert base['scope']=='LOCAL_SYNTHETIC_RUNTIME_READ_MODEL';assert 'historical-development' not in base['sources']
 before=sha(q);start=time.perf_counter();x=call('runtime-status',q,'--historical-db',db,'--historical-db-sha256',pin);elapsed=time.perf_counter()-start
 rows={r['key']:r for domain in x['domains'].values() for r in domain}
 assert len(x['domains'])==7 and x['sources']['historical-development']['database_sha256']==pin
 assert rows['historical-trade-candles']['value']==44640 and rows['historical-mark-candles']['value']==44640 and rows['historical-live-availability']['value']=='UNKNOWN' and rows['historical-decision']['status']=='HOLD'
 assert rows['task-count']['value']==0 and rows['qualified']['value']==0 and rows['real-orders']['value']==0 and rows['run-scope']['value']=='SYNTHETIC_ENGINEERING_ONLY' and rows['virtual-ledger']['value']=='NOT_INTEGRATED'
 assert sha(q)==before and sha(db)==pin
 refused('HISTORICAL_CATALOG_PIN_REQUIRED','runtime-status',q,'--historical-db',db)
 refused('HISTORICAL_DATABASE_PIN_MISMATCH','runtime-status',q,'--historical-db',db,'--historical-db-sha256','0'*64)
 out={'status':'PASS_SCOPED_ACTUAL_HISTORICAL_ARCHIVE_SEVEN_DOMAIN_OVERLAY','actual_read_seconds':elapsed,'domains':len(x['domains']),'synthetic_task_count':rows['task-count']['value'],'historical_trade_rows':rows['historical-trade-candles']['value'],'historical_mark_rows':rows['historical-mark-candles']['value'],'historical_availability':rows['historical-live-availability']['value'],'historical_decision_status':rows['historical-decision']['value'],'actual_site_binding':False,'source_pin_verified':True,'both_read_only_db_hashes_unchanged':True,'absent_pin_refused':True,'wrong_pin_refused':True,'synthetic_scope_unchanged':True,'real_orders':0,'raw_rows_public':0,'real_market_requests':0}
 (ROOT/'overlay-receipt.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out))
