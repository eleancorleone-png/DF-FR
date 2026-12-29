import os,time,json
from pathlib import Path
import readside as A
R=Path(__file__).resolve().parent;os.umask(0o077)
kr=R/'kline-fixture';mr=R/'mark-fixture';kr.mkdir(mode=0o700);mr.mkdir(mode=0o700)
S,M=A.adapters(kr);M.ROOT=mr
K=kr/'k.sqlite';Z=mr/'events.sqlite'
S.J.init(K,'SYNTHETIC_CONTROL',100)
with M.connect(mr,M.SYNTH,create=True):pass
mc=time.monotonic_ns();mw=time.time_ns();mg=M.begin(mr,M.SYNTH,mw,mc)
kc=time.monotonic_ns();kw=time.time_ns()
ke={'boot':'SYNTHETIC_BOOT','invocation':'K1','start_mono_ns':kc-1,'scope':'KLINE'}
me={'boot':'SYNTHETIC_BOOT','invocation':'M1','start_mono_ns':mc-1,'scope':'MARK'}
T0=1700000040000;N=0
def check(v):
 global N
 assert v;N+=1
def mark(i):
 t=T0+i*3000
 return json.dumps({'e':'markPriceUpdate','s':'SOLUSDT','st':1,'E':t,'p':'100','i':'99','r':'0.002','T':t+1000})
def bar(i):
 t=T0+i*60000
 return json.dumps({'e':'kline','s':'SOLUSDT','E':t+60000,'k':{'s':'SOLUSDT','i':'1m','x':True,'t':t,'T':t+59999,'o':'100','h':'102','l':'99','c':'101','v':'1','q':'101'}})
def capture_mark(i):return M.capture(mr,M.SYNTH,mg,mark(i),time.time_ns(),time.monotonic_ns())
def bind(e=ke,f=me):
 return A.bind(K,Z,S,M,e,f,time.monotonic_ns(),'SYNTHETIC_CONTROL',M.SYNTH)
def bad(code,e=ke,f=me):
 try:bind(e,f)
 except ValueError as ex:check(str(ex)==code)
 else:raise AssertionError('EXPECTED_HOLD')
with S.J.Writer(K,kc,kw,kw) as w:
 for i in range(60):
  check(capture_mark(i)=='COMMITTED_WITNESSED')
  check(w.observe(bar(i),time.time_ns(),time.monotonic_ns(),S.technical_consumer)['status']=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER')
  if i==58:bad('K_WINDOW_INSUFFICIENT')
 r,pairs=bind()
 check(r['matched_prior_mark']==r['closed_bars']==60)
 check(all(a['mark']['witness']<a['kline']['rx'] for a in pairs))
 check([x['mark']['event'] for x in pairs]==[T0+i*3000 for i in range(60)])
 check(r['settled_funding']=='UNKNOWN_NO_SETTLED_HISTORY' and r['execution_price']=='UNKNOWN_NO_BBO_FILL' and r['position_economics']=='NOT_RUN')
 # A future mark after the last bar can't rewrite that bar's as-of association.
 check(capture_mark(60)=='COMMITTED_WITNESSED')
 rr,pp=bind();check(pp==pairs and rr==r)
 bad('BOOT_OR_INVOCATION',f={**me,'boot':'OTHER_BOOT'})
 bad('SESSION_EPOCH',f={**me,'start_mono_ns':time.monotonic_ns()})
 A.MAX_ARRIVAL_AGE_NS=1;bad('M_ASOF_FRESHNESS');A.MAX_ARRIVAL_AGE_NS=15_000_000_000
 # New Mark source gap forces a new segment; no previous segment reused.
 check(capture_mark(65)=='COMMITTED_WITNESSED');bad('M_ASOF_FRESHNESS')
 # Explicit missing commit witness is not economic zero.
 with M.connect(mr,M.SYNTH) as d:d.execute('UPDATE observations SET witness_mono=NULL WHERE g=? AND event_ms=?',(mg,T0+65*3000))
 bad('M_MISSING_WITNESS')
out={'status':'PASS_SYNTHETIC_READONLY_CROSS_SOURCE_ARRIVAL_BINDING_ONLY','checks':N,'window':60,'same_boot_and_current_epoch_required':True,'max_arrival_age_seconds':15,'source_clock_quality':'UNKNOWN','field_availability_only':True,'future_mark_rejected':True,'market_requests':0,'market_values_output':0,'economic_calculations':0,'real_orders':0,'settled_funding':'UNKNOWN'}
with (R/'technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out))

