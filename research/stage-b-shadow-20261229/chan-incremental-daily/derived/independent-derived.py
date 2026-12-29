import sys,json,hashlib,copy
from pathlib import Path
sys.dont_write_bytecode=True
import consume as D
R=Path(__file__).parent;n=0
def ck(x):
 global n
 assert x
 n+=1
l=D.C.read(R/'lock.json');ck(all(D.C.sha(R/f)==v for f,v in l['public_files'].items()))
ck(D.C.sha(D.T/'lock.json')==l['source_timer_lock_sha256'])
ck(not any((R/f).exists() for f in ('authorization.json','attempt-reservation.json','decision.private.json','decision-commit.private.json','technical.json')))
# Only independently fabricated bars; do not invoke or inspect future actual observation.
b=dict(source_id='SYNTH',symbol='ZZTESTUSDT',timeframe_seconds=86400,warmup_start_open_ms=D.src.OPEN-60*D.C.DAY,warmup_end_exclusive_ms=D.src.OPEN,observation_session_start_mono_ns=1)
st=D.C.core.fresh(b);cs=D.I.fresh()
def ev(i,phase='EXPOSED_PREHEAT',rx=None):
 a=b['warmup_start_open_ms']+i*D.C.DAY;c=100+i
 return dict(source_id=b['source_id'],symbol=b['symbol'],timeframe_seconds=86400,open_ms=a,end_exclusive_ms=a+D.C.DAY,closed=True,ohlc=list(map(str,[c,c+2,c-1,c+1])),phase=phase,received_mono_ns=rx)
for i in range(60):
 e=ev(i);st,_=D.C.core.advance(st,e);cs,_=D.I.step(cs,list(map(float,e['ohlc'])))
ch=dict(scope='EXPOSED_PREHEAT_ONLY',observation_count=0,state=cs,source_binding=b,last_open_ms=D.src.OPEN-D.C.DAY,candidate_ids=['A','B'])
init=D.C.initial(st,'BOOT',100,'ARRIVAL_REFERENCE_OBSERVATION');e=ev(60,'ARRIVAL_REFERENCE_OBSERVATION',110)
new,k=D.C.step(init,e,'BOOT',110,100)
rec=dict(new=new,reference_account_intervals=k,received_mono_ns=110,real_orders=0,virtual_fills=False);c=dict(index=1,post_fsync_mono_ns=120)
def go(now=130,wall=D.STOP-1,commit=c,row=e):return D.derive(ch,init,rec,commit,row,'BOOT',wall,now,False)
z=go();ck(z['source_receive_mono_ns']<z['source_commit_mono_ns']<z['decision_mono_ns'] and z['reference_intervals']==0)
for kwargs in [dict(now=120),dict(wall=D.STOP),dict(commit=dict(index=1,post_fsync_mono_ns=110)),dict(row={**e,'received_mono_ns':111})]:
 try:go(**kwargs)
 except ValueError:ck(True)
 else:ck(False)
src=(R/'consume.py').read_text()
ck(src.index("C.store(R/'decision.private.json',result)")<src.index("START<=time.time_ns()//1000000<STOP,'POST_FSYNC_WITNESS'")<src.index("C.store(R/'decision-commit.private.json'"))
out=dict(status='PASS_DERIVED_LATER_TARGET_ONLY',checks=n,market_requests=0,source_values_output=0,economic_scoring=False,actual_authorization_present=False)
(R/'independent-derived-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
