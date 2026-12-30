"""Thin source-only wrapper around pinned long-window observer, lane02."""
import hashlib,importlib.util,sys,types,os,json
from pathlib import Path
R=Path(__file__).resolve().parent
BASE=Path.home()/'df-fr-autonomous-lane03-observer-long-r1r1-20261230-private/observer.py'
BASE_PIN='475995e88449be099e673044b5f8d21a276bf5d88e14308dea1ea04b6dd88107'
LANE=R/'lane02.py'
LANE_PIN='1cfc21dbf8d14c99ed757585447da16c029d49b845391b44a09996efaa84d24d'
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def need(v,m):
 if not v:raise ValueError(m)
def once(raw,a,b):
 need(raw.count(a)==1,'EXACT_LABEL_ANCHOR')
 return raw.replace(a,b,1)
def load():
 need(BASE.is_file() and not BASE.is_symlink() and h(BASE)==BASE_PIN,'LONG_BASE_PIN')
 need(LANE.is_file() and not LANE.is_symlink() and h(LANE)==LANE_PIN,'ADAPTER_PIN')
 raw=BASE.read_text()
 # Only three evidence labels; no algorithm/cadence/budget edits.
 for a,b in (
 ('ONE_LANE03_READ_ONLY_LONG_AUTO_REFERENCE_WITNESS_WAIT_PILOT','ONE_LANE02_READ_ONLY_LONG_AUTO_REFERENCE_WITNESS_WAIT_PILOT'),
 ('PASS_LANE03_LONG_AUTONOMOUS_REFERENCE_PILOT','PASS_LANE02_LONG_AUTONOMOUS_REFERENCE_PILOT'),
 ('HOLD_LANE03_LONG_AUTONOMOUS_REFERENCE_PILOT_NO_RETRY','HOLD_LANE02_LONG_AUTONOMOUS_REFERENCE_PILOT_NO_RETRY')):
  raw=once(raw,a,b)
 m=types.ModuleType('pinned_long_observer_lane02');m.__file__=__file__
 exec(compile(raw,str(BASE),'exec'),m.__dict__)
 need(m.R==R and m.MAX_REFERENCE_BARS==240 and m.MAX_POPULATION==16 and m.MAX_OBSERVATION_SECONDS==12060,'COHORT_BUDGET')
 sp=importlib.util.spec_from_file_location('lane02_adapter',LANE);a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
 old=m.source_module
 m.source_module=lambda:a.retarget(old())
 m.PINS={**m.PINS,BASE:BASE_PIN,LANE:LANE_PIN}
 return m
if __name__=='__main__':
 os.umask(0o077)
 try:
  m=load()
  if sys.argv[1:]==['--preflight']:
   m.build_consumer(True);m.source_module()
   print(json.dumps({'status':'PASS_PINNED_LANE02_LONG_OBSERVER_STATIC_PREFLIGHT','source_reads':0,'new_ws':0,'new_get':0,'real_orders':0}))
  else:
   need(sys.argv[1:]==['actual'],'MODE');m.actual()
 except Exception:
  print('HOLD_LANE02_LONG_OBSERVER_PREFLIGHT_NO_REQUEST');raise SystemExit(1) from None
