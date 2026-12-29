"""Independent CM cold review; private inputs retained local, bounded synthetic only."""
import os,sys,json,hashlib,copy,time,ssl,subprocess
from pathlib import Path
sys.dont_write_bytecode=True
import service as M
os.umask(0o077)
N=0
def ck(v):
 global N
 if not v:raise AssertionError('cold check '+str(N+1))
 N+=1
def rejected(fn):
 try:fn()
 except Exception:return True
 return False
def run():
 ck(M.sha(M.R/'service.py')=='8ad4b876cf17e94829f3fa9185e5d6f72d1427fdbbcee6a00431de188922dc84')
 ck(M.sha(M.R/'df-fr-coinm-source@.service')=='1810f0c87e3169a11eddac3985ab90e013caf0c53eda2eff18ea251c864ac96c')
 a,b=[M.read(M.DIR/n) for n in M.PRIVATE]
 configs={}
 for mode in M.MODES:
  p=M.root(mode);c=M.trace(mode);configs[mode]=c
  ck(c==M.read(p/'binding.private.json') and M.lock(mode,c)==M.read(p/'prelock.private.json'))
  ck(set(i.name for i in p.iterdir())=={'binding.private.json','prelock.private.json','prepare-technical.json'})
  ck(c['identity']['base_asset'] not in ('BTC','ETH','SOL') and c['identity']['settle_asset']==c['identity']['base_asset'] and c['identity']['contract_family']=='INVERSE')
  ck(type(c['terms']['contract_size_quote'])is int and c['terms']['contract_size_quote']>0)
  ck(c['source']=='wss://dstream.binance.com/ws/'+c['identity']['symbol'].lower()+'@kline_1m')
  ck(c['status_freshness']=='SNAPSHOT_ONLY_NOT_CONTEMPORANEOUS' and c['absolute_clock']=='HOLD' and M.expiry(c,time.time_ns()//1000000))
  s,t,_=M.bind(c,p);ck(s.SOURCE==s.J.SOURCE==c['source'] and s.J.R==p and s.J.SCOPES==(c['scope'],))
  ck(s.TRANSIENT=={'TRANSPORT_TIMEOUT','TRANSPORT_RESET','ESTABLISHED_EOF_NO_CLOSE_FRAME','NORMAL_CONNECTION_ROTATION'})
  ck(set(t.PERMANENT).issubset(s.PERMANENT) and not(s.TRANSIENT&s.PERMANENT))
  ck(s.classify(ssl.SSLEOFError())=='TLS_OR_PROTOCOL' and s.classify(RuntimeError())=='UNKNOWN_TRANSPORT')
  ck(s.classify(M.Expiry())=='DELIVERY_EXPIRY_HOLD' and s.classify(M.Expiry()) not in s.TRANSIENT)
  bb=copy.deepcopy(b);mm=next(x for x in bb['symbols'] if x.get('symbol')==c['identity']['symbol']);mm['contractSize']=True
  ck(rejected(lambda:M.source_config(mode,a,bb)))
  aa=copy.deepcopy(a);aa['plan']['selected_market_ids']=[x for x in aa['plan']['selected_market_ids'] if x!=c['market_id']]+['synthetic-unbound']
  ck(rejected(lambda:M.source_config(mode,aa,b)))
  cmd=['systemctl','--user','show','df-fr-coinm-source@'+mode+'.service','-p','ActiveState','-p','MainPID','--value']
  q=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
  ck('0' in q.stdout.splitlines() and 'inactive' in q.stdout.splitlines())
 ck(configs['perp']['identity']['base_asset']!=configs['dated']['identity']['base_asset'] and configs['perp']['market_id']!=configs['dated']['market_id'])
 ck(configs['perp']['terms']['delivery_ms'] is None and type(configs['dated']['terms']['delivery_ms'])is int)
 unit=(M.R/'df-fr-coinm-source@.service').read_text()
 ck(all(x in unit for x in ('Restart=no','RestartForceExitStatus=75','RestartPreventExitStatus=78','NoNewPrivileges=true','UMask=0077','run %i','StartLimitBurst=3')) and 'User=' not in unit)
 c={'identity':{'product':'COINM_DELIVERY'},'terms':{'delivery_ms':1800000000000}}
 boundary=c['terms']['delivery_ms']-M.DAY
 class Feed:
  def __init__(self):self.n=0
  def recv(self,_):self.n+=1;return 'synthetic'
 f=Feed();vals=iter([boundary-1,boundary+100]);ex=M.ExpiryFeed(f,c,lambda:next(vals))
 ck(rejected(lambda:ex.recv(1)) and f.n==1)
 f=Feed();ex=M.ExpiryFeed(f,c,lambda:boundary+100)
 ck(rejected(lambda:ex.recv(1)) and f.n==0)
 return {'status':'PASS_CM_DUAL_SOURCE_COLD_TECHNICAL','checks':N,'lanes':{'perp':'GO_SOURCE_ONLY','dated':'GO_SOURCE_ONLY_WITH_EXPIRY_HOLD'},'private_binding_checked':True,'market_values_output':0,'market_ids_output':0,'private_data_hashes_output':0,'network_requests':0,'external_connections':0,'live_authorizations':'ABSENT','live_databases':'ABSENT','real_orders':0,'economic_calculations':0}
try:
 out=run()
except Exception:
 print(json.dumps({'status':'HOLD_CM_DUAL_SOURCE_COLD','checks_completed':N}))
 sys.exit(1)
p=M.R/'independent-cold-technical.json'
with p.open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))
