"""One new fixed Lane03 daily cohort source. No model, ledger, order or automatic retry.
Default import has no I/O or network. Actual stages require distinct exact authorization markers.
"""
import os,sys,json,re,time,stat,hashlib,uuid,fcntl,datetime,ssl,urllib.parse,urllib.request,importlib.util
from pathlib import Path
from decimal import Decimal
DAY=86400000
def ms(s):return int(datetime.datetime.fromisoformat(s+'T00:00:00+00:00').timestamp()*1000)
FIRST=ms('2026-12-31');START=FIRST-60*DAY;LIVE_CLOSE=FIRST+DAY
CLOCK='ARRIVAL_ONLY_ABSOLUTE_HOLD'
SCHEMA='DF_FR_DUAL_PHASE_DAILY_RECEIPT_V1'
H=Path.home();R=Path(__file__).resolve().parent
FWD=H/'df-fr-sixteen-forward-lane03-20261230-private'
P=H/'df-fr-daily-prototype-public-warmup-20261229-private'
W=P/'warmup-entry.py';T=H/'df-fr-shared-transport-r2-20261229-private/transport_r2.py';PARSER=H/'df-fr-binance-arrival-reference-20261229-private/capture.py'
CLOCK_CODE=R/'clock_authority_r2.py'
CLOCK_PIN='f4f5ebe8c26f2102b19102a05d3bb2dfceb29c12113b5b70be0ec6a8d72b32c0'
PINS={CLOCK_CODE:CLOCK_PIN,FWD/'forward.py':'5b065e39e8bee22b2c88cfa30c51cd418474cd454cd6dec2a3590fcf1d815c71',W:'cc1048914a3a8f41f64918777cac4c6d315cbeee1d9c34fec6b500923d814c67',T:'d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3',PARSER:'4bcc7e9380e7a1b3fa449b90a4d2f8d774000da24961c69e3fe678cb2455d0b3'}
def need(v,e):
 if not v:raise ValueError(e)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def read(p):
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRIVATE_FILE')
 return json.loads(p.read_bytes())
def write(p,data,created=None):
 need(p.parent.is_dir() and not p.parent.is_symlink() and stat.S_IMODE(p.parent.stat().st_mode)==0o700,'PRIVATE_ROOT')
 fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:
  if created is not None:created()
  f.write(data);f.flush();os.fsync(f.fileno())
 d=os.open(p.parent,os.O_DIRECTORY)
 try:os.fsync(d)
 finally:os.close(d)
 need(p.read_bytes()==data,'READBACK')
def save(p,obj,created=None):write(p,canon(obj),created)
def load(path,name):
 need(digest(path.read_bytes())==PINS[path],'PIN')
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def boot():return Path('/proc/sys/kernel/random/boot_id').read_text().strip()
def wall():return time.time_ns()//1000000
def clocks():return wall(),time.monotonic_ns()
def identity(i):
 need(i['venue']=='BINANCE' and i['product']=='SPOT' and i['quote_asset']==i['settle_asset']=='USDT' and i['source_id']=='BINANCE.SPOT.PUBLIC' and i['base_asset'] not in ('BTC','ETH','SOL') and i['symbol']==i['base_asset']+'USDT' and re.fullmatch('[A-Z0-9]{1,30}USDT',i['symbol']),'IDENTITY')
 return i
def source_binding():
 wsenv=H/'df-fr-binance-ws-qualification-20261229-private/venv';need(Path(sys.executable)==wsenv/'bin/python' and Path(sys.prefix)==wsenv,'WS_INTERPRETER')
 # Exact mature runtime is appended, not prepended: primary transport remains fixed wsenv 1.9.2.
 native=H/'df-fr-mature-daily-prototypes-20261229-private/venv/lib/python3.12/site-packages';need(native.is_dir(),'NATIVE_BINDING_DEPENDENCY')
 if str(native) not in sys.path:sys.path.append(str(native))
 sys.path.insert(0,str(FWD));need(digest((FWD/'consumer.py').read_bytes())=='206af70c5016ab714f1dff9d85083be53d68c2f3afe9f051ad023ce41f1f9e8d','CONSUMER_PIN')
 f=load(FWD/'forward.py','fixed_lane03_binding');need(all(f.C.h(p)==v for p,v in f.C.PINS.items()),'NATIVE_BINDING_PINS')
 import websocket
 need(websocket.__version__=='1.9.2' and Path(websocket.__file__).is_relative_to(wsenv),'WS_VERSION_OR_ORIGIN')
 b=f.source_binding();f.source_unheld();e=f.service_witness();f.guard(e,time.monotonic_ns()+5*10**9)
 return identity(b['identity']),f
def decimal(s):
 need(type(s)is str and 0<len(s)<=48 and re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.[0-9]+)?',s),'DECIMAL')
 x=Decimal(s);need(x.is_finite() and 0<=x<=Decimal('1e15'),'DECIMAL_RANGE');return x
def values(o,h,l,c,v,q,tb,tq):
 o,h,l,c,v,q,tb,tq=map(decimal,(o,h,l,c,v,q,tb,tq))
 need(0<l<=min(o,c)<=max(o,c)<=h and 0<=tb<=v and 0<=tq<=q,'OHLCV_RELATION')
def row(index,start,o,h,l,c,v):return dict(index=index,open_ms=start,end_exclusive_ms=start+DAY,closed=True,ohlc=[o,h,l,c],base_qty=v)
def parse_history(rows):
 need(type(rows)is list and len(rows)==60,'HISTORY_COUNT')
 out=[]
 for i,r in enumerate(rows):
  t=START+i*DAY
  need(type(r)is list and len(r)==12 and type(r[0]) is int and type(r[6]) is int and r[0]==t and r[6]==t+DAY-1,'HISTORY_LABEL')
  need(type(r[8]) is int and r[8]>=0,'TRADE_COUNT')
  values(r[1],r[2],r[3],r[4],r[5],r[7],r[9],r[10])
  out.append(row(i,t,*r[1:6]))
 return out
def parse_live(o,symbol,label,index):
 need(type(o)is dict and o.get('e')=='kline' and o.get('s')==symbol,'EVENT_TYPE')
 k=o.get('k');need(type(k)is dict and k.get('s')==symbol and k.get('i')=='1d' and type(k.get('x')) is bool,'EVENT_SCHEMA')
 t,u,e=k.get('t'),k.get('T'),o.get('E')
 need(all(type(x)is int for x in (t,u,e)) and t%DAY==0 and u==t+DAY-1 and e>=t,'SOURCE_CLOCK')
 if not k['x']:
  need(t in (label,label+DAY),'UNEXPECTED_LABEL');return None
 need(t==label and e>=u,'CLOSED_LABEL')
 values(k['o'],k['h'],k['l'],k['c'],k['v'],k['q'],k['V'],k['Q'])
 return row(index,t,k['o'],k['h'],k['l'],k['c'],k['v'])
def scope(i,bid,epoch):
 return dict(source_id=i['source_id'],venue=i['venue'],instrument=i['symbol'],product='SPOT',timeframe_seconds=86400,base_unit='base_qty',boot_id=bid,source_epoch=epoch)
def make_history(sc,raw,rows,rx,co):
 need(rx[0]<=co[0] and rx[1]<co[1],'LOCAL_RECEIVE_COMMIT')
 return dict(schema='HISTORY_SINGLE_BATCH_WARMUP_ONLY',**sc,source_batch_id='fixed-cohort-single-rest-preheat',source_batch_sha256=digest(raw),received_wall_ms=rx[0],received_mono_ns=rx[1],commit_wall_ms=co[0],commit_mono_ns=co[1],rows=rows)
def make_live(sc,r,prior,rx,co):
 need(prior['commit_wall_ms']<rx[0]<=co[0] and prior['commit_mono_ns']<rx[1]<co[1],'LIVE_LOCAL_CLOCK')
 return dict(**r,source_id=sc['source_id'],boot_id=sc['boot_id'],source_epoch=sc['source_epoch'],received_wall_ms=rx[0],received_mono_ns=rx[1],commit_wall_ms=co[0],commit_mono_ns=co[1])
def checked_plan(root):
 q=read(root/'cohort-lock.private.json');i,_=source_binding()
 need(q['identity']==i and q['source_code_sha256']==digest(Path(__file__).read_bytes()) and q['clock_code_sha256']==CLOCK_PIN and digest(CLOCK_CODE.read_bytes())==CLOCK_PIN and q['first_live_open_ms']==FIRST and q['boot_id']==boot() and q['scope']=='NEW_LANE03_DAILY_ARRIVAL_REFERENCE_ONLY','COHORT_LOCK')
 return q
OWNED_STAGE=None
def own(stage):
 global OWNED_STAGE
 OWNED_STAGE=stage
def marker(root,stage,q):
 a=read(root/(stage+'-authorization.json'))
 need(a=={'scope':'ONE_NEW_DAILY_SOURCE_STAGE_ONLY','stage':stage,'cohort_lock_sha256':digest((root/'cohort-lock.private.json').read_bytes()),'source_code_sha256':q['source_code_sha256']},'AUTH')
 need(not (root/'terminal-hold.json').exists(),'TERMINAL_HOLD')
 save(root/(stage+'-reservation.json'),{'scope':stage,'max_requests':1},lambda:own(stage))
def prepare(root):
 need(wall()<FIRST and not any(root.iterdir()),'PRELOCK_TIME_OR_EXISTS')
 i,_=source_binding()
 q=dict(scope='NEW_LANE03_DAILY_ARRIVAL_REFERENCE_ONLY',identity=i,boot_id=boot(),source_epoch=str(uuid.uuid4()),first_live_open_ms=FIRST,source_code_sha256=digest(Path(__file__).read_bytes()),clock_code_sha256=CLOCK_PIN)
 save(root/'cohort-lock.private.json',q)
def history_closure_authority(root,q):
 return load(CLOCK_CODE,'fixed_history_clock').verify(root,q,FIRST,sys.modules[__name__])
def clock_stage(root):
 q=checked_plan(root);load(CLOCK_CODE,'fixed_history_clock').actual(root,q,sys.modules[__name__])
def window(q,lo,hi,deadline):
 need(lo<=wall()<hi and time.monotonic_ns()<deadline and boot()==q['boot_id'],'SOURCE_STAGE_WINDOW_OR_BOOT')
def history(root):
 q=checked_plan(root);need(FIRST+120000<=wall()<FIRST+300000,'WARMUP_WINDOW')
 deadline=time.monotonic_ns()+(FIRST+300000-wall())*10**6
 guard=lambda:window(q,FIRST+120000,FIRST+300000,deadline)
 guard()
 history_closure_authority(root,q)
 sys.path.insert(0,str(P));w=load(W,'fixed_history_transport')
 sc=scope(q['identity'],q['boot_id'],q['source_epoch'])
 url=w.BASE+'?'+urllib.parse.urlencode({'symbol':sc['instrument'],'interval':'1d','startTime':START,'endTime':FIRST-1,'timeZone':'0','limit':60})
 marker(root,'history',q)
 proof=history_closure_authority(root,q);guard();sent=clocks()
 need(proof['valid_from_mono_ns']<=sent[1]<proof['valid_until_mono_ns'] and boot()==q['boot_id'],'HISTORY_REQUEST_CLOCK')
 raw,mono=w.fetch(url);rx=(wall(),mono)
 need(sent[0]<=rx[0] and sent[1]<rx[1],'HISTORY_SEND_RECEIVE_ORDER')
 need(FIRST+120000<=rx[0]<FIRST+300000 and boot()==q['boot_id'],'WARMUP_RECEIPT_WINDOW')
 rows=parse_history(w.parse(raw));guard();write(root/'history-source.private.bin',raw);guard();co=clocks()
 need(co[0]<FIRST+300000 and boot()==q['boot_id'],'WARMUP_COMMIT_WINDOW')
 hist=make_history(sc,raw,rows,rx,co)
 guard();save(root/'history-request.private.json',{'schema':'ONE_HISTORY_REQUEST_PROOF','source_epoch':q['source_epoch'],'boot_id':q['boot_id'],'clock_authority_sha256':digest((root/'history-closure-authority.private.json').read_bytes()),'send_wall_ms':sent[0],'send_mono_ns':sent[1],'received_wall_ms':rx[0],'received_mono_ns':rx[1],'commit_wall_ms':co[0],'commit_mono_ns':co[1]})
 guard();save(root/'history.private.json',hist);guard()
 b=dict(**sc,clock_state=CLOCK,source_lock_sha256=digest((root/'cohort-lock.private.json').read_bytes()),history_batch_sha256=digest(canon(hist)))
 save(root/'binding.private.json',b);guard()
 guard();save(root/'history-technical.json',{'status':'PASS_EXPOSED_PREHEAT_ONLY','rows':60,'batch_requests':1,'live_rows':0,'market_values_output':0,'real_orders':0})
 guard();save(root/'history-final-witness.private.json',{'status':'FINAL_HISTORY_COMMIT','history_sha256':digest((root/'history.private.json').read_bytes()),'binding_sha256':digest((root/'binding.private.json').read_bytes()),'request_sha256':digest((root/'history-request.private.json').read_bytes())})
 guard()
def verify_history(root,q,hist,b):
 sc=scope(q['identity'],q['boot_id'],q['source_epoch'])
 need(b==dict(**sc,clock_state=CLOCK,source_lock_sha256=digest((root/'cohort-lock.private.json').read_bytes()),history_batch_sha256=digest(canon(hist))),'HISTORY_BINDING')
 need(read(root/'history-authorization.json')=={'scope':'ONE_NEW_DAILY_SOURCE_STAGE_ONLY','stage':'history','cohort_lock_sha256':b['source_lock_sha256'],'source_code_sha256':q['source_code_sha256']} and read(root/'history-reservation.json')=={'scope':'history','max_requests':1},'HISTORY_REQUEST_AUTHORITY')
 req=read(root/'history-request.private.json');need(set(req)=={'schema','source_epoch','boot_id','clock_authority_sha256','send_wall_ms','send_mono_ns','received_wall_ms','received_mono_ns','commit_wall_ms','commit_mono_ns'} and req['schema']=='ONE_HISTORY_REQUEST_PROOF' and req['source_epoch']==q['source_epoch'] and req['boot_id']==boot()==q['boot_id'] and req['clock_authority_sha256']==digest((root/'history-closure-authority.private.json').read_bytes()),'HISTORY_REQUEST_BINDING')
 need(all(type(req[k])is int for k in set(req)-{'schema','source_epoch','boot_id','clock_authority_sha256'}) and FIRST+120000<=req['send_wall_ms']<=req['received_wall_ms']<=req['commit_wall_ms']<FIRST+300000 and req['send_mono_ns']<req['received_mono_ns']<req['commit_mono_ns'],'HISTORY_PAST_WINDOW_OR_ORDER')
 load(CLOCK_CODE,'fixed_past_history_clock').verify(root,q,FIRST,sys.modules[__name__],at_mono=req['send_mono_ns'],at_wall=req['send_wall_ms'])
 rawfile=root/'history-source.private.bin';need(rawfile.is_file() and not rawfile.is_symlink() and stat.S_IMODE(rawfile.stat().st_mode)==0o600,'HISTORY_RAW')
 raw=rawfile.read_bytes();sys.path.insert(0,str(P));w=load(W,'fixed_history_reparse')
 expected=make_history(sc,raw,parse_history(w.parse(raw)),(req['received_wall_ms'],req['received_mono_ns']),(req['commit_wall_ms'],req['commit_mono_ns']))
 need(hist==expected and hist['rows'][-1]['end_exclusive_ms']==FIRST,'HISTORY_RAW_REPARSE')
 need(read(root/'history-final-witness.private.json')=={'status':'FINAL_HISTORY_COMMIT','history_sha256':digest((root/'history.private.json').read_bytes()),'binding_sha256':digest((root/'binding.private.json').read_bytes()),'request_sha256':digest((root/'history-request.private.json').read_bytes())},'HISTORY_FINAL_WITNESS')
 return sc
def live(root):
 q=checked_plan(root);need(LIVE_CLOSE-120000<=wall()<LIVE_CLOSE-30000,'LIVE_CONNECT_WINDOW')
 hist=read(root/'history.private.json');b=read(root/'binding.private.json');sc=verify_history(root,q,hist,b)
 need(LIVE_CLOSE-120000<=wall()<LIVE_CLOSE-30000 and boot()==q['boot_id'],'LIVE_CONNECT_WINDOW_RECHECK')
 t=load(T,'fixed_ws_transport');parser=load(PARSER,'fixed_json_parser')
 need(not urllib.request.getproxies(),'NETWORK_ENV')
 marker(root,'live-first',q)
 # One dedicated 1d stream, not the minute source fence or shared socket. No reconnect.
 source='wss://data-stream.binance.vision:443/ws/'+sc['instrument'].lower()+'@kline_1d'
 deadline=time.monotonic_ns()+430*10**9;ws=None
 guard=lambda:window(q,LIVE_CLOSE-120000,LIVE_CLOSE+300000,deadline)
 guard()
 try:
  import websocket
  websocket.enableTrace(False)
  ws=t.connect(source,timeout=10,redirect_limit=0,sslopt={'cert_reqs':ssl.CERT_REQUIRED,'check_hostname':True})
  need(ws.connected and ws.getstatus()==101 and wall()<LIVE_CLOSE,'LIVE_HANDSHAKE')
  cn=clocks();feed=t.Feed(ws,root/'transport-failures-technical.jsonl')
  while True:
   remain=(deadline-time.monotonic_ns())/1e9
   need(remain>0 and wall()<LIVE_CLOSE+300000 and boot()==q['boot_id'],'LIVE_DEADLINE')
   wire=feed.recv(min(20,remain));rx=clocks()
   need(cn[1]<rx[1] and rx[0]<LIVE_CLOSE+300000 and time.monotonic_ns()<deadline and boot()==q['boot_id'],'LIVE_RECEIVE')
   r=parse_live(parser.safe_json(wire),sc['instrument'],FIRST,len(hist['rows']))
   if r is None:continue
   guard();write(root/'live-first-source.private.bin',wire.encode());guard();co=clocks()
   need(co[0]<LIVE_CLOSE+300000 and co[1]<deadline and boot()==q['boot_id'],'LIVE_COMMIT_DEADLINE')
   x=make_live(sc,r,hist,rx,co);guard();save(root/'live-first-authority.private.json',{'closed_flag_verified':True,'source_event_private_sha256':digest(wire.encode()),'connection_wall_ms':cn[0],'connection_mono_ns':cn[1],'absolute_clock':CLOCK})
   guard();save(root/'receipt.private.json',{'schema':SCHEMA,'binding':b,'history':hist,'live':[x]})
   guard();save(root/'live-first-technical.json',{'status':'PASS_FIRST_ARRIVAL_REFERENCE_SOURCE_ONLY','history_rows':60,'live_rows':1,'closed_flag_verified':True,'ws_connections':1,'absolute_clock':'HOLD','market_values_output':0,'real_orders':0})
   break
 finally:
  if ws is not None:ws.shutdown()
 guard();save(root/'live-first-final-witness.private.json',{'status':'FINAL_LIVE_SOURCE_COMMIT','receipt_sha256':digest((root/'receipt.private.json').read_bytes()),'authority_sha256':digest((root/'live-first-authority.private.json').read_bytes())})
 guard()
def main():
 os.umask(0o077)
 need(len(sys.argv)==2 and sys.argv[1] in ('prepare','clock','history','live-first'),'MODE')
 root=R/'cohort-private'
 need(root.is_dir() and not root.is_symlink() and stat.S_IMODE(root.stat().st_mode)==0o700,'PRIVATE_ROOT')
 # Caller sets shared ordinary-user Python and pinned dependency path. One process fence for daily only.
 fd=os.open(R/'daily-cohort-process.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 locked=False
 try:
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);locked=True
  mode=sys.argv[1]
  need(not (root/'terminal-hold.json').exists(),'TERMINAL_HOLD')
  (prepare if mode=='prepare' else clock_stage if mode=='clock' else history if mode=='history' else live)(root)
 except Exception:
  if locked and OWNED_STAGE==sys.argv[1] and sys.argv[1] in ('clock','history','live-first') and not (root/'terminal-hold.json').exists():
   save(root/'terminal-hold.json',{'status':'HOLD_NO_RETRY','stage':sys.argv[1],'market_values_output':0,'real_orders':0})
  print('HOLD_NO_ACTUAL_QUALIFICATION');raise SystemExit(1) from None
 finally:os.close(fd)
if __name__=='__main__':main()
