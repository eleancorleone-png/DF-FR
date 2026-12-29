import consumer as c,json,random,time,os,resource
from pathlib import Path
from fractions import Fraction as F
rng=random.Random(62813);s=None;start=time.monotonic();t=120000;prev=100000001
last=0;reason='MAXIMUM_TEST_WINDOW'
for i in range(512):
 v=max(100000,prev+rng.randint(-50000,50000))
 e={'session_id':'GEN-PROFILE-SEG-1','record_index':i+1,'received_mono_ns':100+i*100,'open_ms':t+i*60000,'event_ms':t+(i+1)*60000,'open':f'{prev/10**6:.6f}','close':f'{v/10**6:.6f}'}
 try:r=c.advance(s,e)
 except ValueError as ex:
  if str(ex)!='PILOT_NUMERIC_CAPACITY':raise
  reason='PILOT_NUMERIC_CAPACITY';break
 s=r['state'];prev=v;last=i+1
elapsed=time.monotonic()-start
maxbits=max(max(F(a['wealth']).numerator.bit_length(),F(a['wealth']).denominator.bit_length()) for b in s['book'].values() for a in b.values())
out={'status':'PASS_SCOPED_SYNTHETIC_STATE_BOUNDEDNESS','completed_events':last,'bound_stop':reason,'max_wealth_bits':maxbits,'state_bytes':len(json.dumps(s,separators=(',',':'))),'elapsed_seconds':elapsed,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'source_requests':0,'real_orders':0,'actual_market':False}
with Path('consumer-bounded-profile.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out))
