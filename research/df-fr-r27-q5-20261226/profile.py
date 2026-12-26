"""Deterministic coverage/capacity qualification, no raw record export."""
import argparse, datetime as dt, hashlib, json, pathlib, statistics
import numpy as np
import pyarrow.parquet as pq
import pyarrow.compute as pc
from collections import Counter
FIXTURES=[
("BTCUSDT","2026-09-02T12:00:00Z",22211171,"6b7259ac1f0f015b3f372a14c2b7e3d8912aaf8cb10db84bfc33369b03805eed"),
("BTCUSDT","2026-12-04T23:00:00Z",122942035,"e795ba56fd4166b5f351fabeaa4f5d357fcb800731c8f2c33d7d81d7e0f59f7d"),
("ETHUSDT","2026-12-04T23:00:00Z",116336953,"70842096f6fadb73b4eba4014b80e1575ae4382a5bb88641ab42521730825d19")]
NS=60_000_000_000; MS=60_000
def verify(path,size,sha):
    if path.stat().st_size!=size:raise ValueError("SIZE_MISMATCH")
    with path.open("rb") as f: h=hashlib.file_digest(f,"sha256").hexdigest()
    if h!=sha:raise ValueError("HASH_MISMATCH")
def summarize_counts(counts):
    return {"minutes_with_updates":int(np.count_nonzero(counts)),"min_rows":int(min(counts)),"median_rows":float(statistics.median(map(int,counts))),"max_rows":int(max(counts))}
def profile(path,fixture):
    sym,start,size,sha=fixture;verify(path,size,sha)
    start_s=int(dt.datetime.fromisoformat(start.replace("Z","+00:00")).timestamp())
    f=pq.ParquetFile(path);received=np.zeros(60,dtype=np.int64);event=received.copy()
    out=Counter(); prev=None
    for b in f.iter_batches(batch_size=131072,columns=["received_time","event_time","event_type","symbol"]):
        if not pc.all(pc.equal(b["symbol"],sym)).as_py():raise ValueError("SYMBOL")
        et=b["event_type"];valid=pc.equal(et,"update").to_numpy(zero_copy_only=False)
        if et.null_count:raise ValueError("EVENT_TYPE_NULL")
        out["rows"]+=len(valid);out["update_rows"]+=int(valid.sum());out["snapshot_rows"]+=int(pc.sum(pc.cast(pc.equal(et,"snapshot"),"int64")).as_py())
        for field,unit,base,counts in [("received_time",NS,start_s*1_000_000_000,received),("event_time",MS,start_s*1000,event)]:
            col=b[field];nonnull=pc.is_valid(col).to_numpy(zero_copy_only=False)
            x=pc.fill_null(col,0).to_numpy(zero_copy_only=False)[valid&nonnull]
            m=(x-base)//unit; inside=(m>=0)&(m<60)
            counts+=np.bincount(m[inside],minlength=60)
            out[field+"_null"]+=int((valid&~nonnull).sum())
            out[field+"_out_of_hour"]+=int((~inside).sum())
            if field=="received_time" and len(x):
                out["received_regressions"]+=int((x[1:]<x[:-1]).sum())+int(prev is not None and x[0]<prev)
                prev=x[-1]
    if out["rows"]!=f.metadata.num_rows or out["update_rows"]+out["snapshot_rows"]!=out["rows"]:raise ValueError("ROW_COUNT")
    for field,counts in [("received_time",received),("event_time",event)]:
        if int(counts.sum())+out[field+"_out_of_hour"]+out[field+"_null"]!=out["update_rows"]:raise ValueError("CONSERVATION")
    return {"symbol":sym,"advertised_hour":start,"sha256":sha,"bytes":size,"counts":dict(out),"received":summarize_counts(received),"exchange_event":summarize_counts(event),"row_groups":f.metadata.num_row_groups}
def main():
    p=argparse.ArgumentParser();p.add_argument("paths",nargs=3,type=pathlib.Path);a=p.parse_args()
    results=[profile(path,fixture) for path,fixture in zip(a.paths,FIXTURES)]
    print(json.dumps({"status":"SCOPED_OBSERVED_SAMPLE_STORAGE_PROFILE","samples":results,"raw_total_bytes":sum(r["bytes"] for r in results),"number_of_sample_hours":len(results),"new_downloads":0,"annual_coverage":"UNKNOWN","raw_data_exported":False},sort_keys=True,indent=2))
if __name__=="__main__":main()
