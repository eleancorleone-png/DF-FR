"""Fixed Connors R2 cross-domain price-reference diagnostic, no live trading."""
import argparse,csv,datetime as dt,hashlib,io,json,math,os,stat,importlib.util
from decimal import Decimal,getcontext
from pathlib import Path
getcontext().prec=64
DAY=dt.timedelta(days=1)
START=dt.date(2017,1,1)
PHASES={'DEV':(dt.date(2018,1,1),dt.date(2022,12,31)),'OBS':(dt.date(2023,1,1),dt.date(2025,12,31))}
ROOT=Path('/home/northstarlab')
TREND=ROOT/'df-fr-ebr-trend-20261228-private/trend.py'
READER=ROOT/'df-fr-x07a-20261227-private/x07a.py'
INPUT=READER.parent/'private-input'
PINS={'trend':'f499ce74968851653e0d2094d8201cc557c91d6e94a7afe5da3988ff12a92c6b','reader':'e0ec5e04a9e50b87d98674a63c51b89d80bb1d8da28a06169b27a71cd34516fc'}
ASSETS=('BTC','ETH')
ARMS=('R2','R2_NO_TREND','SMA200_GATE','HOLD','CASH')
FEES=(0.,.0025)
class Hold(Exception):pass
def need(x,why):
 if not x:raise Hold(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def filepin(p,h):
 need(p.is_file() and not p.is_symlink(),'PIN_FILE')
 b=p.read_bytes();need(sha(b)==h,'PIN_HASH');return b
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def save(path,x):
 b=canon(x)
 with path.open('xb')as f:f.write(b);f.flush();os.fsync(f.fileno())
 need(path.read_bytes()==b,'WRITE_READBACK');return sha(b)
def module():
 filepin(TREND,PINS['trend']);filepin(READER,PINS['reader'])
 s=importlib.util.spec_from_file_location('prior_hma_fixed',TREND);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m,m.load_reader(READER)
def days(a,b):return [a+i*DAY for i in range((b-a).days+1)]
def load(rd,asset,end):
 need(INPUT.is_dir() and not INPUT.is_symlink() and stat.S_IMODE(INPUT.stat().st_mode)==0o700,'INPUT_MODE')
 p=INPUT/(asset.lower()+'.csv')
 need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,'PRICE_FILE')
 try:
  raw=rd.read_bytes(p,asset) # exact prior bytes/blob pins, no market request
 except rd.Hold:
  raise Hold('SOURCE_PIN_MISMATCH') from None
 r=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')));need(r.fieldnames is not None and {'time','PriceUSD'}<=set(r.fieldnames),'SOURCE_COLUMNS')
 prices={}
 for row in r:
  t=dt.datetime.fromisoformat(row['time'].replace('Z','+00:00'));d=t.date()
  if not START<=d<=end:continue
  need((t.hour,t.minute,t.second,t.microsecond)==(0,0,0,0) and (t.utcoffset() is None or t.utcoffset()==dt.timedelta(0)),'DATE_UTC')
  need(d not in prices,'DUP_DATE')
  v=Decimal(row['PriceUSD']);need(v.is_finite() and v>0,'PRICE_DOMAIN');prices[d]=v
 need(sorted(prices)==days(START,end),'DATE_COVERAGE')
 return prices
def rsi(g,l):
 return Decimal(50) if g==l==0 else Decimal(100) if l==0 else Decimal(0) if g==0 else Decimal(100)*g/(g+l)
def indicators(p):
 ds=sorted(p);out={};g=l=Decimal(0);rolling=Decimal(0)
 for k,d in enumerate(ds):
  v=p[d];rolling+=v
  if k>=200:rolling-=p[ds[k-200]]
  if k>=1:
   z=v-p[ds[k-1]];up=max(z,Decimal(0));down=max(-z,Decimal(0))
   if k<=2:
    g+=up/2;l+=down/2
   else:g=(g+up)/2;l=(l+down)/2
  if k>=2:out[d]=(rsi(g,l),v>rolling/200 if k>=199 else None)
 return out
def entry(ind,s):
 a,b,c=[ind[s-i*DAY][0] for i in (2,1,0)]
 return a<65 and a>b>c
def targets(p,first,last):
 ind=indicators(p);state={k:0 for k in ARMS};rows={k:[] for k in ARMS};stats={k:{'entries':0,'threshold_or_gate_exits':0,'forced_phase_exit':0,'holding_days':0,'closed_trade_durations':[]} for k in ARMS};start={k:None for k in ARMS}
 for d in days(first,last):
  s=d-2*DAY # signal at t, position at t+1 reference, earns t+1→t+2
  r,trend=ind[s];need(trend is not None,'WARMUP')
  desired={'HOLD':1,'CASH':0,'SMA200_GATE':int(trend)}
  for k,gated in [('R2',True),('R2_NO_TREND',False)]:
   desired[k]=(0 if r>75 else 1) if state[k] else int(entry(ind,s) and (trend or not gated))
  move=math.log(float(p[d]))-math.log(float(p[d-DAY]))
  for k in ARMS:
   old=state[k];w=desired[k];turn=abs(w-old);q=stats[k]
   if old==0 and w==1:q['entries']+=1;start[k]=d
   if old==1 and w==0:
    q['threshold_or_gate_exits']+=1;q['closed_trade_durations'].append((d-start[k]).days);start[k]=None
   q['holding_days']+=w;state[k]=w
   if d==last and w:
    turn+=w;q['forced_phase_exit']+=1;q['closed_trade_durations'].append((d-start[k]).days+1)
   rows[k].append((d,None,float(w),float(w)*move,float(turn)))
 return rows,stats
def summarize(m,rows,stats):
 out={}
 for k in ARMS:
  q=stats[k];dur=q.pop('closed_trade_durations')
  need(len(dur)==q['entries'] and sum(dur)==q['holding_days'],'TRADE_COUNTS')
  out[k]={'trade_counts':q,'mean_holding_days':sum(dur)/len(dur) if dur else None,'median_holding_days':__import__('statistics').median(dur) if dur else None,'metrics':{str(f):m.summary(rows[k],f)for f in FEES}}
 return out
def validate_seal(path,pin):
 b=filepin(path,pin);z=json.loads(b)
 need(z['status']=='EXPOSED_HISTORICAL_DESCRIPTIVE_ONLY' and z['phase']=='DEV' and z['formal_qualification']=='NOT_EVALUATED','DEV_SEAL')
 return pin
def main():
 a=argparse.ArgumentParser();a.add_argument('--phase',choices=PHASES,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--dev-receipt',type=Path);a.add_argument('--dev-receipt-sha');x=a.parse_args()
 os.umask(0o077)
 try:
  need(not x.output.exists(),'OUTPUT_EXISTS')
  if x.phase=='OBS':need(x.dev_receipt is not None and x.dev_receipt_sha is not None,'DEV_REQUIRED');validate_seal(x.dev_receipt,x.dev_receipt_sha)
  else:need(x.dev_receipt is None and x.dev_receipt_sha is None,'NO_PARENT_DEV')
  phase_start,end=PHASES[x.phase];m,rd=module();out={}
  for asset in ASSETS:
   p=load(rd,asset,end);rows,stats=targets(p,phase_start,end);out[asset]=summarize(m,rows,stats)
  result={'status':'EXPOSED_HISTORICAL_DESCRIPTIVE_ONLY','phase':x.phase,'score_first':phase_start.isoformat(),'score_last':end.isoformat(),'dev_parent_sha':x.dev_receipt_sha,'assets':out,'scope':'REFERENCE_LOG_PROXY_NOT_EXECUTABLE_PRICE_OR_NAV','formal_qualification':'NOT_EVALUATED','independent_financial_evidence':'NOT_ESTABLISHED','new_market_gets':0,'raw_output':0,'real_orders':0,'frozen_reads':0}
  print(json.dumps({'status':result['status'],'receipt_sha256':save(x.output,result),'phase':x.phase,'days':len(days(phase_start,end)),'assets':2,'arms':len(ARMS),'cost_points':2,'main_runs':1}))
 except Hold as e:
  print(json.dumps({'status':'HOLD','reason':str(e),'main_runs':0}));raise SystemExit(2) from None
 except (OSError,ValueError,KeyError,ArithmeticError,UnicodeError,csv.Error,RuntimeError,TypeError,AttributeError) as e:
  print(json.dumps({'status':'HOLD','reason_class':type(e).__name__,'main_runs':0}));raise SystemExit(2) from None
if __name__=='__main__':main()

