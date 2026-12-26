"""Fixed hourly research decisions and past-received mark/oracle reference."""
import json,hashlib,datetime as dt
from pathlib import Path
from decimal import Decimal as D
import numpy as np
import pyarrow.parquet as pq
P=Path(__file__).resolve().parent
meta={x["kind"]:x for x in json.loads((P/"one-day-acquisition.json").read_bytes())}
markfile=P/"BTC-mark_price.parquet";assert hashlib.sha256(markfile.read_bytes()).hexdigest()==meta["mark_price"]["sha256"]
m=pq.read_table(markfile,columns=["received_time","mark_price","index_price"]).to_pydict();rec=np.array(m["received_time"],dtype=np.int64)
assert (np.diff(rec)>=0).all()
craw=(P/"official-candle-BTC-day.json").read_bytes();assert hashlib.sha256(craw).hexdigest()==json.loads((P/"official-candle-acquisition.json").read_bytes())["sha256"]
c={int(x["t"])*10**6:x for x in json.loads(craw)};H=3600*10**9;M=60*10**9;start=min(c);assert set(c)==set(range(start,start+24*H,H))
bookraw=(P/"minute-book-bridge-private.json").read_bytes();assert hashlib.sha256(bookraw).hexdigest()==json.loads((P/"causal-book-mark-bridge-summary.json").read_bytes())["bridge_sha256"]
book=json.loads(bookraw);bi={x["decision_ns"]:i for i,x in enumerate(book)};assert len(bi)==1440
dec=[]
for t in range(start+3*H,start+24*H,H):
    prev=D(c[t-2*H]["c"]);old=D(c[t-3*H]["c"]);arrival=t+M;assert arrival in bi
    j=int(np.searchsorted(rec,arrival,side="left")-1);assert j>=0 and 0<arrival-int(rec[j])<=120*10**9
    assert book[bi[arrival]]["received_ns"]<arrival and book[bi[arrival]]["event_ns"]<arrival
    dec.append(dict(signal_ns=t,feature_cutoff_ns=t-H,arrival_ns=arrival,book_index=bi[arrival],prior_closed_trade=str(prev),direction_up=prev>old,mark_proxy=m["mark_price"][j],mark_received_ns=int(rec[j])))
fundraw=(P/"funding-oracle-proxy-private.json").read_bytes();fund=json.loads(fundraw);assert len(fund)==23
final=start+24*H;j=int(np.searchsorted(rec,final,side="left")-1);assert 0<final-int(rec[j])<=120*10**9
payload=dict(decisions=dec,funding_pairs=fund,missing_initial_settlement_ns=start,final=dict(time_ns=final,mark_proxy=m["mark_price"][j],mark_received_ns=int(rec[j])),source_book_sha256=hashlib.sha256(bookraw).hexdigest(),source_fund_proxy_sha256=hashlib.sha256(fundraw).hexdigest())
b=json.dumps(payload,separators=(",",":"),sort_keys=True).encode();(P/"account-input-bridge-private.json").write_bytes(b)
print(json.dumps(dict(status="L1_CAUSAL_ACCOUNT_INPUT_BRIDGE",decisions=len(dec),funding_pairs=len(fund),initial_settlement_missing=1,final_valuation=1,bridge_sha256=hashlib.sha256(b).hexdigest(),raw_rows_public=0,real_orders=0,scope="Hourly signals, 60s hypothetical arrival using prior received static book and mark; distinct prior oracle proxy for funding, true settlement oracle not known. CryptoHFTData CC BY-NC 4.0."),sort_keys=True,indent=2))
