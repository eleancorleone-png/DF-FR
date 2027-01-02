import copy,runpy
from pathlib import Path
D=Path(__file__).resolve().parent
B=runpy.run_path(str(D/'host.py'));W=runpy.run_path(str(D/'window.py'))
from types import SimpleNamespace
W=SimpleNamespace(**W)
fact={'symbol':'FIXTUREUSDT','boot':'fixture','clock':'WSL_MONOTONIC_LOCAL_BOOT','generation':1,'segment':1,'event_ms':3000,'next_funding_ms':900000,'received_mono_ns':110,'witness_mono_ns':120}
keys=('mark_namespace','successor_namespace','successor_db_identity','successor_generation','successor_segment','successor_connected_ns','successor_segment_first_witness_ns','mark_generation','mark_segment','kline_epoch','mark_epoch','mark_identity_sha','kline_identity_sha','lineage_sha','mark_lineage_sha','mark_predecessor_identity_sha')
proof={k:'fixture' for k in keys};proof['successor_segment_first_witness_ns']=1
anchor=B['anchor_from'](fact,proof,W)
rows=[(1,3000,1,1,110,120,900000,1),(2,6000,1,1,130,140,900000,1),(3,9000,1,1,150,160,900000,1)]
latest=dict(fact,event_ms=12000,received_mono_ns=170,witness_mono_ns=180)
m=B['checked_rows'](rows,latest,proof,anchor,10000,190)
assert m['event_ms']==9000 and m['witness_ns']==160 and m['boundary_ms']==900000
# Later resolver metadata cannot be included in input rows, and is never marker payload.
for k in ('gap','postcut','future','boundary','segment','stale','pre_event','anchor'):
 z=list(rows);event=10000;cut=190
 if k=='gap':z[1]=(3,*z[1][1:])
 if k=='postcut':cut=150
 if k=='future':event=8000
 if k=='boundary':z[2]=(*z[2][:6],800000,1)
 if k=='segment':z[2]=(*z[2][:3],2,*z[2][4:])
 if k=='stale':event=17000
 if k=='pre_event':z[1]=(*z[1][:-1],0)
 if k=='anchor':z=z[1:]
 try:B['checked_rows'](z,latest,proof,anchor,event,cut)
 except ValueError:pass
 else:raise AssertionError(k)
plan=W.plan(anchor,'fixture',60000,420000,200,'B_INTRADAY_LEVERAGE')
assert plan['flat_lock_open_ms']==360000 and plan['final_settle_open_ms']==420000
try:W.plan(dict(anchor,boundary_ms=500000),'fixture',60000,420000,200,'B_INTRADAY_LEVERAGE')
except ValueError:pass
else:raise AssertionError('boundary crossing')

def reject(f):
 try:f()
 except ValueError:return
 raise AssertionError('unexpected accept')
assert m['strict_event_cadence'] is True and m['over3_lt6_pairs']==0 and m['observed_pairs']==2
j=[rows[0],(2,6500,1,1,130,140,900000,1),(3,9500,1,1,150,160,900000,1)]
mj=B['checked_rows'](j,latest,proof,anchor,10000,190)
assert mj['strict_event_cadence'] is False and mj['over3_lt6_pairs']==1 and mj['observed_pairs']==2 and mj['schedule_observed_constant'] is True and 'schedule_constant_contiguous' not in mj
# Original exact B predicate separately rejects the same observed jitter.
S=runpy.run_path(str(Path.home()/'df-fr-um-shared-b-intraday-20270102-source-only-r2/host.py'))
SW=SimpleNamespace(**runpy.run_path(str(Path.home()/'df-fr-um-windowed-cultivation-20270102-source-only-r1/window.py')))
strict_anchor=S['anchor_from'](fact,proof,SW)
reject(lambda:S['checked_rows'](j,latest,proof,strict_anchor,10000,190))
for gap in (6000,6001,9000):
 a=[rows[0],(2,3000+gap,1,1,130,140,900000,1)]
 reject(lambda:B['checked_rows'](a,latest,proof,anchor,3000+gap,190))
reject(lambda:B['checked_rows'](rows,latest,proof,anchor,15000,190)) # exactly 6s endpoint gap
reject(lambda:W.mark_ok(dict(mj,strict_event_cadence=True)))
reject(lambda:W.mark_ok(dict(mj,over3_lt6_pairs=3)))
reject(lambda:W.mark_ok(dict(mj,local_sequence_contiguous=False)))
e={'session_id':'s','record_index':1,'received_mono_ns':220,'open_ms':60000,'event_ms':119999,'open':'1','close':'1'}
wit={'symbol':'FIXTUREUSDT','boot':'fixture','clock':'WSL_MONOTONIC_LOCAL_BOOT','source_scope':'fixture','session_id':'s','record_index':1,'witness_ns':230}
marker=dict(mj,event_ms=119000,witness_ns=235,coverage_start_ms=anchor['event_ms'])
out=W.phase(plan,None,e,wit,marker,240)
assert out['strict_3s_counterfactual_gate']=='HOLD_MARK_WINDOW_GAP_OR_CLOCK' and out['complete_mark_path']=='UNKNOWN_NOT_PROVED' and out['net'] is None and out['regular_funding_boundary_status']=='NOT_CROSSED_OBSERVED_SCHEDULE_ONLY_NOT_COMPLETE_PATH'
marker2=dict(marker,strict_event_cadence=True,over3_lt6_pairs=0)
assert W.phase(plan,None,e,wit,marker2,240)['strict_3s_counterfactual_gate']=='PASS'
reject(lambda:W.phase(plan,None,e,wit,dict(marker,event_ms=e['event_ms']-6000),240))
assert B['actual']()==78
print('PASS original 11 plus observed schedule strict-vs-jitter, hard ge6s, endpoint, schema and no-path/no-net controls; actual requests=0')

