import sys,types,json
from pathlib import Path
oldroot=Path('/home/northstarlab/df-fr-dual-phase-daily-intake-20261230-private')
R=Path(__file__).resolve().parent
import dual as new
old=types.ModuleType("dual_old");exec(compile((oldroot/'dual.py').read_text(),"previous_dual","exec"),old.__dict__)
# reuse only the pinned fixture/source setup, not previous 19-step controls.
setup=(oldroot/'controls.py').read_text().split("honly=fresh(0)")[0]
g={};exec(compile(setup,"fixed_fixture_setup","exec"),g)
cp=g['cp'];b=g['b'];raw=g['raw'];ar=g['ar'];receipt=g['receipt'];L=g['L'];B=g['B']
def session(m,n):
 z=receipt(n);m=m.build_module(raw);return m,m.build_from_receipt(b[11],b[12],b[8],b[9],z,m.dig(z),B)
w=L[0];n=L[1]
badwall=n["received_wall_ms"]+1;badmono=w["commit_mono_ns"]+50
ck=0
def reject(fn,why):
 global ck
 try:fn()
 except ValueError as e:assert why in str(e),(why,str(e));ck+=1;return
 raise AssertionError(why)
m,s=session(old,2);s.snapshot(63,badwall,badmono);ck+=1
m,s=session(new,2);reject(lambda:s.snapshot(63,badwall,badmono),"DECISION_AFTER_NEXT_RECEIVE")
# Same bad snapshot is accepted while next row is not yet known; extension must reject when next appears.
m,s=session(old,1);s.snapshot(63,badwall,badmono);z=receipt(2);m.extend_verified_receipt(s,b[11],b[12],b[8],b[9],z,m.dig(z),B);ck+=1
m,s=session(new,1);s.snapshot(63,badwall,badmono);reject(lambda:m.extend_verified_receipt(s,b[11],b[12],b[8],b[9],z,m.dig(z),B),"EXTENSION_DECISION_CLOCK")
wall=w['commit_wall_ms']+5;mono=w['commit_mono_ns']+50
m0,s0=session(old,2);m1,s1=session(new,2)
assert cp.canon(s0.snapshot(63,wall,mono))==cp.canon(s1.snapshot(63,wall,mono));ck+=1
m0,s0=session(old,1);m1,s1=session(new,1)
a=s0.snapshot(63,wall,mono);b1=s1.snapshot(63,wall,mono)
assert cp.canon(a)==cp.canon(b1);ck+=1
m0.extend_verified_receipt(s0,b[11],b[12],b[8],b[9],z,m0.dig(z),B)
m1.extend_verified_receipt(s1,b[11],b[12],b[8],b[9],z,m1.dig(z),B)
ck+=1
print(json.dumps({"scope":"DELTA_SYNTHETIC_ONLY","checks":ck,"old_non_tail_wall_bug_reproduced":True,"corrected_non_tail_refused":True,"old_extension_wall_bug_reproduced":True,"corrected_extension_refused":True,"valid_snapshot_exact":True,"valid_extension_pass":True,"original_19_step_not_rerun":True,"original_receipt_unmodified":True,"real_market_requests":0},sort_keys=True))
