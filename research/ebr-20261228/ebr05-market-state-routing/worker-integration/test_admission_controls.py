"""Pre-outcome fixed-family controls. Never manufacture a panel carrying real source pins."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from df_fr_runtime import ebr05_fixed as e,contract as c,task_store as t,worker as w,registry as r
def need(ok,reason):
    if not ok:raise AssertionError(reason)
def refuse(fn,reason):
    try:fn()
    except ValueError as exc:need(str(exc)==reason,"bad refusal:"+str(exc))
    else:raise AssertionError("unexpected accept:"+reason)
controls=[]
e.verify_artifacts();controls.append("exact_three_science_artifact_pins")
fixture={"schema":"ebr05-market-state-panel-fixture-v1","source_sha256":{"artificial":"SYNTHETIC"},"months":[{"month":f"{2000+i//12:04d}-{1+i%12:02d}","market_excess":0,"factor_returns":[0,0,0]} for i in range(240)]}
refuse(lambda:e.capture_panel(fixture),"PANEL_IDENTITY");controls.append("fixture_never_real_panel")
refuse(lambda:c.parse(c.canonical({"schema":e.SCHEMA})),"EBR05_SPEC_FIELDS");controls.append("missing_spec_fields")
refuse(lambda:c.parse(b"x"*(c.LIMIT_BYTES+1)),"CONFIG_TOO_LARGE");controls.append("global_size_gate")
with TemporaryDirectory() as tmp:
    db=Path(tmp)/"control.sqlite";t.init(db);w.init(db);r.init(db)
    refuse(lambda:t.submit(db,c.canonical({"schema":e.SCHEMA})),"EBR05_SPEC_FIELDS")
    with t._open(db,"ro") as con:counts=[con.execute("SELECT COUNT(*) FROM "+n).fetchone()[0] for n in ("tasks","receipts","fixture_worker_claims","research_assets")]
    need(counts==[0,0,0,0],"unexpected admission");controls.append("malformed_refused_no_tasks_receipts_claims_assets")
print(json.dumps({"status":"PASS_SCOPED_EBR05_PREOUTCOME_ADMISSION","controls":controls,"control_count":len(controls),"actual_source_reads":0,"worker_runs":0,"real_orders":0,"counts":counts},sort_keys=True))
