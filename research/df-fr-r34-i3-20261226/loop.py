"""Finite synthetic engineering-feedback task pilot, not a host wake system."""
import pathlib,json,base64,gzip,tempfile,sqlite3
from fractions import Fraction as F
import p0_helpers as h
P=pathlib.Path(__file__).parent
freeze_raw=(P/"freeze.json").read_bytes()
assert h.sha(freeze_raw)=="16b51e771516ecbc6f68c0bbeb5b4e1636707f75b6f297281c41b5d7c20006de"
f=h.policy(freeze_raw);catalog={x["id"]:x for x in f["tasks"]}
def pin(name):
 raw=(P/name).read_bytes();assert h.sha(raw)==f["source_pins"][name];return raw
assert h.sha(pin("p0_helpers.py"))==f["source_pins"]["p0_helpers.py"]
def task_key(t):
 return h.sha(h.canonical({"descriptor":t,"sources":{k:f["source_pins"][k] for k in t["files"]},"scope":f["scope"]}))
def execute(t):
 if t["id"]=="A":
  n=json.loads(pin("e03c-native.json"));a=json.loads(pin("e03c-audit.json"))
  skipped=[x for x in n["arms"] if x["arm_name"]=="skip_middle"]
  assert len(skipped)==2 and a["native_order_rows"]==10
  for x in skipped:assert [F(y["filled"]) for y in x["rows"]]==[F(".1"),F(0)]
  return {"outcome":"NEGATIVE","claim":t["claim"],"scope":"UNIVERSAL_RESET_CLAIM_ONLY","evidence_rows":len(skipped),"raw_real_data":False}
 if t["id"]=="B":
  x=json.loads(pin("i2a-mismatch.json"))
  assert x["expected"]["filled_lot"]==100 and F(x["actual"]["filled"])==0 and x["cause"]=="UNESTABLISHED"
  return {"outcome":"NEGATIVE","claim":t["claim"],"scope":"UNIVERSAL_RESET_CLAIM_ONLY","evidence_rows":1,"raw_real_data":False}
 if t["id"]=="C":
  r=json.loads(pin("i2b-result.json"));a=json.loads(pin("i2b-audit.json"))
  assert r["status"]=="PASS_SCOPED" and a["rows"]==360 and a["real_orders"]==0 and a["i2a_original_positive_native_payload_exact_equal"]
  counter=json.loads(gzip.decompress(base64.b64decode(pin("counter.json.gz.b64").strip(),validate=True)))
  cash=json.loads(gzip.decompress(base64.b64decode(pin("cash.json.gz.b64").strip(),validate=True)))
  # Verify aggregate from actual independent arm traces; no rerunning the engine.
  c=counter["rows"];k=cash["rows"];assert len(c["rows"])==len(k["rows"])==120
  assert len(c["orders"])==73 and len(c["fills"])==29 and len(k["orders"])==len(k["fills"])==0
  assert F(k["cash"])==5000 and F(k["base"])==0
  return {"outcome":"PASS_SCOPED_AUDIT","claim":t["claim"],"counter_orders":73,"counter_fills":29,"cash_orders":0,"evidence_rows":240,"raw_real_data":False}
 raise ValueError("UNREGISTERED_TASK")
def init(db):
 db.executescript("CREATE TABLE budget(used INTEGER NOT NULL); INSERT INTO budget VALUES(0); CREATE TABLE tasks(k TEXT PRIMARY KEY,id TEXT UNIQUE,state TEXT NOT NULL); CREATE TABLE effects(k TEXT PRIMARY KEY,id TEXT UNIQUE,result BLOB); CREATE TABLE negatives(claim TEXT PRIMARY KEY,scope TEXT NOT NULL); CREATE TABLE exposure(k TEXT PRIMARY KEY,known_development INTEGER);")
def next_task(db,feedback):
 states=dict(db.execute("SELECT id,state FROM tasks"))
 neg={x[0] for x in db.execute("SELECT claim FROM negatives")}
 if db.execute("SELECT used FROM budget").fetchone()[0]>=f["budget"]["engineering_task_units"]:return None
 eligible=[]
 for t in f["tasks"]:
  if t["id"] in states or any(states.get(z)!="COMMITTED" for z in t["prerequisites"]):continue
  if feedback and t["claim"] in neg:continue
  eligible.append(t)
 if not eligible:return None
 return sorted(eligible,key=lambda x:(not x["mandatory"],-x["priority"],x["id"]))[0]
def reserve(db,t):
 if catalog.get(t.get("id"))!=t:return "UNBOUND"
 k=task_key(t)
 with db:
  db.execute("BEGIN IMMEDIATE")
  old=db.execute("SELECT state FROM tasks WHERE k=?",(k,)).fetchone()
  if old:return "REUSE_COMMITTED" if old[0]=="COMMITTED" else "HOLD_UNKNOWN"
  states=dict(db.execute("SELECT id,state FROM tasks"))
  if any(states.get(a)!="COMMITTED" for a in t["prerequisites"]):return "WAIT_DEPENDENCY"
  used=db.execute("SELECT used FROM budget").fetchone()[0]
  if used>=f["budget"]["engineering_task_units"]:return "BUDGET"
  db.execute("INSERT INTO tasks VALUES(?,?,?)",(k,t["id"],"RUNNING"))
  db.execute("UPDATE budget SET used=used+1")
  db.execute("INSERT INTO exposure VALUES(?,1)",(k,))
  return "RESERVED"
def commit(db,t,out):
 if catalog.get(t.get("id"))!=t:return "UNBOUND"
 k=task_key(t);b=h.canonical(out)
 with db:
  db.execute("BEGIN IMMEDIATE")
  old=db.execute("SELECT result FROM effects WHERE k=?",(k,)).fetchone()
  if old:return "RETRY" if old[0]==b else "CONFLICT"
  state=db.execute("SELECT state FROM tasks WHERE k=?",(k,)).fetchone()
  if state!=("RUNNING",):return "HELD_UNKNOWN"
  if out["outcome"]!=t["expected"]:return "UNEXPECTED_RESULT"
  db.execute("INSERT INTO effects VALUES(?,?,?)",(k,t["id"],b))
  if out["outcome"]=="NEGATIVE":db.execute("INSERT OR IGNORE INTO negatives VALUES(?,?)",(t["claim"],out["scope"]))
  db.execute("UPDATE tasks SET state='COMMITTED' WHERE k=?",(k,))
  return "COMMITTED"
def reconcile(db):
 with db:
  db.execute("BEGIN IMMEDIATE")
  db.execute("UPDATE tasks SET state='HOLD_UNKNOWN' WHERE state='RUNNING'")
def run_arm(path,feedback):
 db=h.connection(path);init(db);route=[]
 for step in range(2):
  t=next_task(db,feedback);assert t is not None
  assert reserve(db,t)=="RESERVED";out=execute(t);assert commit(db,t,out)=="COMMITTED"
  route.append({"task":t["id"],"key":task_key(t),"result":out})
  db.close();db=h.connection(path);reconcile(db)
  assert reserve(db,t)=="REUSE_COMMITTED" and commit(db,t,out)=="RETRY"
 assert next_task(db,feedback) is None
 assert db.execute("SELECT used FROM budget").fetchone()==(2,)
 assert db.execute("SELECT COUNT(*) FROM effects").fetchone()==(2,)
 assert db.execute("SELECT COUNT(*) FROM exposure").fetchone()==(2,)
 assert db.execute("SELECT SUM(known_development) FROM exposure").fetchone()==(2,)
 assert commit(db,t,{**out,"outcome":"FAKE"})=="CONFLICT"
 db.close()
 return {"route":route,"engineering_units_consumed":2,"archived_development_exposures":2,"fresh_information_units":0,"statistical_alpha_units":0,"duplicate_effects":0}
if __name__=="__main__":
 import sys
 root=pathlib.Path(sys.argv[1]);root.mkdir(exist_ok=False)
 result={name:run_arm(root/(name+".db"),name=="feedback") for name in ("feedback","no_feedback")}
 for n in result:assert [x["task"] for x in result[n]["route"]]==f["expected_routes"][n]
 db=h.connection(root/"crash.db");init(db);assert reserve(db,catalog["A"])=="RESERVED";db.close()
 db=h.connection(root/"crash.db");reconcile(db)
 assert reserve(db,catalog["A"])=="HOLD_UNKNOWN" and next_task(db,True) is None and db.execute("SELECT used FROM budget").fetchone()==(1,) and db.execute("SELECT COUNT(*) FROM effects").fetchone()==(0,)
 assert db.execute("SELECT COUNT(*) FROM exposure").fetchone()==(1,);db.close()
 print(json.dumps({"status":"PASS_SCOPED_EVIDENCE_FEEDBACK_TASK_SELECTION","arms":result,"crash_reopen":{"state":"HOLD_UNKNOWN","reserved_units":1,"effects":0,"exposure_not_refunded":True,"next":"WAIT_DEPENDENCY"},"actual_task_executions":4,"native_new_orders":0,"real_orders":0,"active_esa":0,"claim":"deterministic engineering route difference only; no scientific utility or host auto-wake claim"},sort_keys=True))
