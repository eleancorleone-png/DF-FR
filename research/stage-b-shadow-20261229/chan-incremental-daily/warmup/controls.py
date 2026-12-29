import sys,json,random
from pathlib import Path
P=Path.home()/'df-fr-chan-material-supply-r1-20261229-private'
sys.path.insert(0,str(P));import supply as S
import incremental as I
m=S.read_manifest();orig=S.source(m);N=0
def ck(x):
 global N;assert x;N+=1
def compare(rows):
 bars=[orig.T.Bar(i+1,*r) for i,r in enumerate(rows)];signals,events=orig.states(bars)
 state=I.fresh();sealed=[]
 for i,r in enumerate(rows):
  state,event=I.step(state,r)
  # Persist/reopen compact representation each step.
  state=json.loads(json.dumps(state,allow_nan=False))
  ck(state['sealed']==signals['sealed'][i] and state['raw_pivot']==signals['raw_pivot'][i])
  ck(len(state['tail'])<=3 and len(state['raw_tail'])<=2)
  if event:sealed.append(event)
 ck(sealed==[e for e in events if e['kind']=='RIGHT_BAR_SEALED'])
ranges=[(10,20),(12,25),(14,22),(8,15),(9,11),(13,18),(15,30),(17,25),(9,14),(12,19)]
compare([[lo,hi,lo,hi] for lo,hi in ranges*6])
# One-price/equal boundaries, inclusion chains, both directions and seeded finite random OHLC.
compare([[lo,hi,lo,hi] for lo,hi in [(10,10),(10,15),(12,12),(15,15),(8,15),(8,8),(7,9),(6,6),(6,9),(10,11)]*6])
rng=random.Random(771)
for _ in range(8):
 rows=[]
 for j in range(180):
  l=rng.randrange(1,100);h=l+rng.randrange(0,25);rows.append([l,h,l,h])
 compare(rows)
for x in ([1,2,3,4],[1,float('inf'),1,1],[True,2,1,1]):
 try:I.step(I.fresh(),x)
 except ValueError:ck(True)
 else:raise AssertionError('BAD_OHLC_ACCEPTED')
out={'status':'PASS_INCREMENTAL_SCOPED_CHAN_SYNTHETIC_PARITY','checks':N,'paths':10,'synthetic_bars':1560,'market_reads':0,'economic_scoring':False,'new_get':0,'real_orders':0,'state_bound':'3 effective bars +2 raw bars'}
with open('controls-technical.json','x') as f:json.dump(out,f,sort_keys=True)
print(json.dumps(out,sort_keys=True))
