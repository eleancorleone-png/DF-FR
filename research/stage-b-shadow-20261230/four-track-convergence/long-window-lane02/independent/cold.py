"""Independent lane02 source-only adapter cold review. Metadata/status only."""
import sys,importlib.util,sqlite3,time,types
from pathlib import Path
R=Path.home()/'df-fr-shadow-lane02-adapter-20261230-private';sys.path.insert(0,str(R))
import observer as W
checks=0
def ck(x):
 global checks
 assert x;checks+=1
stage='pins'
try:
 for p,h in [(R/'lane02.py','1cfc21dbf8d14c99ed757585447da16c029d49b845391b44a09996efaa84d24d'),(R/'observer.py','02dc148670b9886deedc834bdd1dc5b3730563eb4a4b66406195fa1cc1659c31'),(R/'controls.py','36de6320364d61e0ed4c1cc908de57a81922e327711ce8e4b360ffe7e3929833'),(R/'technical.json','af2f302cbbee0f501c150d99e08fc05645f1574304e86692e90c1c6e3405e651')]:ck(W.h(p)==h)
 ck(not (R/'authorization.json').exists() and not (R/'native-run-private').exists())
 m=W.load();parent=types.ModuleType('parent_pinned');parent.__file__=str(W.BASE);exec(compile(W.BASE.read_bytes(),str(W.BASE),'exec'),parent.__dict__)
 ck(W.h(W.BASE)=='39a60c42daccf4606331cea277ec0356a46481da141df4ebae6075da2540b61d')
 ck(m.actual.__code__.co_code==parent.actual.__code__.co_code)
 ck(all(getattr(m,k).__code__.co_code==getattr(parent,k).__code__.co_code and getattr(m,k).__code__.co_consts==getattr(parent,k).__code__.co_consts for k in ('build_consumer','prepare_preheat','durable_preheat','fresh_bootstrap','persist','warmup','advance_next','check_source_step')))
 ck((m.MAX_REFERENCE_BARS,m.MAX_FRESH,m.MAX_LATER,m.MAX_POPULATION,m.MAX_OBSERVATION_SECONDS)==(240,191,190,16,12060))
 stage='capture_and_identity'
 a=m.source_module();other=parent.source_module()
 ck(a.LANE!=other.LANE and a.SERVICE!=other.SERVICE and a.source_unheld.__defaults__==(a.LANE,) and a.guard.__defaults__[-2:]==(a.service_witness,a.source_unheld))
 ck(all(getattr(a,k).__globals__ is a.snapshots.__globals__ for k in ('source_unheld','service_witness','guard','check_row','active_segment_matches')))
 ck(other.source_unheld.__defaults__==(other.LANE,) and other.guard.__defaults__[-2:]==(other.service_witness,other.source_unheld))
 c=m.build_consumer(True);base_c=parent.build_consumer(True)
 ck(c.COST==base_c.COST and c.MAX_BARS==base_c.MAX_BARS==240 and c.MAX_POP==base_c.MAX_POP==16 and c.START==base_c.START==50 and c.SCOPE==base_c.SCOPE)
 b=a.source_binding();b0=other.source_binding()
 ck(b['source']!=b0['source'] and b['identity']['base_asset']!=b0['identity']['base_asset'] and b['identity']['base_asset'] not in ('BTC','ETH','SOL'))
 ck(b['interval_seconds']==b0['interval_seconds']==60 and b['fees']==b0['fees']==['0','1/400'])
 ep=a.service_witness();a.guard(ep,time.monotonic_ns()+5*10**9)
 other_ep=other.service_witness();other.guard(other_ep,time.monotonic_ns()+5*10**9)
 ck(ep['pid']!=other_ep['pid'] and ep['invocation']!=other_ep['invocation'] and ep['boot']==other_ep['boot'])
 stage='source_metadata_only'
 with sqlite3.connect((a.LANE/'live.sqlite').resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  ck(db.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone()==(b['scope'],b['source']))
  ck(db.execute('PRAGMA user_version').fetchone()==(1,))
  ck(db.execute('PRAGMA application_id').fetchone()==(0x4446524a,))
  ck(not db.execute("SELECT 1 FROM sessions WHERE state='HOLD' LIMIT 1").fetchone() and not db.execute("SELECT 1 FROM segments WHERE state='HOLD' LIMIT 1").fetchone())
  ck(db.execute("SELECT count(*) FROM sessions WHERE state='ACTIVE'").fetchone()==(1,))
  ck(db.execute("SELECT count(*) FROM segments WHERE state='ACTIVE'").fetchone()==(1,))
  g,s,last=db.execute("SELECT generation,segment,last_index FROM segments WHERE state='ACTIVE'").fetchone()
  ck(last>=50 and db.execute('SELECT count(*),min(record_index),max(record_index) FROM observations WHERE generation=? AND segment=?',(g,s)).fetchone()==(last,1,last))
  count=db.execute('SELECT count(*) FROM observations WHERE generation=? AND segment=? AND witness_mono IS NOT NULL AND witness_mono>received_mono',(g,s)).fetchone()[0]
  ck(count==last)
 a.guard(ep,time.monotonic_ns()+5*10**9);other.guard(other_ep,time.monotonic_ns()+5*10**9)
 print({'status':'GO_LANE02_DISTINCT_SOURCE_LONG_CANDIDATE_LOCAL_ONLY','checks':checks,'active_current_segment_witnesses':count,'same_cadence_seconds':60,'same_cost_risk_policy':True,'observation_budget':191,'max_population':16,'authorization_absent':True,'source_value_reads':0,'new_requests':0,'economics_output':0,'formal_qualification':'NOT_EVALUATED'})
except Exception as e:print('HOLD_STAGE',stage,'TYPE',type(e).__name__,'CHECKS',checks);sys.exit(1)

