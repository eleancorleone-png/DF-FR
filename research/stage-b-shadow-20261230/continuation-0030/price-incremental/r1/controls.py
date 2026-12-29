import incremental as I,json
N=0
def ck(x):
 global N;assert x;N+=1
def fail(f,m):
 try:f()
 except ValueError as e:ck(str(e)==m)
 else:raise AssertionError(m)
rows=[]
for trigger,confirm in [(120,100),(120,115),(80,100),(80,85)]:
 rows += [100]*21+[trigger,confirm]+[100]*8
_,expected=I.S.plan(I.CTX,rows)
st=I.initial(rows[:21],21,'SYNTH','ZZTEST',20*I.DAY,'SYNTH_SESSION')
out=[]
for i,x in enumerate(rows[21:],21):
 e={'source_id':'SYNTH','symbol':'ZZTEST','session_id':'SYNTH_SESSION','open_ms':i*I.DAY,'end_exclusive_ms':(i+1)*I.DAY,'closed':True,'close':x,'received_mono_ns':i*100+20}
 z=I.advance(st,e,i*100+10);st=json.loads(json.dumps(z['state']))
 if z['plan']:out.append(z['plan'])
 ck(st['count']==i+1 and len(st['tail'])==21 and not z['actual_decision_committed'] and not z['economic_scoring'])
ck(out==expected)
e={'source_id':'SYNTH','symbol':'ZZTEST','session_id':'SYNTH_SESSION','open_ms':len(rows)*I.DAY,'end_exclusive_ms':(len(rows)+1)*I.DAY,'closed':True,'close':100,'received_mono_ns':len(rows)*100+20}
fail(lambda:I.advance(st,e,e['received_mono_ns']),'DECISION_BEFORE_RECEIPT')
fail(lambda:I.advance(st,{**e,'session_id':'OTHER'},0),'SOURCE_SESSION')
fail(lambda:I.advance(st,{**e,'open_ms':e['open_ms']+I.DAY},0),'GAP_REPEAT_OR_PARTIAL')
fail(lambda:I.advance(st,{**e,'closed':False},0),'GAP_REPEAT_OR_PARTIAL')
fail(lambda:I.advance(st,{**e,'close':100.0},st['last_rx']+1),'CLOSE_DECIMAL')
# Fine decimal near-tie remains exactly distinct, no binary float collapse.
st2=I.initial(['1.000000000000000000000000000001']*20+['1.000000000000000000000000000002'],21,'SYNTH','ZZTEST',20*I.DAY,'SYNTH_SESSION')
e2={**e,'open_ms':21*I.DAY,'end_exclusive_ms':22*I.DAY,'close':'1.000000000000000000000000000001','received_mono_ns':2120}
z=I.advance(st2,e2,2110);ck(z['plan']['event_category']=='RES_FAIL')
# New counterexample: prior commit must be after previous arrival, before new arrival.
for bad in (1,st['last_rx'],True,'123',0):
 fail(lambda:I.advance(st,e,bad),'DECISION_BEFORE_RECEIPT')
first=I.initial(rows[:21],21,'SYNTH','ZZTEST',20*I.DAY,'SYNTH_SESSION')
fail(lambda:I.advance(first,e2,0),'DECISION_BEFORE_RECEIPT')
ck(I.advance(st,e,st['last_rx']+1)['state']['count']==st['count']+1)
receipt={'status':'PASS_R1_SYNTHETIC_INCREMENTAL_COMMIT_GUARD_ONLY','checks':N,'plans_match_full_existing':True,'state_bound_close_count':21,'actual_source_reads':0,'new_get':0,'actual_decisions':0,'economic_scoring':False,'real_orders':0,'live_consumer':'HOLD_NO_CONTINUOUS_DAILY_SOURCE'}
with open('technical.json','x') as f:json.dump(receipt,f,sort_keys=True)
print(json.dumps(receipt,sort_keys=True))
