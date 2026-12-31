import ast,json,hashlib,ssl,types,tempfile,threading
from pathlib import Path
import seam as X
T=X.Transport;from websocket import ABNF
# Reuse original authored synthetic directory fixture, not actual records.
F=X.R.parent/'controls.py';assert hashlib.sha256(F.read_bytes()).hexdigest()=='18cda8f7cc7c163ee7220f0702eafa9a472319e23fa142fa8d6dedf6d2f989e2'
ns={'json':json,'hashlib':hashlib,'U':X.U,'S':X.S};nodes=[n for n in ast.parse(F.read_text()).body if isinstance(n,ast.FunctionDef) and n.name in ('row','pair')];exec(compile(ast.Module(body=nodes,type_ignores=[]),'synthetic-fixture','exec'),ns)
pair=ns['pair']();syms=('FIXAUSDT','FIXBUSDT');adm=X.A.load(X.A.ADMISSION,'test_admission');contracts={x:adm.product_from_pair(X.U,X.S,pair,x,cut_mono=100,cut_wall=100,boot='boot',clock='clock')['contract_id'] for x in syms}
count=0
class Clock:
 def __init__(self):self.i=100
 def __call__(self):self.i+=10;return self.i
class Mock(T.ObservedWebSocket):
 def __init__(self,items):self.items=list(items);self.calls=0;self.connected=True;self.sock=object();self.close_frame_observed=False;self.readlock=threading.RLock()
 def settimeout(self,t):assert 0<t<=10
 def recv_data_frame(self,control_frame=False):
  self.calls+=1
  x=self.items.pop(0)
  if isinstance(x,BaseException):raise x
  return ABNF.OPCODE_TEXT,types.SimpleNamespace(data=x.encode())
def ck(x):
 global count
 assert x;count+=1
def reject(f):
 try:f()
 except Exception:ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
def wire(symbol,kind):return json.dumps({'stream':symbol.lower()+('@kline_1m' if kind=='KLINE' else '@markPrice'),'data':{'s':symbol,'st':1,'e':'kline' if kind=='KLINE' else 'markPriceUpdate'}},indent=2)
def instance(dispatch=None,ids=contracts):
 c=Clock();w=Clock();calls=[]
 def call(kind,symbol,stream,raw,rx,rw):
  calls.append((kind,symbol,stream,raw,rx,rw));return dispatch(kind,symbol,stream,raw,rx,rw) if dispatch else {'state':'COMMITTED','rx':rx,'witness':c()}
 return X.MixedSeam(pair,ids,boot='boot',clock='clock',mono=c,wall=w,cut_mono=100,cut_wall=100,dispatch=call),calls
s,c=instance();ck(len(s.routes)==4 and s.url.count('@markPrice')==2 and s.url.count('@kline_1m')==2);raw=[wire(syms[0],'KLINE'),wire(syms[0],'MARK'),wire(syms[1],'MARK')];w=Mock(raw);feed=T.Feed(w)
for r in raw:ck(s.once(feed)=='COMMITTED')
ck(w.calls==3 and len(c)==3 and [x[3] for x in c]==raw and all(x[4]<y[4] for x,y in zip(c,c[1:])));s.finish();reject(lambda:s.once(feed));ck(w.calls==3)
reject(lambda:instance(ids={**contracts,syms[0]:'wrong'}))
for frame in (wire('BADUSDT','MARK'),wire(syms[0],'MARK').replace('markPriceUpdate','kline'),wire(syms[0],'MARK').replace('"st": 1','"st": 2')):
 s,c=instance();w=Mock([frame]);f=T.Feed(w);reject(lambda:s.once(f));ck(s.done and not c and w.calls==1);reject(lambda:s.once(f));ck(w.calls==1)
for err,reason in ((ssl.SSLError('synthetic'),'TLS_OR_PROTOCOL'),(RuntimeError('synthetic'),'UNKNOWN_TRANSPORT'),(TimeoutError('synthetic'),'TRANSPORT_TIMEOUT')):
 s,c=instance();w=Mock([err]);f=T.Feed(w)
 try:s.once(f)
 except T.ReceiveOutcome as e:ck(e.category==reason)
 else:raise AssertionError('TRANSPORT_HOLD')
 ck(s.done and w.calls==1 and not c);reject(lambda:s.once(f));ck(w.calls==1)
for state,witness in (('COMMITTED',None),('UNKNOWN',None),('NO_EFFECT',1)):
 s,c=instance(lambda *x:{'state':state,'rx':x[-2],'witness':witness});w=Mock(raw[:1]);reject(lambda:s.once(T.Feed(w)));ck(s.done and w.calls==1 and len(c)==1)
s,c=instance(lambda *x:{'state':'LOCAL_HOLD' if x[0]=='KLINE' else 'NO_EFFECT','rx':x[-2],'witness':None});w=Mock([raw[0],raw[0],raw[1]]);f=T.Feed(w);ck(s.once(f)=='LOCAL_HOLD');ck(s.once(f)=='SKIP_BLOCKED');ck(s.once(f)=='NO_EFFECT');ck(len(c)==2 and w.calls==3)
s,c=instance();w=Mock(raw[:1]);f=T.Feed(w);ck(s.once(f)=='COMMITTED');q=Mock(raw[:1]);reject(lambda:s.once(T.Feed(q)));ck(q.calls==0 and s.done)
s,c=instance();w=Mock(raw[:1]);f=T.Feed(w);ck(s.once(f)=='COMMITTED');q=Mock(raw[:1]);f.ws=q;reject(lambda:s.once(f));ck(q.calls==0 and s.done)
# Prior R1 cold counterexample: public mapping rebind Kline stream to MARK,
# then supply mark event under Kline key. R2 prevents mutation and refuses
# even a deliberately replaced private mapping before dispatch.
s,c=instance();key=syms[0].lower()+'@kline_1m'
reject(lambda:s.routes.__setitem__(key,('MARK',syms[0])));reject(lambda:setattr(s,'routes',{key:('MARK',syms[0])}));reject(lambda:setattr(s,'url','wss://bad.invalid'))
bad=json.loads(raw[1]);bad['stream']=key;w=Mock([json.dumps(bad)]);reject(lambda:s.once(T.Feed(w)));ck(not c and s.done and w.calls==1)
s,c=instance();mut=dict(s.routes);mut[key]=('MARK',syms[0]);s._routes=types.MappingProxyType(mut);w=Mock([json.dumps(bad)]);reject(lambda:s.once(T.Feed(w)));ck(not c and s.done and w.calls==1)
s,c=instance();s._planned=tuple((k,('MARK' if k==key else v),x) for k,v,x in s._planned);w=Mock([raw[0]]);reject(lambda:s.once(T.Feed(w)));ck(not c and s.done and w.calls==1)
print(json.dumps({'status':'PASS_SYNTHETIC_MIXED_RECEIVE_SEAM_ONLY','checks':count,'actual_connections':0,'actual_requests':0,'actual_source_reads':0,'economic_evaluations':0,'funding_history_calls':0,'actual_authority_generated':False},sort_keys=True))
