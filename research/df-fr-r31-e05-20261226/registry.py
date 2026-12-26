"""Closed synthetic test registry; no production activation or trade path."""
import json,pathlib,copy
from fractions import Fraction as F
import p0_helpers as h
import ir
P=pathlib.Path(__file__).parent
f=h.policy((P/"freeze.json").read_bytes())
h.check(h.sha((P/"freeze.json").read_bytes())=="488d2a608e4f5e76c7509afb7a6836502a24fecb1f59697841ff8343055ab13c","FREEZE")
h.check(h.sha((P/"p0_helpers.py").read_bytes())=="7854fa13572aafcc7b55a29da9538dabe6995368c75025e638db3636cf1bbf8b","HELPERS")
for n,d in f["source_pins"].items():h.check(h.sha((P/n).read_bytes())==d,"PIN:"+n)
old=json.loads((P/"ir-freeze.json").read_bytes());ef=json.loads((P/"e03-freeze.json").read_bytes());r=json.loads((P/"e03-result.json").read_bytes());a=json.loads((P/"e03-audit.json").read_bytes())
h.check(r["status"]=="PASS_SCOPED_SYNTHETIC_RESEARCH_INTENT_TO_NATIVE_IOC" and r["formal_active_esa"]==r["real_orders"]==0 and a["status"]=="PASS_SEPARATE_FRACTION_ENGINE_AUDIT","SOURCE_SCOPE")
# Independent reconstruction of evidence from the two actual synthetic order records.
for case in r["cases"]:
 if case["native_invoked"]:
  e=case["engine"];x=e["actual"];w=F(e["case"]["W"]);q=w/F(10000);f1=min(F(".1"),q);f2=min(F(".2"),q-f1);notional=f1*1001+f2*1003;fee=notional/F(1000)
  h.check(F(x["filled"])==f1+f2 and F(x["remaining"])==q-f1-f2 and F(x["wallet"])==w-fee and F(x["fee"])==fee,"INDEPENDENT_AMOUNT")
 else:h.check(case["orders"]==0,"PHANTOM_ORDER")
h.check(sum(x["native_invoked"] for x in r["cases"])==2 and a["native_ledger_rows"]==2,"SOURCE_COUNT")
base={"version":old["version"],"claim_id":"SYNTH-PLANTED-PREDICATE","domain":"SYNTHETIC_ONLY","decision_ms":old["decision_ms"],"allocation":old["allocation"],"max_age_ms":old["max_age_ms"],"feature_unit":"synthetic_quote_delta","ast":old["noncash_ast"],"qualification":old["qualification"],"parent_source_sha256":old["parent_source_sha256"]}
compiled=ir.compile_candidate(base);cash_compiled=ir.compile_candidate({**base,"claim_id":"SYNTH-CASH-CONTROL","ast":old["cash_ast"]})
neg=ir.compile_candidate({**base,"claim_id":"SYNTH-PLANTED-COUNTEREXAMPLE","ast":["lt",["term","n","delta1"],["term","n","0"]]})
h.check(compiled["ir_id"]==ef["candidate_id"] and cash_compiled["ir_id"]==ef["cash_id"],"IR_BINDING")
def expected_receipt(kind,c):
 return {"asset_id":c["ir_id"],"ir":c,"scope":"SYNTHETIC_REGISTRY_TEST_ONLY","kind":kind,"review":"SYNTHETIC_REFERENCE_FIXTURE_NOT_FORMAL_REVIEW","real_execution_authorized":False,"evidence_sha":f["source_pins"]["e03-result.json"],"task_sha":f["source_pins"]["e03-freeze.json"],"audit_sha":f["source_pins"]["e03-audit.json"],"program_sha":f["source_pins"]["e03-run.py"],"valid_from":f["start"],"valid_until":f["end"],"known_at":f["known"],"wallet_points":f["valid_wallets"][kind]}
expected={kind:expected_receipt(kind,c) for kind,c in [("noncash",compiled),("cash",cash_compiled)]}
trusted={x["asset_id"]:h.sha(h.canonical(x)) for x in expected.values()}
negative_scope={"asset_id":neg["ir_id"],"wrong_evidence_sha":f["source_pins"]["e03-result.json"],"scope":"COPIED_BINDING_ONLY"}
graph={compiled["ir_id"]:["noncash-receipt"],cash_compiled["ir_id"]:["cash-receipt"],"noncash-receipt":["compiler-source"],"cash-receipt":["compiler-source"],"compiler-source":[]}
def wire(x):
 return h.canonical(dict(x,content_hash=h.sha(h.canonical(x))))
def qualify(raw,ctx):
 try:
  x=h.policy(raw);c=h.policy(h.canonical(ctx))
 except (ValueError,TypeError):return "WIRE"
 if type(x)is not dict or type(c)is not dict:return "WIRE"
 supplied=x.pop("content_hash",None);digest=h.sha(h.canonical(x))
 if type(x.get("asset_id")) is not str:return "STRUCTURE"
 if supplied!=digest:return "HASH"
 if x.get("asset_id")==negative_scope["asset_id"] and x.get("evidence_sha")==negative_scope["wrong_evidence_sha"]:return "NEGATIVE_BINDING"
 if trusted.get(x.get("asset_id"))!=digest:return "UNBOUND"
 if c.get("mode")!="synthetic" or x.get("real_execution_authorized") is not False or c.get("scope")!=f["scope"]:return "SCOPE"
 try:now=h.utc(c["now"]);known=h.utc(c["available"]);last=h.utc(c["last"]);start=h.utc(x["valid_from"]);end=h.utc(x["valid_until"]);recorded=h.utc(x["known_at"])
 except (KeyError,TypeError,ValueError):return "TIME"
 if not start<=now<end:return "WINDOW"
 if not (recorded<=now and known<=now):return "FUTURE"
 if (now-last).total_seconds()*1000<x["ir"]["candidate"]["decision_ms"]:return "CADENCE"
 if type(c.get("capital"))is not int or c["capital"] not in x["wallet_points"]:return "UNTESTED_CAPITAL"
 return "ALLOW_CASH_TEST_ONLY" if x["kind"]=="cash" else "ALLOW_SYNTHETIC_TEST_ONLY"
def init(db):
 db.executescript("CREATE TABLE authority(epoch INTEGER NOT NULL,denied TEXT NOT NULL); INSERT INTO authority VALUES(1,'[]'); CREATE TABLE admitted(job TEXT PRIMARY KEY,epoch INTEGER,asset TEXT,request BLOB,decision TEXT);")
def resume(db,raw,ctx,epoch,job):
 with db:
  db.execute("BEGIN IMMEDIATE")
  current,denied=db.execute("SELECT epoch,denied FROM authority").fetchone()
  if type(epoch)is not int or epoch<1 or type(current)is not int:return "BAD_EPOCH"
  if current!=epoch:return "STALE"
  q=qualify(raw,ctx)
  if q not in {"ALLOW_SYNTHETIC_TEST_ONLY","ALLOW_CASH_TEST_ONLY"}:return q
  x=h.policy(raw);asset=x["asset_id"];state=h.closure(graph,json.loads(denied),asset)
  if state!="OK":return state
  request=h.canonical({"raw_sha":h.sha(raw),"ctx":ctx})
  row=db.execute("SELECT asset,request,decision FROM admitted WHERE job=?",(job,)).fetchone()
  if row is not None:return "RETRY_NO_NEW_EFFECT" if row==(asset,request,q) else "CONFLICT"
  db.execute("INSERT INTO admitted VALUES(?,?,?,?,?)",(job,epoch,asset,request,q))
  return q
