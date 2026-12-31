import sys,hashlib,json
from pathlib import Path
base=Path('/home/northstarlab/df-fr-um-mixed-source-seam-20270101-synthetic-r1')
for n,h in [('seam.py','afe7c6263a8d0255b20280b6fd7a73c0a5be5081e5871c5a5db170947b974de8'),('controls.py','934af0c8d2954b2ec75342d41a7e6db41c4658f169b757fadfc696cc952887d8')]:
 assert hashlib.sha256((base/n).read_bytes()).hexdigest()==h
sys.path.insert(0,str(base))
import controls as C
X=C.X;T=C.T;n=0
def ck(b):
 global n
 assert b;n+=1
def reject(fn):
 try:fn()
 except Exception:ck(True)
 else:raise AssertionError('expected rejection')
s,c=C.instance()
raw=[C.wire(C.syms[0],'MARK'),C.wire(C.syms[1],'KLINE')]
w=C.Mock(raw);feed=T.Feed(w)
for kind,symbol in [('MARK',C.syms[0]),('KLINE',C.syms[1])]:
 ck(s.once(feed)=='COMMITTED');ck(c[-1][:2]==(kind,symbol))
ck(w.calls==2 and c[0][4]<c[1][4] and c[0][3]==raw[0] and c[1][3]==raw[1])
s.finish();reject(lambda:s.once(feed));ck(w.calls==2)
s,c=C.instance()
s.deadline=101
w=C.Mock(raw);reject(lambda:s.once(T.Feed(w)));ck(w.calls==0 and s.done and not c)
# Authentic fixed planned stream is Kline; mutation reinterprets it as MARK.
s,c=C.instance();st=C.syms[0].lower()+'@kline_1m'
fixed_url=s.url
s.routes[st]=('MARK',C.syms[0])
bad=json.loads(C.wire(C.syms[0],'MARK'));bad['stream']=st
w=C.Mock([json.dumps(bad)]);ck(s.once(T.Feed(w))=='COMMITTED')
ck(c[0][:3]==('MARK',C.syms[0],st) and s.url==fixed_url)
report={'status':'HOLD_SYNTHETIC_ROUTE_IMMUTABILITY','author_checks':48,'independent_checks':n,'counterexample':'MUTABLE_ROUTE_TABLE_REINTERPRETS_KLINE_AS_MARK','actual_connections':0,'actual_requests':0,'actual_source_reads':0,'economic_values_output':0,'real_orders':0}
print(json.dumps(report,sort_keys=True));(Path(__file__).parent/'cold-technical.json').write_text(json.dumps(report,sort_keys=True)+'\n')
