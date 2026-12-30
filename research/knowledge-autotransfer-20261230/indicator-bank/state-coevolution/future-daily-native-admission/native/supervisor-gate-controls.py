"""Synthetic-only supervisor gate controls using prior artificial R4r1 layout.
No fixed actual source path or actual systemctl call is made.
"""
from pathlib import Path
import os,shutil,json
import supervisor_gate as g
R=Path(__file__).resolve().parent
P=R/'source-verifier-artificial-r4r1/cohort-private'
F=R/'supervisor-gate-artificial';F.mkdir(mode=0o700)
for p in P.iterdir():
 if p.name!='terminal-hold.json':shutil.copy2(p,F/p.name)
def obj(n,o):
 fd=os.open(F/n,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'wb') as f:f.write(g.canon(o));f.flush();os.fsync(f.fileno())
qpin=g.sha((F/'cohort-lock.private.json').read_bytes());apin=g.sha((F/'history-closure-authority.private.json').read_bytes())
obj("schedule-authorized.private.json",{"scope":"ONE_FIXED_NEW_LANE03_DAILY_COHORT_TWO_TIMERS_ONLY","cohort_lock_sha256":qpin,"supervisor_sha256":g.SUP,"source_code_sha256":g.SOURCE,"clock_code_sha256":g.CLOCK,"units":g.UNITS,"request_budgets":{"clock":1,"history":1,"live_first_ws":1}})
for mode,expected in (("history-pair",g.HIST),("live-first",g.LIVE)):
 obj("supervisor-"+mode+"-attempt.json",{"scope":"ONE_FIXED_SUPERVISOR_ATTEMPT_ONLY","mode":mode})
 obj("supervisor-"+mode+"-technical.json",expected)
def state(unit,start,exit,**kw):
 v={"FragmentPath":str(g.T/unit),"ActiveState":"inactive","SubState":"dead","Result":"success","ExecMainCode":"1","ExecMainStatus":"0","ExecMainStartTimestampMonotonic":str(start),"ExecMainExitTimestampMonotonic":str(exit)}
 v.update(kw);return '\n'.join(k+"="+x for k,x in v.items())
hunit="df-fr-lane03-daily-preheat.service";lunit="df-fr-lane03-daily-first.service"
h=g.parse_show(state(hunit,900000,1100000),hunit);l=g.parse_show(state(lunit,1900000,2100000),lunit)
checks=0
def reject(fn,why):
 global checks
 try:fn()
 except ValueError as e:assert why in str(e),(why,str(e));checks+=1;return
 raise AssertionError(why)
g.verify_records(F,qpin,apin,{"history-pair":h,"live-first":l});checks+=1
reject(lambda:g.parse_show(state(hunit,900000,1100000,ExecMainCode="2",ExecMainStatus="9",Result="signal"),hunit),"SUPERVISOR_NORMAL_EXIT_UNPROVEN")
reject(lambda:g.parse_show(state(hunit,900000,1100000,Result="timeout"),hunit),"SUPERVISOR_NORMAL_EXIT_UNPROVEN")
reject(lambda:g.parse_show(state(hunit,900000,1100000,ActiveState="active",SubState="running"),hunit),"SUPERVISOR_NORMAL_EXIT_UNPROVEN")
reject(lambda:g.parse_show(state(hunit,0,0),hunit),"SYSTEMD_EXIT_TIMESTAMPS")
reject(lambda:g.parse_show(state(hunit,900000,1100000,FragmentPath="/tmp/not-authorized.service"),hunit),"SYSTEMD_FRAGMENT")
reject(lambda:g.verify_records(F,qpin,apin,{"history-pair":(900000000,1006000000),"live-first":l}),"SUPERVISOR_EXECUTION_NOT_BOUND_TO_SOURCE")
reject(lambda:g.verify_records(F,qpin,apin,{"history-pair":h,"live-first":(1900000000,2001000000)}),"SUPERVISOR_EXECUTION_NOT_BOUND_TO_SOURCE")
reject(lambda:g.verify_records(F,qpin,apin,{"history-pair":h,"live-first":(1000000000,2100000000)}),"SUPERVISOR_EXECUTION_NOT_BOUND_TO_SOURCE")
reject(lambda:g.verify_records(F,'0'*64,apin,{"history-pair":h,"live-first":l}),"EXPECTED_SOURCE_PINS")
# New independent fixture copy without supervisor PASS must not infer an exit.
F2=R/'supervisor-gate-missing-artificial';F2.mkdir(mode=0o700)
for p in F.iterdir():
 if p.name!='supervisor-live-first-technical.json':shutil.copy2(p,F2/p.name)
try:g.verify_records(F2,qpin,apin,{"history-pair":h,"live-first":l})
except FileNotFoundError:checks+=1
else:raise AssertionError("MISSING_PASS")
obj("supervisor-live-first-hold.json",{"status":"HOLD_SUPERVISOR_NO_RETRY"})
reject(lambda:g.verify_records(F,qpin,apin,{"history-pair":h,"live-first":l}),"SOURCE_OR_SUPERVISOR_HOLD")
print(json.dumps({"status":"PASS_SUPERVISOR_SEAL_GATE_SYNTHETIC_ONLY","checks":checks,"normal_exit_required":True,"zero_timestamp_refused":True,"hardkill_even_with_pass_refused":True,"source_window_bound_to_service":True,"missing_pass_refused":True,"hold_precedence":True,"actual_systemctl_calls":0,"actual_source_access":0,"actual_build_exists":False},sort_keys=True))
