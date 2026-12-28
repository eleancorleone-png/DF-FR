"""Fixed retrospective long/cash trend comparator; never a trading strategy deployment."""
import csv,datetime as dt,hashlib,io,json,math,random,stat,statistics,sys,time,importlib.util
from pathlib import Path
D=dt.timedelta(days=1)
ASSETS=("BTC","ETH")
START=dt.date(2017,1,1); END=dt.date(2025,12,31); FIRST=dt.date(2018,2,1)
PIN={"BTC":(2482497,"06495ff8e643432e6948b7b4686ce44fc106217287dabdc1b38351d9ddec46c3","5e50f336d268e1f3a38e9885b5aaef36de529700"),"ETH":(2121732,"46b18f3df967405374b1f6ee8a3d11ee1b7a5b176ac9fb4342caf6bf8648f2cc","d8e4f389b37626f432a923805e5cc5fa2ad5490b")}
READER_SHA="e0ec5e04a9e50b87d98674a63c51b89d80bb1d8da28a06169b27a71cd34516fc"
ARMS=("TREND","REVERSE","HOLD","HALF","CASH","RANDOM")
FEES=(0.,.0005,.001,.0025)
def need(x,why):
 if not x:raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def mean(x):return math.fsum(x)/len(x)
def days(a,b):return [a+i*D for i in range((b-a).days+1)]
def months(a,b):
 x=[]
 while a<=b:
  x.append(a);a=dt.date(a.year+(a.month==12),a.month%12+1,1)
 return x
def next_month(a):return dt.date(a.year+(a.month==12),a.month%12+1,1)
def load_reader(path):
 need(path.is_file() and not path.is_symlink(),"READER_FILE")
 need(sha(path.read_bytes())==READER_SHA,"READER_PIN")
 spec=importlib.util.spec_from_file_location("old_x07a_fixed",path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m
def load(rd,folder,asset):
 need(folder.is_dir() and not folder.is_symlink() and stat.S_IMODE(folder.stat().st_mode)==0o700,"INPUT_MODE")
 p=folder/(asset.lower()+".csv")
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,"FILE_MODE")
 raw=rd.read_bytes(p,asset)
 size,h,blob=PIN[asset]
 need(len(raw)==size and sha(raw)==h and hashlib.sha1(b"blob "+str(size).encode()+b"\0"+raw).hexdigest()==blob,"SOURCE_PIN")
 reader=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
 need(reader.fieldnames is not None and {"time","PriceUSD"}<=set(reader.fieldnames),"SOURCE_COLUMNS")
 prices={}
 for row in reader:
  t=dt.datetime.fromisoformat(row["time"].replace("Z","+00:00"));d=t.date()
  if not START<=d<=END:continue
  need((t.hour,t.minute,t.second,t.microsecond)==(0,0,0,0) and (t.utcoffset() is None or t.utcoffset()==dt.timedelta(0)),"DATE_UTC")
  need(d not in prices,"DATE_DUPLICATE");v=float(row["PriceUSD"]);need(math.isfinite(v) and v>0,"PRICE")
  prices[d]=math.log(v)
 need(sorted(prices)==days(START,END),"COVERAGE")
 return prices
def sign(p,t):
 a=t-2*D;b=dt.date(t.year-1,t.month,1)-2*D
 x=p[a]-p[b]
 return 1 if x>0 else -1 if x<0 else 0
def weights(p,t):
 s=sign(p,t);r=hashlib.sha256(("EBR-TREND-20261228:"+t.isoformat()).encode()).digest()[0]%2
 return {"TREND":float(s>0),"REVERSE":float(s<0),"HOLD":1.,"HALF":.5,"CASH":0.,"RANDOM":float(r)}
def calc(p):
 ms=months(FIRST,END);need(len(ms)==95,"MONTHS")
 rows={k:[] for k in ARMS};prev={k:0. for k in ARMS};retgroups={1:[],-1:[],0:[]};states={k:[] for k in ARMS}
 for t in ms:
  w=weights(p,t);ss=sign(p,t);dd=days(t,min(END,next_month(t)-D))
  gross=math.fsum(p[d]-p[d-D] for d in dd);retgroups[ss].append(gross)
  for k in ARMS:
   a=w[k];states[k].append(a)
   for d in dd:
    turn=abs(a-prev[k]);prev[k]=a
    if d==END:turn+=a
    rows[k].append((d,t,a,a*(p[d]-p[d-D]),turn))
 return rows,states,retgroups
def dd(v):
 s=peak=0.;worst=0.
 for x in v:
  s+=x;peak=max(peak,s);worst=max(worst,-math.expm1(s-peak))
 return worst
def summary(rows,fee):
 gross=math.fsum(r[3] for r in rows);turn=math.fsum(r[4] for r in rows);net=[r[3]-fee*r[4] for r in rows]
 return {"days":len(rows),"gross_log_proxy":gross,"turn_L1":turn,"hypothetical_fee_log":fee*turn,"net_log_proxy":math.fsum(net),"daily_exposure_mean":mean([r[2] for r in rows]),"drawdown_proxy":dd(net),"worst_daily_log_proxy":min(net)}
def bucket(rows,fee,ms):
 v={t:[] for t in ms}
 for _,t,_,g,k in rows:v[t].append(g-fee*k)
 return [math.fsum(v[t]) for t in ms]
def quant(v,p):
 a=sorted(v);z=(len(a)-1)*p;i=int(z);return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(z-i)
def paired(calcs):
 ms=months(FIRST,END);n=len(ms);rng=random.Random(202612281212);ix=[]
 for _ in range(2000):
  x=[]
  while len(x)<n:
   a=rng.randrange(n);x.extend((a+j)%n for j in range(12))
  ix.append(x[:n])
 out={}
 for f in FEES:
  deltas={}
  for asset in ASSETS:
   r=calcs[asset][0];a=bucket(r["TREND"],f,ms);b=bucket(r["HALF"],f,ms);deltas[asset]=[x-y for x,y in zip(a,b)]
  deltas["COMMON_EQUAL_ASSET_STATISTIC"]=[mean(v) for v in zip(*(deltas[a] for a in ASSETS))]
  out[str(f)]={}
  for k,d in deltas.items():
   boot=[mean([d[j] for j in i]) for i in ix]
   out[str(f)][k]={"mean_month_delta":mean(d),"positive_months":sum(v>0 for v in d),"paired_block95":[quant(boot,.025),quant(boot,.975)]}
 return out
def execute(reader,inputdir):
 b=time.perf_counter();cpu=time.process_time();rd=load_reader(reader)
 calcs={a:calc(load(rd,inputdir,a)) for a in ASSETS};out={}
 for a,(rr,state,g) in calcs.items():
  out[a]={"conditional_next_month":{"positive_trend":{"n":len(g[1]),"mean_gross_reference_log":mean(g[1]) if g[1] else None},"negative_trend":{"n":len(g[-1]),"mean_gross_reference_log":mean(g[-1]) if g[-1] else None},"zero_trend":{"n":len(g[0]),"mean_gross_reference_log":mean(g[0]) if g[0] else None}},"arms":{}}
  for k,v in rr.items():
   segs={"full":v,"2018_02_2022":[r for r in v if r[0].year<=2022],"2023_2025":[r for r in v if r[0].year>=2023]}
   out[a]["arms"][k]={"month_exposure_counts":{"0":state[k].count(0.),"0.5":state[k].count(.5),"1":state[k].count(1.)},"internal_month_target_changes":sum(x!=y for x,y in zip(state[k],state[k][1:])),"metrics":{n:{str(f):summary(z,f) for f in FEES} for n,z in segs.items()}}
 return {"status":"ACTUAL_RETROSPECTIVE_REFERENCE_TREND_DESCRIPTION","source_pins":PIN,"source_range":[START.isoformat(),END.isoformat()],"score_range":[FIRST.isoformat(),END.isoformat()],"months":95,"assets":out,"paired_trend_minus_half":paired(calcs),"fee_assumptions":FEES,"raw_rows_public":0,"formal_oos":False,"esa":False,"real_orders":0,"resource":{"wall_sec":time.perf_counter()-b,"cpu_sec":time.process_time()-cpu}}
def control():
 p={d:i*.001 for i,d in enumerate(days(START,END))}
 t=FIRST;before=weights(p,t);p[t]=9999.;p[t-D]=-9999.;need(weights(p,t)==before,"PREFIX")
 p={d:i*.001 for i,d in enumerate(days(START,END))};r,s,g=calc(p)
 need(len(s["TREND"])==95 and all(x==1 for x in s["TREND"]),"TREND_POSITIVE")
 need(all(x==0 for x in s["REVERSE"]),"REVERSE_ZERO")
 need(abs(summary(r["HOLD"],.0025)["net_log_proxy"]-((p[END]-p[FIRST-D])-.005))<1e-10,"HOLD_COST")
 need(summary(r["CASH"],.0025)["net_log_proxy"]==0.,"CASH")
 need(summary(r["HALF"],.0025)["turn_L1"]==1.,"HALF_L1")
 return {"checks":6,"raw_reads":0}
if __name__=="__main__":
 try:
  if sys.argv[1:]==["--control"]:print(json.dumps(control(),sort_keys=True))
  elif len(sys.argv)==4 and sys.argv[1]=="--execute":print(json.dumps(execute(Path(sys.argv[2]),Path(sys.argv[3])),sort_keys=True,allow_nan=False))
  else:raise ValueError("MODE")
 except (OSError,ValueError,UnicodeError,csv.Error) as e:
  print(json.dumps({"status":"HOLD","error_class":type(e).__name__}));sys.exit(1)
