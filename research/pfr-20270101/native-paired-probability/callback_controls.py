"""Actual source callback functions over synthetic shared writer only."""
from pathlib import Path
from unittest.mock import patch
import tempfile,time,json,os,sqlite3
import adapter,sidecar
O=adapter.observer();model=adapter.consumer()
with tempfile.TemporaryDirectory(dir=Path(__file__).parent,prefix='synthetic-callback-') as tmp:
 d=Path(tmp);lane=d/'lane-000';lane.mkdir(mode=0o700)
 ad=O.load_adapter();c,ready=ad.modules();p,t,s,j,b,m=c.modules();j.R=d
 sym='PFRPAIRFIXUSDT';url=c.WS+sym.lower()+'@kline_1m#lane='+sym
 route=b.BoundRoute('SPOT_COMBINED_BOUNDED',('SPOT',sym),url,sym,sym.lower()+'@kline_1m',p.validate,p.P.safe_json,lambda raw:raw.get('s')==sym)
 db=lane/'live.sqlite';j.init(db,c.SCOPE,512,source=url)
 cn,cw=time.monotonic_ns(),time.time_ns()
 epoch={'boot':'SYNTHETIC','pid':1,'invocation':'SYNTHETIC','start_mono_ns':cn,'fragment':'SYNTHETIC'}
 binding={'scope':c.SCOPE,'source':url,'identity':{'symbol':sym},'lane_index':0}
 n=0;checks=0
 with route.writer(j,db,cn,cw,cw) as w:
  bridge=b.SharedReceiveBridge([b.Lane(route,w,c.technical_consumer)],p.P.safe_json)
  def send():
   global n
   x=1700000040000+n*60000;op=100+n%5;cl=op+(1 if n%7<4 else -1)
   raw=json.dumps({'stream':sym.lower()+'@kline_1m','data':{'e':'kline','E':x+60000,'s':sym,'k':{'s':sym,'t':x,'T':x+59999,'i':'1m','x':True,'o':str(op),'h':str(max(op,cl)+1),'l':str(min(op,cl)-1),'c':str(cl),'v':'3','q':'4'}}})
   assert bridge.receive_once(lambda:raw)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER';n+=1
  for _ in range(50):send()
  src=O.source_module();src.LANE=lane
  guard=lambda:None
  cut=time.monotonic_ns();snap=src.snapshots(db,binding,epoch,cut=cut)
  preheat,snap=O.prepare_preheat(snap,cut)
  run=d/'native-run-private';run.mkdir(mode=0o700);native=run/'native.sqlite';O.init_db(native)
  a=O.durable_preheat(run,preheat,snap,cut,epoch,src.store,guard)
  metrics={'pending_witness_rows_seen':0,'pending_witness_rows_resolved':0,'pending_witness_polls':0}
  for i in range(50,55):
   send();previous=a['durable_arm_completion_mono_ns'] if i==50 else O.previous(native)[-1]
   nxt=O.wait_next(src,binding,epoch,snap,previous,guard,metrics);item=nxt['rows'][0]
   assert item['event']['record_index']==i;checks+=1
   if i==50:
    out=O.warmup(model,O.fresh_bootstrap(preheat,item,previous))
    out['state']['preheat_authority']=a;out['receipt']['preheat_authority']=a
   else:out=O.advance_next(model,native,item)
   O.persist(native,item,out['state'],out['receipt'],guard);snap=nxt
   assert O.previous(native)[0]==i;checks+=1
  # Stop after known synthetic prefix; not a successful full pilot.
  q=sidecar.report(out['state'],model.paired);assert q['closed']==3 and q['pending']==2 and n==55;checks+=1
  assert q['forecast_mature']==0;checks+=1
 print(json.dumps({'status':'PASS_SYNTHETIC_SHARED_SOURCE_CALLBACK_PARTIAL','checks':checks,'source_rows':n,'fresh_decisions':5,'mature':3,'pending':2,'actual_reads':0,'actual_requests':0,'actual_authorizations':0,'real_orders':0,'economic_values_output':0}))
