"""Independent narrow future witness-wait diagnostic review; synthetic fixture only."""
import sys,time,sqlite3,types,hashlib,copy,ast
from pathlib import Path
R=Path.home()/'df-fr-autonomous-lane03-observer-long-r1-20261230-private';sys.path.insert(0,str(R));import observer as O
N=0
def ck(x):
 global N
 assert x;N+=1
def refuse(fn,reason):
 global N
 try:fn()
 except ValueError as e:assert str(e)==reason;N+=1
 else:raise AssertionError('EXPECTED_REFUSAL')
stage='pins'
try:
 for p,h in [(R/'observer.py','bf1b16970ae7e267e8b226dd322661661160ba35c18cf335702361406e3a51ed'),(R/'controls.py','867959df61c58982835da731960596284c35b4d36afd6d652077ecc19d387257'),(R/'witness-race-controls'/'technical.json','1df168ff21404edd9e25c008b1e94707896b2e394ac948549c37e6fc1848a357')]:ck(O.h(p)==h)
 ck(not (R/'authorization.json').exists() and not (R/'native-run-private').exists())
 P=R.parent/'df-fr-autonomous-lane03-observer-long-20261230-private'/'observer.py'
 ck(O.h(P)=='39a60c42daccf4606331cea277ec0356a46481da141df4ebae6075da2540b61d')
 parent=types.ModuleType('pinned_parent');parent.__file__=str(P);exec(compile(P.read_bytes(),str(P),'exec'),parent.__dict__)
 nodes=lambda p:{n.name:ast.dump(n,include_attributes=False) for n in ast.parse(p.read_text()).body if isinstance(n,ast.FunctionDef)}
 a0,a1=nodes(P),nodes(R/'observer.py')
 ck(all(a0[k]==a1[k] for k in ('build_consumer','durable_preheat','fresh_bootstrap','persist','warmup','advance_next','check_source_step')))
 ck((O.MAX_REFERENCE_BARS,O.MAX_FRESH,O.MAX_LATER,O.MAX_POPULATION,O.MAX_OBSERVATION_SECONDS)==(240,191,190,16,12060))
 ck(O.MAX_PENDING_WITNESS_NS==10_000_000_000)
 source=O.source_module()
 writer=source.BASE/'journal.py'
 ck(O.h(writer)=='0480500ca1190c976b0e72642b1afaf8bca41170059ba1e9d91793211d2465bc')
 raw=writer.read_text()
 ck(raw.count('UPDATE observations SET witness_mono=? WHERE seq=? AND generation=? AND witness_mono IS NULL')==1 and raw.index('INSERT INTO observations(')<raw.index('db.commit();committed=True')<raw.index('UPDATE observations SET witness_mono=?'))
 stage='fixture_metadata_and_terminal'
 p=R/'witness-race-controls'/'fixture.sqlite'
 with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as db:
  ck(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)])
  rows=db.execute('SELECT seq,open_ms,event_ms,generation,segment,record_index,received_mono,witness_mono FROM observations ORDER BY seq').fetchall()
  ck(len(rows)==2 and all(x[-2]<x[-1] for x in rows))
  ck(db.execute('SELECT state FROM sessions').fetchall()==[('CLOSED',)])
 tech=source.read(R/'witness-race-controls'/'technical.json')
 ck(tech['checks']==13 and tech['status']=='PASS_NARROW_SYNTHETIC_SQLITE_WITNESS_RACE' and tech['actual_source_reads']==tech['new_ws']==tech['new_get']==tech['real_orders']==0 and tech['previous_actual_hold_trigger']=='UNKNOWN_NOT_RECORDED')
 stage='independent_pending_boundaries'
 seq,o,e,g,s,j,rx,w=rows[1];prior=rows[0]
 start={'generation':g,'segment':s,'offset':0,'rows':[{'source_index':prior[5],'seq':prior[0],'event':{'open_ms':prior[1],'event_ms':prior[2]},'witness':prior[7]}],'next_source_index':j}
 pending=(seq,o,e,g,s,j,rx,None);after=prior[7];cut=rx
 mock_clock=O.time.monotonic_ns
 try:
  O.time.monotonic_ns=lambda:rx+O.MAX_PENDING_WITNESS_NS
  a=O.pending_ticket([pending],g,s,j,j,start,after,cut);ck(set(a)=={'pending_witness'})
  O.time.monotonic_ns=lambda:rx+O.MAX_PENDING_WITNESS_NS+1
  refuse(lambda:O.pending_ticket([pending],g,s,j,j,start,after,cut),'SOURCE_WITNESS_PENDING_TIMEOUT_HOLD')
  O.time.monotonic_ns=lambda:rx-1
  refuse(lambda:O.pending_ticket([pending],g,s,j,j,start,after,cut),'SOURCE_WITNESS_PENDING_TIMEOUT_HOLD')
  O.time.monotonic_ns=lambda:rx+1
  refuse(lambda:O.pending_ticket([pending],g,s,j,j,start,rx,cut),'PENDING_LATE_DECISION')
  refuse(lambda:O.pending_ticket([pending],g,s,j+1,j,start,after,cut),'PENDING_NOT_EXACT_NEXT_TAIL')
  refuse(lambda:O.pending_ticket([pending,pending],g,s,j,j,start,after,cut),'MULTIPLE_OR_PRIOR_WITNESS_HOLD')
  refuse(lambda:O.pending_ticket([rows[1]],g,s,j,j,start,after,cut),'SOURCE_WITNESS_AFTER_CUT_HOLD')
  wrong=list(pending);wrong[1]+=60000
  refuse(lambda:O.pending_ticket([tuple(wrong)],g,s,j,j,start,after,cut),'PENDING_SOURCE_GAP_OR_ORDER')
 finally:O.time.monotonic_ns=mock_clock
 ck(O.causal_category(ValueError('private path and value'))=='UNKNOWN_EXCEPTION_HOLD')
 ck(O.causal_category(ValueError('PENDING_LATE_DECISION'))=='PENDING_LATE_DECISION')
 print({'status':'PASS_NARROW_WITNESS_WAIT_ENGINEERING_ONLY','checks':N,'synthetic_rows':2,'author_controls':13,'new_requests':0,'actual_source_values_read':0,'historical_trigger':'UNKNOWN_NOT_RECORDED','activation':'NOT_RUN','qualification':'NOT_EVALUATED'})
except Exception as e:print('HOLD_STAGE',stage,'TYPE',type(e).__name__,'CHECKS',N);sys.exit(1)

