"""C5 R1 closed artificial historical snapshots in the original local sync receiver.
This module is a separate c_profile replacement only inside the isolated C2 candidate.
"""
import datetime as dt,json,hashlib
from pathlib import Path
from . import sync_contract as sync
VERSION_C="df-fr/owner-c5-closed-observation-sync/v0.1"
SOURCE_VERSION="C5_R1_HISTORICAL_CLOSED_ARTIFICIAL_OBSERVATION"
RUNTIME_VERSION="C5_R1_FIXED_PROJECTOR"
PIN_FILE_SHA="51f84359cbfe50f8dfb2400038fd53094ef2c34dea1cf8c82ead326c77f81fe6"
RAW=(Path(__file__).resolve().parent/"source-pins.json").read_bytes()
sync.require(sync.sha(RAW)==PIN_FILE_SHA)
PINS=json.loads(RAW)
SOURCE_PIN=sync.digest([PINS["c5_ref"],PINS["projector_sha256"],PIN_FILE_SHA])
LINEAGE=sync.digest(["C5_R1_CLOSED_HISTORICAL_READ_ONLY",SOURCE_PIN])
ORIGIN="C_LOCAL_OBSERVATION_ONLY"
EPOCH=1
ORDER=("unknown-waiting","unknown-postcommit","unknown-final")
def enc(o):return json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=True).encode("ascii")+b"\n"
def stamp(s):
    sync.require(type(s) is str and s.endswith("+00:00"))
    z=s[:-6]+"Z";sync.stamp(z);return z
def validate_sample(raw,label):
    sync.require(type(raw) is bytes and 0<len(raw)<=131072)
    v=json.loads(raw)
    sync.require(enc(v)==raw and sync.exact(v,{"evidence","evidence_sha256","observer_read_at","observer_state","source_fact_time"}))
    b=v["evidence"];p=PINS["snapshot_pins"][label]
    sync.require(v["evidence_sha256"]==p["evidence_sha256"]==sync.digest(b) and v["observer_state"]=="CLOSED_LOCAL_READ_COMPLETED" and v["source_fact_time"]=="UNKNOWN")
    # The fixed C5 body's digest binds everything, including scope, exact facts and ledger.
    sync.require(b["schema"]=="DF-FR.C5.R1.MOCK_FEEDBACK.v1" and b["run_id"]==PINS["run_id"] and b["snapshot"]==label and b["revision"]==p["revision"] and b["source_db_sha256"]==p["db_sha256"] and b["source_profile_ref"]==p["source_profile_ref"] and b["source_package_sha256"]==p["source_package_sha256"] and b["profile_scope"]==p["scope"] and b["summary"]==p["summary"])
    sync.require(b["scope"]["source_fact_time"]==b["scope"]["source_currentness"]=="UNKNOWN" and b["scope"]["real_execution_authorized"] is False and b["scope"]["esa_granted"] is False and b["scope"]["real_funds"] is False and type(b["scope"]["real_orders"]) is int and b["scope"]["real_orders"]==0 and b["scope"]["actual_execution_feedback"]=="NOT_RUN")
    stamp(v["observer_read_at"])
    return v
def from_samples(pool,unknown,revision):
    sync.require(sync.integer(revision,1,3))
    label=ORDER[revision-1];a=validate_sample(pool,"pool-final");b=validate_sample(unknown,label)
    ta,tb=stamp(a["observer_read_at"]),stamp(b["observer_read_at"])
    sync.require(0<=sync.stamp(tb)-sync.stamp(ta)<=30000)
    c={"profile":"C5_R1_CLOSED_HISTORICAL_READ_ONLY","historical_selector":label,"selected_source_fact_time":"UNKNOWN","source_currentness":"UNKNOWN","combined_account":False,"execution_authorized":False,"samples":{"pool":a,"unknown":b}}
    e={"contract":VERSION_C,"source_version":SOURCE_VERSION,"runtime_version":RUNTIME_VERSION,"source_pin":SOURCE_PIN,"lineage":LINEAGE,"epoch":EPOCH,"revision":revision,
       "source_read_at":ta,"projection_sha256":sync.digest([sync.sha(pool),sync.sha(unknown)]),"content_sha256":sync.digest(c),"content":c}
    # Prior to the receiver, construction derives the exact envelope, not a self-reported timestamp.
    return e
def check_envelope(e):
    sync.require(sync.exact(e,{"contract","source_version","runtime_version","source_pin","lineage","epoch","revision","source_read_at","projection_sha256","content_sha256","content"}))
    sync.require((e["contract"],e["source_version"],e["runtime_version"],e["source_pin"],e["lineage"],e["epoch"])==(VERSION_C,SOURCE_VERSION,RUNTIME_VERSION,SOURCE_PIN,LINEAGE,EPOCH) and sync.integer(e["revision"],1,3))
    c=e["content"];sync.require(sync.exact(c,{"profile","historical_selector","selected_source_fact_time","source_currentness","combined_account","execution_authorized","samples"}) and sync.exact(c["samples"],{"pool","unknown"}))
    r=from_samples(enc(c["samples"]["pool"]),enc(c["samples"]["unknown"]),e["revision"])
    sync.require(enc(r)==enc(e))
