"""Second aggregate computation using Arrow group-by and independent batch sizes."""
import sys,json,pathlib,datetime,collections,statistics,hashlib
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
r=json.loads(pathlib.Path(sys.argv[1]).read_text())
assert len(sys.argv[2:])==len(r["samples"])==3
checks=0
for path,entry in zip(sys.argv[2:],r["samples"]):
    p=pathlib.Path(path)
    with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==entry["sha256"]
    assert p.stat().st_size==entry["bytes"]
    hour=int(datetime.datetime.fromisoformat(entry["advertised_hour"].replace("Z","+00:00")).timestamp())//3600
    counts=collections.Counter()
    minutes={f:collections.Counter() for f in ["received_time","event_time"]}
    for batch in pq.ParquetFile(p).iter_batches(batch_size=250003,columns=["event_type","received_time","event_time"]):
        counts.update({x["values"]:x["counts"] for x in pc.value_counts(batch["event_type"]).to_pylist()})
        update=pc.equal(batch["event_type"],"update")
        for f,scale in [("received_time",60*10**9),("event_time",60000)]:
            col=pc.filter(batch[f],update)
            # Timestamp values are nonnegative; integer divide by minute duration.
            bucket=pc.divide(col,pa.scalar(scale,type=pa.int64()))
            minutes[f].update({x["values"]:x["counts"] for x in pc.value_counts(bucket).to_pylist()})
    assert counts["update"]==entry["counts"]["update_rows"]
    assert counts["snapshot"]==entry["counts"]["snapshot_rows"]
    for field,tag in [("received_time","received"),("event_time","exchange_event")]:
        allb=minutes[field]; vals=[allb[hour*60+k] for k in range(60)]
        expected={"minutes_with_updates":sum(x>0 for x in vals),"min_rows":min(vals),"median_rows":statistics.median(vals),"max_rows":max(vals)}
        assert expected==entry[tag]
        assert sum(allb.values())-sum(vals)-allb[None]==entry["counts"][field+"_out_of_hour"]
        assert allb[None]==entry["counts"][field+"_null"]
        checks+=1
print(json.dumps({"status":"PASS_SCOPED_SECOND_AGGREGATION","files":3,"timestamp_profiles":checks,"raw_output":False},sort_keys=True))
