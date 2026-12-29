#!/usr/bin/env python3
"""Independent read-only synthetic restart control review; never start/stop any service."""
import hashlib,json,sqlite3,subprocess
from pathlib import Path
ROOT=Path("/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/systemd-control-r1")
UNIT="df-fr-synth-durable-r1.service"
db=ROOT/"restart.sqlite"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n):return json.loads((ROOT/n).read_bytes())
def safe_unit():
 q=subprocess.run(["systemctl","--user","show",UNIT,"--no-pager","--property=Id,LoadState,ActiveState,SubState,Restart,NRestarts,ExecMainStatus,Result,RestartPreventExitStatus,RestartUSec,Transient"],check=True,capture_output=True,text=True)
 return dict(line.split("=",1) for line in q.stdout.splitlines() if "=" in line)
checks=0
def ck(k,v):
 global checks
 if not v:raise AssertionError(k)
 checks+=1
before=sha(db);source=sha(ROOT/"service-control.py");technical=sha(ROOT/"restart-technical.json")
ck("source pin",source=="8f60a3648a4f65163238f3b01bcc07a03c1de1e80efed70e47b0b84ec48107a9")
ck("receipt pin",technical=="21b4572b0d0afdfff5384535e5e1312e97a9b28ca10f0d0aa0f7b29d8e08af2d")
u=safe_unit()
expected={"Id":UNIT,"LoadState":"loaded","ActiveState":"failed","SubState":"failed","Restart":"on-failure","NRestarts":"1","ExecMainStatus":"78","Result":"exit-code","RestartPreventExitStatus":"78","RestartUSec":"1s","Transient":"yes"}
for k,v in expected.items():ck("unit:"+k,u.get(k)==v)
j=subprocess.run(["journalctl","--user","-u",UNIT,"--no-pager","-o","cat","-n","20"],check=True,capture_output=True,text=True).stdout.splitlines()
exit42=[i for i,x in enumerate(j) if "Main process exited" in x and "status=42/" in x]
restart=[i for i,x in enumerate(j) if "Scheduled restart job, restart counter is at 1." in x]
exit78=[i for i,x in enumerate(j) if "Main process exited" in x and "status=78/" in x]
ck("journal exact one failure/restart/permanent exit",len(exit42)==len(restart)==len(exit78)==1 and exit42[0]<restart[0]<exit78[0])
ck("journal starts",sum(x.startswith("Started "+UNIT) for x in j)==2)
ck("first process",load("first-process-technical.json")=={"status":"SYNTHETIC_FIRST_PROCESS_COMMITTED","closed":8})
tr=load("restart-technical.json")
ck("restart technical counters",all(tr[k]==v for k,v in {"committed_closed":9,"commit_witnesses":9,"sessions":2,"interrupted_segments":1,"hold_segments":1,"permanent_exit":78,"duplicate_no_recompute":True,"new_segment_rewarm":True,"market_connections":0,"virtual_fills":0,"real_orders":0,"raw_market_values_output":0,"economic_values_output":0,"derived_economic_hashes_output":0}.items()))
# No access to any other DB or raw market data, scope checked before synthetic rows.
with sqlite3.connect(db.as_uri()+"?mode=ro&immutable=1",uri=True) as con:
 ck("synthetic scope",con.execute("select scope,capacity from meta where singleton=1").fetchone()==("SYNTHETIC_CONTROL",100))
 ck("sqlite integrity",con.execute("pragma integrity_check").fetchall()==[("ok",)] and con.execute("pragma foreign_key_check").fetchall()==[])
 ck("sqlite identity",con.execute("pragma application_id").fetchone()==(0x4446524a,) and con.execute("pragma user_version").fetchone()==(1,))
 ck("session states",con.execute("select generation,state from sessions order by generation").fetchall()==[(1,"INTERRUPTED"),(2,"HOLD")])
 seg=con.execute("select segment,generation,state,last_index,consumer_state from segments order by segment").fetchall()
 ck("segment states",[(a,b,c,d) for a,b,c,d,_ in seg]==[(1,1,"INTERRUPTED",8),(2,2,"HOLD",1)])
 for i,g,label,last,b in seg:
  state=json.loads(b)
  ck("consumer bound to segment",state["session_id"]==f"GEN-{g}-SEG-{i}" and state["received"]==last and state["decision_eligible"] is False)
  ck("consumer rewarm",state["reference_intervals"]==(1 if g==1 else 0) and len(state["window"])==min(6,last))
  ck("pending/held not carried", (state["pending"] is not None)==(g==1) and (state["held"] is not None)==(g==1))
  ck("book update counts",len(state["book"])==12 and all(len(x)==2 and all(y["updates"]==(1 if g==1 else 0) for y in x.values()) for x in state["book"].values()))
 q=dict(con.execute("select name,n from quality"))
 ck("quality no duplicate scoring",q=={"received":11,"unclosed":0,"raw_cross_clock_fail":11,"duplicate":1,"conflict":1,"gap":0,"capacity":0,"out_of_order":0,"invalid":0,"witness_missing":0,"consumer_hold":0})
 rows=con.execute("select seq,open_ms,event_ms,generation,segment,record_index,received_mono,witness_mono,receipt from observations order by seq").fetchall()
 ck("9 unique committed plus witness",len(rows)==len({x[1] for x in rows})==9 and all(type(x[7]) is int for x in rows))
 prev={}
 for seq,o,e,g,s,i,rm,wm,raw in rows:
  ck("source identity synthetic label",o==1700000040000+(seq-1)*60000 and e==o+60000 and (g,s,i)==((1,1,seq) if seq<9 else (2,2,1)))
  ck("local witnessed ordering",wm>rm and (g not in prev or rm>prev[g]))
  prev[g]=wm
  r=json.loads(raw)
  ck("receipt bound to index",r["record_index"]==i and r["real_orders"]==0 and r["virtual_fills"] is False and r["decision_eligible"] is False and r["formal_qualification"]=="NOT_EVALUATED")
  ck("only complete reference interval",len(r["reference_updates"])==(24 if (g,i)==(1,8) else 0) and (r["decision"] is not None)==(g==1 and i>=6))
ck("database unchanged",sha(db)==before)
ck("unit unchanged",safe_unit()==u)
ck("source/receipt unchanged",sha(ROOT/"service-control.py")==source and sha(ROOT/"restart-technical.json")==technical)
print(json.dumps({"status":"PASS_SCOPED_SYNTHETIC_SYSTEMD_INDEPENDENT_READONLY","checks":checks,"source_sha256":source,"technical_sha256":technical,"synthetic_db_sha256":before,"source_db_unchanged":True,"unit_unchanged":True,"unit_transient":True,"restart_on_failure":True,"restart_count":1,"first_exit":42,"permanent_exit":78,"sessions":2,"closed_unique_records":9,"persisted_witnesses":9,"interrupted_segments":1,"hold_segments":1,"gap_segments":0,"prior_segment_reference_intervals":1,"new_segment_reference_intervals":0,"cross_clock_fail":11,"market_connections":0,"raw_market_values_output":0,"economic_values_output":0,"derived_economic_hashes_output":0,"real_orders":0,"virtual_fills":0,"limits":"One transient user-service crash/restart and supervisor permanent-exit stop only; not reboot persistence, real source reconnect test, market-time qualification, actual transaction, or proof of an application-level persistent HOLD gate across future manual launches."},sort_keys=True))

