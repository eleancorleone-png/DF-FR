import os,sys,json,time,hashlib
from pathlib import Path
import bridge,source_verifier,dual,prepare
import checkpoint as cp
R=Path(__file__).resolve().parent
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def save(p,obj):
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(canon(obj));f.flush();os.fsync(f.fileno())
 d=os.open(p.parent,os.O_DIRECTORY)
 try:os.fsync(d)
 finally:os.close(d)
def clocks():return time.time_ns()//1000000,time.monotonic_ns()
def later(w):
 while True:
  q=clocks()
  if q[0]>w[0] and q[1]>w[1]:return q
  time.sleep(.001)
def fixture():
 b=cp.bundle();_,rows=cp.fixture(b)
 binding={"source_id":"SYNTHETIC_NATIVE_DYNAMIC","venue":"SYNTHETIC","instrument":"DYNAMIC.DAILY","product":"SPOT","timeframe_seconds":86400,"base_unit":"base_qty","boot_id":"SYNTHETIC_LOCAL_BOOT","source_epoch":"SYNTHETIC_LOCAL_EPOCH","clock_state":"ARTIFICIAL_ARRIVAL_ONLY","source_lock_sha256":"a"*64}
 common={"index","open_ms","end_exclusive_ms","closed","ohlc","base_qty"}
 # Artificial rows, real local disk witness for receipt processing; no market proof.
 rx=clocks();save(R/'history-fixture-raw.json',[{k:r[k] for k in common} for r in rows[:63]]);co=later(rx)
 h={"schema":"HISTORY_SINGLE_BATCH_WARMUP_ONLY",**{k:binding[k] for k in ("source_id","venue","instrument","product","timeframe_seconds","base_unit","boot_id","source_epoch")},"source_batch_id":"SYNTHETIC_BATCH","source_batch_sha256":hashlib.sha256((R/'history-fixture-raw.json').read_bytes()).hexdigest(),"received_wall_ms":rx[0],"commit_wall_ms":co[0],"received_mono_ns":rx[1],"commit_mono_ns":co[1],"rows":[{k:r[k] for k in common} for r in rows[:63]]}
 binding['history_batch_sha256']=dual.dig(h)
 rx=later(co);r={k:rows[63][k] for k in common};save(R/'live-fixture-raw.json',r);co=later(rx)
 r.update({k:binding[k] for k in ("source_id","boot_id","source_epoch")});r.update(received_wall_ms=rx[0],received_mono_ns=rx[1],commit_wall_ms=co[0],commit_mono_ns=co[1])
 receipt={"schema":dual.SCHEMA,"binding":binding,"history":h,"live":[r]};save(R/'synthetic-receipt.json',receipt)
 return receipt
if __name__=='__main__':
 receipt=fixture();print(json.dumps({'status':'SYNTHETIC_LOCAL_RECEIPT_FIXED','receipt_sha256':dual.dig(receipt)}))
