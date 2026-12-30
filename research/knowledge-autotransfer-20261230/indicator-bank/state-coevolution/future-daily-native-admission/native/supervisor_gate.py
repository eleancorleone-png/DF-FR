"""Read-only source supervisor completion gate, fixed two one-shot services.
This is an additional native seal precondition, not a source request or scheduler.
"""
import json,hashlib,os,stat,subprocess
from pathlib import Path
BASE=Path("/home/northstarlab/df-fr-lane03-daily-source-candidate-20261230-private")
T=BASE/"timer-candidate-r1"
SUP="d4c710f99151337dd64ace1b678eab203e8fb654e8dd02fa25947f994b130dd7"
SOURCE="e5ba7fa3fe5051dcd871d719ffd66f2978e378d6e7a6eb81fb0cf4ecee27896e"
CLOCK="f4f5ebe8c26f2102b19102a05d3bb2dfceb29c12113b5b70be0ec6a8d72b32c0"
UNITS={"df-fr-lane03-daily-first.service":"0a93f5491c4c0418cda684353f2ec80968647697df751d98f86a60d2bb10cd09","df-fr-lane03-daily-preheat.service":"2c1c5f7b541516cf100941a17fe6b03e1955962aa132871a2890038129b4ed66","df-fr-lane03-daily-first.timer":"f23386c2a18c52e3297d30be3b4071fcae8b090b6aff85b300486ecc09442133","df-fr-lane03-daily-preheat.timer":"af80b3afee6c6effca0cd1baf7391f8cb0c3ac57591482f5d5ab039d02c97c28"}
HIST={"status":"PASS_HISTORY_PAIR_ONLY","clock_gets":1,"historical_gets":1,"historical_rows":60,"live_rows":0,"source_values_output":0,"real_orders":0}
LIVE={"status":"PASS_FIRST_DAILY_SOURCE_ONLY","ws_connections":1,"historical_rows":60,"live_rows":1,"closed_flag_verified":True,"absolute_clock":"HOLD","source_values_output":0,"real_orders":0}
PROPS=("FragmentPath","ActiveState","SubState","Result","ExecMainCode","ExecMainStatus","ExecMainStartTimestampMonotonic","ExecMainExitTimestampMonotonic")
def need(v,e):
 if not v:raise ValueError(e)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def parse_show(text,unit):
 a={}
 for row in text.splitlines():
  k,sep,v=row.partition("=");need(sep and k not in a,"SYSTEMD_PROPS")
  a[k]=v
 need(set(a)==set(PROPS),"SYSTEMD_PROPS")
 need(Path(a["FragmentPath"]).resolve()==(T/unit).resolve(),"SYSTEMD_FRAGMENT")
 need(a["ActiveState"]=="inactive" and a["SubState"]=="dead" and a["Result"]=="success" and a["ExecMainCode"]=="1" and a["ExecMainStatus"]=="0","SUPERVISOR_NORMAL_EXIT_UNPROVEN")
 s=a["ExecMainStartTimestampMonotonic"];e=a["ExecMainExitTimestampMonotonic"]
 need(s.isdecimal() and e.isdecimal() and 0<int(s)<int(e),"SYSTEMD_EXIT_TIMESTAMPS")
 # systemd timestamp unit is microsecond, conservatively keep strict start<receive<commit<exit.
 return int(s)*1000,int(e)*1000
def show(unit):
 cmd=["systemctl","--user","show",unit]
 for p in PROPS:cmd+=["-p",p]
 x=subprocess.run(cmd,capture_output=True,text=True,timeout=5)
 need(x.returncode==0,"SYSTEMD_READBACK")
 return parse_show(x.stdout,unit)
def safe_obj(path):
 st=path.lstat();need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==os.getuid() and st.st_nlink==1,"PRIVATE_FILE_ROLE")
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,"rb") as f:
  a=os.fstat(f.fileno());need((a.st_dev,a.st_ino)==(st.st_dev,st.st_ino),"FILE_RACE")
  raw=f.read(10000001);b=os.fstat(f.fileno());need(len(raw)<=10000000 and (a.st_size,a.st_mtime_ns)==(b.st_size,b.st_mtime_ns),"FILE_MUTATION")
 o=json.loads(raw);need(canon(o)==raw,"CANONICAL_FILE");return o,raw
def verify_records(root,expected_lock,expected_closure,intervals):
 # This helper is used by the fixed-path runtime and also an isolated synthetic fixture.
 # External pins must originate from independent local review; no source self-hash authorization.
 def read(n):return safe_obj(root/n)[0]
 def digest(n):return sha(safe_obj(root/n)[1])
 def absent():
  need(not any((root/n).exists() or (root/n).is_symlink() for n in ("terminal-hold.json","supervisor-history-pair-hold.json","supervisor-live-first-hold.json")),"SOURCE_OR_SUPERVISOR_HOLD")
 absent()
 q,qraw=safe_obj(root/"cohort-lock.private.json")
 need(sha(qraw)==expected_lock and digest("history-closure-authority.private.json")==expected_closure and q["source_code_sha256"]==SOURCE and q["clock_code_sha256"]==CLOCK,"EXPECTED_SOURCE_PINS")
 a=read("schedule-authorized.private.json")
 need(a=={"scope":"ONE_FIXED_NEW_LANE03_DAILY_COHORT_TWO_TIMERS_ONLY","cohort_lock_sha256":expected_lock,"supervisor_sha256":SUP,"source_code_sha256":SOURCE,"clock_code_sha256":CLOCK,"units":UNITS,"request_budgets":{"clock":1,"history":1,"live_first_ws":1}},"SCHEDULE_AUTHORITY")
 for mode,expected in (("history-pair",HIST),("live-first",LIVE)):
  need(read("supervisor-"+mode+"-attempt.json")=={"scope":"ONE_FIXED_SUPERVISOR_ATTEMPT_ONLY","mode":mode},"SUPERVISOR_ATTEMPT")
  need(read("supervisor-"+mode+"-technical.json")==expected,"SUPERVISOR_PASS_REQUIRED")
 # Exact final witnesses and real source monotonic chronology in same local boot.
 c=read("clock-receipt.private.json");h=read("history-request.private.json");r=read("receipt.private.json");auth=read("live-first-authority.private.json")
 need(read("clock-final-witness.private.json")=={"status":"FINAL_CLOCK_COMMIT","receipt_sha256":digest("clock-receipt.private.json"),"authority_sha256":expected_closure},"FINAL_CLOCK_WITNESS")
 need(read("history-final-witness.private.json")=={"status":"FINAL_HISTORY_COMMIT","history_sha256":digest("history.private.json"),"binding_sha256":digest("binding.private.json"),"request_sha256":digest("history-request.private.json")},"FINAL_HISTORY_WITNESS")
 need(read("live-first-final-witness.private.json")=={"status":"FINAL_LIVE_SOURCE_COMMIT","receipt_sha256":digest("receipt.private.json"),"authority_sha256":digest("live-first-authority.private.json")},"FINAL_LIVE_WITNESS")
 need(q["boot_id"]==Path("/proc/sys/kernel/random/boot_id").read_text().strip() and c["boot_id"]==q["boot_id"]==h["boot_id"]==r["binding"]["boot_id"] and len(r["live"])==1,"SAME_BOOT")
 a0,a1=intervals["history-pair"];b0,b1=intervals["live-first"];rw=r["live"][0]
 need(a0<c["send"][1]<c["receive"][1]<c["commit"][1]<h["send_mono_ns"]<h["received_mono_ns"]<h["commit_mono_ns"]<a1<b0<auth["connection_mono_ns"]<rw["received_mono_ns"]<rw["commit_mono_ns"]<b1,"SUPERVISOR_EXECUTION_NOT_BOUND_TO_SOURCE")
 absent()
def verify_fixed(expected_lock,expected_closure):
 # Call only after validated, independently pinned review record. This is non-mutating.
 for name,pin in UNITS.items():
  p=T/name;need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==pin,"TIMER_UNIT_PIN")
 p=T/"supervisor.py";need(p.is_file() and not p.is_symlink() and sha(p.read_bytes())==SUP,"SUPERVISOR_PIN")
 root=BASE/"cohort-private";s=root.lstat();need(stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==0o700 and s.st_uid==os.getuid(),"PRIVATE_ROOT")
 intervals={"history-pair":show("df-fr-lane03-daily-preheat.service"),"live-first":show("df-fr-lane03-daily-first.service")}
 verify_records(root,expected_lock,expected_closure,intervals)
 # If systemd no longer retains exact exit state (e.g. manager/reboot/GC), HOLD rather than infer success from PASS file.
 need(intervals=={"history-pair":show("df-fr-lane03-daily-preheat.service"),"live-first":show("df-fr-lane03-daily-first.service")},"SUPERVISOR_STATE_CHANGED")
 return {"status":"PASS_BOTH_SUPERVISORS_NORMAL_EXIT_AND_FINAL_WITNESSES","real_orders":0}
