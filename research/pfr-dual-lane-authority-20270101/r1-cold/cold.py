import sys,hashlib,json,copy
from pathlib import Path
base=Path('/home/northstarlab/df-fr-pfr-dual-lane-authority-20270101-synthetic-r1')
for n,h in [('authority.py','d916cab551c926be7cc61f7ceb6d432d5b7d085539ae40e0119be7d63bf8a34a'),('controls.py','e2f51bb0916dbbae1781e8c12d4940b6fba9ff256c4bb016f7ef0fca2c19dfcd')]:
 assert hashlib.sha256((base/n).read_bytes()).hexdigest()==h
sys.path.insert(0,str(base));import controls as C
A=C.A;n=0
def ck(x):
 global n
 assert x;n+=1
def reject(fn):
 try:fn()
 except (ValueError,TypeError,KeyError):ck(True)
 else:raise AssertionError('expected reject')
def run(live):return A.admit(C.plan,C.pair,C.auth,A.SELECTION,live,C.cut,C.prior)
def altered(**fields):
 v=copy.deepcopy(C.live);v['children'][0]['lanes'][0].update(fields);return v
ck(run(C.live)['status']=='SYNTHETIC_ADMISSION_ONLY_ACTUAL_HOLD')
for fields in ({'capacity':80},{'last_witness':C.cut},{'first_warmup_receive':C.prior},{'writer_active':False}):
 reject(lambda fields=fields:run(altered(**fields)))
# Impossible clock order and duplicate DB inode accepted under initial admission.
for fields in ({'last_witness':-1},{'first_warmup_receive':C.cut+1},{'first_warmup_receive':C.pair['started_mono_ns']},{'last_witness':C.prior+1}):
 ck(run(altered(**fields))['status']=='SYNTHETIC_ADMISSION_ONLY_ACTUAL_HOLD')
x=copy.deepcopy(C.live);x['children'][0]['lanes'][1]['inode']=x['children'][0]['lanes'][0]['inode'];z=run(x);ck(z['workers'][0]['inode']==z['workers'][1]['inode'])
x=altered(capacity=1000000000);ck(run(x)['status']=='SYNTHETIC_ADMISSION_ONLY_ACTUAL_HOLD')
reject(lambda:A.recheck(C.initial,C.plan,C.pair,C.auth,A.SELECTION,altered(generation=2),C.cut,C.prior))
reject(lambda:A.recheck(C.initial,C.plan,C.pair,C.auth,A.SELECTION,altered(inode=[5,5]),C.cut,C.prior))
report={'status':'HOLD_SYNTHETIC_WARMUP_CLOCK_AND_INODE_CUSTODY','author_checks':C.checks,'independent_checks':n,'counterexamples':['IMPOSSIBLE_WARMUP_RECEIVE_WITNESS_ORDER','DUPLICATE_LANE_DB_INODE_ACCEPTED'],'actual_source_authority':'HOLD','actual_data_reads':0,'new_requests':0,'real_orders':0}
print(json.dumps(report,sort_keys=True));(Path(__file__).parent/'cold-technical.json').write_text(json.dumps(report,sort_keys=True)+'\n')
