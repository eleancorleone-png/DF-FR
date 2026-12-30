import sqlite3,json,hashlib,random,math
from pathlib import Path
from fractions import Fraction as F
R=Path.home()/'df-fr-autonomous-minute-bridge-20261230-synthetic'
P=Path.home()/'df-fr-paired-shadow-measurement-r2-20261230-synthetic'
pins={R/'consumer.py':'889ea600e8b8f4d4aec3c2feb574965fc4af099b23618109053632dd67ef8b6c',R/'writer.py':'6513f54ee857a35f88b3b5f843e637b75eff651556d1314aabfaef0c6139abc9',R/'native.py':'b2219142174940a98eeb1c3e021b8bc4e823cf0148250b92640bd0a1ff51e8ba',R/'technical.json':'380832898b3b430f3614669fdcf4a62b66f82b708cf17ab67a066b832d30c746',P/'paired.py':'cd58b205b39c3901196ece2a2bbd51b3df68c2ad50258fef5eeea535243b4438',P/'controls.py':'121b658a7dd3c1af37cda5c481b5cf5cfe5140bd4dfce37fb8799270c03767a3',P/'technical.json':'5e80a7f1d36730ea073d890d9c9a6ce18714c0bdb81e0cf9ee46ec9cd6bb0feb'}
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==x for p,x in pins.items())
assert hashlib.sha256((Path.home()/'df-fr-paired-shadow-measurement-20261230-synthetic'/'paired.py').read_bytes()).hexdigest()==pins[P/'paired.py']
checks=0
def ck(b):
 global checks
 assert b
 checks+=1
def dig(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def near(x,y):return math.isclose(float(x),float(y),abs_tol=2e-12,rel_tol=2e-10)
db=sqlite3.connect(f'file:{R}/native.sqlite?mode=ro',uri=True)
ck(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)])
ck(not db.execute('PRAGMA foreign_key_check').fetchall())
rows=db.execute('SELECT generation,segment,record_index,received_mono,witness_mono,bar,receipt FROM observations ORDER BY seq').fetchall()
ck(len(rows)==76 and all(x[3]<x[4] for x in rows))
seg=db.execute('SELECT state,last_index,consumer_state FROM segments ORDER BY segment').fetchall()
ck([(x[0],x[1]) for x in seg]==[('GAP',74),('CLOSED',1),('CLOSED',1)])
s=json.loads(seg[0][2]);scope=s['paired']['scope'];fee=F(str(s['paired']['fee']));locks={};history=0;fixed=None;settled=0
arms=('adaptive','fixed','static','random','cash')
w={a:F(0) for a in arms};wealth={a:F(1) for a in arms};turns={a:F(0) for a in arms};peaks={a:F(1) for a in arms};dd={a:F(0) for a in arms};sums={a:F(0) for a in arms}
for k,row in enumerate(rows[:74],1):
 g,sg,i,rx,wit,bar,rec=row;rec=json.loads(rec);ck(i==k)
 if k>1:ck(rows[k-2][4]<rx)
 if rec['decision']:
  d=rec['decision'];lock=d['lock'];draft=d['paired_draft'];lid=lock['id'];cp={key:v for key,v in lock.items() if key!='id'}
  ck(dig(cp)==lid and lock['witness'] is None and draft['commit_mono_ns'] is None and draft['first_next_receive_mono_ns'] is None)
  ck(d['mature_feedback']==history)
  ck(lock['origin']==i and lock['source_receive_mono']==rx and draft['origin']==i and draft['lock_id']==lid and draft['scope']==scope)
  valid=sorted(key for key,v in lock['candidates'].items() if v is not None)
  if k==50 and valid:fixed=valid[0]
  choice=random.Random(dig({'seed':3032,'scope':scope,'origin':i})).choice([None]+valid)
  ck(draft['random_id']==choice and draft['fixed_id']==fixed)
  targets={'adaptive':float(lock['target']),'fixed':None if lock['candidates'].get(fixed) is None else float(lock['candidates'][fixed]),'static':1.,'random':0. if choice is None else float(lock['candidates'][choice]),'cash':0.}
  ck(draft['targets']==targets)
  locks[i]=(draft,wit,rx)
 if rec['settlement']:
  z=rec['settlement'];o=z['origin'];draft,oldwit,oldrx=locks[o]
  ck(o==i-2 and z['reference_start']==i-1 and z['reference_end']==i and z['lock_id']==draft['lock_id'])
  ck(oldrx<oldwit<rows[i-2][3]<rx)
  movement=F(str(json.loads(bar)['c']))/F(str(json.loads(rows[i-2][5])['c']))-1
  ck(near(movement,z['movement']))
  pair=z['paired'];ck(pair['all_paired'] and pair['scope']==scope and pair['origin']==o and pair['lock_id']==draft['lock_id'])
  for a in arms:
   target=F(str(draft['targets'][a]));turn=2*abs(target-w[a]);gross=target*movement;net=(1-fee*turn)*(1+gross)-1
   w[a]=target*(1+movement)/(1+gross);wealth[a]*=1+net;turns[a]+=turn;peaks[a]=max(peaks[a],wealth[a]);dd[a]=min(dd[a],wealth[a]/peaks[a]-1);sums[a]+=target
   rr=pair['arms'][a]
   ck(near(rr['net'],net) and near(rr['turn'],turn) and near(rr['wealth'],wealth[a]) and near(rr['target'],target))
  history+=len(z['candidate_results']);settled+=1
ck(settled==23 and history==114 and len(locks)==25)
for a in arms:
 v=s['paired']['joint'][a]
 ck(v['count']==23 and near(v['wealth'],wealth[a]) and near(v['max_drawdown'],dd[a]) and near(v['turnover'],turns[a]) and near(v['risk_sum'],sums[a]))
ck(len(s['paired']['pending'])==2)
cr=sqlite3.connect(f'file:{R}/crash.sqlite?mode=ro',uri=True)
ck(cr.execute('PRAGMA integrity_check').fetchall()==[('ok',)])
ck(cr.execute('SELECT count(*),count(witness_mono) FROM observations').fetchone()==(2,1))
ck(cr.execute('SELECT state FROM sessions ORDER BY generation').fetchall()==[('INTERRUPTED',),('CLOSED',)])
print('INDEPENDENT_COLD_PASS',checks,'FIXED_PINS',len(pins),'SOURCE_WITNESSES',76,'PAIRED_INTERVALS',settled,'CANDIDATE_FEEDBACK',history,'LOCKS',len(locks),'VALUE_OUTPUT',0)

