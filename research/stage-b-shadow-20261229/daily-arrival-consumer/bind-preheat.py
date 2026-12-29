"""Prepare next independent observation binding only. Does not consume market data."""
import consumer as C,json,time,hashlib
from pathlib import Path
P=Path.home()/'df-fr-daily-prototype-public-warmup-20261229-private'
R=Path(__file__).resolve().parent
t=C.read(P/'technical.json')
assert t['status']=='PASS_LOCAL_DAILY_PREHEAT_STATE_ONLY' and t['warmup_bars']==60 and t['state_ready'] is True and t['observed_count']==0 and t['economic_scoring'] is False
assert (P/'attempt-reservation.json').exists()
st=C.read(P/'warmup-state.private.json')
b=C.read(P/'binding.private.json')
assert all(st['binding'][k]==b[k] for k in ('source_id','symbol','timeframe_seconds'))
session=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
assert session
init=C.initial(st,session,time.monotonic_ns(),'ARRIVAL_REFERENCE_OBSERVATION')
C.store(R/'initial.private.json',init)
C.store(R/'binding-lock.private.json',{'scope':'PREPARED_ONLY_NO_OBSERVATION_AUTHORIZATION','origin_state_sha256':C.sha(P/'warmup-state.private.json'),'origin_binding_sha256':C.sha(P/'binding.private.json'),'prepared_state_sha256':C.sha(R/'initial.private.json'),'protocol_sha256':C.sha(R/'protocol.json'),'consumer_sha256':C.sha(R/'consumer.py'),'derived_core_sha256':C.sha(R/'daily-core.py'),'faber_sha256':C.sha(C.K)})
receipt={'status':'PASS_ACTUAL_WARMUP_BOUND_NO_OBSERVATIONS','warmup_bars':60,'state_ready':True,'observations':0,'reference_intervals':0,'new_get':0,'new_ws':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED','source_capture_authorized':False}
C.store(R/'binding-technical.json',receipt)
print(json.dumps(receipt,sort_keys=True))
