"""Read back completed synthetic long DB; preserve terminal test harness error."""
import json,os,statistics,time
from pathlib import Path
import observer as O
os.umask(0o077)
R=Path(__file__).resolve().parent;D=R/'long-controls';db=D/'synthetic-long.sqlite';C=O.build_consumer(False);F=O.source_module();N=O.MAX_REFERENCE_BARS
q=O.connect(db,'ro')
try:
 z=q.execute('SELECT i,source_receive,source_witness,witness,witness_done,length(state),receipt FROM commits ORDER BY i').fetchall()
 st=json.loads(q.execute('SELECT state FROM commits ORDER BY i DESC LIMIT 1').fetchone()[0]);integrity=q.execute('PRAGMA integrity_check').fetchone()==('ok',)
finally:q.close()
assert integrity and len(z)==O.MAX_FRESH and all(rx<sw<w<wd for _,rx,sw,w,wd,_,_ in z) and all(x[4]<y[1] for x,y in zip(z,z[1:]))
paired=C.paired.technical(st['paired']);assert paired['closed_decisions']==O.MAX_LATER-1 and paired['pending']==2
assert len(st['rows'])==N and len(st['population'])<=O.MAX_POPULATION and any(x['parent'] for x in st['population'].values())
fixture=C.r3.fixture(3031,N+3)
before=O.previous(db);last_event=st['rows'][-1]
def fresh(i):
 v=fixture[i];a=time.monotonic_ns();b=time.monotonic_ns()
 return {'event':{'source':st['source'],'session_id':st['session'],'record_index':i,'received_mono_ns':a,'open_ms':last_event['close_ms']+(i-N-1)*60000,'event_ms':last_event['close_ms']+(i-N)*60000,'open':str(v['open']),'high':str(v['high']),'low':str(v['low']),'close':str(v['close']),'base_qty':str(v['base_qty'])},'source_index':before[1]+i-N,'seq':before[4]+i-N,'witness':b if b>a else time.monotonic_ns()}
try:O.advance_next(C,db,fresh(N+1))
except ValueError as e: assert str(e)=='SEGMENT_OR_BOUND'
else:raise AssertionError('MAX_BAR_CAP')
try:O.advance_next(C,db,fresh(N+2))
except ValueError as e: assert str(e)=='SOURCE_NEXT_OR_LATE_DECISION'
else:raise AssertionError('GAP')
assert O.previous(db)==before
receipts=[json.loads(x[-1]) for x in z];attempts=[p for r in receipts for p in r['decision']['proposal_attempts']]
accepted=[x for x in attempts if x['accepted']]
popfull=accepted[O.MAX_POPULATION-1]['origin'] if len(accepted)==O.MAX_POPULATION else None
elapsed=[(x[4]-x[1])/1e6 for x in z]
result={'status':'PASS_LONG_MINUTE_OBSERVER_SYNTHETIC_RESOURCE_LIMIT_READBACK','preheat_rows':49,'fresh_decisions':len(z),'closed_reference_intervals':paired['closed_decisions'],'all_arm_paired_prefix':paired['all_arm_paired_prefix'],'paired_arms':paired['arm_count'],'pending_unscored':paired['pending'],'accepted_candidates':len(st['population']),'parent_derived':sum(x['parent'] is not None for x in st['population'].values()),'candidate_feedback':len(st['feedback']),'proposal_attempts':len(attempts),'accepted_proposals':len(accepted),'population_full_at_local_row':popfull,'max_state_bytes':max(x[5] for x in z),'native_db_bytes':db.stat().st_size,'peak_rss':'NOT_CAPTURED_HARNESS_TERMINAL_INDEX_ERROR','sum_observed_receive_to_fsync_sec':round(sum(elapsed)/1000,3),'max_receive_to_fsync_ms':round(max(elapsed),3),'median_receive_to_fsync_ms':round(statistics.median(elapsed),3),'p95_receive_to_fsync_ms':round(statistics.quantiles(elapsed,n=20)[-1],3),'cap_and_gap_reject_without_recompute':True,'initial_controls_terminal':'INDEX_ERROR_IN_TEST_GAP_FIXTURE_AFTER_ALL_191_COMMITS','actual_source_reads':0,'real_orders':0,'new_get':0,'new_ws':0}
F.store(D,'technical-readback.json',result);print(json.dumps(result,sort_keys=True))
