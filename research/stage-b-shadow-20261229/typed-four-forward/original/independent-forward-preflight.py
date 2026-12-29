import sys,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
import forward as F,consumer as C
R=Path(__file__).parent
l=json.loads((R/'lock.json').read_bytes())
assert all(C.h(R/f)==h for f,h in l['public_files'].items())
assert len(C.candidates())==4 and callable(C.kernel().step)
assert C.fixed_context(256).prec==256
assert not any((R/f).exists() for f in ('authorization.json','attempt-reservation.json','technical.json','decision-1.private.json'))
out=dict(status='HOLD_SOURCE_EPOCH_PERMANENT_AND_DEADLINE_GUARDS',public_import='PASS',native_candidates=4,actual_source_db_reads=0,market_requests=0,actual_execution=False)
(R/'independent-forward-preflight-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
