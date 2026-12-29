"""One prospective daily source observation. No automatic retry; no real orders."""
import datetime as D,sys,os,time,json,re,urllib.parse,importlib.util
from pathlib import Path
from fractions import Fraction as F
R=Path(__file__).resolve().parent;CROOT=R.parent
P=Path.home()/'df-fr-daily-prototype-public-warmup-20261229-private'
sys.path.insert(0,str(CROOT));import consumer as C
sys.path.insert(0,str(P))
def load():
 assert C.sha(P/'warmup-entry.py')=='cc1048914a3a8f41f64918777cac4c6d315cbeee1d9c34fec6b500923d814c67'
 s=importlib.util.spec_from_file_location('prior_public_fetch',P/'warmup-entry.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
W=load()
OPEN=int(D.datetime(2026,12,29,tzinfo=D.timezone.utc).timestamp())*1000;END=OPEN+C.DAY
START=END+120000;STOP=END+300000
def need(ok,s):
 if not ok:raise ValueError(s)
def guard(wall,boot,init,previous):
 need(type(wall)is int and START<=wall<STOP,'MISSED_OR_PREMATURE_FIXED_WINDOW')
 need(boot==init['session'],'BOOT_CHANGED_HOLD')
 need(init['phase']=='ARRIVAL_REFERENCE_OBSERVATION' and init['index']==0 and init['state']['last_open_ms']+C.DAY==OPEN and init['decision'] is None and not init['accounts'] and init['state']['warmup_count']==60,'PRELOCK_STATE')
 need(not previous,'ALREADY_ATTEMPTED_OR_OBSERVED')
def receipt_guard(wall,boot,init,rx,mono):
 need(type(wall)is int and START<=wall<STOP,'RECEIPT_OUTSIDE_FIXED_WINDOW')
 need(boot==init['session'],'BOOT_CHANGED_HOLD')
 need(type(rx)is int and type(mono)is int and init['start_mono_ns']<rx<=mono,'RECEIPT_MONO_HOLD')
def endpoint(b):
 W.validate_binding(b);need(b['warmup_end_exclusive_ms']==OPEN,'INTENDED_DAY')
 return W.BASE+'?'+urllib.parse.urlencode({'symbol':b['symbol'],'interval':'1d','startTime':OPEN,'endTime':END-1,'timeZone':'0','limit':1})
def parse_row(raw,b,rx):
 rows=W.parse(raw);need(type(rows)is list and len(rows)==1,'ONE_COMPLETE_DAY')
 r=rows[0];need(type(r)is list and len(r)==12 and type(r[0])is int and type(r[6])is int and r[0]==OPEN and r[6]==END-1,'SOURCE_LABEL')
 o,h,l,c,v,q,tb,tq=map(W.fnum,[r[1],r[2],r[3],r[4],r[5],r[7],r[9],r[10]])
 need(0<l<=min(o,c)<=max(o,c)<=h and 0<=tb<=v and 0<=tq<=q and type(r[8])is int and r[8]>=0,'SOURCE_OHLCV')
 need(type(rx)is int and rx>0,'MONO')
 return {'source_id':b['source_id'],'symbol':b['symbol'],'timeframe_seconds':86400,'open_ms':OPEN,'end_exclusive_ms':END,'closed':True,'ohlc':r[1:5],'phase':'ARRIVAL_REFERENCE_OBSERVATION','received_mono_ns':rx}
def actual():
 os.umask(0o077)
 lock=C.read(R/'lock.json');auth=C.read(R/'authorization.json')
 need(auth=={'scope':'ONE_FIXED_FUTURE_DAILY_OBSERVATION_ONLY','lock_sha256':C.sha(R/'lock.json')},'AUTH')
 for f,h in lock['public_files'].items():need(C.sha(R/f)==h,'PUBLIC_LOCK')
 pl=C.read(CROOT/'binding-lock.private.json');init=C.read(CROOT/'initial.private.json')
 for f,key in [('initial.private.json','prepared_state_sha256'),('consumer.py','consumer_sha256'),('daily-core.py','derived_core_sha256'),('protocol.json','protocol_sha256')]:need(C.sha(CROOT/f)==pl[key],'PREHEAT_LOCK')
 need(C.sha(C.K)==pl['faber_sha256'] and C.sha(P/'warmup-state.private.json')==pl['origin_state_sha256'] and C.sha(P/'binding.private.json')==pl['origin_binding_sha256'],'ORIGIN_LOCK')
 b=C.read(P/'binding.private.json');need(b==W.p.bind(),'SOURCE_IDENTITY_CHANGED')
 need(all(init['state']['binding'][k]==b[k] for k in ('source_id','symbol','timeframe_seconds')),'IDENTITY')
 boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip()
 # The first intended UTC day was only partially covered by the minute stream at binding.
 # No fabricated reconstruction; one exact-label public request is the approved fallback.
 guard(time.time_ns()//1000000,boot,init,(R/'attempt-reservation.json').exists() or any(CROOT.glob('record-*')) or any(CROOT.glob('commit-*')))
 url=endpoint(b);C.store(R/'attempt-reservation.json',{'one_attempt':True,'scope':auth['scope']})
 requests=0
 try:
  requests=1;raw,rx=W.fetch(url)
  receipt_guard(time.time_ns()//1000000,Path('/proc/sys/kernel/random/boot_id').read_text().strip(),init,rx,time.monotonic_ns())
  with (R/'day.private.json').open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
  need((R/'day.private.json').read_bytes()==raw,'PRIVATE_READBACK')
  e=parse_row(raw,b,rx);need(rx>init['start_mono_ns'],'ARRIVAL_BEFORE_BIND')
  receipt_guard(time.time_ns()//1000000,Path('/proc/sys/kernel/random/boot_id').read_text().strip(),init,rx,time.monotonic_ns())
  result=C.append(CROOT,e,boot,rx)
  need(result['index']==1 and result['reference_account_intervals']==0,'FIRST_OBS_NO_REFERENCE_SCORING')
  out={'status':'PASS_FIRST_DAILY_OBSERVATION_TARGET_ONLY','requests':requests,'observations':1,'reference_intervals':0,'real_orders':0,'market_values_output':0,'absolute_clock':'HOLD'}
 except W.Stop as e:out={'status':'HOLD_PERMANENT_ATTEMPT','reason':e.code,'requests':requests,'real_orders':0}
 except Exception:out={'status':'HOLD_PERMANENT_ATTEMPT','reason':'LOCAL_SOURCE_OR_CONSUMER_CONTRACT','requests':requests,'real_orders':0}
 C.store(R/'technical.json',out);print(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 try:
  need(sys.argv[1]=='actual','MODE');actual()
 except Exception:
  print(json.dumps({'status':'HOLD_LOCAL_PRECONDITION','requests':0,'real_orders':0}));raise SystemExit(1) from None
