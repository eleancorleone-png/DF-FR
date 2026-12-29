"""Read-only independent two-lane G2 cold integration audit; no value output."""
import os,json,sqlite3,stat,hashlib,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('recovery_cold',R/'recover-service.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
N=0
def ck(x):
 global N
 assert x;N+=1
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 os.umask(0o077)
 ck(h(R/'recover-service.py')=='6f4beecb8a6761150abf01ac7461cbb54f55d280865d25a8ef03100bd12f824f')
 ck(h(R/'df-fr-usdm-source.service')=='68d86d5e9e5492dc0dfa99b89fa079ecb68361e2bf2c2dc67dbb8ad25db8c238')
 ck(h(R/'df-fr-usdm-source@.service')=='c6f3ac7eed4dd215679a61efe44603419f1aaa2f38d36d8694badba8c0874f3e')
 ck(json.loads((R/'controls-technical.json').read_bytes())['status']=='PASS_SHARED_TRANSPORT_G2_USDM_TWO_LANES_SOCKETPAIR_ONLY')
 actual=[]
 for mode in ('sol','lane-002'):
  old=M.old(mode);new=M.root(mode)
  ck(M.old_hold(mode))
  ck(all(not (new/x).exists() for x in ('live.sqlite','cutover-authorized.json','permanent-hold.json')))
  q=json.loads((new/'prelock.json').read_bytes())
  ck(q=={'status':'PRELOCKED_NEW_GENERATION_SOURCE_ONLY','mode':mode,'code_pins':M.identities(),'old_unknown_hold_preserved':True})
  S,T=M.bind(mode,new)
  ck(S.J.SOURCE==S.SOURCE and S.J.R==new and S.TRANSIENT==T.TRANSIENT|{'NORMAL_CONNECTION_ROTATION'})
  ck({'EXPLICIT_CLOSE_HOLD','HTTP_REJECTED','TLS_OR_PROTOCOL','UNKNOWN_TRANSPORT'}<=S.PERMANENT)
  if mode=='sol':ck(S.SOURCE=='wss://fstream.binance.com/market/ws/solusdt@kline_1m')
  else:
   c=json.loads((old/'config.private.json').read_bytes())
   ck(S.SOURCE==c['source'] and c['identity']['base_asset'] not in ('BTC','ETH','SOL') and c['identity']['product']=='USDM_PERPETUAL')
  actual.append(S.SOURCE)
  p=R/('synthetic-'+mode);db=p/'synthetic.sqlite'
  hdb=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
  ck(hdb.execute('PRAGMA quick_check').fetchall()==[('ok',)])
  ck(hdb.execute('SELECT count(*),count(witness_mono) FROM observations').fetchone()==(5,5))
  ck(hdb.execute('SELECT last_index FROM segments ORDER BY segment').fetchall()==[(2,),(2,),(1,)])
  ck(all(json.loads(v[0])['scope']=='USDM_SOURCE_ONLY_NO_ECONOMICS' for v in hdb.execute('SELECT receipt FROM observations')))
  hdb.close()
  ck(json.loads((p/'permanent-hold.json').read_bytes())['reason']=='EXPLICIT_CLOSE_HOLD')
 ck(len(set(actual))==2)
 out={'status':'PASS_INDEPENDENT_USDM_G2_WIRING_ONLY','checks':N,'new_lane_bindings':2,'synthetic_common_closed_per_lane':5,'synthetic_witnesses_per_lane':5,'new_authorization_present':False,'new_live_db_present':False,'old_hold_preserved':True,'market_requests':0,'network_connections':0,'raw_market_values_output':0,'symbol_values_output':0,'data_hashes_output':0,'economic_calculations':0,'real_orders':0}
 with (R/'independent-wiring-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
