"""Compact strict default inclusion / three-effective-bar sealing state.
Only matches the fixed scoped daily.states() source, not full Chan theory.
"""
import math
def need(v,m):
 if not v:raise ValueError(m)
def fresh():
 return {'count':0,'tail':[],'raw_tail':[],'sealed':0,'raw_pivot':0}
def step(state,ohlc):
 need(type(ohlc)is list and len(ohlc)==4 and all(type(z) in (int,float) and math.isfinite(z) and z>0 for z in ohlc),'OHLC')
 o,h,l,c=map(float,ohlc);need(l<=min(o,c)<=max(o,c)<=h,'OHLC_RELATION')
 i=state['count']+1;tail=[dict(b) for b in state['tail']];raw=[list(b) for b in state['raw_tail']]
 sealed=state['sealed'];pivot=state['raw_pivot'];event=None
 if not tail:tail.append({'lo':l,'hi':h,'first':i,'last':i,'dir':'UP'})
 else:
  b=tail[-1]
  if (b['hi']>=h and b['lo']<=l) or (b['hi']<=h and b['lo']>=l):
   if b['dir']=='UP':
    if h!=l or h!=b['hi']:b['hi']=max(b['hi'],h);b['lo']=max(b['lo'],l)
   else:
    need(b['dir']=='DOWN','DIRECTION')
    if h!=l or l!=b['lo']:b['hi']=min(b['hi'],h);b['lo']=min(b['lo'],l)
   b['last']=i
  else:
   need((b['hi']<h and b['lo']<l) or (b['hi']>h and b['lo']>l),'DIRECTION')
   direction='UP' if b['hi']<h else 'DOWN'
   if len(tail)==3:
    a,m,r=tail
    typ='TOP' if m['hi']>max(a['hi'],r['hi']) and m['lo']>max(a['lo'],r['lo']) else 'BOTTOM' if m['hi']<min(a['hi'],r['hi']) and m['lo']<min(a['lo'],r['lo']) else None
    if typ:
     sealed=int(typ=='BOTTOM');event={'at':i,'center':[m['first'],m['last']],'type':typ,'kind':'RIGHT_BAR_SEALED'}
   tail=(tail+[{'lo':l,'hi':h,'first':i,'last':i,'dir':direction}])[-3:]
 if len(raw)==2:
  a,m=raw;top=m[1]>max(a[1],h);bottom=m[2]<min(a[2],l)
  if top!=bottom:pivot=int(bottom)
 raw=(raw+[[o,h,l,c]])[-2:]
 return {'count':i,'tail':tail,'raw_tail':raw,'sealed':sealed,'raw_pivot':pivot},event
