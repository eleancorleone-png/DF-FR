# Read-only aggregation; no row values or prices leave this process.
import pyarrow.parquet as pq, pyarrow.compute as pc, numpy as np, pathlib,json,hashlib,collections,sys
p=pathlib.Path(sys.argv[1]);f=pq.ParquetFile(p)
fields=["received_time","event_time","transaction_time","symbol","event_type","first_update_id","final_update_id","prev_final_update_id","last_update_id"]
required=fields+["side","price","quantity","order_count"]
assert set(f.schema_arrow.names)==set(required)
# Use published order; group contiguous rows by all available event identity fields.
# Vectorized equality (None normalized separately) avoids input row printing.
def keys(b):
 d=[]
 for n in fields:
  a=b.column(b.schema.get_field_index(n))
  if str(a.type)=="int64":
   d.append(pc.fill_null(a,-1).to_numpy(zero_copy_only=False))
   d.append(pc.is_null(a).to_numpy(zero_copy_only=False))
  else:
   d.append(pc.fill_null(a,"").to_numpy(zero_copy_only=False))
   d.append(pc.is_null(a).to_numpy(zero_copy_only=False))
 return d
prior=None;previous_u=None;mode="NO_SNAPSHOT";cnt=collections.Counter();rows=0
for b in f.iter_batches(batch_size=131072,columns=fields):
 arr=keys(b);n=b.num_rows;rows+=n
 if not n:continue
 switch=np.ones(n,dtype=bool)
 if n>1:
  switch[1:]=False
  for x in arr:switch[1:]|=x[1:]!=x[:-1]
 if prior is not None:switch[0]=any(x[0]!=p for x,p in zip(arr,prior))
 idx=np.flatnonzero(switch)
 for j in idx:
  # Each field has value and separate null-mask.
  event=arr[8][j];U,u,pu,last=(int(arr[k][j]) for k in (10,12,14,16))
  isU,isu,ispu,islast=(bool(arr[k][j]) for k in (11,13,15,17))
  if event=="snapshot":
   cnt["snapshot_groups"]+=1
   if islast:cnt["bad_snapshot_identity"]+=1;mode="NO_SNAPSHOT";previous_u=None
   else:mode="SNAPSHOT_SEEN";previous_u=last
  elif event=="update":
   cnt["update_groups"]+=1
   if isU or isu or ispu or U>u:
    cnt["invalid_update_identity"]+=1;mode="NO_SNAPSHOT";previous_u=None;continue
   if previous_u is None:cnt["first_update_unbound"]+=1
   elif pu==previous_u:cnt["adjacent_link_matches"]+=1
   elif mode=="SNAPSHOT_SEEN" and U<=previous_u<=u:cnt["snapshot_overlap"]+=1
   else:cnt["adjacent_link_nonmatches"]+=1;mode="NO_SNAPSHOT"
   previous_u=u
   if mode=="SNAPSHOT_SEEN":mode="AFTER_SNAPSHOT"
  else:cnt["unknown_event"]+=1;previous_u=None;mode="NO_SNAPSHOT"
 prior=[x[-1] for x in arr]
assert rows==f.metadata.num_rows
print(json.dumps({"rows":rows,"row_groups":f.metadata.num_row_groups,"group_counts":dict(cnt),"status":"OBSERVED_NORMALIZED_ID_CHAIN_CHECK","full_book_qualification":"NOT_ESTABLISHED","source_authenticity":"VENDOR_ONLY","no_raw_export":True},sort_keys=True))
