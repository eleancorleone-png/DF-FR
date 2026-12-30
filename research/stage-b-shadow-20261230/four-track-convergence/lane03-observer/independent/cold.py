import sys,json,sqlite3,math
from pathlib import Path
sys.path.insert(0,'/home/northstarlab/df-fr-autonomous-lane03-observer-r2r1-20261230-private');import observer as O
ck=0
def need(x):
 global ck
 assert x
 ck+=1
stage='pins'
try:
 need(O.h(O.R/'observer.py')=='d43efa95864ef5fb758441f32b0224d886316717ba082b3d2e07f763fd44bb69')
 need(O.h(O.R/'controls-r1.py')=='be6c60bf87ddfc20be8968d516deccd0d9cf053dbb9e03d91c520f147da382ca')
 need(O.h(O.R/'marker-controls-r1'/'technical.json')=='da90dedcdfc9dfcc40e7783c9767e2ef7ab3e0f615c110fb4fb1b0543fb112fe')
 need(not (O.R/'authorization.json').exists() and not (O.R/'native-run-private').exists())
 module=O.build_consumer(True);src=O.source_module()
 stage='synthetic_marker'
 D=O.R/'marker-controls-r1';marker=src.read(D/'preheat-marker.private.json');arm=src.read(D/'preheat-armed.private.json')
 need(marker['scope']=='EXPOSED_PREHEAT_ONLY_NO_DECISIONS' and len(marker['rows'])==49)
 need(all(x['received']<x['witness']<=marker['startup_cut'] for x in marker['rows']))
 need(all(a['index']+1==b['index'] and a['seq']<b['seq'] and a['witness']<b['received'] for a,b in zip(marker['rows'],marker['rows'][1:])))
 need(marker['rows'][-1]['index']+1==marker['cursor']['next_source_index'])
 row=O.previous(D/'synthetic.sqlite');state=json.loads(row[5]);receipt=json.loads(row[6]);auth=state['preheat_authority']
 need(auth==receipt['preheat_authority'])
 need(auth['startup_cut']==marker['startup_cut'] and auth['armed_mono_ns']==arm['armed_mono_ns'] and auth['marker_sha256']==arm['marker_sha256']==O.h(D/'preheat-marker.private.json') and auth['arm_sha256']==O.h(D/'preheat-armed.private.json'))
 need(auth['startup_cut']<auth['armed_mono_ns']<auth['durable_arm_completion_mono_ns']<row[2]<row[3]<row[-2]<row[-1])
 need(row[0]==50 and row[1]==marker['cursor']['next_source_index'] and len(state['rows'])==50 and not state['feedback'] and receipt['settlement'] is None)
 stage='prior_full_synthetic'
 P=O.R.parent/'df-fr-autonomous-lane03-observer-r2-20261230-private'/'synthetic-controls'/'reference.sqlite'
 with sqlite3.connect(P.as_uri()+'?mode=ro',uri=True) as db:
  rows=db.execute('SELECT i,source_index,source_receive,source_witness,source_seq,state,receipt,witness,witness_done FROM commits ORDER BY i').fetchall()
  need(db.execute('PRAGMA integrity_check').fetchone()==('ok',))
 need(len(rows)==13 and all(x[2]<x[3]<x[7]<x[8] for x in rows))
 need(all(a[0]+1==b[0] and a[1]+1==b[1] and a[4]<b[4] and a[8]<b[2] for a,b in zip(rows,rows[1:])))
 decisions=0;settles=0
 for x in rows:
  r=json.loads(x[6]);need(r['decision'] is not None and r['decision']['lock']['origin']==x[0]);decisions+=1
  if r['settlement']:
   z=r['settlement'];need(z['origin']==x[0]-2 and z['reference_start']==x[0]-1 and z['reference_end']==x[0] and z['paired']['all_paired']);settles+=1
 need(decisions==13 and settles==11 and len(json.loads(rows[-1][5])['paired']['pending'])==2)
 stage='actual_source_metadata_only'
 b=src.source_binding();ep=src.service_witness();src.guard(ep,__import__('time').monotonic_ns()+5*10**9)
 with sqlite3.connect((src.LANE/'live.sqlite').resolve().as_uri()+'?mode=ro',uri=True,timeout=3) as db:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  need(db.execute('SELECT scope,source FROM meta WHERE singleton=1').fetchone()==(b['scope'],b['source']))
  need(db.execute("SELECT count(*) FROM sessions WHERE state='ACTIVE'").fetchone()==(1,))
  need(db.execute("SELECT count(*) FROM segments WHERE state='ACTIVE'").fetchone()==(1,))
  n=db.execute("SELECT last_index FROM segments WHERE state='ACTIVE'").fetchone()[0];need(n>=50)
  need(not db.execute("SELECT 1 FROM sessions WHERE state='HOLD' LIMIT 1").fetchone() and not db.execute("SELECT 1 FROM segments WHERE state='HOLD' LIMIT 1").fetchone())
  need(db.execute('SELECT count(*) FROM observations WHERE generation=(SELECT generation FROM sessions WHERE state=\'ACTIVE\') AND witness_mono IS NULL').fetchone()==(0,))
 src.guard(ep,__import__('time').monotonic_ns()+5*10**9)
 print('GO_OBSERVER_R2R1_LOCAL_GUARDED_CANDIDATE',ck,'PINS',3,'SYNTHETIC_DURABLE_MARKER_ROWS',49,'SYNTHETIC_LOCKS',decisions,'SYNTHETIC_SETTLEMENTS',settles,'ACTUAL_SOURCE_ACTIVE_SEGMENT_IMMATURE',False,'ACTUAL_SOURCE_DATA_VALUES_READ',0,'NEW_REQUESTS',0,'AUTH_ABSENT',True)
except Exception as e:print('HOLD_STAGE',stage,'TYPE',type(e).__name__);sys.exit(1)

