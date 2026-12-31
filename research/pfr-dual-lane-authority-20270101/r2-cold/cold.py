import sys,hashlib,json,copy
from pathlib import Path
base=Path('/home/northstarlab/df-fr-pfr-dual-lane-authority-20270101-synthetic-r2')
for n,h in [('authority.py','fd22c26da8f3ac2547ccff1017cb44da4849674a33d6cbfd625ae418e543d7d6'),('controls.py','720bcdc8452f128ff200c0c46791040df861861f7dd49ac91e57b97c2252497b')]:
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
 x=copy.deepcopy(C.live);x['children'][0]['lanes'][0].update(fields);return x
ck(A.SOURCE_LANE_CAPACITY==512 and A.source.count('j.init(db,SCOPE,512,source=source)')==1)
for fields in ({'last_witness':-1},{'last_witness':True},{'first_warmup_receive':C.cut+1},{'first_warmup_receive':C.pair['started_mono_ns']},{'last_witness':C.prior+1},{'first_warmup_receive':C.prior},{'capacity':1000000000},{'capacity':513},{'witnesses':482}):
 reject(lambda fields=fields:run(altered(**fields)))
ck(run(altered(witnesses=481))['status']=='SYNTHETIC_ADMISSION_ONLY_ACTUAL_HOLD')
x=copy.deepcopy(C.live);x['children'][1]['lanes'][0]['inode']=x['children'][0]['lanes'][0]['inode'];reject(lambda:run(x))
ck(run(C.live)==C.initial)
reject(lambda:A.recheck(C.initial,C.plan,C.pair,C.auth,A.SELECTION,altered(inode=[5,5]),C.cut,C.prior))
reject(lambda:A.admit(C.plan,C.pair,C.auth,A.SELECTION,C.live,C.cut,C.prior,scope='ACTUAL'))
report={'status':'GO_SYNTHETIC_WARMUP_CLOCK_AND_INODE_CUSTODY_ONLY','author_checks':C.checks,'independent_checks':n,'prior_counterexamples_fixed':2,'actual_source_authority':'HOLD','actual_data_reads':0,'new_requests':0,'real_orders':0}
print(json.dumps(report,sort_keys=True));(Path(__file__).parent/'cold-technical.json').write_text(json.dumps(report,sort_keys=True)+'\n')
