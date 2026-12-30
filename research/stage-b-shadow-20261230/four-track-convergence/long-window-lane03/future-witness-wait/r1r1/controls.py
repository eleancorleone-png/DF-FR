"""Targeted ticket identity control only; no actual source reads."""
import copy,json,os,time,types
from pathlib import Path
import observer as O
os.umask(0o077)
R=Path(__file__).resolve().parent
now=time.monotonic_ns();rx=now-10000;start={'rows':[{'source_index':1,'seq':1,'witness':rx-3000,'event':{'open_ms':60000,'event_ms':120000}}]}
ticket=O.pending_ticket([(2,120000,180000,1,1,2,rx,None)],1,1,2,2,start,rx-2000,now)
nxt={'generation':1,'segment':1,'offset':0,'rows':[{'source_index':2,'seq':2,'witness':now,'event':{'received_mono_ns':rx,'open_ms':120000,'event_ms':180000}}],'next_source_index':3}
assert O.ticket_for(nxt)==ticket['pending_witness']
for field in ('event_ms','open_ms'):
 wrong=copy.deepcopy(nxt);wrong['rows'][0]['event'][field]+=1
 seq=iter([ticket,wrong]);adapter=types.SimpleNamespace(LANE=R,snapshots=lambda *_,**__:next(seq))
 try:O.wait_next(adapter,{}, {}, start,rx-2000,lambda:None,{'pending_witness_rows_seen':0,'pending_witness_rows_resolved':0,'pending_witness_polls':0})
 except ValueError as e:assert str(e)=='PENDING_RESOLUTION_ID_CHANGED'
 else:raise AssertionError('MUTATED_TIMESTAMP_ACCEPTED')
result={'status':'PASS_TARGETED_TICKET_TIMESTAMP_IDENTITY','checks':3,'exact_match':True,'event_timestamp_mutation_refused':True,'open_label_mutation_refused':True,'actual_source_reads':0,'new_ws':0,'new_get':0,'real_orders':0}
with (R/'technical.json').open('x') as f:json.dump(result,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(result,sort_keys=True))
