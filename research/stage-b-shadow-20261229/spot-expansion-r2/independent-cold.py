"""Independent narrow Spot expansion review; all identities local; synthetic only."""
import os,json,time,ssl,subprocess
import service as S
os.umask(0o077);N=0
def ck(x):
 global N
 if not x:raise AssertionError('check '+str(N+1))
 N+=1
def run():
 ck(S.sha(S.ROOT/'service.py')=='1bce307c02b544d48c60e63e05b377a17c14692e23443f28cfa76fb9a483dc78')
 ck(S.sha(S.ROOT/'df-fr-spot-expansion-lane02.service')=='d67fdb3db7710b07e616810f312ad8bbfd98cbcfa57e4476537e28c7900896a1')
 P,c=S.trace();p=S.root()
 ck(S.private(p/'binding.private.json')==c and S.private(p/'prelock.private.json')==S.pins(c))
 ck(set(x.name for x in p.iterdir())=={'binding.private.json','prelock.private.json','prepare-technical.json'})
 a,m,t,*existing=[S.private(x) for x in S.INPUTS]
 candidates=[x for z in a['proposals'].values() for x in z]
 ck(len(candidates)==7 and len({x['identity']['base_asset'] for x in candidates})==7)
 ck(c['identity']==a['proposals']['SPOT'][0]['identity'] and c['market_id']==P.identity_id(c['identity']))
 ck(c['identity']['base_asset'] not in {'BTC','ETH','SOL'}|{x['identity']['base_asset'] for x in existing})
 ck(c['identity']['symbol'] in t['symbol_names'] and c['source']=='wss://data-stream.binance.vision:443/ws/'+c['identity']['symbol'].lower()+'@kline_1m')
 ck(c['interval_seconds']==60 and c['status_freshness']=='SNAPSHOT_ONLY_NOT_CONTEMPORANEOUS' and S.freshness(c))
 ck(c['fees']==['0','1/400'] and c['formal_qualification']=='NOT_EVALUATED' and c['candidate_ids']==sorted(x['native_candidate_id'] for x in P.C.candidates()) and len(c['candidate_ids'])==12)
 q=subprocess.run(['systemctl','--user','show','df-fr-spot-expansion-lane02.service','-p','ActiveState','-p','MainPID','--value'],capture_output=True,text=True,timeout=5)
 ck('inactive' in q.stdout.splitlines() and '0' in q.stdout.splitlines())
 unit=(S.ROOT/'df-fr-spot-expansion-lane02.service').read_text()
 ck(all(x in unit for x in ('Restart=no','RestartForceExitStatus=75','RestartPreventExitStatus=78','StartLimitBurst=3','UMask=0077','NoNewPrivileges=true','spot-expansion-r2/service.py run')) and 'User=' not in unit)
 # New independent synthetic contiguous, replay, and gap evidence.
 p=S.ROOT/'independent-synthetic';p.mkdir(mode=0o700)
 P=S.load('cold_new_spot_parameterized',S.PARAM)
 T=S.bind_runtime(P,{'identity':{'symbol':'COLDUSDT'},'source':'wss://data-stream.binance.vision:443/ws/coldusdt@kline_1m'},p,True)
 ck(P.J.R==p and P.ROOT==S.BASE/'spot-parameterized-r1')
 ck(P.G.TRANSIENT==T.TRANSIENT|{'SOURCE_SHUTDOWN','NORMAL_CONNECTION_ROTATION'} and not(P.G.TRANSIENT&P.G.PERMANENT))
 ck(T.classify(ssl.SSLEOFError())=='TLS_OR_PROTOCOL' and T.classify(RuntimeError())=='UNKNOWN_TRANSPORT')
 db=p/'synthetic.sqlite';P.J.init(db,'SYNTHETIC_CONTROL',20)
 cn=time.monotonic_ns();cw=time.time_ns()
 def wire(i,s='COLDUSDT'):
  t=1700000040000+i*60000
  return json.dumps({'e':'kline','E':t+59999,'s':s,'k':{'s':s,'i':'1m','t':t,'T':t+59999,'x':True,'o':'100','h':'103','l':'98','c':'101','v':'5','q':'505'}})
 with P.J.Writer(db,cn,cw,cw) as w:
  def ob(i,s='COLDUSDT'):return w.observe(wire(i,s),time.time_ns(),time.monotonic_ns(),P.C.advance)
  ck(ob(0)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
  ck(ob(0)['status']=='REPLAY_NO_RECOMPUTE')
  z=ob(2);ck(z['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER' and z['segment_started'])
  ck(ob(3,'OTHERUSDT')['status']=='HOLD_SOURCE_CONTRACT')
 with P.J.opened(db,'ro') as d:
  ck(d.execute('select count(*),count(witness_mono),count(distinct segment) from observations').fetchone()==(2,2,2))
  state=[json.loads(r[0]) for r in d.execute('select consumer_state from segments order by segment')]
  ck(all(x['reference_intervals']==0 and x['decision_eligible'] is False and len(x['book'])==12 for x in state))
 ck(not P.G.guarded(p,db,'SYNTHETIC_CONTROL'))
 return {'status':'PASS_NEW_SPOT_LANE02_COLD_SOURCE_REFERENCE_ONLY','checks':N,'identity_verified_private':True,'current_metadata_status':'UNKNOWN_SNAPSHOT_ONLY','candidate_structures':12,'synthetic_rows':2,'witnesses':2,'new_market_requests':0,'external_connections':0,'actual_market_values_output':0,'private_ids_output':0,'private_hashes_output':0,'real_orders':0,'actual_source_read':0,'live_authorization':'ABSENT','live_database':'ABSENT'}
try:out=run()
except Exception:
 print(json.dumps({'status':'HOLD_NEW_SPOT_COLD','checks_completed':N}));raise SystemExit(1)
with (S.ROOT/'independent-cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out,sort_keys=True))
