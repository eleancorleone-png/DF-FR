"""Pure synthetic bounded source admission; no network, no actual authorization."""
from pathlib import Path
import sys,hashlib
H=Path.home()
R=H/'df-fr-okx-adapter-semantic-r2-20270101-synthetic'
assert hashlib.sha256((R/'product_semantics.py').read_bytes()).hexdigest()=='bdae227c35e389eee5e383322dd8f9d0ab5f9e94c3d505fc58bcd09616a270e2'
sys.path.insert(0,str(R))
import product_semantics as P
S=P.S
def need(x,r):
 if not x:raise ValueError(r)
def admit(scope, directory, time_response, sent_mono,sent_wall,received_mono,received_wall, now_mono,now_wall):
 need(scope=={'purpose':'SYNTHETIC_PERSONAL_LOCAL_SOURCE_ONLY','region':'SYNTHETIC_REGION','transport':'FIXTURE_NO_NETWORK','directory_gets':1,'time_gets':1,'ws_connections':1,'retry':0,'data_export':False,'credentials':False},'HOLD_SCOPE')
 bracket=S.ClockBracket.from_rest(time_response,sent_mono,sent_wall,received_mono,received_wall)
 lower,upper=bracket.bounds_ms(now_mono,now_wall)
 rows=S.rest_data(directory,1_048_576)
 products={}
 for row in rows:
  p=S.instrument(row,'SPOT')
  need(p.symbol not in products,'DUPLICATE_ID')
  products[p.symbol]=p
 eligible=[]
 for p in products.values():
  if p.eligible and p.start_ms<=lower<=upper<p.stop_ms:
   P.economic_metadata(p,lower)
   eligible.append(p.symbol)
 need(eligible,'NO_ELIGIBLE_PRODUCT')
 selected=tuple(sorted(eligible)[:3])
 cohort,command=S.subscription(products,selected,lower,'SyntheticPilot1')
 return {'status':'SYNTHETIC_ONLY_ACTUAL_HOLD','cohort':cohort,'command':command,'bracket':bracket,
 'deadline_mono':min(now_mono+S.MAX_SESSION_NS,bracket.received_mono+S.MAX_BRACKET_AGE_MS*S.NS_PER_MS),
 'technical_budget':{'directory':1,'time':1,'connections':1,'subscriptions':1,'retries':0}}
