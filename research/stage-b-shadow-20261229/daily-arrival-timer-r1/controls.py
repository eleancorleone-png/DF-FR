import importlib.util,json,sys,urllib.parse
from pathlib import Path
s=importlib.util.spec_from_file_location('daily_once',Path(__file__).parent/'daily-once.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
N=0
def check(x):
 global N;assert x;N+=1
def failed(f,reason):
 try:f()
 except (ValueError,KeyError) as e:check(str(e)==reason)
 else:raise AssertionError(reason)
init={'session':'BOOT_SYNTH','phase':'ARRIVAL_REFERENCE_OBSERVATION','index':0,'state':{'last_open_ms':m.OPEN-m.C.DAY,'warmup_count':60},'decision':None,'accounts':{}}
m.guard(m.START,'BOOT_SYNTH',init,False);check(True)
failed(lambda:m.guard(m.START-1,'BOOT_SYNTH',init,False),'MISSED_OR_PREMATURE_FIXED_WINDOW')
failed(lambda:m.guard(m.STOP,'BOOT_SYNTH',init,False),'MISSED_OR_PREMATURE_FIXED_WINDOW')
failed(lambda:m.guard(m.START,'OTHER',init,False),'BOOT_CHANGED_HOLD')
failed(lambda:m.guard(m.START,'BOOT_SYNTH',init,True),'ALREADY_ATTEMPTED_OR_OBSERVED')
failed(lambda:m.guard(m.START,'BOOT_SYNTH',{**init,'decision':{'x':'1'}},False),'PRELOCK_STATE')
b={'source_id':'BINANCE.SPOT.PUBLIC','product':'SPOT','quote_asset':'USDT','symbol':'ZZTESTUSDT','base_asset':'ZZTEST','timeframe_seconds':86400,'warmup_start_ms':m.W.p.START,'warmup_end_exclusive_ms':m.OPEN,'fixed_days':60,'scope':'HISTORICAL_PREHEAT_ONLY_NOT_INDEPENDENT'}
q=urllib.parse.parse_qs(urllib.parse.urlsplit(m.endpoint(b)).query)
check(q=={'symbol':['ZZTESTUSDT'],'interval':['1d'],'startTime':[str(m.OPEN)],'endTime':[str(m.END-1)],'timeZone':['0'],'limit':['1']})
r=[m.OPEN,'10','12','9','11','100',m.END-1,'1000',10,'30','300','0']
def raw(rows):return json.dumps(rows).encode()
e=m.parse_row(raw([r]),b,123);check(e['phase']=='ARRIVAL_REFERENCE_OBSERVATION' and e['received_mono_ns']==123)
failed(lambda:m.parse_row(raw([]),b,123),'ONE_COMPLETE_DAY')
failed(lambda:m.parse_row(raw([r,r]),b,123),'ONE_COMPLETE_DAY')
failed(lambda:m.parse_row(raw([[m.OPEN-m.C.DAY]+r[1:]]),b,123),'SOURCE_LABEL')
failed(lambda:m.parse_row(raw([r[:6]+[m.END]+r[7:]]),b,123),'SOURCE_LABEL')
bad=r.copy();bad[2]='5';failed(lambda:m.parse_row(raw([bad]),b,123),'SOURCE_OHLCV')
failed(lambda:m.parse_row(raw([r]),b,0),'MONO')
ri={**init,'start_mono_ns':100}
m.receipt_guard(m.START+1,'BOOT_SYNTH',ri,110,111);check(True)
failed(lambda:m.receipt_guard(m.STOP,'BOOT_SYNTH',ri,110,111),'RECEIPT_OUTSIDE_FIXED_WINDOW')
failed(lambda:m.receipt_guard(m.STOP+20000,'BOOT_SYNTH',ri,110,111),'RECEIPT_OUTSIDE_FIXED_WINDOW')
failed(lambda:m.receipt_guard(m.START+1,'OTHER',ri,110,111),'BOOT_CHANGED_HOLD')
failed(lambda:m.receipt_guard(m.START+1,'BOOT_SYNTH',ri,100,111),'RECEIPT_MONO_HOLD')
failed(lambda:m.receipt_guard(m.START+1,'BOOT_SYNTH',ri,112,111),'RECEIPT_MONO_HOLD')
print(json.dumps({'status':'PASS_SYNTHETIC_ONCE_TIMER_GUARDS','checks':N,'network_requests':0,'actual_source_observations':0,'installed':False,'started':False,'real_orders':0}))
