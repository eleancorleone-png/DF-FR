#!/usr/bin/env python3
"""R1 read-only source + minimal copied synthetic missing-witness continuity control. No sockets."""
import os,sys,ssl,json,sqlite3,hashlib,shutil,time,inspect,subprocess,stat
from pathlib import Path
R=Path("/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/spot-service-r1")
OUT=Path(__file__).resolve().parent
P=R.parent/"systemd-control-r1/restart.sqlite"
sys.path.insert(0,str(R))
import service as S
import journal as J
import consumer_decimal as C
import websocket
N=0
def ck(k,v):
 global N
 if not v:raise AssertionError(k)
 N+=1
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read_db(p):return sqlite3.connect(p.as_uri()+"?mode=ro&immutable=1",uri=True)
os.umask(0o077)
pins={"service.py":"489904fdd65f70dd4d56dc97e1741ae217a606d5ca67984d6ad628395d734c49","controls.py":"81084aff4bcfe035936793a7ae7ae3efd42530750e95e57924906a2634b78bcd","df-fr-spot-research.service":"cda74c0f82a83c56974fff88f72145d2b29d3890871540398f6d20c2b33cbe00","controls-technical.json":"4b0fd2b3650ed0f330728ab1d9bca3a578ea6102ca798d056955a51f313d123b"}
for f,h in pins.items():ck("pin",sha(R/f)==h)
S.preflight();ck("pinned dependency and no proxy",websocket.__version__=="1.9.2" and len(C.candidates())==12)
ck("library auto ping/pong", "self.pong(frame.data)" in inspect.getsource(websocket.WebSocket.recv_data_frame))
ck("no live cutover",not (R/"cutover-authorized.json").exists() and not (R/"live.sqlite").exists())
ck("owner ordinary",stat.S_IMODE(R.stat().st_mode)==0o700 and R.stat().st_uid==os.getuid() and os.getuid()!=0)
unit=(R/"df-fr-spot-research.service").read_text()
for s in ("Restart=on-failure","RestartSec=60s","RestartPreventExitStatus=78","StartLimitIntervalSec=900","StartLimitBurst=3","UMask=0077","NoNewPrivileges=true","Type=simple"):
 ck("unit restriction",s in unit)
ck("rotation and timeout",S.ROTATE_SECONDS==23*3600 and S.RECV_TIMEOUT==60)
ck("no unit installation",subprocess.run(["systemctl","--user","show","df-fr-spot-research.service","--property=LoadState","--value"],capture_output=True,text=True,check=True).stdout.strip()=="not-found")
q=subprocess.run(["systemd-analyze","--user","verify",str(R/"df-fr-spot-research.service")],capture_output=True)
ck("unit verify",q.returncode==0)
# Test recoverability without invoking run_live or any connector: classifier and permanent marker from author synthetic evidence.
for status in (403,451,429):
 ck("access not transient",S.classify(websocket.WebSocketBadStatusException("synthetic",status))=="HTTP_REJECTED")
for e,r in ((ssl.SSLError(),"TLS_OR_PROTOCOL"),(websocket.WebSocketProtocolException(),"TLS_OR_PROTOCOL"),(TimeoutError(),"TRANSPORT_TIMEOUT"),(ConnectionResetError(),"TRANSPORT_RESET"),(BrokenPipeError(),"TRANSPORT_RESET"),(websocket.WebSocketConnectionClosedException(),"UNKNOWN_TRANSPORT"),(ValueError(),"UNKNOWN_TRANSPORT")):
 ck("classify",S.classify(e)==r)
ck("official shutdown exact shape",S.shutdown_message('{"e":"serverShutdown","E":10,"T":11}'))
ck("shutdown duplicate/invalid rejected",not S.shutdown_message('{"e":"serverShutdown","E":10,"T":11,"T":12}') and not S.shutdown_message('{"e":"serverShutdown","E":10,"T":9}'))
A=R/"synthetic-runtime";B=R/"synthetic-http";a=A/"control.sqlite";oldhash=sha(a)
ck("durable marker blocks regardless DB",not S.guarded(B,B/"absent.sqlite","SYNTHETIC_CONTROL"))
ck("prior synthetic permanent hold blocks start",not S.guarded(A,a,"SYNTHETIC_CONTROL"))
with read_db(a) as d:
 ck("actual prior test scope and receipt count",d.execute("select scope from meta").fetchone()==("SYNTHETIC_CONTROL",) and d.execute("select count(*),count(witness_mono) from observations").fetchone()==(10,10))
 ck("prior gap and hold containment",d.execute("select count(*) from segments where state='GAP'").fetchone()==(1,) and d.execute("select count(*) from sessions where state='HOLD'").fetchone()==(1,))
# Minimal new counterexample, copy ONLY the independently confirmed synthetic systemd DB, no re-execution of old 8-bar segment.
ph=sha(P);ck("synthetic origin pin",ph=="b26930c3e5ded6d1cbdd4c52648042082c788c70a2a881f0e903e2c820de5cc8")
with read_db(P) as d:ck("copy source scope",d.execute("select scope from meta").fetchone()==("SYNTHETIC_CONTROL",))
test=OUT/"synthetic-missing-witness.sqlite";assert not test.exists();shutil.copyfile(P,test);test.chmod(0o600)
with sqlite3.connect(test) as d:
 # Isolated copy: remove second synthetic session only; reconstruct pre-restart technical shape with a missing last witness.
 d.execute("PRAGMA foreign_keys=ON")
 d.execute("delete from observations where generation=2")
 d.execute("delete from segments where generation=2")
 d.execute("delete from sessions where generation=2")
 d.execute("update sessions set state='ACTIVE' where generation=1")
 d.execute("update segments set state='ACTIVE' where generation=1")
 d.execute("update observations set witness_mono=NULL where seq=8")
 d.commit()
 previous=d.execute("select consumer_state from segments where segment=1").fetchone()[0]
 oldrow=d.execute("select seq,receipt,bar,witness_mono from observations where seq=8").fetchone()
 ck("witness missing retained old reference",oldrow[3] is None and json.loads(previous)["reference_intervals"]==1)
 # Mark proper service capacity for this test, no other source touched.
 d.execute("update meta set capacity=100000")
ck("local old unknown does not block independent new segment",S.guarded(OUT,test,"SYNTHETIC_CONTROL"))
def frame(i):
 t=1700000040000+i*60000
 return json.dumps({"e":"kline","s":"SOLUSDT","E":t+60000,"k":{"s":"SOLUSDT","i":"1m","x":True,"t":t,"T":t+59999,"o":"100","c":"101","h":"102","l":"99","v":"1","q":"100"}})
class FakeFeed:
 def __init__(self):self.it=iter((frame(7),frame(8),TimeoutError()))
 def recv(self,remaining):
  x=next(self.it)
  if isinstance(x,Exception):raise x
  return x
# Record which state advance saw; previous duplicate must not call it.
seen=[]
def check_advance(state,event):
 seen.append((state is None,event["record_index"]))
 return C.advance(state,event)
cn=time.monotonic_ns();result=S.consume_session(OUT,test,FakeFeed(),check_advance,cn,time.time_ns(),cn+30000000000)
ck("one new segment advance, duplicate not recomputed",result=="TRANSPORT_TIMEOUT" and seen==[(True,1)])
with read_db(test) as d:
 ck("old missing witness and receipt untouched",d.execute("select seq,receipt,bar,witness_mono from observations where seq=8").fetchone()==oldrow)
 seg=d.execute("select generation,state,last_index,consumer_state from segments order by segment").fetchall()
 ck("old segment interrupted, new independent",[(x[0],x[1],x[2]) for x in seg]==[(1,"INTERRUPTED",8),(2,"CLOSED",1)] and seg[0][3]==previous)
 new=json.loads(seg[1][3])
 ck("new no prior held/pending/intervals",new["received"]==1 and new["reference_intervals"]==0 and new["pending"] is None and new["held"] is None and all(y["updates"]==0 for x in new["book"].values() for y in x.values()))
 ck("old missing visible not new witness",d.execute("select count(*),count(witness_mono) from observations").fetchone()==(9,8))
 ck("source integrity",d.execute("pragma integrity_check").fetchall()==[("ok",)] and not d.execute("pragma foreign_key_check").fetchall())
ck("source original unchanged",sha(P)==ph and sha(a)==oldhash)
for f,h in pins.items():ck("candidate unchanged",sha(R/f)==h)
ck("actual live source absent and unit not installed",not (R/"cutover-authorized.json").exists() and not (R/"live.sqlite").exists())
print(json.dumps({"status":"GO_SCOPED_ONLY_AFTER_AUTHORIZED_R2_NATURAL_END","checks":N,"unit_verify":True,"preflight":True,"source_code_sha256":pins["service.py"],"duplicate_no_recompute":True,"old_missing_witness_preserved_unknown":True,"new_segment_rewarm":True,"new_segment_intervals":0,"new_candidate_advance_calls":1,"old_sources_and_candidate_unchanged":True,"actual_market_connections":0,"raw_market_values_output":0,"economic_values_output":0,"derived_economic_hashes_output":0,"real_orders":0,"virtual_fills":0,"live_cutover_not_authorized":True,"limits":"Only bounded ordinary user source. Durable source authorization must follow exact old-process exit; no claim host reboot auto-start, market connectivity or source/clock qualification. Old missing-witness segment is retained unknown, not eligible and not transferred to new state; no economic output from it. No retry on access/restriction or unknown."},sort_keys=True))

