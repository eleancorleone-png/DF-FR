import pathlib,json,sys,hashlib,datetime as dt
import pyarrow.csv as csv,pyarrow as pa, numpy as np
root=pathlib.Path(sys.argv[1]);r=json.loads(pathlib.Path(sys.argv[2]).read_text());receipts=json.loads(pathlib.Path(sys.argv[3]).read_text())
sets=[];segments=[]
for prof,item in zip(r["profiles"],receipts["objects"][1:]):
 p=root/item["name"]
 with p.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==item["sha256"]
 t=csv.read_csv(p,convert_options=csv.ConvertOptions(column_types={k:pa.string() for k in ["symbol","datetime_utc","funding_rate","mark_price","open_interest","open_interest_value"]},strings_can_be_null=True))
 assert t.num_rows==prof["rows"]
 stamps=np.asarray([int(dt.datetime.fromisoformat(x.replace("Z","+00:00")).replace(tzinfo=dt.timezone.utc).timestamp()) if dt.datetime.fromisoformat(x.replace("Z","+00:00")).tzinfo is None else int(dt.datetime.fromisoformat(x.replace("Z","+00:00")).timestamp()) for x in t["datetime_utc"].to_pylist()],dtype=np.int64)
 unique,counts=np.unique(np.diff(stamps),return_counts=True)
 assert {str(int(a)):int(b) for a,b in zip(unique,counts)}==prof["gap_histogram_seconds"]
 assert len(np.unique(stamps))==prof["unique_timestamps"]
 for k in ["mark_price","open_interest","open_interest_value","funding_rate"]:
  assert t[k].null_count==prof["null_counts"].get(k,0)
 breaks=np.flatnonzero(np.diff(stamps)!=28800)+1
 blocks=np.split(stamps,breaks)
 segments.append({"symbol":prof["symbol"],"blocks":[{"rows":len(b),"start":dt.datetime.fromtimestamp(int(b[0]),dt.timezone.utc).isoformat(),"end":dt.datetime.fromtimestamp(int(b[-1]),dt.timezone.utc).isoformat()} for b in blocks]})
 sets.append(set(stamps.tolist()))
assert len(set.intersection(*sets))==r["shared_timestamps"]
print(json.dumps({"status":"PASS_SECOND_FULL_SAMPLE_PROFILE","segments":segments,"shared_timestamps":len(set.intersection(*sets)),"raw_exported":False},sort_keys=True,indent=2))
