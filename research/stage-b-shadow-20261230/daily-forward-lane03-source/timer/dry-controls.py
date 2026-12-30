import tempfile,pathlib,copy,time,json,types,os
import supervisor as x
n=0
def ck(v):
 global n
 assert v;n+=1
def bad(f):
 global n
 try:f()
 except ValueError:n+=1;return
 raise AssertionError('missing refusal')
s=x.source_module();ck(s.CLOCK=='ARRIVAL_ONLY_ABSOLUTE_HOLD')
q={'boot_id':'fixture'}
f=types.SimpleNamespace(FIRST=1000000,LIVE_CLOSE=90000000,boot=lambda:'fixture',wall=lambda:1120001)
x.window(f,'history-pair',q);ck(True)
f.wall=lambda:1300000;bad(lambda:x.window(f,'history-pair',q))
f.wall=lambda:1120001;bad(lambda:x.window(f,'history-pair',q,0))
f.boot=lambda:'wrong';bad(lambda:x.window(f,'history-pair',q));f.boot=lambda:'fixture'
f.wall=lambda:f.LIVE_CLOSE-120000;x.window(f,'live-first',q);ck(True)
f.wall=lambda:f.LIVE_CLOSE+300000;bad(lambda:x.window(f,'live-first',q))
with tempfile.TemporaryDirectory() as tmp:
 x.ROOT=pathlib.Path(tmp)
 x.clear_stage('clock');ck(True)
 (x.ROOT/'clock-reservation.json').write_text('{}');bad(lambda:x.clear_stage('clock'))
 (x.ROOT/'clock-reservation.json').unlink()
 calls=[]
 x.grant=lambda s,q,stage:calls.append('grant:'+stage)
 x.child=lambda s,mode,q,stage,deadline,max_seconds:calls.append('child:'+stage)
 def rejectproof(*a,**k):raise ValueError('FIXTURE_CLOCK_REFUSAL')
 f.load=lambda *a:types.SimpleNamespace(verify=rejectproof);f.CLOCK_CODE='fixture';f.wall=lambda:1120001
 d=time.monotonic_ns()+10**10
 bad(lambda:x.execute(f,'history-pair',q,d));ck(calls==['grant:clock','child:clock'])
 calls.clear();f.load=lambda *a:types.SimpleNamespace(verify=lambda *a:calls.append('clock-proof'))
 x.validate_history=lambda *a:calls.append('history-proof')
 r=x.execute(f,'history-pair',q,d);ck(r['clock_gets']==r['historical_gets']==1 and calls==['grant:clock','child:clock','clock-proof','grant:history','child:history','history-proof'])
 calls.clear();f.wall=lambda:f.LIVE_CLOSE-29000
 bad(lambda:x.execute(f,'live-first',q,d));ck(calls==[])
 f.wall=lambda:f.LIVE_CLOSE-120000;x.validate_live=lambda *a:calls.append('live-proof')
 r=x.execute(f,'live-first',q,d);ck(r['ws_connections']==1 and calls==['grant:live-first','child:live-first','live-proof'])
print(json.dumps({'status':'PASS_DRY_SUPERVISOR_ONLY','controls':n,'network_requests':0,'actual_timers_started':0,'actual_authority_written':0},sort_keys=True))
