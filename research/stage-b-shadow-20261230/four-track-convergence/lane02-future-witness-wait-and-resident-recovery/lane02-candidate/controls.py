"""Independent-source-delta preflight only; no source reads/requests."""
from pathlib import Path
import hashlib,json
import observer as O
import lane02 as A
H=Path.home();R=Path(__file__).resolve().parent
OLD=H/'df-fr-shadow-lane02-adapter-20261230-private'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=0
def yes(v):
 global checks
 assert v
 checks+=1
yes(h(OLD/'lane02.py')==h(R/'lane02.py')=='1cfc21dbf8d14c99ed757585447da16c029d49b845391b44a09996efaa84d24d')
raw=OLD.joinpath('observer.py').read_text()
for x,y in (
 ('df-fr-autonomous-lane03-observer-long-20261230-private','df-fr-autonomous-lane03-observer-long-r1r1-20261230-private'),
 ('39a60c42daccf4606331cea277ec0356a46481da141df4ebae6075da2540b61d','475995e88449be099e673044b5f8d21a276bf5d88e14308dea1ea04b6dd88107'),
 ('ONE_LANE03_READ_ONLY_LONG_AUTO_REFERENCE_PILOT','ONE_LANE03_READ_ONLY_LONG_AUTO_REFERENCE_WITNESS_WAIT_PILOT'),
 ('ONE_LANE02_READ_ONLY_LONG_AUTO_REFERENCE_PILOT','ONE_LANE02_READ_ONLY_LONG_AUTO_REFERENCE_WITNESS_WAIT_PILOT')):
 yes(raw.count(x)==1);raw=raw.replace(x,y)
yes(raw==R.joinpath('observer.py').read_text())
m=O.load();s=m.source_module()
yes(m.MAX_REFERENCE_BARS==240 and m.MAX_FRESH==191 and m.MAX_LATER==190 and m.MAX_POPULATION==16 and m.MAX_OBSERVATION_SECONDS==12060)
yes(m.MAX_PENDING_WITNESS_NS==10*10**9)
yes(s.snapshots.__globals__['pending_ticket'] is m.pending_ticket)
yes(s.snapshots.__globals__['MAX_PENDING_WITNESS_NS']==m.MAX_PENDING_WITNESS_NS)
yes(s.guard.__defaults__[-2:]==(s.service_witness,s.source_unheld))
yes(s.source_unheld.__defaults__==(s.LANE,)==(A.LANE,))
yes(s.source_binding.__module__=='lane02_adapter' and s.LANE==A.LANE and s.SERVICE==A.SERVICE)
yes(m.PINS[O.BASE]==O.BASE_PIN and m.PINS[O.LANE]==O.LANE_PIN)
yes(not (R/'authorization.json').exists() and not (R/'native-run-private').exists())
try:m.auth()
except ValueError as e:yes(str(e)=='ACTUAL_DISABLED')
else:raise AssertionError('actual enabled')
out={'status':'PASS_EXACT_LANE02_WITNESS_WAIT_SOURCE_DELTA_ONLY','checks':checks,'same_source_adapter':True,'same_budget':True,'pending_ticket_reused':True,'observer_activation':'DISABLED','source_reads':0,'new_ws':0,'new_get':0,'economic_values_output':0,'raw_market_values_output':0}
with (R/'technical.json').open('x') as f:json.dump(out,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
