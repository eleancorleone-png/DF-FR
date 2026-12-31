"""Synthetic shared UM mark/Kline receive seam; no socket creator or actual entry."""
import ast,hashlib,importlib.util,json,sys,time,types
from pathlib import Path
H=Path.home(); R=H/'df-fr-um-mark-funding-source-20270101-synthetic-r2/source.py'; B=H/'df-fr-market-scale-um-combined-bounded-20261230-private/bounded.py'; T=H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py'; P=H/'df-fr-transport-eof-synthetic-20261229-private/transport.py'; K=H/'df-fr-market-scale-native-20261230-synthetic/shared_bridge.py'
PINS={R:'563e2ff2131461207618c24a10343580cb8916b6b3677d1651591a190487995d', B:'0794e0bf27de03a28a4105cbb76bfbb7bda2059006424bac1400c757dba28715',T:'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3',P:'988817b8530f2aa62af69f1fe350205df25c7eeafd721fd3e0883ca279e60d3b',K:'e5e6eca28a377fe9e9292ad9902f99c76ad00514edf9295f4c730fabf691cf74'}
def need(v,tag):
 if not v:raise ValueError(tag)
def pinned(p):
 need(p.resolve()==p and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==PINS[p],'PIN');return p.read_text()
def load(p,name):
 pinned(p);spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
for p in PINS:pinned(p)
A=load(R,'um_mark_mixed_pinned');U,S,strict,sync,save=A.existing();Transport=load(T,'um_mixed_pinned_transport')
# Only byte-pinned functions from previously qualified actual transport caller,
# not actual preflight, connection, directory read, or launch functions.
ns={'time':time,'need':need};n=[x for x in ast.parse(pinned(B)).body if isinstance(x,(ast.ClassDef,ast.FunctionDef)) and x.name in ('Deadline','bounded_recv')];need(len(n)==2,'RECV_PIN');exec(compile(ast.Module(body=n,type_ignores=[]),'bounded-existing-source','exec'),ns)
Deadline=ns['Deadline'];bounded_recv=ns['bounded_recv']
class MixedSeam:
 """Route-only candidate. A downstream writer must accept exact shared arrival
 stamp and persist its own causal witness. No journal identity promotion.
 No connection, account endpoint, direct API request, history or retry here."""
 def __init__(self,pair,existing_lane_contracts,*,boot,clock,mono,wall,cut_mono,cut_wall,dispatch):
  need(type(existing_lane_contracts)is dict and all(type(k)is str and type(v)is str for k,v in existing_lane_contracts.items()),'BOUND_LANES')
  symbols=tuple(sorted(existing_lane_contracts));cfg=A.plan(U,S,pair,symbols,mono=cut_mono,wall=cut_wall,boot=boot,clock=clock)
  adm=A.load(A.ADMISSION,'um_mixed_admission');contracts={x:adm.product_from_pair(U,S,pair,x,cut_mono=cut_mono,cut_wall=cut_wall,boot=boot,clock=clock)['contract_id'] for x in symbols}
  need(contracts==existing_lane_contracts,'EXACT_PRIOR_LANE_CONTRACTS')
  # Immutable planned stream binding; independently validate event kind
  # from exact stream spelling, not only the mapping value.
  self._symbols=symbols
  self._planned=tuple((x.lower()+'@kline_1m','KLINE',x) for x in symbols)+tuple((x.lower()+'@markPrice','MARK',x) for x in symbols)
  self._routes=types.MappingProxyType({k:(v,x) for k,v,x in self._planned})
  self._url=A.MARK_WS+'/'.join(k for k,_,_ in self._planned);need(all(len(self.url+'#lane='+s)<=1024 for s in symbols),'MIXED_SOURCE_LENGTH')
  need(len(self.routes)==2*len(symbols)<=60 and callable(dispatch),'BOUND_ROUTES')
  self.pair=pair;self.boot=boot;self.clock=clock;self.mono=mono;self.wall=wall;self.dispatch=dispatch;self.last_done=cut_mono;self.deadline=cut_mono+240*10**9;self.done=False;self.busy=False;self.blocked=set();self.feed=None;self.socket=None
  need(self.remaining()>=260*10**9,'METADATA_RUNWAY')
 @property
 def routes(self):return self._routes
 @property
 def url(self):return self._url
 def route(self,key):
  expected=tuple((x.lower()+'@kline_1m','KLINE',x) for x in self._symbols)+tuple((x.lower()+'@markPrice','MARK',x) for x in self._symbols)
  need(self._planned==expected and type(self._routes)is types.MappingProxyType and dict(self._routes)=={k:(v,x) for k,v,x in expected} and self._url==A.MARK_WS+'/'.join(k for k,_,_ in expected),'ROUTE_PLAN_CHANGED')
  kind,symbol=self._routes[key]
  need((kind=='KLINE' and key==symbol.lower()+'@kline_1m') or (kind=='MARK' and key==symbol.lower()+'@markPrice'),'STREAM_KIND')
  return kind,symbol
 def remaining(self):
  mn,wn=self.mono(),self.wall();stamps=(self.pair.um,self.pair.cm)
  need(all(mn>=x.end_mono and wn>=x.end_wall for x in stamps),'CLOCK')
  return min([600*10**9-(mn-x.end_mono) for x in stamps]+[600*10**9-(wn-x.end_wall) for x in stamps])
 def once(self,feed):
  need(not self.done and not self.busy,'NO_REPEAT_OR_REENTRANT');self.busy=True
  try:
   need(type(feed)is Transport.Feed and isinstance(feed.ws,Transport.ObservedWebSocket),'PINNED_FEED')
   if self.feed is None:self.feed=feed;self.socket=feed.ws
   need(feed is self.feed and feed.ws is self.socket,'SINGLE_FEED_SCOPE')
   stamps=[]
   class StampedFeed:
    def recv(_self,remaining):
     outer=feed.recv(remaining);stamps.append((self.mono(),self.wall()));return outer
   outer=bounded_recv(StampedFeed(),self.deadline,self.remaining,self.mono)
   # Stamp immediately after the one application-level receive, before
   # deadline recheck and JSON dispatch. Not a physical packet timestamp.
   need(len(stamps)==1,'EXACT_RECEIVE');rx,rw=stamps[0];need(type(rx)is int and rx>self.last_done and type(rw)is int and rw>=0,'ARRIVAL')
   d=strict(outer);need(type(d)is dict and set(d)=={'stream','data'} and type(d['stream'])is str and d['stream'] in self.routes and type(d['data'])is dict,'ENVELOPE')
   key=d['stream'];kind,symbol=self.route(key);need(self.pair.valid(symbol,rx,rw,self.boot,self.clock),'EXPIRED_ROLE')
   p=d['data'];need(p.get('s')==symbol and ('st' not in p or type(p['st'])is int and p['st']==1),'PRODUCT')
   need(p.get('e')==('kline' if kind=='KLINE' else 'markPriceUpdate'),'EVENT_KIND')
   if key in self.blocked:self.last_done=rx;return 'SKIP_BLOCKED'
   # Dispatch is synchronous; no queued/second recv. Proof must be specific to
   # same shared-arrival timestamp, source route and original outer wire.
   out=self.dispatch(kind,symbol,key,outer,rx,rw);done=self.mono();need(type(done)is int and done>rx,'WITNESS_CLOCK')
   need(type(out)is dict and set(out)=={'state','rx','witness'} and type(out['state'])is str and out['rx']==rx,'DISPATCH_PROOF')
   st=out['state']
   if st=='COMMITTED':need(type(out['witness'])is int and rx<out['witness']<=done,'UNWITNESSED')
   elif st=='LOCAL_HOLD':need(out['witness'] is None,'HOLD_WITNESS');self.blocked.add(key)
   elif st=='NO_EFFECT':need(out['witness'] is None,'NO_EFFECT_WITNESS')
   else:raise ValueError('UNKNOWN_WRITER_OUTCOME')
   self.last_done=done;return st
  except BaseException:
   self.done=True;raise
  finally:self.busy=False
 def finish(self):self.done=True
