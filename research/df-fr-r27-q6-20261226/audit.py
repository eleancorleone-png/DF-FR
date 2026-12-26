import sys,json,pathlib,hashlib,datetime,statistics
import h5py,numpy as np
p=pathlib.Path(sys.argv[1]);a=json.loads(pathlib.Path(sys.argv[2]).read_text())
with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==a["source"]["sha256"]
dates=[];rows=[];total_equal=0;index_day=0;time_day=0;size=0
with h5py.File(p,"r") as f:
    for k in sorted(f.keys()):
        d=f[k]["table"]
        # Whole-day two-field reads, distinct count and sortedness, separate from streaming code.
        v=d.fields(["index","time"])[:]
        n=len(v);rows.append(n);dates.append(int(k[1:]));size+=int(d.id.get_storage_size())
        assert np.array_equal(v["index"],np.sort(v["index"]))
        assert np.unique(v["index"]).size==n
        assert np.array_equal(v["time"],np.sort(v["time"]))
        equal=n-np.unique(v["time"]).size;total_equal+=equal;time_day+=int(equal>0)
assert len(dates)==a["date_count"]==250 and sum(rows)==a["row_checks"]["rows"]
assert total_equal==a["row_checks"]["time_equal"] and time_day==a["days_with_observations"]["time_equal"]
assert size==a["dataset_storage_bytes"]
assert {"min":min(rows),"median":statistics.median(rows),"max":max(rows)}==a["rows_per_day"]
print(json.dumps({"status":"SCOPED_SECOND_FULL_SCAN_PASS","days":len(dates),"rows":sum(rows),"duplicate_timestamp_adjacencies":total_equal,"raw_rows_exported":0},sort_keys=True))
