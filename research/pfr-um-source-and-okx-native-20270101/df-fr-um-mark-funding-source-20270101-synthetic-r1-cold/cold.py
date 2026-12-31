import sys, tempfile, sqlite3, json, copy, hashlib
from pathlib import Path
base=Path('/home/northstarlab/df-fr-um-mark-funding-source-20270101-synthetic-r1')
for n,h in [('source.py','8a96453a62aba8210cfff3b7891f44a4c37a16ecb7f3314d9656faaa8b0414e6'),('controls.py','9080868b2e640a0f38139c971a7c1d4b5d744b97e3e6519d8a4744c2774b5268')]:
 assert hashlib.sha256((base/n).read_bytes()).hexdigest()==h
sys.path.insert(0,str(base))
import controls as C
A=C.A;n=0
def check(x):
 global n
 assert x
 n+=1
def reject(fn):
 try:fn()
 except (ValueError,TypeError,KeyError,AssertionError):check(True)
 else:raise AssertionError('expected reject')
S=C.symbols;t=1700028800000
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 s=C.shard(td,C.Clock())
 wrong=json.loads(C.wire(S[0],t-3000,t=t));wrong['data']['s']=S[1]
 check(s.receive_once(lambda:json.dumps(wrong))['status']=='LOCAL_LANE_HOLD')
 check(s.receive_once(lambda:C.wire(S[1],t-3000,t=t))['witness_persisted'])
 check(s.finish()['blocked_lanes']==1)
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 s=C.shard(td,C.Clock())
 for ev in range(t-6000,t+15001,3000):
  check(s.receive_once(lambda ev=ev:C.wire(S[0],ev,t=t if ev<t else t+28800000))['witness_persisted'])
 h=A.history_plan_from_journal(s,s.cfg['streams'][0],'C',t-6000,t+15000)
 h2=A.history_plan_from_journal(s,s.cfg['streams'][0],'WRONG',t-6000,t+15000)
 check(h['url']==h2['url'] and h['plan_id']!=h2['plan_id'])
 check(h['contract_id']!=h2['contract_id'])
 calls=[]
 def fetch(url):
  calls.append(url)
  raw=json.dumps([{'symbol':S[0],'fundingTime':t,'fundingRate':'0.001','markPrice':'103','rateType':'Regular'}]).encode()
  return raw,200,url,True
 for i in range(2):
  with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as target:
   ticks=iter((h['earliest_local_request_ns']+1,h['earliest_local_request_ns']+2,h['earliest_local_request_ns']+3))
   out=A.capture_history(Path(target),h,fetch,strict=C.strict,save=C.save,mono=lambda:next(ticks))
   check(out['actual_funding_payment']=='UNKNOWN')
 check(calls==[h['url'],h['url']])
 s.finish()
with tempfile.TemporaryDirectory(prefix='synthetic-mark-') as td:
 s=C.shard(td,C.Clock())
 for ev in range(t-6000,t+15001,3000):
  check(s.receive_once(lambda ev=ev:C.wire(S[0],ev,t=t if ev<t else t+28800000))['witness_persisted'])
 with sqlite3.connect(Path(td)/'lane-000'/'events.sqlite') as db:db.execute('UPDATE observations SET witness_mono=NULL WHERE seq=2')
 reject(lambda:A.history_plan_from_journal(s,s.cfg['streams'][0],'C',t-6000,t+15000))
 s.finish()
raw=C.raw
hp=C.hp
r={'scope':A.SCOPE,'plan_id':hp['plan_id'],'boot':hp['boot'],'clock':hp['clock'],'requested_url':hp['url'],'final_url':hp['url'],'status':200,'complete':True,'request_start_ns':201,'receive_ns':202,'witness_ns':203,'raw_sha256':A.raw_digest(raw)}
check(A.parse_history(hp,r,raw,C.strict)['actual_funding_payment']=='UNKNOWN')
for k,v in [('request_start_ns',200),('receive_ns',200),('witness_ns',202),('raw_sha256','0'*64),('status',429),('complete',False),('clock','WRONG')]:
 reject(lambda k=k,v=v:A.parse_history(hp,{**r,k:v},raw,C.strict))
report={'status':'HOLD_SYNTHETIC_PLAN_CUSTODY','author_checks':86,'independent_checks':n,'directed_counterexamples':['CALLER_CONTRACT_ID_NOT_DIRECTORY_BOUND','SAME_PLAN_TWO_FRESH_ROOTS_TWO_CALLBACKS'],'actual_requests':0,'actual_reads':0,'real_orders':0,'economic_values_output':0}
print(json.dumps(report,sort_keys=True))
(Path(__file__).parent/'cold-technical.json').write_text(json.dumps(report,sort_keys=True)+'\n')
