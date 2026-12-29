import sys,json,sqlite3,bisect,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
import readside as A
R=Path(__file__).parent;n=0
def ck(x):
 global n
 assert x
 n+=1
def main():
 ck(hashlib.sha256((R/'readside.py').read_bytes()).hexdigest()=='92bc6c196f6acd3560ca2d595944bcfce3637f21b3f186a19cf5a4147836f80a')
 ck(hashlib.sha256((R/'actual-readiness.py').read_bytes()).hexdigest()=='f0f68c620e1ef034a220e5d107cf78c88f43a9962cff8b5afbef52d6007700a6')
 ck(all(A.h(p)==v for p,v in A.PINS.items()))
 ck(not any((R/x).exists() for x in ('actual-read-authorized.json','actual-read-reservation.json','actual-read-technical.json')))
 k=A.ro(R/'kline-fixture/k.sqlite');m=A.ro(R/'mark-fixture/events.sqlite')
 try:
  ck(k.execute('pragma query_only').fetchone()==m.execute('pragma query_only').fetchone()==(1,))
  ck(k.execute('pragma integrity_check').fetchone()==m.execute('pragma integrity_check').fetchone()==('ok',))
  kr=k.execute('select received_mono,witness_mono,open_ms from observations order by seq').fetchall()
  mr=m.execute('select witness_mono,segment from observations order by seq').fetchall()
  ck(len(kr)==60 and all(x[0]<x[1] for x in kr))
  ck(all(b[0]>a[1] and b[2]==a[2]+60000 for a,b in zip(kr,kr[1:])))
  ck(len(mr)==62 and mr[-1][0] is None and mr[-1][1]!=mr[0][1])
  t=[x[0] for x in mr if x[1]==mr[0][1] and x[0] is not None]
  for r in kr:
   i=bisect.bisect_left(t,r[0])-1
   ck(i>=0 and 0<r[0]-t[i]<=A.MAX_ARRIVAL_AGE_NS)
  ck(bisect.bisect_left([100,200,300],200)-1==0) # equality excluded
 finally:k.close();m.close()
 A.epoch(dict(boot='B',invocation='I',start_mono_ns=10,scope='MARK'),20,30,'MARK');ck(True)
 for e,c,u in [(dict(boot='B',invocation='I',start_mono_ns=21,scope='MARK'),20,30),(dict(boot='B',invocation='I',start_mono_ns=10,scope='MARK'),20,20)]:
  try:A.epoch(e,c,u,'MARK')
  except ValueError:ck(True)
  else:ck(False)
 out=dict(status='PASS_INDEPENDENT_CROSS_SOURCE_SYNTHETIC_ONLY',checks=n,synthetic_closed=60,synthetic_prior_marks=60,latest_gap_unwitnessed=True,actual_authorization_present=False,market_requests=0,actual_source_reads=0,economic_calculations=0)
 (R/'independent-readside-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n');print(json.dumps(out,sort_keys=True))
try:main()
except Exception:print('LOCAL_INDEPENDENT_HOLD');sys.exit(1)
