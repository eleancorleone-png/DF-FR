from pathlib import Path
import importlib.util,json,copy
from fractions import Fraction as F
from df_fr_runtime.daily_signal import signal
s=importlib.util.spec_from_file_location('daily_warmup',Path('daily-warmup.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
d=m.DAY;start=1000*d
binding={'source_id':'SYNTHETIC.DAILY.V1','symbol':'SYNTHETIC.A','timeframe_seconds':86400,'warmup_start_open_ms':start,'warmup_end_exclusive_ms':start+28*d,'observation_session_start_mono_ns':1000}
rows=[];events=[]
for i in range(40):
 close=100+3*i if i<30 else 187-4*(i-29)
 op=rows[-1][3] if rows else 100;hi=max(op,close)+2;lo=min(op,close)-2
 rows.append((op,hi,lo,close))
 events.append({'source_id':binding['source_id'],'symbol':binding['symbol'],'timeframe_seconds':86400,'open_ms':start+i*d,'end_exclusive_ms':start+(i+1)*d,'closed':True,'ohlc':list(map(str,rows[-1])),'phase':'EXPOSED_PREHEAT' if i<28 else 'SYNTHETIC_OBSERVATION','received_mono_ns':None if i<28 else 2000+i*100})
oracle=signal([tuple(map(F,q)) for q in rows]);st=m.fresh(binding);n=0
for i,e in enumerate(events):
 st,r=m.advance(st,e)
 if i<28:
  assert r['research_signals'] is None and r['earliest_reference_mark_open_ms'] is None;n+=2
 else:
  assert r['research_signals']=={'TV_ST10_3':oracle[i][0],'DONCHIAN20':oracle[i][2]} and r['earliest_reference_mark_open_ms']==e['end_exclusive_ms']+d;n+=3
 assert r['economic_scoring'] is False and r['real_orders']==0;n+=2
 # Exercise actual state serialization/reopen; future input changes cannot retroactively alter state.
 st=json.loads(json.dumps(st))
assert st['count']==40 and st['warmup_count']==28 and st['observed_count']==12;n+=3
pre=m.fresh(binding)
for e in events[:28]:pre,_=m.advance(pre,e)
assert pre['warmup_count']==28 and pre['last_receive_mono_ns'] is None;n+=2
for issue in ('wrong_symbol','wrong_source','gap','duplicate','preheat_after_boundary','future_preheat','early_receive','unclosed','wrong_interval','not_warm','wrong_start'):
 state=copy.deepcopy(pre);e=copy.deepcopy(events[28])
 if issue=='wrong_symbol':e['symbol']='SYNTHETIC.B'
 if issue=='wrong_source':e['source_id']='OTHER'
 if issue=='gap':e['open_ms']+=d;e['end_exclusive_ms']+=d
 if issue=='duplicate':e=copy.deepcopy(events[27])
 if issue=='preheat_after_boundary':state,_=m.advance(state,e);e=copy.deepcopy(events[29]);e['phase']='EXPOSED_PREHEAT';e['received_mono_ns']=None
 if issue=='future_preheat':e['phase']='EXPOSED_PREHEAT';e['received_mono_ns']=None
 if issue=='early_receive':e['received_mono_ns']=1000
 if issue=='unclosed':e['closed']=False
 if issue=='wrong_interval':e['timeframe_seconds']=60
 if issue=='not_warm':state=m.fresh(binding)
 if issue=='wrong_start':state=m.fresh(binding);e=copy.deepcopy(events[1])
 before=copy.deepcopy(state)
 try:m.advance(state,e)
 except ValueError:assert state==before;n+=1
 else:raise AssertionError(issue)
out={'status':'PASS_SYNTHETIC_DAILY_BOUND_WARMUP_ONLY','checks':n,'preheat_bars':28,'observation_bars':12,'prototype_signals':2,'actual_real_data_reads':0,'market_requests':0,'real_orders':0,'formal_qualification':'NOT_EVALUATED','live_service_consumption':'NOT_CONNECTED'}
with Path('warmup-controls-r1.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps(out))
