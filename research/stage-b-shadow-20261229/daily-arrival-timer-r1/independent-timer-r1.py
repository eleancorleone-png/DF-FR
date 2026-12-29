import importlib.util,sys,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
R=Path(__file__).parent;old=R.parent/'timer-candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(old/'lock.json')=='ba298477ff3ca56ff1c5657531f75326728f9e54bc604279300e2cfd4330675b'
assert not any((p/f).exists() for p in (old,R) for f in ('authorization.json','attempt-reservation.json','technical.json'))
l=json.loads((R/'lock.json').read_bytes());assert all(sha(R/f)==h for f,h in l['public_files'].items())
s=importlib.util.spec_from_file_location('daily_once',R/'daily-once.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
i={'session':'TEST','start_mono_ns':100}
m.receipt_guard(m.STOP-1,'TEST',i,200,201)
for args in [(m.STOP,'TEST',i,200,201),(m.START,'WRONG',i,200,201),(m.START,'TEST',i,100,201),(m.START,'TEST',i,202,201)]:
 try:m.receipt_guard(*args)
 except ValueError:pass
 else:raise AssertionError
out={'status':'PASS_RECEIPT_GUARD_DELTA_ONLY','additional_checks':8,'market_requests':0,'actual_install':False,'actual_authorization_present':False}
(R/'independent-timer-r1-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
