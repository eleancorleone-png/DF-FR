import sys,json,stat,sqlite3
from pathlib import Path
sys.dont_write_bytecode=True
import service as S
R=Path(__file__).parent;n=0
def ck(x):
 global n
 if not x:raise AssertionError('LOCAL_TECH_CHECK')
 n+=1
def run():
 p=S.lane_path('lane-01')
 c=S.private(p/'binding.private.json')
 ck(c==S.bind_proposal() and len(c['candidate_ids'])==12 and c['interval_seconds']==60)
 ck(c['identity']['base_asset'] not in ('SOL','BTC','ETH') and c['scope']==S.SCOPE)
 ck(c['source']=='wss://data-stream.binance.vision:443/ws/'+c['identity']['symbol'].lower()+'@kline_1m')
 ck(not any((p/x).exists() for x in ('live.sqlite','start-authorized.private.json','permanent-hold.json','foreground-host.lock')))
 ck(all(S.sha(p)==x for p,x in S.G.PINS.items()))
 ck(S.sha(R/'service.py')=='08dcd21e525eb9ab24d0913147261f89ce70d592c2a91d8199c7c2aa34a0d98d')
 db=R/'synthetic-new-lane'/'data.sqlite'
 with sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True) as q:
  ck(q.execute('pragma integrity_check').fetchone()==('ok',))
  ck(q.execute('select count(*),count(witness_mono) from observations').fetchone()==(13,13))
  ck(q.execute('select count(*) from segments').fetchone()==(2,))
  ck(q.execute('select scope from meta').fetchone()==('SYNTHETIC_CONTROL',))
  a,b=[S.J.dec(x[0]) for x in q.execute('select consumer_state from segments order by segment')]
  ck(a['reference_intervals']==5 and b['reference_intervals']==0 and len(a['book'])==12)
 ck((R/'synthetic-new-lane'/'permanent-hold.json').exists())
 u=(R/'df-fr-spot-reference@.service').read_text()
 ck(all(a in u for a in ('Restart=no','RestartForceExitStatus=75','RestartPreventExitStatus=78','RestartSec=60s','StartLimitIntervalSec=900','StartLimitBurst=3','NoNewPrivileges=true')))
 S.configure(c['identity']['symbol']);ck(S.J.SOURCE==c['source'])
 out=dict(status='PASS_SPOT_PARAMETERIZED_PRIVATE_BINDING_ONLY',checks=n,market_requests=0,raw_market_values_output=0,economic_values_output=0,data_hashes_output=0,actual_lane_started=False,absolute_clock='HOLD')
 (R/'independent-spot-lane-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
 print(json.dumps(out,sort_keys=True))
try:run()
except Exception:print('LOCAL_INDEPENDENT_HOLD');sys.exit(1)
