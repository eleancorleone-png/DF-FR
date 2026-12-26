"""One symbol/day open-licensed third-party market sample, private L1 research.
No user wallet, account API, real orders or paid service."""
import urllib.request,urllib.error,hashlib,json,datetime as dt
from pathlib import Path
P=Path(__file__).resolve().parent
meta=json.loads((P/"source-metadata.json").read_text());assert meta["license"]=="cc-by-nc-4.0"
out=[]
for path in meta["files"]:
    kind=path.split("/")[1];name=f"BTC-{kind}.parquet"
    url=f"https://huggingface.co/datasets/{meta['repo']}/resolve/{meta['revision']}/{path}"
    try:
        with urllib.request.urlopen(url,timeout=60) as r:
            assert r.status==200
            size=r.headers.get("Content-Length")
            if size is not None and int(size)>100_000_000:raise ValueError("SIZE_CAP")
            raw=r.read(100_000_001);assert len(raw)<=100_000_000
        assert raw[:4]==raw[-4:]==b"PAR1"
        with (P/name).open("xb") as f:f.write(raw)
        out.append(dict(kind=kind,status="RECEIVED_PRIVATE_PARQUET",source=url,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),received_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
    except Exception as e:
        out.append(dict(kind=kind,status="HOLD",reason=f"HTTP_{e.code}" if isinstance(e,urllib.error.HTTPError) else type(e).__name__))
        break
(P/"one-day-acquisition.json").write_text(json.dumps(out,sort_keys=True,indent=2))
print(json.dumps(dict(status="L1_BOUNDED_OPEN_SAMPLE_ACQUISITION",license=meta["license"],revision=meta["revision"],files=out,raw_rows_public=0,real_orders=0,scope="One named market and one day; provider-selected clean day not independent representative sample; no fee or actual execution claim."),sort_keys=True,indent=2))
