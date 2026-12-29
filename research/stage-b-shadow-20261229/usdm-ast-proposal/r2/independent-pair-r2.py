import sys,copy,json
from pathlib import Path
sys.dont_write_bytecode=True
import proposal as P,observe as O
R=P.R;n=0
def ck(x):
 global n
 assert x
 n+=1
ck(P.sha(R/'proposal.py')=='12c690972d217bfc3572ab3ea449d5407ec94f8b6a0cc6cdf87307d08407eed3')
ck(P.sha(R/'observe.py')=='b7f3a530b95e766815c532fc8d5a9f807c59274ac31f683daaff74d60a59a2a6')
def row(i,rx,w):
 return dict(label=i*60000,index=i+1,rx=rx,witness=w,bar={'o':'1','c':str(i+1),'x':True},event=i*60000+59999)
old=[row(i,100+i*10,102+i*10) for i in range(6)]
e=dict(boot='SYNTH',invocation='I',start_mono_ns=10,scope='KLINE')
s=dict(pid='P',epoch=e);b=dict(generation=1,segment=2,connected_mono_ns=30,last_index=6,source='synthetic',scope='SYNTHETIC')
p=dict(observed_service=s,binding=b,input_rows=old,cut_mono_ns=160,minimum_label_exclusive=old[-1]['label'],predicates=P.propose(old,160))
w=dict(observed_service=s,binding=b,witness_mono_ns=170,proposal_sha256='SYNTH')
z={**b,'last_index':7};new=old[1:]+[row(6,180,182)]
ck(O.next_fact(p,w,s,z,new,190)['interpretation']=='ARRIVAL_LATER_REFERENCE_CHANGE_ONLY_NOT_VALIDATED_PREDICTION')
for mod in [dict(last_index=5),dict(last_index=8),dict(segment=3)]:
 try:O.stable(p,w,s,{**z,**mod})
 except ValueError:ck(True)
 else:ck(False)
try:O.next_fact(p,w,s,z,old[1:]+[row(6,170,182)],190)
except ValueError:ck(True)
else:ck(False)
bad={**w,'witness_mono_ns':160}
try:O.next_fact(p,bad,s,z,new,190)
except ValueError:ck(True)
else:ck(False)
ck(all(x['position_target'] is None and x['risk_budget'] is None for x in p['predicates']))
ck(not any((R/f).exists() for f in ('authorized.json','reservation.json','proposal.private.json','commit-witness.private.json','observe-authorized.json','observe-reservation.json','next-close.private.json','observe-technical.json')))
out=dict(status='PASS_NEXT_CLOSE_R2_DELTA_ONLY',checks=n,actual_source_reads=0,market_requests=0,actual_proposal='NOT_RUN',actual_observation='NOT_RUN',cross_boot_custody='UNKNOWN_NO_PERSISTED_BOOT')
(R/'independent-pair-r2-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
