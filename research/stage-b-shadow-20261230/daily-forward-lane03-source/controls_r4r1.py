import json,copy
import source_adapter_r4r1 as s
n=0
def ck(v):
 global n
 assert v;n+=1
def bad(fn):
 global n
 try:fn()
 except ValueError:n+=1;return
 raise AssertionError('missing refusal')
rows=[]
for i in range(60):
 t=s.START+i*s.DAY
 rows.append([t,'1','3','1','2','4',t+s.DAY-1,'8',1,'2','4','0'])
v=s.parse_history(rows);ck(len(v)==60 and v[-1]['end_exclusive_ms']==s.FIRST and v[0]['base_qty']=='4')
for a,b in [(0,1),(6,1)]:
 z=copy.deepcopy(rows);z[9][a]+=b;bad(lambda:s.parse_history(z))
z=copy.deepcopy(rows);z[0][9]='5';bad(lambda:s.parse_history(z));bad(lambda:s.parse_history(rows[:-1]))
symbol='SYNTHETICUSDT';k=dict(s=symbol,i='1d',x=True,t=s.FIRST,T=s.FIRST+s.DAY-1,o='1',h='3',l='1',c='2',v='4',q='8',V='2',Q='4')
event=dict(e='kline',s=symbol,E=k['T'],k=k)
r=s.parse_live(event,symbol,s.FIRST,60);ck(r['base_qty']=='4' and r['index']==60)
z=copy.deepcopy(event);z['k']['x']=False;ck(s.parse_live(z,symbol,s.FIRST,60) is None)
for field,value in [('i','1m'),('x','true'),('s','SYNTHETICOTHERUSDT'),('t',s.FIRST-s.DAY),('T',s.FIRST+s.DAY),('v','NaN'),('V','5')]:
 z=copy.deepcopy(event);z['k'][field]=value;bad(lambda:s.parse_live(z,symbol,s.FIRST,60))
z=copy.deepcopy(event);z['E']=k['T']-1;bad(lambda:s.parse_live(z,symbol,s.FIRST,60))
sc=dict(source_id='SYNTH',venue='SYNTH',instrument=symbol,product='SPOT',timeframe_seconds=86400,base_unit='base_qty',boot_id='SYNTH_BOOT',source_epoch='SYNTH_EPOCH')
a=s.make_history(sc,b'raw fixture',v,(10,10),(11,11));ck(a['schema']=='HISTORY_SINGLE_BATCH_WARMUP_ONLY' and 'received_mono_ns' not in a['rows'][0])
b=s.make_live(sc,r,a,(12,12),(13,13));ck(b['source_epoch']==sc['source_epoch'] and b['index']==60 and b['commit_mono_ns']==13)
bad(lambda:s.make_live(sc,r,a,(11,11),(13,13)))
bad(lambda:s.make_live(sc,r,a,(12,12),(11,13)))
bad(lambda:s.make_history(sc,b'raw fixture',v,(10,10),(11,10)))
ck(s.CLOCK=='ARRIVAL_ONLY_ABSOLUTE_HOLD')
print(json.dumps({'status':'PASS_SYNTHETIC_SOURCE_ADAPTER_ONLY','checks':n,'source_requests':0,'ws_connections':0,'actual_auth_created':0,'market_values_output':0,'real_orders':0},sort_keys=True))
