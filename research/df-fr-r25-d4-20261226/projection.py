"""Fixed D3 observation-only projection; no market, engine or strategy operations."""
import hashlib,json,sys
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parent
if hashlib.sha256((ROOT/'store.py').read_bytes()).hexdigest()!='1329b96384b97059c912d62d13df38220cc63be3b680bf69f550fed244cacd88':raise ValueError('D3_PIN')
sys.path.insert(0,str(ROOT))
import store
POLICY='SYNTHETIC_CLOSE_EXCLUSIVE_CLOCK_NOT_AVAILABILITY'
DIGEST='612cbc22cc213b2f2d4fb815dd1ca5e3567b32642a2b6413b36693c7d0515ae1'
def need(x,m):
 if not x:raise ValueError(m)
def exact(s,p):
 d=Decimal(s);need(d.is_finite() and d>=0,'FINITE')
 q=format(d,f'.{p}f');need(Decimal(q)==d,'PRECISION');return q
def project(p,policy):
 need(policy==POLICY,'EXPLICIT_OBSERVATION_POLICY_REQUIRED')
 r=store.inspect(p)
 need(r['logical_digest']==DIGEST and r['source_manifest_count']==4 and r['source_observation_count']==8 and r['distinct_canonical_bar_count']==4,'D3_BIND')
 events=[]
 for i,b in enumerate(r['bars']):
  start=1735689480000000+i*60000000;end=start+60000000
  need(b['series']==store.SERIES and b['open_us']==start and b['end_exclusive_us']==end and b['available_us'] is None,'TIME_PROVENANCE')
  o,h,l,c=[exact(x,2) for x in b['values'][:4]];v=exact(b['values'][4],6)
  need(Decimal(l)<=min(Decimal(o),Decimal(c))<=max(Decimal(o),Decimal(c))<=Decimal(h),'OHLC')
  events.append({'series':b['series'],'open_us':start,'end_exclusive_us':end,'synthetic_clock_ns':end*1000,'ohlcv':[o,h,l,c,v],'historical_available_us':None,'strategy_eligible':False})
 return {'status':'PASS_FIXED_SYNTHETIC_PROJECTION_ONLY','policy':POLICY,'source_logical_digest':DIGEST,'source_observations':8,'canonical_events':events,'native_engine_status':'HOLD_RC11_NOT_RUN','market_requests':0}
if __name__=='__main__':
 try:
  need(len(sys.argv)==4 and sys.argv[1]=='project','ARGUMENTS');print(json.dumps(project(Path(sys.argv[2]),sys.argv[3]),sort_keys=True))
 except (ValueError,OSError,store.sqlite3.Error,ArithmeticError):print('{"status":"HOLD","reason":"PROJECTION_BOUNDARY"}');sys.exit(2)
