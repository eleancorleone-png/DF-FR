import consumer as C,tempfile,json
from pathlib import Path
N=0
def check(ok):
 global N; assert ok;N+=1
def fails(f,msg):
 try:f()
 except ValueError as e:check(str(e)==msg)
 else:raise AssertionError(msg)
with tempfile.TemporaryDirectory() as t:
 p=Path(t);b={'source_id':'SYNTHETIC_SPOT','symbol':'ARTIFICIALUSDT','timeframe_seconds':86400,'warmup_start_open_ms':0,'warmup_end_exclusive_ms':60*C.DAY,'observation_session_start_mono_ns':1}
 st=C.core.fresh(b)
 def ev(i,rx=None,symbol=b['symbol'],phase='EXPOSED_PREHEAT'):
  c=100+i
  return {'source_id':b['source_id'],'symbol':symbol,'timeframe_seconds':86400,'open_ms':i*C.DAY,'end_exclusive_ms':(i+1)*C.DAY,'closed':True,'ohlc':list(map(str,[c,c+2,c-1,c+1])),'phase':phase,'received_mono_ns':rx}
 for i in range(60):st,_=C.core.advance(st,ev(i))
 init=C.initial(st,'SYNTH_BOOT',100,'SYNTHETIC_OBSERVATION')
 C.store(p/'initial.private.json',init)
 def a(i,rx,session='SYNTH_BOOT',**kw):return C.append(p,ev(i,rx,phase='SYNTHETIC_OBSERVATION',**kw),session,rx,lambda:rx+2)
 fails(lambda:a(61,110),'BAR_GAP_REPEAT_OR_REORDER')
 fails(lambda:a(60,110,symbol='WRONG'),'SOURCE_DOMAIN_MISMATCH')
 fails(lambda:a(60,100),'ARRIVAL_SESSION_OR_WITNESS')
 r1=a(60,110);check(r1['reference_account_intervals']==0)
 fails(lambda:a(60,120),'BAR_GAP_REPEAT_OR_REORDER')
 fails(lambda:a(61,112),'ARRIVAL_SESSION_OR_WITNESS')
 fails(lambda:a(61,120,'OTHER_BOOT'),'ARRIVAL_SESSION_OR_WITNESS')
 r2=a(61,120);check(r2['reference_account_intervals']==0)
 r3=a(62,130);check(r3['reference_account_intervals']==12)
 saved=C.read(p/'record-000003.private.json')['new'];check(len(saved['accounts'])==12)
 for k,v in saved['accounts'].items():
  check(C.F(v['wealth'])>0)
  if k.startswith('CASH@'):check(v['wealth']=='1')
 check(len(saved['decision'])==6);check(max(map(C.F,saved['decision'].values()))<=C.F(1,4))
 # New process can reopen and consume next receipt; simulation only.
 r4=a(63,140);check(r4['reference_account_intervals']==12)
 C.store(p/'record-000005.private.json',{'interrupted':True})
 fails(lambda:a(64,150),'INTERRUPTED_UNWITNESSED_PREFIX')
 check(len(list(p.glob('commit-*')))==4)
 print(json.dumps({'status':'PASS_SYNTHETIC_DAILY_CONSUMER_ONLY','checks':N,'network_requests':0,'real_orders':0,'actual_market_data_read':False,'reference_interval_accounts':12,'synthetic_commits':4},sort_keys=True))
