"""Synthetic counterexamples to deriving a durable source epoch from current unit state.
No source database, systemd query, or market access.
"""
import json,os
from pathlib import Path
N=0
def ck(x):
 global N
 assert x;N+=1
def legacy_accept(unit,db,now):
 return unit['active'] and unit['pid']>0 and db['state']=='ACTIVE' and unit['start_ns']<=db['connected_mono']<=db['last_mono']<=now and db['witnesses']==60
def exact_accept(unit,db,now):
 # Proposed future source-side durable session binding, absent today.
 return legacy_accept(unit,db,now) and db.get('boot')==unit['boot'] and db.get('invocation')==unit['invocation'] and db.get('pid')==unit['pid']
def main():
 os.umask(0o077)
 old={'state':'ACTIVE','connected_mono':200,'last_mono':400,'witnesses':60}
 new={'active':True,'pid':22,'boot':'B','invocation':'new','start_ns':100}
 ck(legacy_accept(new,old,500))
 ck(not exact_accept(new,old,500)) # old schema has no boot/invocation
 persisted={**old,'boot':'A','invocation':'old','pid':11}
 ck(legacy_accept(new,persisted,500))
 ck(not exact_accept(new,persisted,500)) # cross reboot monotonic overlap
 same={**old,'boot':'B','invocation':'new','pid':22}
 ck(exact_accept(new,same,500))
 ck(not exact_accept({**new,'invocation':'replacement','pid':23},same,500))
 # Same manager snapshot before/after is insufficient if DB epoch is unbound.
 ck(new==dict(new) and legacy_accept(new,old,500) and not exact_accept(new,old,500))
 # Readiness acceptance for segment 1 cannot authorize a later distinct segment.
 gate={'generation':1,'segment':1,'epoch':'old'}
 snap={'generation':2,'segment':2,'epoch':'new'}
 ck(gate!=snap)
 out={'status':'HOLD_TIMER_SOURCE_EPOCH_UNBOUND_SYNTHETIC_COUNTEREXAMPLE','checks':N,'current_source_db_has_persisted_boot_invocation':False,'legacy_cross_boot_false_accept':True,'before_after_unit_epoch_alone_insufficient':True,'gate_snapshot_identity_required':True,'recommended_current_timer':'DO_NOT_DEPLOY','actual_source_db_reads':0,'market_requests':0,'market_values_output':0,'economic_values_output':0,'real_orders':0}
 p=Path(__file__).resolve().parent/'technical.json'
 with p.open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
