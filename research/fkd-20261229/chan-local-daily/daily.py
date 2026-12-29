"""Daily local-only descriptive indicator comparison. No account or order interface."""
import datetime as dt,hashlib,json,math,os,sys
from pathlib import Path
import trial as T
SCHEMA='DF-FR.BINANCE.VISION.SEVEN_SPOT.DAILY.2019_2024.v1'
ASSETS=('CELR','ZEC')
WINDOWS=(('DEV','2020-01-01','2021-12-31'),('OBS','2022-01-01','2024-12-31'))
START='2019-05-01'
END='2024-12-31'
COSTS=(0,25)
def need(ok,code):
 if not ok:raise ValueError(code)
def dates(start,end):
 a=dt.date.fromisoformat(start);b=dt.date.fromisoformat(end)
 return [(a+dt.timedelta(days=i)).isoformat() for i in range((b-a).days+1)]
def read_pin(path,record):
 b=path.read_bytes()
 need(len(b)==record['bytes'] and hashlib.sha256(b).hexdigest()==record['sha256'],'SOURCE_PIN')
 return b
def read_rows(path):
 meta=json.loads((path/'capture-aggregate.private.json').read_bytes())
 read_pin(path/'manifest.private.json',meta['manifest'])
 p=json.loads(read_pin(path/'panel.private.json',meta['panel']))
 need(p['schema']==SCHEMA,'PANEL_SCHEMA')
 out={}
 days=dates(START,END)
 for ident in ASSETS:
  rows=p['daily'][ident];need(all(d in rows for d in days),'INCOMPLETE_CALENDAR')
  vals=[]
  for i,d in enumerate(days):
   r=rows[d];need(type(r) is list and len(r)==8,'ROW_SHAPE')
   need(r[0]==ident,'SYMBOL')
   # Prices only; other fields not used in indicators.
   need(all(not isinstance(x,bool) for x in r[1:5]),'NUMBER')
   vals.append(T.Bar(i+1,*map(float,r[1:5])))
  out[ident]=(days,vals)
 return out
def states(bars):
 hist,events=T.replay(bars)
 signals={a:[] for a in ('sealed','raw_pivot','breakout')}
 now={a:0 for a in signals}
 at={e['at']:e['type'] for e in events if e['kind']=='RIGHT_BAR_SEALED'}
 for i,b in enumerate(bars):
  e=at.get(b.time)
  if e is not None:now['sealed']=int(e=='BOTTOM')
  if i>=2:
   a,m,c=bars[i-2:i+1]
   top=m.high>max(a.high,c.high);bottom=m.low<min(a.low,c.low)
   if top != bottom:now['raw_pivot']=int(bottom)
  br=hist[i]['baseline']['breakout']
  if br in ('UP','DOWN'):now['breakout']=int(br=='UP')
  for k in signals:signals[k].append(now[k])
 signals.update({'cash':[0]*len(bars),'static':[1]*len(bars)})
 return signals,events
def lane(days,bars,signal,start,end,bp):
 first=days.index(start);last=days.index(end)
 exposure=0;wealth=1.;peak=1.;maxdd=0.;changes=0;fees=0.;path=[]
 # Only completed intervals within declared window: final day has no outgoing mark.
 for i in range(first,last):
  need(i>=2,'WARMUP')
  target=signal[i-2]
  need(target in (0,1),'TARGET')
  turnover=abs(target-exposure)
  fee=turnover*bp/10000
  gross=1+target*(bars[i+1].open/bars[i].open-1)
  net=(1-fee)*gross
  need(net>0 and math.isfinite(net),'NET_DOMAIN')
  wealth*=net;peak=max(peak,wealth);maxdd=max(maxdd,1-wealth/peak)
  changes+=turnover;fees+=fee
  path.append({'signal_available_close':days[i-2],'rebalance_open':days[i],'mark_open':days[i+1],'exposure':target,'turnover':turnover,'fee_fraction':fee,'gross_factor':gross,'net_factor':net,'wealth':wealth})
  exposure=target
 return {'wealth':wealth,'max_drawdown':maxdd,'changes':changes,'sum_fee_fractions':fees,'terminal_exposure':exposure,'terminal_liquidation_assumed':False,'intervals':len(path),'path':path}
def control():
 ds=dates('2019-12-28','2020-01-04')
 bs=[T.Bar(i+1,p,p+1,p-1,p) for i,p in enumerate((10,10,10,10,12,12,11,11))]
 s=[0,1,0,1,0,0,0,0]
 z=lane(ds,bs,s,'2020-01-01','2020-01-04',25)
 need([r['exposure'] for r in z['path']]==[0,1,0],'LAG')
 need(z['changes']==2 and not z['terminal_liquidation_assumed'],'TURNOVER')
 need(abs(z['wealth']-(1-.0025)**2*(11/12))<1e-12,'COST')
 need(z['intervals']==3 and z['path'][-1]['mark_open']=='2020-01-04','TERMINAL')
 # A raw outside middle bar is ambiguous, must not change target.
 raw=[T.Bar(1,3,4,2,3),T.Bar(2,3,5,1,3),T.Bar(3,3,4,2,3)]
 sig,_=states(raw)
 need(sig['raw_pivot']==[0,0,0],'AMBIGUOUS')
 print(json.dumps({'status':'PASS_SYNTHETIC_DAILY_CONTRACT','checks':5,'market_rows':0,'economic_results_exported':0}))
def main(src,out):
 need(not out.exists(),'NO_OVERWRITE')
 os.umask(0o077)
 out.mkdir(mode=0o700)
 try:
  table=read_rows(src)
  reports={}
  for ident,(days,bars) in table.items():
   sig,events=states(bars)
   reports[ident]={'events':events,'lanes':{}}
   for name,a,b in WINDOWS:
    reports[ident]['lanes'][name]={k:{str(bp):lane(days,bars,v,a,b,bp) for bp in COSTS} for k,v in sig.items()}
  # Recheck source identity, independent of output, before exclusive private save.
  meta=json.loads((src/'capture-aggregate.private.json').read_bytes())
  read_pin(src/'manifest.private.json',meta['manifest']);read_pin(src/'panel.private.json',meta['panel'])
  (out/'report.private.json').open('x',encoding='utf-8').write(json.dumps(reports,allow_nan=False,sort_keys=True))
 except Exception:
  print('HOLD_PRIVATE_LOCAL_FAILURE')
  return 2
 print('PASS_LOCAL_DESCRIPTIVE_REPORT_CREATED')
 return 0
if __name__=='__main__':
 if sys.argv[1:]==['control']:control()
 elif len(sys.argv)==4 and sys.argv[1]=='main':sys.exit(main(Path(sys.argv[2]),Path(sys.argv[3])))
 else:sys.exit(2)
