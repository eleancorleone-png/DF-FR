"""Synthetic longer-resident actual writer controls. Network never permitted."""
from pathlib import Path
import os,time,json,sys,sqlite3,signal,subprocess
from unittest.mock import patch
import combined as c
from fixture_predecessor import bind_synthetic_predecessor
bind_synthetic_predecessor(c)
from controls import fake_row
ROOT=Path(__file__).resolve().parent
os.umask(0o077)
def case(kind):
 d=ROOT/("resident-"+kind);d.mkdir(mode=0o700)
 p,t,s,j,b,m=c.modules()
 c.R=d;c.DURATION=25 if kind=="load" else 1
 c.modules=lambda:(p,t,s,j,b,m);c.prior_exclusion=lambda p:set()
 p.ROOT=d;(d/"source-fences").mkdir(mode=0o700)
 width=30 if kind=="load" else 2
 c.CAP=width # explicitly test-only source width
 req=[];conn=[]
 c.fetch_once=lambda _:(req.append(1) or json.dumps({"symbols":[fake_row(i) for i in range(width)]}).encode())
 c.save(d/"directory-authorized.json",c.auth(c.DIRECTORY_SCOPE))
 assert c.directory()["selected"]==width
 cfg=c.private(d/"batch-prelock.private.json")
 c.save(d/"run-authorized.json",{**c.auth(c.RUN_SCOPE),"selected_count":width,"prelock_private_sha":c.sha(d/"batch-prelock.private.json")})
 syms=cfg["symbols"];epoch=1700000040000
 def frame(q,i):
  start=epoch+i*60000
  return json.dumps({"stream":q.lower()+"@kline_1m","data":{"e":"kline","E":start+60000,"s":q,"k":{"s":q,"t":start,"T":start+59999,"i":"1m","x":True,"o":"1","h":"2","l":"1","c":"2","v":"3","q":"4"}}})
 rounds=90 if kind=="load" else 1
 frames=[frame(q,i) for i in range(rounds) for q in syms]
 class WS:
  connected=True
  def getstatus(self):return 101
  def shutdown(self):pass
 t.connect=lambda *a,**k:(conn.append(1) or WS())
 class Feed:
  def __init__(self,*_):pass
  def recv(self,budget):
   if frames:return frames.pop(0)
   if kind in ("stop","stop_timeout"):
    os.kill(os.getpid(),signal.SIGTERM)
    if kind=="stop_timeout":raise t.ReceiveOutcome("TRANSPORT_TIMEOUT","WebSocketTimeoutException")
    return frame(syms[0],rounds)
   if kind=="tls":raise t.ReceiveOutcome("TLS_OR_PROTOCOL","SSLEOFError")
   time.sleep(budget+.005)
   return frame(syms[0],rounds)
 t.Feed=Feed
 then=time.monotonic()
 with patch.object(c.urllib.request,"getproxies",return_value={}):z=c.run()
 elapsed=time.monotonic()-then
 assert len(req)==len(conn)==1 and z["closed_unique"]==z["durable_witnesses"]==width*rounds
 assert z["actual_lane_receipt_count"]==width and not frames
 expected="STOPPED_REQUESTED" if kind in ("stop","stop_timeout") else "HOLD_BOUNDED_SOURCE_OR_DURABILITY" if kind=="tls" else "PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY"
 assert z["status"]==expected,(kind,z["status"])
 for i in range(width):
  with sqlite3.connect((d/("lane-%03d"%i)/"live.sqlite").as_uri()+"?mode=ro",uri=True) as db:
   assert db.execute("SELECT count(*),count(witness_mono) FROM observations").fetchone()==(rounds,rounds)
   assert db.execute("SELECT count(*) FROM sessions WHERE state='ACTIVE'").fetchone()==(0,)
 # Attempt marker persists after normal, stopped, or uncertain outcome.
 try:c.run()
 except Exception:pass
 else:raise AssertionError("rerun")
 assert len(conn)==1
 return {"status":expected,"width":width,"witnesses":width*rounds,"seconds":round(elapsed,3),"actual_market_requests":0,"actual_socket_connections":0}
if __name__=="__main__":
 if len(sys.argv)>1:print(json.dumps(case(sys.argv[1]),sort_keys=True));raise SystemExit(0)
 result={}
 for kind in ("late","stop","stop_timeout","tls","load"):
  p=subprocess.run([sys.executable,"-B",__file__,kind],capture_output=True,text=True,timeout=45)
  if p.returncode:print(p.stderr);raise SystemExit(p.returncode)
  result[kind]=json.loads(p.stdout)
 out={"status":"PASS_LONG_RESIDENT_DIRECTED_SYNTHETIC_ONLY","cases":result,"actual_market_requests":0,"actual_socket_connections":0,"actual_authorizations":0,"actual_deployment":False}
 with (ROOT/"resident-technical.json").open("x") as f:json.dump(out,f,sort_keys=True,indent=2);f.flush();os.fsync(f.fileno())
 print(json.dumps(out,sort_keys=True))
