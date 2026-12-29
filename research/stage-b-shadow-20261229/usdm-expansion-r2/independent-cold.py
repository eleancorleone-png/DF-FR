"""Independent private identity verification and synthetic source-only controls."""
import os,json,time,ssl,copy,subprocess
import service as M
os.umask(0o077);N=0
def ck(v):
 global N
 if not v:raise AssertionError('check '+str(N+1))
 N+=1
def rejected(fn):
 try:fn()
 except Exception:return True
 return False
def run():
 ck(M.sha(M.R/'service.py')=='ca6b1196fbecf95c4a03407835d21c45ea35ea275bbfac6b5dbae1fd897320f5')
 ck(M.sha(M.R/'df-fr-usdm-expansion-lane003.service')=='69c823a45e47eb85ec4ef7558542f581c615a10cda7d0a142ae52cb78179502e')
 P,S,c=M.trace();p=M.root()
 ck(c==M.private(p/'binding.private.json') and M.prelock(c)==M.private(p/'prelock.private.json'))
 ck(set(x.name for x in p.iterdir())=={'binding.private.json','prelock.private.json','prepare-technical.json'})
 a,m,*bound=[M.private(x) for x in M.INPUTS]
 z=[i for q in a['proposals'].values() for i in q]
 ck(len(z)==7 and len({x['identity']['base_asset'] for x in z})==7)
 x=c['identity'];ck(x==a['proposals']['USDM_PERPETUAL'][0]['identity'])
 ck(x['base_asset'] not in {'BTC','ETH','SOL'}|{b['identity']['base_asset'] for b in bound})
 ck(x['product']=='USDM_PERPETUAL' and x['contract_family']=='LINEAR' and x['quote_asset']==x['settle_asset']=='USDT')
 ck(c['metadata']['contractType']=='PERPETUAL' and c['metadata']['marginAsset']=='USDT' and c['metadata']['status']=='TRADING')
 ck(c['source']=='wss://fstream.binance.com/market/ws/'+x['symbol'].lower()+'@kline_1m')
 ck(M.freshness() and M.prelock(c)['local_age_policy']=='FILE_MTIME_PROXY_WITHIN_2H_NO_PERSISTED_MONOTONIC_NOT_CURRENT_VENUE_STATUS')
 q=M.private(p/'prepare-technical.json')
 ck(q['persisted_receipt_mono']=='ABSENT' and q['current_market_status']=='UNKNOWN' and q['market_requests']==q['source_connections']==0)
 # Old TLS identity excluded via private binding only; no source values emitted.
 ck(M.INPUTS[2].parent.name=='lane-002' and x['base_asset']!=bound[0]['identity']['base_asset'])
 u=subprocess.run(['systemctl','--user','show','df-fr-usdm-expansion-lane003.service','-p','ActiveState','-p','MainPID','--value'],capture_output=True,text=True,timeout=5)
 ck('inactive' in u.stdout.splitlines() and '0' in u.stdout.splitlines())
 unit=(M.R/'df-fr-usdm-expansion-lane003.service').read_text()
 ck(all(k in unit for k in ('Restart=no','RestartForceExitStatus=75','RestartPreventExitStatus=78','StartLimitBurst=3','NoNewPrivileges=true','UMask=0077')) and 'User=' not in unit)
 # Independent real pinned parser + anchor ordering adversarial sequence.
 pp=M.R/'independent-synthetic';pp.mkdir(mode=0o700)
 P=M.load('cold_param_new',M.PARAM);S=P.load('cold_base',P.OLD)
 S,T=M.bind(P,S,{'identity':{'symbol':'COLDUSDT'},'source':'wss://fstream.binance.com/market/ws/coldusdt@kline_1m'},pp,True)
 ck(S.SOURCE==S.J.SOURCE and S.J.R==pp and S.J.SCOPES==('SYNTHETIC_CONTROL',))
 ck(S.TRANSIENT==T.TRANSIENT|{'NORMAL_CONNECTION_ROTATION'} and not(S.TRANSIENT&S.PERMANENT))
 ck(T.classify(ssl.SSLEOFError())=='TLS_OR_PROTOCOL' and T.classify(RuntimeError())=='UNKNOWN_TRANSPORT')
 def obj(i):
  t=1700000040000+i*60000
  return {'e':'kline','s':'COLDUSDT','E':t+59999,'st':1,'k':{'s':'COLDUSDT','i':'1m','t':t,'T':t+59999,'x':True,'o':'100','h':'103','l':'99','c':'101','v':'1','q':'101'}}
 anchor=S.D.Anchor();ck(anchor.accept(obj(0)) is False and anchor.accept(obj(0)) is False)
 y=obj(0);y['k']['c']='102';ck(rejected(lambda:anchor.accept(y)))
 anchor=S.D.Anchor();ck(not anchor.accept(obj(0)) and anchor.accept(obj(1)))
 y=obj(2);y['E']=obj(0)['E'];ck(rejected(lambda:anchor.accept(y)))
 # Local same-lane exclusive fence is reversible and never touches live lock.
 fd=S.lock(pp)
 try:ck(rejected(lambda:S.lock(pp)))
 finally:os.close(fd)
 # Source-only persistence, single accepted closed after anchor in synthetic.
 db=pp/'synthetic.sqlite';S.J.init(db,'SYNTHETIC_CONTROL',10)
 cn=time.monotonic_ns();cw=time.time_ns()
 with S.J.Writer(db,cn,cw,cw) as w:
  z=w.observe(json.dumps(obj(1)),time.time_ns(),time.monotonic_ns(),S.technical_consumer)
  ck(z['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and z['witness_persisted'])
 with S.J.opened(db,'ro')as d:
  ck(d.execute('select count(*),count(witness_mono) from observations').fetchone()==(1,1))
  ck(json.loads(d.execute('select receipt from observations').fetchone()[0])['scope']=='USDM_SOURCE_ONLY_NO_ECONOMICS')
 return {'status':'PASS_NEW_USDM_LANE003_COLD_SOURCE_ONLY','checks':N,'identity_verified_private':True,'current_status':'UNKNOWN_SNAPSHOT_ONLY','persisted_mono':'ABSENT','local_file_age_proxy':'WITHIN_2H','synthetic_rows':1,'witnesses':1,'live_authorization':'ABSENT','live_database':'ABSENT','market_requests':0,'external_connections':0,'market_values_output':0,'private_ids_output':0,'private_hashes_output':0,'real_orders':0,'economic_calculations':0}
try:out=run()
except Exception:
 print(json.dumps({'status':'HOLD_NEW_USDM_COLD','checks_completed':N}));raise SystemExit(1)
with (M.R/'independent-cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))
