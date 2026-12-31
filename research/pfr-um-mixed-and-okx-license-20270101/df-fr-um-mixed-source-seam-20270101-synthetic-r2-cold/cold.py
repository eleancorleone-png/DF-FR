import sys,hashlib,json,types
from pathlib import Path
base=Path('/home/northstarlab/df-fr-um-mixed-source-seam-20270101-synthetic-r2')
for n,h in [('seam.py','f35403dd13b6c4f68e3d9922a55d11e35b9cc2cd21c77e5344a2cf8af05375b8'),('controls.py','626efa15de2b97eb6b75e82678eadc335cf0abb1aa180283eb77b2b741313cad')]:
 assert hashlib.sha256((base/n).read_bytes()).hexdigest()==h
sys.path.insert(0,str(base))
import controls as C
T=C.T;n=0
def ck(b):
 global n
 assert b;n+=1
def reject(fn):
 try:fn()
 except Exception:ck(True)
 else:raise AssertionError('expected rejection')
s,c=C.instance();key=C.syms[0].lower()+'@kline_1m'
def mutate():s.routes[key]=('MARK',C.syms[0])
reject(mutate);reject(lambda:setattr(s,'url','wss://bad.invalid'))
bad=json.loads(C.wire(C.syms[0],'MARK'));bad['stream']=key
w=C.Mock([json.dumps(bad)]);reject(lambda:s.once(T.Feed(w)));ck(s.done and not c and w.calls==1)
for field in ('_routes','_url','_planned'):
 s,c=C.instance();mut=dict(s.routes);mut[key]=('MARK',C.syms[0])
 if field=='_routes':s._routes=types.MappingProxyType(mut)
 elif field=='_url':s._url='wss://bad.invalid'
 else:s._planned=tuple((k,('MARK' if k==key else v),x) for k,v,x in s._planned)
 w=C.Mock([C.wire(C.syms[0],'KLINE')]);f=T.Feed(w)
 reject(lambda:s.once(f));ck(s.done and not c and w.calls==1);reject(lambda:s.once(f));ck(w.calls==1)
s,c=C.instance();w=C.Mock([C.wire(C.syms[0],'KLINE'),C.wire(C.syms[1],'MARK')]);f=T.Feed(w)
ck(s.once(f)=='COMMITTED');ck(s.once(f)=='COMMITTED');ck([x[0] for x in c]==['KLINE','MARK'] and c[0][4]<c[1][4])
report={'status':'GO_SYNTHETIC_MIXED_ROUTE_SCOPE_ONLY','author_checks':C.count,'independent_checks':n,'prior_counterexample_fixed':True,'actual_authority':'HOLD','actual_connections':0,'actual_requests':0,'actual_source_reads':0,'real_orders':0,'economic_values_output':0}
print(json.dumps(report,sort_keys=True));(Path(__file__).parent/'cold-technical.json').write_text(json.dumps(report,sort_keys=True)+'\n')
