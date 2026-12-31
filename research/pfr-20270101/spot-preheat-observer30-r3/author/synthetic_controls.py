"""Native synthetic combined journal + existing 30-lock economics observer.
No exchange request, real data, or service launch; only isolated synthetic files.
"""
from pathlib import Path
from unittest.mock import patch
import os,sys,json,time,sqlite3,types,subprocess
import observer as O
ROOT=Path(__file__).resolve().parent
os.umask(0o077)
def case(kind):
 d=ROOT/('synthetic-'+kind);d.mkdir(mode=0o700);O.R=d
 lane=d/'lane-000';lane.mkdir(mode=0o700)
 adapter=O.load_adapter();c,ready=adapter.modules()
 # exact pinned native writer/bridge, no actual source access
 # modules() would load old actual source definitions only, never read market values.
 p,t,s,j,b,m=c.modules();j.R=d
 sym='PFRPILOTFIXUSDT';url=c.WS+sym.lower()+'@kline_1m#lane='+sym
 route=b.BoundRoute('SPOT_COMBINED_BOUNDED',('SPOT',sym),url,sym,sym.lower()+'@kline_1m',p.validate,p.P.safe_json,lambda raw:raw.get('s')==sym)
 db=lane/'live.sqlite';j.init(db,c.SCOPE,512,source=url)
 cn,cw=time.monotonic_ns(),time.time_ns()
 epoch={'boot':'SYNTHETIC','pid':1,'invocation':'SYNTHETIC','start_mono_ns':cn,'fragment':'SYNTHETIC'}
 binding={'scope':c.SCOPE,'source':url,'identity':{'symbol':sym},'lane_index':0}
 a=O.authorization_value(epoch,binding,1,1,O.h(ROOT/'observer.py'),{str(k):v for k,v in O.PINS.items()})
 # Synthetic only; actual candidate root remains unmarked.
 O.source_module().store(d,'authorization.json',a)
 n=0;checks=[]
 def ck(name,ok):
  assert ok,name;checks.append(name)
 with route.writer(j,db,cn,cw,cw) as w:
  bridge=b.SharedReceiveBridge([b.Lane(route,w,c.technical_consumer)],p.P.safe_json)
  def send():
   nonlocal n
   x=1700000040000+n*60000;op=100+(n%5);cl=op+(1 if n%7<4 else -1)
   raw=json.dumps({'stream':sym.lower()+'@kline_1m','data':{'e':'kline','E':x+60000,'s':sym,'k':{'s':sym,'t':x,'T':x+59999,'i':'1m','x':True,'o':str(op),'h':str(max(op,cl)+1),'l':str(min(op,cl)-1),'c':str(cl),'v':'3','q':'4'}}})
   out=bridge.receive_once(lambda:raw);assert out['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER'
   n+=1
  for _ in range(50):send()
  class FakeAuthority:
   def source_binding(self):return binding
   def admit(self):return epoch,1,1
   def service_witness(self):return epoch
   def guard(self,e,deadline):
    assert e==epoch and time.monotonic_ns()<deadline
   def recheck_full_window(self,e,deadline,g,s):
    assert e==epoch and (g,s)==(1,1)
  src=O.source_module(FakeAuthority());src.LANE=lane
  original=src.snapshots
  def snapshots(dbpath,binding,e,start=None,cut=None,required_after=None):
   if start is not None and n<start['next_source_index']:
    if kind=='partial' and n>=55:raise ValueError('SOURCE_PROCESS_CHANGED')
    send()
   return original(dbpath,binding,e,start,cut=cut,required_after=required_after)
  src.snapshots=snapshots
  old_consumer=O.build_consumer
  with patch.object(O,'source_module',lambda *a:src),patch.object(O,'load_adapter',lambda:types.SimpleNamespace(SourceAuthority=FakeAuthority)),patch.object(O,'build_consumer',lambda actual=False:old_consumer(False)),patch.object(O.time,'sleep',lambda _:None):
   if kind=='partial':
    try:O.actual()
    except SystemExit as e:ck('partial classified nonzero',e.code==1)
    else:raise AssertionError('partial mistaken pass')
   else:O.actual()
   try:O.actual()
   except (ValueError,SystemExit):ck('one attempt enforced',True)
   else:raise AssertionError('same scope rerun')
 run=d/'native-run-private'
 with sqlite3.connect((run/'native.sqlite').as_uri()+'?mode=ro',uri=True) as q:
  count,persisted=q.execute('SELECT count(*),count(witness_done) FROM commits').fetchone()
  span=q.execute('SELECT min(i),max(i) FROM commits').fetchone()
 ck('durable fresh count',count==persisted==(30 if kind=='full' else 5))
 ck('indices from 50',span==(50,79 if kind=='full' else 54))
 ck('source produced exactly required rows',n==50+count)
 marker=src.read(run/'preheat-marker.private.json');ck('49 exposed',len(marker['rows'])==49)
 if kind=='full':
  tech=src.read(run/'technical.json')
  ck('complete exact 28 paired',tech['decision_locks']==30 and tech['settled_reference_intervals']==tech['paired_all_arm_prefix']==28 and tech['pending_unscored_decisions']==2 and tech['paired_arm_count']==5)
  ck('terminal final no HOLD',(run/'final-witness.json').is_file() and not (run/'terminal-hold.json').exists())
 else:
  tech=src.read(run/'terminal-hold.json');ck('partial hold only',tech['reason_category']=='SOURCE_PROCESS_CHANGED' and not (run/'final-witness.json').exists())
 # safe technical summary only, no synthetic economic value values emitted.
 return {'case':kind,'checks':len(checks),'decision_locks':count,'source_rows':n,'terminal':'PASS_COMPLETE_SYNTHETIC' if kind=='full' else 'PASS_PARTIAL_HOLD_SYNTHETIC','actual_market_requests':0,'actual_source_reads':0}
if __name__=='__main__':
 if len(sys.argv)>1:
  print(json.dumps(case(sys.argv[1]),sort_keys=True));raise SystemExit(0)
 outcomes={}
 for kind in ('full','partial'):
  p=subprocess.run([sys.executable,'-B',__file__,kind],capture_output=True,text=True,timeout=180)
  if p.returncode:print(p.stderr);raise SystemExit(p.returncode)
  outcomes[kind]=json.loads(p.stdout.strip().splitlines()[-1])
 result={'status':'PASS_PFR_OBSERVER30_SYNTHETIC_ONLY','cases':outcomes,'actual_market_requests':0,'actual_source_reads':0,'actual_deployment':False,'real_orders':0}
 O.source_module().store(ROOT,'synthetic-technical.json',result);print(json.dumps(result,sort_keys=True))
