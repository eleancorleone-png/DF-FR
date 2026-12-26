import pathlib,json,hashlib,os,time,resource,sys
import pyarrow.parquet as pq
src,dest=map(pathlib.Path,sys.argv[1:3])
start=time.perf_counter()
h=hashlib.sha256()
with src.open("rb") as r:
 for b in iter(lambda:r.read(1024*1024),b""):h.update(b)
assert h.hexdigest()=="e795ba56fd4166b5f351fabeaa4f5d357fcb800731c8f2c33d7d81d7e0f59f7d"
cols=["received_time","event_time","transaction_time","symbol","event_type","first_update_id","final_update_id","prev_final_update_id","last_update_id","side","price","quantity"]
f=pq.ParquetFile(src);current=None;obj=None;count=groups=rows=max_group=0;terminal=False
arr=hashlib.sha256(b"[");line_hash=hashlib.sha256();times=[]
with open(dest,"xb",opener=lambda p,f:os.open(p,f,0o600)) as w:
 def flush(obj):
  global groups,rows,max_group
  assert obj and len(obj["levels"])>0
  assert obj["header"]["event_type"]==("snapshot" if not groups else "update")
  raw=json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
  if groups:arr.update(b",")
  arr.update(raw);w.write(raw+b"\n");line_hash.update(raw+b"\n");groups+=1;rows+=len(obj["levels"]);max_group=max(max_group,len(obj["levels"]))
  times.append(obj["header"]["received_time"])
 for batch in f.iter_batches(batch_size=4096,columns=cols):
  d=batch.to_pydict()
  for i in range(batch.num_rows):
   count+=1
   if count>1100000:raise ValueError("ROW_CAP")
   key=tuple(d[c][i] for c in cols[:9])
   if current!=key:
    if obj:flush(obj)
    if count-1>=1000000: terminal=True;break
    if groups>=10000:raise ValueError("GROUP_CAP")
    obj={"header":dict(zip(cols[:9],key)),"levels":[]};current=key
   obj["levels"].append([d[c][i] for c in cols[9:]])
  if terminal:break
 w.flush();os.fsync(w.fileno())
arr.update(b"]");assert terminal and groups==4855 and rows>=1000000
assert arr.hexdigest()=="49b0986f87650e3cac8e37a353565cc5094a7c396347a1809294bffd18b1f7e1"
assert all(a<=b for a,b in zip(times,times[1:]))
print(json.dumps({"scope":"private_group_stream_replay_input","complete_groups":groups,"rows":rows,"max_group_rows":max_group,"canonical_array_sha_exact":True,"ndjson_sha256":line_hash.hexdigest(),"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"elapsed_s":time.perf_counter()-start,"raw_exported":False},sort_keys=True))
