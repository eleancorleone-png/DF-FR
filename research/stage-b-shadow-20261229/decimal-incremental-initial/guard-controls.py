import consumer_decimal as c,json,copy
from pathlib import Path
from decimal import localcontext,ROUND_DOWN,ROUND_UP
def fixture(n=8):
 s=None;e=None
 for i in range(n):
  t=120000+i*60000
  e={'session_id':'SYNTHETIC-GUARD','record_index':i+1,'received_mono_ns':100+i*100,'open_ms':t,'event_ms':t+60000,'open':'1','close':'1' if i%2==0 else '1.001'}
  if i==n-1:return s,e
  s=c.advance(s,e)['state']
s,e=fixture();n=0
with localcontext() as ctx:
 ctx.rounding=ROUND_DOWN;ctx.prec=10;a=c.advance(s,e)
with localcontext() as ctx:
 ctx.rounding=ROUND_UP;ctx.prec=19;b=c.advance(s,e)
assert a==b;n+=1
for case in ('ratio_too_high','ratio_too_low','wealth_exponent','old_schema','capacity'):
 st,x=copy.deepcopy(s),copy.deepcopy(e)
 if case=='ratio_too_high':x['close']='1000000000'
 if case=='ratio_too_low':x['close']='1e-12'
 if case=='wealth_exponent':next(iter(st['book'].values()))['0']['wealth']='1e100001'
 if case=='old_schema':st['schema']='df-fr/incremental-arrival-reference-state/v1'
 if case=='capacity':st['received']=1000000;x['record_index']=1000001
 before=copy.deepcopy(st)
 try:c.advance(st,x)
 except ValueError:assert st==before;n+=1
 else:raise AssertionError(case)
out={'status':'PASS_SYNTHETIC_DECIMAL_GUARDS','checks':n,'source_requests':0,'real_orders':0}
with Path('guard-controls.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out))
