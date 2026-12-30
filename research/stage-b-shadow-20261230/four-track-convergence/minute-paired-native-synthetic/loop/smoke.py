import sys,time,copy
import consumer as c
s=None;N=74;settled=0;proposals=0;children=0;max_features=0
for j,v in enumerate(c.r3.fixture(3031,N)):
 i=j+1
 e={'source':'fixture:SPOT:TEST','session_id':'GEN-1-SEG-1','record_index':i,'received_mono_ns':i*100000,'prior_witness':None if i==1 else (i-1)*100000+50,'open_ms':(i+1000)*60000,'event_ms':(i+1001)*60000,'open':str(v['open']),'high':str(v['high']),'low':str(v['low']),'close':str(v['close']),'base_qty':str(v['base_qty'])}
 out=c.advance(s,e);s=out['state'];r=out['receipt']
 if r['decision']:
  max_features=max(max_features,r['decision']['features_used'])
  for p in r['decision']['proposal_attempts']:
   proposals+=int(p['accepted']);children+=int(p['accepted'] and p['parent'] is not None)
 if r['settlement']:settled+=1
print({'settled':settled,'accepted':proposals,'children':children,'max_features':max_features,'state_bytes':len(c.cp.canon(s))})
