"""Independent stored effect and source-result audit, no registry import."""
import pathlib,json,sqlite3,hashlib
p=pathlib.Path(__file__).parent
f=json.loads((p/"freeze.json").read_text());r=json.loads((p/"result.json").read_text())
for n,sha in f["source_pins"].items():
 assert hashlib.sha256((p/n).read_bytes()).hexdigest()==sha
assert r["vectors"]==f["expected"] and r["revoked_effects"]==0 and r["active_esa"]==0
with sqlite3.connect("file:"+str(p/"audit.sqlite")+"?mode=ro",uri=True) as db:
 epoch,denied=db.execute("SELECT epoch,denied FROM authority").fetchone()
 assert epoch==2 and json.loads(denied)==["noncash-receipt"]
 actual=db.execute("SELECT job,epoch,asset,decision FROM admitted ORDER BY job").fetchall()
 expected=[(a["job"],a["epoch"],a["asset"],a["decision"]) for a in r["admitted_test_effects"]]
 assert actual==expected and len(actual)==2 and db.execute("SELECT COUNT(*) FROM admitted WHERE job='queued'").fetchone()==(0,)
 assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
for row in r["admitted_test_effects"]:
 assert row["decision"].endswith("TEST_ONLY")
assert r["real_orders"]==r["native_new_orders"]==0
print(json.dumps({"status":"PASS_SEPARATE_READONLY_SQLITE_EFFECT_AUDIT","authority_epoch":epoch,"persisted_test_admissions":len(actual),"revoked_effects":0,"fixed_vectors":len(f["expected"]),"formal_active_esa":0,"database_integrity":"ok"},sort_keys=True))
