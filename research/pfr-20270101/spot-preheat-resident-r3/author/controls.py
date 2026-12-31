"""PFR fresh Spot staging synthetic controls; live transport always replaced.
Root preflight only reads authorized technical metadata and source binding identity
locally; no actual market/network request or service changes.
"""
import hashlib, json, os, sqlite3, subprocess, sys, time
from pathlib import Path
from unittest.mock import patch
import combined as c
from fixture_predecessor import bind_synthetic_predecessor
bind_synthetic_predecessor(c)
ROOT=Path(__file__).resolve().parent
os.umask(0o077)
CHECKS=[]
def ck(n,v):
 if not v:raise AssertionError(n)
 CHECKS.append(n)
def refuse(n,fn):
 try:fn()
 except Exception:ck(n,True)
 else:raise AssertionError(n)
def fake_row(j,long=False):
 base=('PFRFIX'+str(j)).ljust(30,'X') if long else 'PFRFIX'+str(j)
 return {'symbol':base+'USDT','baseAsset':base,'quoteAsset':'USDT','status':'TRADING','isSpotTradingAllowed':True,
 'filters':[{'filterType':'PRICE_FILTER','tickSize':'0.1'},{'filterType':'LOT_SIZE','stepSize':'0.01','minQty':'0.01','maxQty':'100'},{'filterType':'MIN_NOTIONAL','minNotional':'1'}]}
def staged_gate():
 c.host_guard()
 p,t,s,j,b,m=c.modules()
 exc=c.prior_exclusion(p)
 old=c.private(c.OLD/'batch-prelock.private.json')
 old_set={q[:-4] for q in old['symbols']}
 ck('prior bounded old cohort excluded',len(old_set)==30 and old_set<=exc and c.FROZEN<=exc)
 ck('old generation cannot be fresh candidate',str(c.PRIOR_PASS)!=str(c.R) and c.sha(c.PRIOR_PASS/'combined.py')==c.PRIOR_CODE_PIN)
 ck('no auth or attempt in staged root',not any((ROOT/f).exists() for f in ('directory-authorized.json','directory-attempt.json','metadata.private.json','batch-prelock.private.json','run-authorized.json','run-attempt.json')))
 calls=[]
 with patch.object(c,'fetch_once',lambda _:calls.append(True)):
  refuse('directory blocked no authorization',c.directory)
 refuse('run blocked no fresh prelock',c.run)
 ck('no fetch invoked',not calls)
 rows=[fake_row(i) for i in range(48)]
 selected,n=c.choose({'symbols':rows},s,p,{'PFRFIX0'})
 ck('synthetic deterministic, disjoint and prior actual width capped',len(selected)==30 and n==47 and 'PFRFIX0USDT' not in selected and selected==c.choose({'symbols':rows[::-1]},s,p,{'PFRFIX0'})[0])
 longrows=[fake_row(i,True) for i in range(40)]
 refuse('exact width cannot silently shrink to URL cap',lambda:c.choose({'symbols':longrows},s,p,set()))
 refuse('duplicate metadata denied',lambda:c.choose({'symbols':[rows[0],rows[0]]},s,p,set()))
 # Boot and both clocks must be valid; minimum lease checked independently.
 cfg={'boot':'SYNTH','received_mono':100,'received_wall':200}
 ck('lease minimum of both clocks',c.lease_remaining(cfg,'SYNTH',105,209)==c.AGE-9)
 refuse('boot mismatch',lambda:c.lease_remaining(cfg,'OTHER',105,209))
 refuse('mono reversed',lambda:c.lease_remaining(cfg,'SYNTH',99,209))
 refuse('wall reversed',lambda:c.lease_remaining(cfg,'SYNTH',105,199))
 ck('full epoch lease not inferred from fresh boolean',c.lease_remaining(cfg,'SYNTH',100+c.AGE-1,200)==1)
 with patch.object(c,'remaining',return_value=10**9),patch.object(c.time,'monotonic_ns',side_effect=[1,11]):
  refuse('late recv before writer denied',lambda:c.bounded_receive(type('F',(),{'recv':lambda self,n:'FAKE'})(),10,cfg))
 with patch.object(c,'remaining',side_effect=[10**9,0]),patch.object(c.time,'monotonic_ns',side_effect=[1,2]):
  refuse('lease expires during receive',lambda:c.bounded_receive(type('F',(),{'recv':lambda self,n:'FAKE'})(),10,cfg))
 a=c.technical_consumer(None,{'record_index':1,'session_id':'X'})
 ck('technical receipt only',a['receipt']=={'record_index':1,'scope':'PFR_SPOT_SOURCE_ONLY_NO_ECONOMICS'})
 ck('same session next index',c.technical_consumer(a['state'],{'record_index':2,'session_id':'X'})['state']['index']==2)
 refuse('wrong session',lambda:c.technical_consumer(a['state'],{'record_index':2,'session_id':'Y'}))
 refuse('non-first fresh state',lambda:c.technical_consumer(None,{'record_index':2,'session_id':'Y'}))
 w=s.ControlWindow(('SPOT','MARKET_DATA_ONLY'))
 ck('4 controls 1 pong limit reserved',all(w.allow(1,'CONTROL') for _ in range(4)) and not w.allow(1,'CONTROL') and w.allow(1,'PONG') and not w.allow(1,'PONG'))
 return {'actual_prior_excluded_count':len(exc),'old_cohort_count':len(old_set),'source_pin_count':len(c.source_pins()),
 'read_only_stage':'HOLD_FRESH_DIRECTORY_AUTH_AND_COLD_REVIEW','metadata_fresh':False,'directory_attempt_absent':True,'run_attempt_absent':True,'source_only':True}
def case(name):
 d=ROOT/('synthetic-'+name);d.mkdir(mode=0o700)
 p,t,s,j,b,m=c.modules()
 c.R=d;c.DURATION=1;c.CAP=2; # explicitly test-only smaller synthetic fixture
 c.modules=lambda:(p,t,s,j,b,m);c.prior_exclusion=lambda p:set()
 # Existing source fence routine, isolated synthetic directory.
 p.ROOT=d;(d/'source-fences').mkdir(mode=0o700)
 requests=[];connections=[]
 raw=json.dumps({'symbols':[fake_row(1),fake_row(2)]}).encode()
 def fake_fetch(_):requests.append(1);return raw
 c.fetch_once=fake_fetch
 c.save(d/'directory-authorized.json',c.auth(c.DIRECTORY_SCOPE))
 z=c.directory()
 assert z['selected']==2 and len(requests)==1
 refuse(name+'-directory-repeat fenced',c.directory)
 ck(name+'-only explicit mocked directory call',len(requests)==1)
 cfg=c.private(d/'batch-prelock.private.json')
 c.save(d/'run-authorized.json',{**c.auth(c.RUN_SCOPE),'selected_count':2,'prelock_private_sha':c.sha(d/'batch-prelock.private.json')})
 syms=cfg['symbols'];T=1700000040000
 def frame(q,i,wrong=False):
  sym='WRONG' if wrong else q;t0=T+i*60000
  return json.dumps({'stream':q.lower()+'@kline_1m','data':{'e':'kline','E':t0+60000,'s':sym,'k':{'s':sym,'t':t0,'T':t0+59999,'i':'1m','x':True,'o':'1','h':'2','l':'1','c':'2','v':'3','q':'4'}}})
 frames=[frame(syms[0],0),frame(syms[1],0)]
 if name=='fault':frames+= [frame(syms[0],1,True),frame(syms[1],1)]
 class FakeWS:
  connected=True
  def getstatus(self):return 101
  def shutdown(self):pass
 def fake_connect(*a,**kw):connections.append(1);return FakeWS()
 t.connect=fake_connect
 class FakeFeed:
  def __init__(self,*a):pass
  def recv(self,duration):
   if frames:return frames.pop(0)
   time.sleep(duration+.005)
   raise t.ReceiveOutcome('TRANSPORT_TIMEOUT','WebSocketTimeoutException')
 t.Feed=FakeFeed
 if name=='crash':
  old=j.Writer.observe
  def doomed(self,*a,**kw):
   def hook(stage):
    if stage=='after_commit':os._exit(77)
   return old(self,*a,**kw,hook=hook)
  j.Writer.observe=doomed
 with patch.object(c.urllib.request,'getproxies',return_value={}):
  z=c.run()
  if name=='crash':raise AssertionError('expected hard exit')
  refuse(name+'-same scope rerun denied',c.run)
 ck(name+'-one fake socket only',len(connections)==1)
 ck(name+'-results match',z['attempts']==1 and z['handshake_101']==1 and z['closed_unique']==z['durable_witnesses']==(3 if name=='fault' else 2)
    and z['local_held_lanes']==(1 if name=='fault' else 0) and z['status']==('HOLD_INCOMPLETE_BATCH_OR_LOCAL_LANES' if name=='fault' else 'PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY'))
 return {'mocked_directory_calls':len(requests),'mocked_connections':len(connections),'status':z['status'],'witnessed':z['durable_witnesses'],'local_holds':z['local_held_lanes'],'assertions':len(CHECKS)}
if __name__=='__main__':
 if len(sys.argv)>1:
  print(json.dumps(case(sys.argv[1]),sort_keys=True));raise SystemExit(0)
 gate=staged_gate()
 cases={}
 for name in ('normal','fault','crash'):
  pr=subprocess.run([sys.executable,'-B',__file__,name],capture_output=True,text=True,timeout=20)
  if name=='crash':
   ck('real process exited after commit',pr.returncode==77)
   d=ROOT/'synthetic-crash';ck('durable reserved attempt',c.private(d/'run-attempt.json')['connections_reserved']==1)
   with sqlite3.connect((d/'lane-000/live.sqlite').as_uri()+'?mode=ro',uri=True) as db:
    ck('committed-but-unwitnessed hard crash retained',db.execute('SELECT count(*),count(witness_mono) FROM observations').fetchone()==(1,0))
   ck('no false terminal synthesized',not (d/'run-technical.json').exists())
   cases[name]={'hard_exit':77,'durable_attempt':True,'unwitnessed_committed':1,'terminal_absent':True}
  else:
   if pr.returncode:print(pr.stderr);raise SystemExit(pr.returncode)
   cases[name]=json.loads(pr.stdout)
 ck('root never authorized directory or run',not any((ROOT/f).exists() for f in ('directory-authorized.json','directory-attempt.json','metadata.private.json','batch-prelock.private.json','run-authorized.json','run-attempt.json')))
 result={'status':'PASS_PFR_FRESH_SPOT_STAGING_SYNTHETIC_ONLY','stage':gate,'cases':cases,'checks':len(CHECKS)+sum(q.get('assertions',0) for q in cases.values()),'code_sha256':c.sha(ROOT/'combined.py'),
 'actual_market_requests':0,'actual_socket_connections':0,'actual_economic_evaluations':0,'real_orders':0,'actual_deployment':False}
 with (ROOT/'technical.json').open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.flush();os.fsync(f.fileno())
 print(json.dumps(result,sort_keys=True))
