import tempfile,time,json
from pathlib import Path
import watcher as V
M=V.M
def refuse(fn):
 try:fn()
 except ValueError:return
 raise AssertionError("false accept")
with tempfile.TemporaryDirectory(prefix='fixture-',dir=M.R) as z:
 root=Path(z);lane=root/'lane-000';lane.mkdir(mode=0o700);res=root/'reservations';res.mkdir(mode=0o700)
 sym='SYNTHETICUSDT';t=1700000009000;base=t-9000
 class Clock:
  def __init__(self):self.n=10**9;self.next_event=t;self.writer=None
  def monotonic_ns(self):self.n+=1;return self.n
  def time_ns(self):return 1700000000000000000+self.n
  def sleep(self,s):
   self.n+=int(s*10**9)
   if self.n//M.NS>=self.next_event_at and self.next_event<=t+15000:
    assert self.writer.observe(wire(self.next_event,t+8*3600000),self.time_ns(),self.monotonic_ns(),None)['witness_persisted']
    self.next_event+=3000;self.next_event_at+=3
 c=Clock();c.next_event_at=4
 k={'scope':'SYNTHETIC_CONTROL','namespace':'fixture','path':'fixture','db_identity':[1,2],'source':'wss://fstream.binance.com/market/ws/syntheticusdt@kline_1m','symbol':sym,'boot':'fixture','lease_end_ns':10**15,'capacity':100000}
 cfg=M.bind_product(k,'fixture-contract',base-60000,'fixture',c.monotonic_ns())
 m,strict=M.pinned_mark(root,lane,cfg);db=lane/'events.sqlite'
 with m.connect(lane,M.FIXTURE,create=True):pass
 def wire(e,b):return json.dumps({'stream':cfg['stream'],'data':{'e':'markPriceUpdate','E':e,'s':sym,'p':'100','i':'100','r':'0.001','T':b,'st':1}},separators=(',',':'))
 calls=[]
 def capture(plan):
  calls.append(plan);start=c.monotonic_ns();rx=c.monotonic_ns()
  raw=json.dumps([{'symbol':sym,'fundingTime':t,'fundingRate':'0.001','markPrice':'100','rateType':'Regular'}]).encode()
  return raw,start,rx
 with M.MarkWriter(m,lane,M.FIXTURE,c.monotonic_ns(),c.time_ns(),cfg,c) as w:
  c.writer=w
  for e in (base,base+3000,base+6000):assert w.observe(wire(e,t),c.time_ns(),c.monotonic_ns(),None)['witness_persisted']
  args=dict(root=root,path=db,scope=M.FIXTURE,cfg=cfg,m=m,mark_scope_id='fixture-mark-scope',lane_claim_id='fixture-lane',prior_scope='legacy',prior_symbol='LEGACYUSDT',expected_boundary=t,reservations=res,clock=c,guard=lambda:None,capture=capture,strict=json.loads)
  status=V.watch(**args);assert status=='FINAL_REGULAR_REFERENCE_ONLY' and len(calls)==1,status
  assert len(list(res.glob('*.attempt.private.json')))==1
  refuse(lambda:V.watch(**args));assert len(calls)==1
  out=json.loads((root/'final-rate-reference.private.json').read_text());assert out['actual_funding_payment']=='UNKNOWN' and out['net'] is None
print("PASS prearmed synthetic local natural boundary -> immutable one request -> delayed final parser -> duplicate refusal, actual requests=0")
