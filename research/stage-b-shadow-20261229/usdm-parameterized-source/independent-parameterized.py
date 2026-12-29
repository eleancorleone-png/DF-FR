import sys,json,stat,sqlite3
from pathlib import Path
sys.dont_write_bytecode=True
import service as G
R=Path(__file__).parent
n=0
def ck(v):
 global n
 if not v:raise AssertionError('LOCAL_TECH_CHECK')
 n+=1
def run():
 p=G.root('lane-002')
 S=G.load('independent_service',G.OLD)
 ck(all(G.sha(x)==v for x,v in S.PINS.items()))
 c=G.verified_config(S,p,'lane-002')
 ck(c['identity']['base_asset'] not in ('BTC','ETH','SOL') and c['identity']['symbol']!= 'SOLUSDT')
 ck(c['source']=='wss://fstream.binance.com/market/ws/'+c['identity']['symbol'].lower()+'@kline_1m')
 ck(all(stat.S_IMODE((p/f).stat().st_mode)==0o600 for f in ['config.private.json','prelock.private.json','prepare-technical.json']))
 ck(not any((p/f).exists() for f in ['live.sqlite','cutover-authorized.json','permanent-hold.json','source-service.lock']))
 # Existing synthetic DB read-only, no service or actual DB opened.
 d=R/'synthetic-source'/'fixture.sqlite'
 with sqlite3.connect(d.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  ck(db.execute('pragma integrity_check').fetchone()==('ok',))
  ck(db.execute('select count(*),count(witness_mono) from observations').fetchone()==(3,3))
  ck(db.execute('select count(*) from segments').fetchone()[0]==2)
  ck(db.execute('select scope from meta').fetchone()==('SYNTHETIC_CONTROL',))
 ck(S.TRANSIENT=={'TRANSPORT_TIMEOUT','TRANSPORT_RESET','NORMAL_CONNECTION_ROTATION'})
 ck('HTTP_REJECTED' in S.PERMANENT and 'SOURCE_CONTRACT' in S.PERMANENT and S.EXIT_PERMANENT==78)
 u=(R/'df-fr-usdm-source@.service').read_text()
 ck(all(x in u for x in ['Restart=no','RestartForceExitStatus=75','RestartSec=60s','RestartPreventExitStatus=78','StartLimitBurst=3','StartLimitIntervalSec=900','NoNewPrivileges=true']))
 ck(G.bind_runtime(S,p,c).J.SOURCE==c['source'] and S.J.R==p)
 out=dict(status='PASS_PARAMETERIZED_SOURCE_PREPARATION_ONLY',checks=n,authenticated_account_requests=0,market_requests=0,private_output=0,new_source_started=False,rule_freshness='SNAPSHOT_ONLY_NOT_CONTEMPORANEOUS')
 (R/'independent-parameterized-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
 print(json.dumps(out,sort_keys=True))
try:run()
except Exception:print('LOCAL_INDEPENDENT_HOLD');sys.exit(1)
