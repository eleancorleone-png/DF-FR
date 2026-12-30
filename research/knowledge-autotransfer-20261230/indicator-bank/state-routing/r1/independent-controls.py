from collections import Counter
from math import isclose
import copy
c=Counter()
def ck(ok,k):
 assert ok,k
 c[k]+=1
def close(x,y):return isclose(x,y,rel_tol=1e-12,abs_tol=1e-12)
env,pins=r3.load(j['sources']);entries=r3.catalog(pins,r3.source_descriptors(j['desc']))
for trial in a['runs']:
 seed=trial['seed'];rows=r3.fixture(seed,85);bank=r3.bank(rows,env,entries)
 cand_signals={'cash':[False]*85,'hold':[True]*85,'trend':[None if bank['sma_rel.10'][i] is None or bank['ema_rel.10'][i] is None else bank['sma_rel.10'][i]>bank['ema_rel.10'][i] for i in range(85)],'flow':[None if bank['ta_cmf20'][i] is None else bank['ta_cmf20'][i]>0 for i in range(85)]}
 hist=[];cp={n:False for n in cand_signals};ap={arm:False for arm in cand.ARMS};wealth={arm:1. for arm in cand.ARMS}
 def sgn(x):return None if x is None else (x>0)-(x<0)
 for i,rec in enumerate(trial['records'],28):
  dec=rows[i]['available_ms']+1;st=rec['snapshot'];cs={'trend_momentum':[sgn(bank['sma_rel.10'][i]),sgn(bank['roc.10'][i])], 'strength_flow':[int(bank['ta_adx14'][i]>25),sgn(bank['ta_cmf20'][i])]}
  ck(st['states']==cs,'state'),ck(st['available']==max(x['available_ms'] for x in rows[:i+1])<dec,'actual_receipt')
  for name,v in st['features'].items():
   ck(v['id']==entries[name]['identity'] and v['unit']==entries[name]['unit'] and v['value']==bank[name][i],'feature')
  mature=[x for x in hist if x[0]<dec]
  for arm,d in rec['routes'].items():
   def score(n,m):
    es=[x[3] for x in mature if x[1]==n and (m is None or x[2][m]==cs[m])]
    return None if len(es)<3 else sum(es)/len(es)-cand.SCOPE['cost']*abs(int(ap[arm])-int(cand_signals[n][i]))
   def rank(m):
    scores={n:score(n,m) for n in cand_signals};p=sorted(((-s,n) for n,s in scores.items() if n!='cash' and s is not None and s>0));return (p[0][1] if p else 'cash'),scores
   if arm=='fixed_state':n='hold' if cs['trend_momentum']==[1,1] else 'cash';m=None;s=[]
   elif arm=='no_state':n,s=rank(None);m='unconditional'
   else:
    opts=[]
    for m0 in cand.MODELS:
     n0,s0=rank(m0)
     if n0!='cash':opts.append((-s0[n0],m0,n0,s0))
    if opts:_,m,n,s=min(opts,key=lambda q:q[:3])
    else:n,m,s='cash',None,{}
   ck((d['candidate'],d['model'],d['target'])==(n,m,cand_signals[n][i]),'independent_route')
   ck(d['accepted']==len(mature),'mature_count')
   if isinstance(s,dict):
    ck(set(s)==set(d['scores']) and all((v is None and d['scores'][k] is None) or (v is not None and close(v,d['scores'][k])) for k,v in s.items()),'scores')
   else:ck(d['scores']==s,'fixed_scores')
   t=cand_signals[n][i];rr=rows[i+2]['close']/rows[i+1]['close']-1;turn=2*abs(int(t)-int(ap[arm]));net=(1-cand.SCOPE['cost']*turn)*(1+t*rr)-1
   ck(close(net,d['net']) and close(turn,d['turnover']),'independent_cost')
   wealth[arm]*=1+net;ap[arm]=t
  rr=rows[i+2]['close']/rows[i+1]['close']-1
  for n,sig in cand_signals.items():
   t=sig[i];turn=2*abs(int(t)-int(cp[n]));net=(1-cand.SCOPE['cost']*turn)*(1+t*rr)-1;cp[n]=t;hist.append((rows[i+2]['available_ms'],n,cs,net))
 for arm in cand.ARMS:
  wealth[arm]*=1-cand.SCOPE['cost']*2*int(ap[arm]);ck(close(wealth[arm],trial['terminal_wealth'][arm]),'terminal')
 ck(len(hist)==trial['candidate_observations']==220,'budget')
# Targeted tests of public helpers only; DO NOT assert self-hash is independently trusted.
i=56;d=rows[i]['available_ms']+1;st=cand.state(bank,entries,rows,i,cand.SCOPE,d)
def rejects(fn):
 try:fn()
 except ValueError:return True
 return False
ck(rejects(lambda:cand.state(bank,entries,rows,i,cand.SCOPE,rows[i]['available_ms'])),'same_receipt_reject')
ck(rejects(lambda:cand.state(bank,entries,rows,i,cand.SCOPE,rows[i]['close_ms']+cand.DAY)),'stale_reject')
ck(rejects(lambda:cand.state(bank,entries,rows,i,dict(cand.SCOPE,product='FUTURES'),d)),'product_reject')
bad=copy.deepcopy(entries);bad['ta_cmf20']['unit']='wrong'
ck(rejects(lambda:cand.state(bank,bad,rows,i,cand.SCOPE,d)),'unhashed_unit_reject')
bad['ta_cmf20']['identity']=cand.dig({k:v for k,v in bad['ta_cmf20'].items() if k!='identity'})
spoof=cand.state(bank,bad,rows,i,cand.SCOPE,d)
ck(spoof['features']['ta_cmf20']['unit']=='wrong','untrusted_rehash_limit_observed')
missing=copy.deepcopy(bank);missing['ta_cmf20'][i]=None
u=cand.state(missing,entries,rows,i,cand.SCOPE,d)
ck(u['states']['strength_flow'] is None,'unknown_state')
print('COLD',sum(c.values()),dict(c),flush=True)
print('WEALTH',[(t['seed'],t['terminal_wealth']) for t in a['runs']],flush=True)
