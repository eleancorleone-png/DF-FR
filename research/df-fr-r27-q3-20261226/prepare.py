import pyarrow.parquet as pq, pathlib, json, hashlib,os,time
started=time.perf_counter_ns()
P=pathlib.Path(__file__).parent;p=P.parent/"private-sample.bin"
h=hashlib.sha256()
with p.open("rb") as r:
 for b in iter(lambda:r.read(1024*1024),b""):h.update(b)
assert h.hexdigest()=="e795ba56fd4166b5f351fabeaa4f5d357fcb800731c8f2c33d7d81d7e0f59f7d"
f=pq.ParquetFile(p)
cols=["received_time","event_time","transaction_time","symbol","event_type","first_update_id","final_update_id","prev_final_update_id","last_update_id","side","price","quantity"]
out=[];current=None;count=0;terminal=False
for batch in f.iter_batches(batch_size=4096,columns=cols):
 d=batch.to_pydict()
 for i in range(batch.num_rows):
  count+=1
  if count>1100000:raise ValueError("ROW_CAP")
  key=tuple(d[c][i] for c in cols[:9])
  if current!=key:
   if count-1>=1000000: terminal=True;break
   if len(out)>=10000:raise ValueError("GROUP_CAP")
   out.append({"header":dict(zip(cols[:9],key)),"levels":[]});current=key
  out[-1]["levels"].append([d[c][i] for c in cols[9:]])
 if terminal:break
assert terminal and sum(len(x["levels"]) for x in out)>=1000000
assert out[0]["header"]["event_type"]=="snapshot" and all(x["header"]["event_type"]=="update" for x in out[1:])
raw=json.dumps(out,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
dest=P/"private-prefix.json"
with open(dest,"xb",opener=lambda p,f:os.open(p,f,0o600)) as w:w.write(raw)
print(json.dumps({"status":"PREPARED_PRIVATE_PREFIX","exact_complete_groups":len(out),"rows":sum(len(x["levels"]) for x in out),"prefix_sha256":hashlib.sha256(raw).hexdigest(),"raw_exported":False,"preparation_ns":time.perf_counter_ns()-started},sort_keys=True))
