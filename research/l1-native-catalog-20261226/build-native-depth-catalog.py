"""Create private native rc11 Parquet catalog once from pinned 120804 observed full-depth source."""
import hashlib,json,gzip,time,resource
from pathlib import Path
from decimal import Decimal as D
from nautilus_trader.persistence import ParquetDataCatalog
from nautilus_trader.model import InstrumentId,OrderBookDepth,BookOrder,Price,Quantity,OrderSide,RecordFlag,FundingRateUpdate
P=Path(__file__).resolve().parent;start=time.perf_counter()
f=P/"native-week-5s-feed-private.ndjson.gz";feed=json.loads((P/"native-week-5s-feed-summary.json").read_text());assert hashlib.sha256(f.read_bytes()).hexdigest()==feed["gzip_sha256"]=="f3be9bcf8225c5a6f509e320f16c69c5b4e17fc9fe64b6ec2b8c7aac8f074c03"
src=(P/"native-week-strategy-inputs-private.json").read_bytes();assert hashlib.sha256(src).hexdigest()=="9bc95d2e082df40dcfd9f26d31ae32132a78063dc1bf029b06cc8cbf45b80f7d";rates=json.loads(src)["rates"]
root=P/"native-catalog-120804-private";root.mkdir(mode=0o700)
iid=InstrumentId.from_str("BTC-OBS.HLSIM");c=ParquetDataCatalog(str(root))
def build(b,i):
 bids=[BookOrder(OrderSide.BUY,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),j+1) for j,(p,q) in enumerate(b["bids"])]
 asks=[BookOrder(OrderSide.SELL,Price.from_str(f"{D(p):.1f}"),Quantity.from_str(f"{D(q):.5f}"),j+21) for j,(p,q) in enumerate(b["asks"])]
 t=b["decision_ns"];return OrderBookDepth(iid,bids,asks,[1]*20,[1]*20,RecordFlag.F_SNAPSHOT.value|RecordFlag.F_LAST.value,i,t,t)
def canon(b):
 return (str(b.instrument_id),int(b.sequence),int(b.ts_event),int(b.ts_init),[(str(x.price),str(x.size)) for x in b.bids],[(str(x.price),str(x.size)) for x in b.asks])
def update(h,x):h.update((json.dumps(x,separators=(",",":"))+"\n").encode())
h=hashlib.sha256();source_hash=hashlib.sha256();batch=[];n=0;first=last=None;chunks=[]
def flush():
 c.write_order_book_depths(batch);chunks.append((int(batch[0].ts_init),int(batch[-1].ts_init),len(batch)));batch.clear()
with gzip.open(f,"rb") as r:
 for line in r:
  source_hash.update(line);n+=1;b=json.loads(line);obj=build(b,n);assert len(obj.bids)==len(obj.asks)==20
  update(h,canon(obj));batch.append(obj)
  if n==1:first=int(obj.ts_init)
  last=int(obj.ts_init)
  if len(batch)==20000:flush()
if batch:flush()
assert n==120804 and source_hash.hexdigest()==feed["uncompressed_ndjson_sha256"]
fr=[FundingRateUpdate(iid,D(x["rate"]),x["time_ns"],x["time_ns"]) for x in rates];c.write_funding_rate_updates(fr)
written=time.perf_counter()
verify=hashlib.sha256();count=0
for a,b,expected in chunks:
 z=c.query_order_book_depths(identifiers=[str(iid)],start=a,end=b)
 assert len(z)==expected and all(len(x.bids)==len(x.asks)==20 for x in z)
 for x in z:update(verify,canon(x));count+=1
 del z
assert count==n and h.hexdigest()==verify.hexdigest()
back=c.query_funding_rate_updates(identifiers=[str(iid)])
def cf(x):return (str(x.instrument_id),str(x.rate),int(x.ts_event),int(x.ts_init),x.interval,x.next_funding_ns)
assert len(back)==len(fr)==168 and [cf(x) for x in back]==[cf(x) for x in fr]
files=[]
for p in sorted(root.rglob("*.parquet")):
 v=hashlib.sha256(p.read_bytes()).hexdigest();files.append(dict(relative_path=str(p.relative_to(root)),bytes=p.stat().st_size,sha256=v))
(P/"native-catalog-private-manifest.json").write_text(json.dumps(dict(files=files,chunks=chunks,first=first,last=last,canonical_sha256=h.hexdigest()),sort_keys=True,indent=2))
print(json.dumps(dict(status="L1_NATIVE_CATALOG_FULL_OBSERVED_DEPTH_ROUNDTRIP",native_full_20_level_snapshots=n,paid_funding_update_records=len(fr),chunk_count=len(chunks),files=len(files),catalog_bytes=sum(x["bytes"] for x in files),exact_roundtrip_count=count,canonical_source_sha256=h.hexdigest(),canonical_readback_sha256=verify.hexdigest(),build_seconds=written-start,total_seconds=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,raw_rows_public=0,real_orders=0,scope="Private native Parquet catalog exact roundtrip of genuinely observed depth and funding data, no reconstructed exchange queue or historical fill/fee/settlement proof."),sort_keys=True,indent=2))
