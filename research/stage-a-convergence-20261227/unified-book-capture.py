import asyncio,json,time,datetime,hashlib
from pathlib import Path
import websockets
URL="wss://uws.kraken.com/v2/public"
SUB={"method":"subscribe","params":{"channel":"book","asset_class":"derivatives","symbol":["PF_XBTUSD","PF_ETHUSD"],"depth":100,"snapshot":True}}
async def main():
    start=time.monotonic()
    count=0
    stats={"url":URL,"subscription":SUB,"start_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),"duration_target_s":75}
    p=Path("book-private.jsonl")
    try:
        async with websockets.connect(URL,open_timeout=12,close_timeout=3,max_size=4*1024*1024) as w:
          with p.open("x") as f:
            await w.send(json.dumps(SUB))
            while (left:=75-(time.monotonic()-start))>0 and count<25000:
                try: raw=await asyncio.wait_for(w.recv(), timeout=min(left,10))
                except asyncio.TimeoutError: break
                if isinstance(raw,bytes): raw=raw.decode()
                f.write(json.dumps({"receive_ns":time.time_ns(),"ordinal":count,"raw":raw},separators=(",",":"))+"\n")
                count+=1
                msg=json.loads(raw)
                if msg.get("method")=="subscribe" and msg.get("success") is False:
                    stats["refusal"]=msg.get("error","rejected")
                    break
    except Exception as e:
        stats["error"]=type(e).__name__+": "+str(e)[:200]
    stats.update(count=count,end_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    if p.exists(): stats["sha256"]=hashlib.sha256(p.read_bytes()).hexdigest()
    Path("capture-summary.json").write_text(json.dumps(stats,indent=2))
    print(json.dumps(stats))
asyncio.run(main())
