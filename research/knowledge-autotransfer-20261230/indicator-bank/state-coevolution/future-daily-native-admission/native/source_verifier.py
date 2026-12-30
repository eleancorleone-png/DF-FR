"""Fixed local source verifier, no fetch and no self-issued authority.
Actual path disabled until independent deployment pins are sealed in reviewed build.
"""
import os,stat,json,hashlib,re,types,sys
from pathlib import Path
SOURCE_DIR=Path("/home/northstarlab/df-fr-lane03-daily-source-candidate-20261230-private")
SOURCE_SHA="4a360ff9e45905590148d4c37338791028b684f054fd003e7a44084302761666"
# A native independent reviewer must seal both externally checked exact hashes in a new build.
# Do not read these from arguments, receipt, environment, or untrusted local caller.
APPROVED_SOURCE_LOCK=None
APPROVED_CLOSURE_AUTHORITY=None
def need(v,e):
 if not v:raise ValueError(e)
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def protected(p):
 s=p.lstat();need(stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==os.getuid() and s.st_nlink==1,"PRIVATE_FILE_ROLE")
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,"rb") as f:
  a=os.fstat(f.fileno());need((a.st_dev,a.st_ino)==(s.st_dev,s.st_ino),"PRIVATE_FILE_RACE")
  out=f.read(10000001);b=os.fstat(f.fileno());need(len(out)<=10000000 and (a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns),"PRIVATE_FILE_MUTATION")
 return out
def obj(p):
 raw=protected(p);v=json.loads(raw);need(canon(v)==raw,"CANONICAL_SOURCE_FILE");return v,raw
def absent(root):
 need(not (root/"terminal-hold.json").exists(),"TERMINAL_HOLD")
def verify_actual_first():
 need(type(APPROVED_SOURCE_LOCK)is str and type(APPROVED_CLOSURE_AUTHORITY)is str and all(re.fullmatch("[0-9a-f]{64}",x) for x in (APPROVED_SOURCE_LOCK,APPROVED_CLOSURE_AUTHORITY)),"NATIVE_APPROVAL_PINS_REQUIRED")
 path=SOURCE_DIR/"source_adapter.py";raw=path.read_bytes();need(h(raw)==SOURCE_SHA,"SOURCE_CODE_PIN")
 m=types.ModuleType("fixed_source_adapter");m.__file__=str(path);exec(compile(raw,str(path),"exec"),m.__dict__)
 root=SOURCE_DIR/"cohort-private";s=root.lstat();need(stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==0o700 and s.st_uid==os.getuid(),"PRIVATE_ROOT_ROLE");absent(root)
 q,qraw=obj(root/"cohort-lock.private.json");a,araw=obj(root/"history-closure-authority.private.json")
 need(h(qraw)==APPROVED_SOURCE_LOCK and h(araw)==APPROVED_CLOSURE_AUTHORITY,"EXTERNAL_APPROVAL_BIND")
 need(q["scope"]=="NEW_LANE03_DAILY_ARRIVAL_REFERENCE_ONLY" and q["source_code_sha256"]==SOURCE_SHA and q["first_live_open_ms"]==m.FIRST and q["boot_id"]==m.boot(),"SOURCE_LOCK_BIND")
 ident=m.identity(q["identity"]);sc=m.scope(ident,q["boot_id"],q["source_epoch"])
 need(a["status"]=="INDEPENDENT_NATIVE_HISTORY_CLOSURE_TIME_WITNESS" and a["boot_id"]==q["boot_id"] and a["source_epoch"]==q["source_epoch"] and a["venue_time_lower_bound_ms"]>=m.FIRST,"CLOSURE_AUTHORITY_BIND")
 for stage in ("history","live-first"):
  x,_=obj(root/(stage+"-authorization.json"));r,_=obj(root/(stage+"-reservation.json"))
  need(x=={"scope":"ONE_NEW_DAILY_SOURCE_STAGE_ONLY","stage":stage,"cohort_lock_sha256":APPROVED_SOURCE_LOCK,"source_code_sha256":SOURCE_SHA} and r=={"scope":stage,"max_requests":1},"SOURCE_STAGE_AUTH")
 hist,hraw=obj(root/"history.private.json");b,braw=obj(root/"binding.private.json")
 fh,_=obj(root/"history-final-witness.private.json")
 need(fh=={"status":"FINAL_HISTORY_COMMIT","history_sha256":h(hraw),"binding_sha256":h(braw)},"FINAL_HISTORY_WITNESS")
 hr=protected(root/"history-source.private.bin");need(hist["source_batch_sha256"]==h(hr),"HISTORY_RAW_PIN")
 sys.path.insert(0,str(m.P));warm=m.load(m.W,'verified_history_parser')
 need(hist["rows"]==m.parse_history(warm.parse(hr)),"HISTORY_RAW_PARSE")
 need(all(hist[k]==v for k,v in sc.items()) and hist["schema"]=="HISTORY_SINGLE_BATCH_WARMUP_ONLY","HISTORY_SCOPE")
 need(a["valid_from_mono_ns"]<=hist["received_mono_ns"]<hist["commit_mono_ns"]<a["valid_until_mono_ns"],"HISTORY_CLOSURE_WINDOW_CONSERVATIVE")
 need(b==dict(**sc,clock_state=m.CLOCK,source_lock_sha256=APPROVED_SOURCE_LOCK,history_batch_sha256=h(canon(hist))),"BINDING_SCOPE")
 receipt,rr=obj(root/"receipt.private.json");auth,authraw=obj(root/"live-first-authority.private.json")
 f,_=obj(root/"live-first-final-witness.private.json")
 need(f=={"status":"FINAL_LIVE_SOURCE_COMMIT","receipt_sha256":h(rr),"authority_sha256":h(authraw)},"FINAL_LIVE_WITNESS")
 lr=protected(root/"live-first-source.private.bin");need(auth["source_event_private_sha256"]==h(lr) and auth["closed_flag_verified"] is True and auth["absolute_clock"]==m.CLOCK,"LIVE_RAW_AUTH")
 need(receipt["schema"]==m.SCHEMA and receipt["binding"]==b and receipt["history"]==hist and len(receipt["live"])==1,"FIRST_ONLY")
 row=receipt["live"][0];parser=m.load(m.PARSER,'verified_live_parser');parsed=m.parse_live(parser.safe_json(lr.decode()),sc["instrument"],m.FIRST,len(hist["rows"]))
 need(parsed is not None and row==m.make_live(sc,parsed,hist,(row["received_wall_ms"],row["received_mono_ns"]),(row["commit_wall_ms"],row["commit_mono_ns"])),"LIVE_RAW_PARSE")
 need(auth["connection_mono_ns"]<row["received_mono_ns"] and auth["connection_wall_ms"]<=row["received_wall_ms"],"LIVE_CONNECTION_ORDER")
 absent(root)
 return receipt,h(rr),b
