import copy,json,sys,os,hashlib
from pathlib import Path
A=Path('/home/northstarlab/df-fr-dual-phase-daily-intake-20261230-private')
O=Path('/home/northstarlab/df-fr-online-durable-20261230-private')
R=Path(__file__).resolve().parent
sys.path.insert(0,str(A));sys.path.insert(0,str(O))
import dual
import checkpoint as cp
pins={'dual.py':'482ba6a797f65728f3d1eb2ace5a7b039b829eccd4bffca78b09912a62e2c33f','controls.py':'6b1c4cfb4db549e5e3985c8a3157a0cab53bbf3fcf3f2634529bc9ffb321ba7d','technical.json':'af55f0a5b06334b9122e79cd4b14d79e0e82f4a684d7ac3be0d332053dbcc9c4'}
checks=[]
def ck(v,name):
 assert v,name
 checks.append(name)
def reject(fn,name):
 try:fn()
 except (ValueError,KeyError):checks.append(name);return
 raise AssertionError(name)
for fn,h in pins.items():ck(hashlib.sha256((A/fn).read_bytes()).hexdigest()==h,'pin:'+fn)
b=list(cp.bundle());b[2]=dual.build_module((O/'intake.py').read_text());b[4]=dual.build_route((O/'arrival.py').read_text());b=tuple(b)
_,rows=cp.fixture(b)
common={'index','open_ms','end_exclusive_ms','closed','ohlc','base_qty'}
base={'source_id':'independent-artificial','venue':'SYNTHETIC','instrument':'SYNTHETIC.COLD','product':'SPOT','timeframe_seconds':86400,'base_unit':'base_qty','boot_id':'BOOT_X','source_epoch':'EPOCH_X','clock_state':'ARTIFICIAL_ARRIVAL_ONLY','source_lock_sha256':'a'*64}
h={'schema':'HISTORY_SINGLE_BATCH_WARMUP_ONLY',**{k:base[k] for k in ('source_id','venue','instrument','product','timeframe_seconds','base_unit','boot_id','source_epoch')},'source_batch_id':'SYNTHETIC_BATCH','source_batch_sha256':'b'*64,'received_wall_ms':rows[63]['received_wall_ms']-10000,'commit_wall_ms':rows[63]['received_wall_ms']-9999,'received_mono_ns':rows[63]['received_mono_ns']-10000,'commit_mono_ns':rows[63]['received_mono_ns']-9999,'rows':[{k:r[k] for k in common} for r in rows[:63]]}
base['history_batch_sha256']=dual.dig(h)
live=[]
for r in rows[63:66]:
 r=copy.deepcopy(r);r['received_wall_ms']-=2000;r['commit_wall_ms']-=2000;r.update({k:base[k] for k in ('source_id','boot_id','source_epoch')});live.append(r)
def rec(n):return {'schema':dual.SCHEMA,'binding':copy.deepcopy(base),'history':copy.deepcopy(h),'live':copy.deepcopy(live[:n])}
def build(r,binding=None,pin=None):return b[2].build_from_receipt(b[11],b[12],b[8],b[9],r,dual.dig(r) if pin is None else pin,r['binding'] if binding is None else binding)
w=live[0]; wall=w['commit_wall_ms']+5;mono=w['commit_mono_ns']+50
s=build(rec(3));s2=build(rec(1))
z=rec(3)
for row in z['live'][1:]:
 row['ohlc']=['500','600','400','550'];row['base_qty']='99999'
s3=build(z)
ck(s.snapshot(63,wall,mono)==s2.snapshot(63,wall,mono)==s3.snapshot(63,wall,mono),'no_future_feature_or_snapshot_pin_leak')
ck(all(s._rows[i]['available_ms']==h['commit_wall_ms'] for i in range(63)),'single_history_availability')
reject(lambda:build(rec(0)).snapshot(62,h['commit_wall_ms']+1,h['commit_mono_ns']+1),'history_no_snapshot')
reject(lambda:cp.restore(b,rec(0)).propose_and_lock(62,h['commit_wall_ms']+1,h['commit_mono_ns']+1,h['commit_wall_ms']+2,h['commit_mono_ns']+2),'history_no_lock')
for f,n in ((lambda z:z['live'][0].update(closed=False),'unclosed'),(lambda z:z['live'][0].update(base_qty='-1'),'negative_qty'),(lambda z:z['live'][0].update(source_epoch='X'),'wrong_epoch'),(lambda z:z['live'][0].update(boot_id='X'),'wrong_boot'),(lambda z:z['live'][0].update(source_id='X'),'wrong_source'),(lambda z:z['live'][0].update(received_mono_ns=h['commit_mono_ns']),'local_mono_overlap')):
 z=rec(1);f(z);reject(lambda:build(z),n)
z=rec(1);z['binding']['clock_state']='QUALIFIED_SAME_BOOT';reject(lambda:build(z),'qualified_cross_wall')
z=rec(1);z['history']['rows'][0]['received_mono_ns']=1;z['binding']['history_batch_sha256']=dual.dig(z['history']);reject(lambda:build(z),'fabricated_history_witness')
z=rec(1);z['binding']['source_lock_sha256']='f'*64;reject(lambda:build(z,binding=base),'source_pin_external_fixed')
reject(lambda:build(rec(1),pin='c'*64),'digest_external_fixed')
o=cp.restore(b,rec(1));l=o.propose_and_lock(63,wall,mono,wall+1,mono+1)['lock']
reject(lambda:o.settle(l,wall+2,mono+2),'no_future_settlement')
z=rec(2);z['live'][1]['received_mono_ns']=mono+1
reject(lambda:o.extend(b[2],b[11],b[12],b[8],b[9],z,dual.dig(z),base),'lock_commit_overlap')
ck(len(o.route.history)==0 and o.route.session.n==64,'failed_extend_no_feedback')
# Explicit trust boundary, caller-issued pins alone cannot authenticate arbitrary future labels or source.
z=rec(1);z['binding']['source_lock_sha256']='f'*64
for r in z['history']['rows']+z['live']:
 r['open_ms']+=dual.DAY*100;r['end_exclusive_ms']+=dual.DAY*100
z['binding']['history_batch_sha256']=dual.dig(z['history'])
ck(build(z).n==64,'self_issued_source_and_closed_cannot_authenticate')
# Direct off-tail snapshot only validates next receive monotonic; wall inconsistency independently found.
s=build(rec(2));a=s.snapshot(63,live[1]['received_wall_ms']+1,mono)
ck(a['decision_ms']>live[1]['received_wall_ms'],'non_tail_wall_late_snapshot_accepted')
reject(lambda:cp.restore(b,rec(2)).propose_and_lock(63,wall,mono,wall+1,mono+1),'non_tail_route_lock_refused')
out={'status':'PASS_SCOPE_SYNTHETIC_PROSPECTIVE_ROUTE_ONLY_WITH_DIRECT_SNAPSHOT_GUARD_GAP','checks':checks,'count':len(checks),'actual_source_authority':'HOLD_EXTERNAL','absolute_clock':'HOLD','native_live_admission':'HOLD','finding':'Direct non-tail snapshot accepts local decision wall later than next local receipt if mono earlier; actual tail Route refuses non-tail lock; extension checks lock wall+mono. Require both local clocks for direct historical live snapshot before native admission. Caller self-digest accepts claimed closure/future labels: external authenticated closed source mandatory.','network_requests':0,'real_orders':0}
with (R/'cold-receipt.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(out,sort_keys=True))
