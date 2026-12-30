"""Independent exact two-line metadata identity hardening review."""
import sys,types,copy
from pathlib import Path
R=Path.home()/'df-fr-autonomous-lane03-observer-long-r1r1-20261230-private';sys.path.insert(0,str(R));import observer as O
N=0
def ck(x):
 global N
 assert x;N+=1
try:
 P=R.parent/'df-fr-autonomous-lane03-observer-long-r1-20261230-private'/'observer.py'
 for p,h in [(P,'bf1b16970ae7e267e8b226dd322661661160ba35c18cf335702361406e3a51ed'),(R/'observer.py','475995e88449be099e673044b5f8d21a276bf5d88e14308dea1ea04b6dd88107'),(R/'controls.py','2dfd9538b78d83a8d9253756e7a99ae186d5e9b2e58e5f03e6a01926f2f92427'),(R/'technical.json','7d7ec958ceb63b8a08af7436892a2d354ff9eb61846f1f44ba5b3a5622464ad5')]:ck(O.h(p)==h)
 old=P.read_text();new=R.joinpath('observer.py').read_text()
 x="return {'pending_witness':{'generation':g,'segment':s,'source_index':lo,'seq':seq,'received_mono_ns':rx}}"
 y="return {'generation':nxt['generation'],'segment':nxt['segment'],'source_index':x['source_index'],'seq':x['seq'],'received_mono_ns':x['event']['received_mono_ns']}"
 ck(old.count(x)==old.count(y)==1)
 ck(new==old.replace(x,x[:-2]+",'open_ms':o,'event_ms':e}}").replace(y,y[:-1]+",'open_ms':x['event']['open_ms'],'event_ms':x['event']['event_ms']}"))
 ck(not (R/'authorization.json').exists() and not (R/'native-run-private').exists())
 now=O.time.monotonic_ns();rx=now-10000
 start={'rows':[{'source_index':1,'seq':1,'witness':rx-3000,'event':{'open_ms':60000,'event_ms':120000}}]}
 ticket=O.pending_ticket([(2,120000,180000,1,1,2,rx,None)],1,1,2,2,start,rx-2000,now)
 nxt={'generation':1,'segment':1,'offset':0,'rows':[{'source_index':2,'seq':2,'witness':now,'event':{'received_mono_ns':rx,'open_ms':120000,'event_ms':180000}}],'next_source_index':3}
 ck(O.ticket_for(nxt)==ticket['pending_witness'] and ticket['pending_witness']['event_ms']==180000 and ticket['pending_witness']['open_ms']==120000)
 orig_sleep=O.time.sleep
 try:
  O.time.sleep=lambda _:None
  for k in ('open_ms','event_ms'):
   bad=copy.deepcopy(nxt);bad['rows'][0]['event'][k]+=1
   vals=iter([ticket,bad]);adapter=types.SimpleNamespace(LANE=R,snapshots=lambda *a,**kw:next(vals))
   try:O.wait_next(adapter,{}, {},start,rx-2000,lambda:None,{'pending_witness_rows_seen':0,'pending_witness_rows_resolved':0,'pending_witness_polls':0});raise AssertionError()
   except ValueError as e:ck(str(e)=='PENDING_RESOLUTION_ID_CHANGED')
 finally:O.time.sleep=orig_sleep
 print({'status':'PASS_R1R1_EXACT_TIMESTAMP_IDENTITY_DELTA_ENGINEERING_ONLY','checks':N,'prior_R1_independent_checks':24,'actual_source_values_read':0,'new_requests':0,'activation':'NOT_RUN','historical_trigger':'UNKNOWN_NOT_RECORDED'})
except Exception as e:print('HOLD_DELTA',type(e).__name__,'CHECKS',N);sys.exit(1)

