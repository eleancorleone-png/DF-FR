import json,tempfile,pathlib,copy,sqlite3,sys
import registry as R
import p0_helpers as h
import ir
ctx={"mode":"synthetic","scope":R.f["scope"],"now":R.f["now"],"last":"2017-01-01T00:02:00Z","available":R.f["known"],"capital":1000}
p=R.wire(R.expected["noncash"]);c=R.wire(R.expected["cash"])
actual={}
def ck(k,v):
 assert v==R.f["expected"][k],(k,v,R.f["expected"][k]);actual[k]=v
ck("positive",R.qualify(p,ctx));ck("cash",R.qualify(c,ctx))
other=ir.compile_candidate({**R.base,"claim_id":"SYNTH-NOT-PLANTED","ast":["not",R.base["ast"]]})
forged={**R.expected["noncash"],"asset_id":other["ir_id"],"ir":other}
ck("forged_rule",R.qualify(R.wire(forged),ctx))
negative={**R.expected["noncash"],"asset_id":R.neg["ir_id"],"ir":R.neg}
ck("negative_scope",R.qualify(R.wire(negative),ctx))
ck("untested_wallet",R.qualify(p,{**ctx,"capital":3000}))
ck("bad_mode",R.qualify(p,{**ctx,"mode":"real"}))
ck("expired",R.qualify(p,{**ctx,"now":R.f["end"]}))
ck("future_knowledge",R.qualify(p,{**ctx,"available":"2017-01-01T00:03:01Z"}))
ck("missing_clock",R.qualify(p,{k:v for k,v in ctx.items() if k!="available"}))
ck("subminute",R.qualify(p,{**ctx,"last":"2017-01-01T00:02:01Z"}))
ck("wire_duplicate",R.qualify(b'{"a":1,"a":1}',ctx))
ck("wire_float",R.qualify(b'{"asset_id":"x","y":1.0}',ctx))
with tempfile.TemporaryDirectory() as d:
 dbpath=pathlib.Path(d)/"fixture.sqlite";db=h.connection(dbpath);R.init(db)
 epoch=db.execute("SELECT epoch FROM authority").fetchone()[0]
 assert R.resume(db,p,ctx,epoch,"positive")==actual["positive"]
 ck("duplicate_job",R.resume(db,p,ctx,epoch,"positive"))
 ck("job_conflict",R.resume(db,c,ctx,epoch,"positive"))
 ck("bad_epoch",R.resume(db,p,ctx,True,"bad"))
 db.close()
 otherdb=h.connection(dbpath)
 with otherdb:otherdb.execute("UPDATE authority SET epoch=2, denied=?",(json.dumps(["noncash-receipt"]),))
 otherdb.close()
 db=h.connection(dbpath)
 ck("stale_epoch",R.resume(db,p,ctx,epoch,"queued"))
 ck("refreshed_revoked",R.resume(db,p,ctx,2,"queued"))
 ck("cash_after_revocation",R.resume(db,c,ctx,2,"cash-after"))
 rows=db.execute("SELECT job,epoch,asset,decision FROM admitted ORDER BY job").fetchall()
 assert rows==[("cash-after",2,R.cash_compiled["ir_id"],"ALLOW_CASH_TEST_ONLY"),("positive",1,R.compiled["ir_id"],"ALLOW_SYNTHETIC_TEST_ONLY")]
 if len(sys.argv)==2:
  dst=pathlib.Path(sys.argv[1]);assert not dst.exists()
  with sqlite3.connect(dst) as snap:db.backup(snap)
 db.close()
ck("missing_parent",h.closure({"x":["absent"]},[],"x"))
ck("cycle",h.closure({"x":["y"],"y":["x"]},[],"x"))
assert actual==R.f["expected"]
# Additional structural controls found after freeze: unhashable identity and strict integer context.
bad={**R.expected["noncash"],"asset_id":[]}
assert R.qualify(R.wire(bad),ctx)=="STRUCTURE"
assert R.qualify(p,{**ctx,"capital":True})=="UNTESTED_CAPITAL"
print(json.dumps({"status":"PASS_SCOPED_SOURCE_BOUND_REGISTRY_TEST","vectors":actual,"post_freeze_controls":{"malformed_asset_id":"STRUCTURE","bool_wallet":"UNTESTED_CAPITAL"},"admitted_test_effects":[{"job":x[0],"epoch":x[1],"asset":x[2],"decision":x[3]}for x in rows],"revoked_effects":0,"native_new_orders":0,"active_esa":0,"negative_asset":R.negative_scope,"real_orders":0,"stage_A":"HOLD"},sort_keys=True))
