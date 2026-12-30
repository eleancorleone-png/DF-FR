import json
import clock_authority as c
import source_adapter_r2 as s
n=0
def ck(v):
 global n
 assert v;n+=1
def bad(fn):
 global n
 try:fn()
 except ValueError:n+=1;return
 raise AssertionError('missing refusal')
f=s.FIRST;raw=json.dumps({'serverTime':f+1}).encode();q={'source_epoch':'fixture','boot_id':'fixture'}
ck(c.parse(raw,{},f)==f+1)
ck(c.parse(raw,{'Age':'0'},f)==f+1)
for v in (f-1,f+300000,True,str(f),None):bad(lambda:c.parse(json.dumps({'serverTime':v}).encode(),{},f))
bad(lambda:c.parse(b'{"serverTime":1,"serverTime":2}',{},f))
bad(lambda:c.parse(json.dumps({'serverTime':f,'unexpected':1}).encode(),{},f))
for headers in ({'Age':'1'},{'Warning':'110 stale'},{'X-Cache':'HIT'},{'CF-Cache-Status':'HIT'}):bad(lambda:c.parse(raw,headers,f))
a=c.authority(q,raw,{},(f+120000,10),(f+120001,20),(f+120002,30),f);ck(a['venue_time_lower_bound_ms']==f+1 and a['valid_from_mono_ns']==30 and a['valid_until_mono_ns']>30 and a['boot_id']=='fixture')
for x,y,z in [((f+119999,10),(f+120001,20),(f+120002,30)),((f+120000,10),(f+120001,20),(f+300000,30)),((f+120000,20),(f+120001,10),(f+120002,30)),((f+120000,10),(f+120001,10+c.MAX_SECONDS*10**9+1),(f+120002,10+c.MAX_SECONDS*10**9+2)),((f+120000,10),(f+120001,20),(f+120000,30))]:bad(lambda:c.authority(q,raw,{},x,y,z,f))
ck(s.CLOCK=='ARRIVAL_ONLY_ABSOLUTE_HOLD')
print(json.dumps({'status':'PASS_SYNTHETIC_VENUE_LOWER_BOUND_ONLY','checks':n,'market_requests':0,'clock_requests':0,'real_orders':0,'actual_authority_created':0},sort_keys=True))
