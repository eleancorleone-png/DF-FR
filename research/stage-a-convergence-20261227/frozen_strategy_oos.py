"""Frozen independent prospective replay of existing four-hour virtual price-proxy policies.
Only acquire after target window fully ended. No real trading, no tuning, no promotion."""
import argparse, datetime as dt, hashlib, importlib.util, json, math, sqlite3, time, urllib.request, urllib.error
from pathlib import Path
from decimal import Decimal as D
from fractions import Fraction as F
P=Path(__file__).resolve().parent
UTC=dt.timezone.utc
START=dt.datetime(2026,12,27,1,tzinfo=UTC);END=dt.datetime(2027,1,3,1,tzinfo=UTC);AFTER=dt.datetime(2027,1,3,3,tzinfo=UTC)
H=3600000;S=int(START.timestamp()*1000);T=int(END.timestamp()*1000);TIMES=tuple(range(S,T,H))
ASSETS=('PF_XBTUSD','PF_ETHUSD')
PINS={'kraken-cost-funded-integration.py':'f0b4e43a5ba23db658308cb85c573decb990864a7017ca4c4374fae83bc13f7f','funding-timestamp-statistics-export.py':'8603d6e9e6736539c127f0d1749d004f8bc9e33a2146e8d951a365b1a0cf6b6e','analytics-calibration-fixed.json':'9e1cab3b2a128573f9cfcf40e6888cbf148051b24e8e7681d44a3d72a84c33f2'}
def pin(name):
 b=(P/name).read_bytes();assert hashlib.sha256(b).hexdigest()==PINS[name],name;return b
def load_module(filename,name):
 pin(filename);s=importlib.util.spec_from_file_location(name,P/filename);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None
OPEN=urllib.request.build_opener(NoRedirect())
def fetch(url,p,manifest,kind,a):
 # No API credentials, no retries, bounded official public read after time guard.
 try:
  with OPEN.open(urllib.request.Request(url,headers={'Accept':'application/json'}),timeout=45) as r:
   assert r.status==200;raw=r.read(15_000_001);assert len(raw)<=15_000_000
  p.write_bytes(raw);manifest.append({'asset':a,'kind':kind,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'file':p.name,'fetched_utc':dt.datetime.now(UTC).isoformat()})
  time.sleep(1.1)
  return json.loads(raw,parse_float=D)
 except Exception as ex:
  manifest.append({'asset':a,'kind':kind,'status':'HOLD_FETCH_STOPPED','error_type':type(ex).__name__,'http_status':getattr(ex,'code',None)})
  raise
def acquire(a,out,manifest):
 data={}
 for kind in ('trade','mark','spot'):
  lo=(S-2*H)//1000 if kind=='trade' else S//1000
  u=f'https://futures.kraken.com/api/charts/v1/{kind}/{a}/1h?from={lo}&to={T//1000-1}&count={len(TIMES)+(2 if kind=="trade" else 0)}'
  j=fetch(u,out/f'{a}-{kind}.json',manifest,kind,a)
  rr=j['candles'];ts=[int(r['time']) for r in rr];expected=list(range(lo*1000,T,H))
  assert ts==expected and j.get('more_candles') is False,kind
  for r in rr:
   o,h,l,c=map(D,(r['open'],r['high'],r['low'],r['close']));assert 0<l<=min(o,c)<=max(o,c)<=h
  data[kind]={int(r['time']):r for r in rr}
 j=fetch(f'https://futures.kraken.com/derivatives/api/v3/historical-funding-rates?symbol={a}',out/f'{a}-funding.json',manifest,'funding',a)
 assert j['result']=='success'
 rates={}
 for x in j['rates']:
  t=int(dt.datetime.fromisoformat(x['timestamp'].replace('Z','+00:00')).timestamp()*1000)
  if S<=t<=T:
   assert t not in rates;rates[t]=D(x['fundingRate']);assert rates[t].is_finite()
 assert set(rates)==set(TIMES)|{T},'missing actual funding rate; no imputation'
 data['funding']={t:rates[t] for t in TIMES}
 return data,rates
def analytics(a,out,manifest,threshold):
 try:
  u=f'https://futures.kraken.com/api/charts/v1/analytics/{a}/orderbook?since={S//1000}&interval=3600&to={T//1000-1}'
  j=fetch(u,out/f'{a}-orderbook-analytics.json',manifest,'analytics',a)['result']
  assert j['timestamp']==[t//1000 for t in TIMES] and j['more'] is False
  d=j['data'];arms=[];sizes={'1k':'slippage1k','10k':'slippage10k','100k':'slippage100k','1m':'slippage1m'}
  for side,sign in [('bid',-1),('ask',1)]:
   for k,field in sizes.items():
    good=miss=0
    for i in range(len(TIMES)):
     bp=d['bid']['bestPrice'][i];ap=d['ask']['bestPrice'][i];p=d[side][field][i]
     if bp is None or ap is None or p is None or not 0<D(bp)<=D(ap) or D(p)<=0:miss+=1;continue
     mid=(F(bp)+F(ap))/2;cost=max(F(0),sign*(F(p)-mid)/mid*10000)
     good+=cost<=F(threshold[a,side,k])
    n=len(TIMES)-miss
    arms.append({'asset':a,'side':side,'size':k,'valid':n,'missing':miss,'covered':good,'observed_coverage':good/n if n else None,'scope':'observed aggregate cost-to-mid only, not arrival cost or fills'})
  return arms
 except Exception as e:return [{'asset':a,'status':'HOLD_ANALYTICS_UNAVAILABLE','error_type':type(e).__name__}]
def metric_record(m):
 out={}
 for k,v in m.items():out[k]={'status':'NOT_APPLICABLE','value':None} if v is None else {'status':'OBSERVED_SCOPED','value':str(v) if isinstance(v,F) else v}
 return out
def main():
 ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['check-only','score']);ap.add_argument('--output',type=Path);args=ap.parse_args()
 E=load_module('kraken-cost-funded-integration.py','engine');R=load_module('funding-timestamp-statistics-export.py','independent')
 raw=pin('analytics-calibration-fixed.json');cost={(x['asset'],x['side'],x['usd_size']):D(x['p95_cost_envelope_bps']) for x in json.loads(raw)['calibration_arms']}
 assert len(TIMES)==168 and len(cost)==16 and E.POLICIES==('trend','reversion','static','cash') and E.CAPS==(1000,10000,100000,1000000)
 E.START=S;E.END=T
 if args.mode=='check-only':
  assert dt.datetime.now(UTC)<START
  print('OFFLINE_FROZEN_CODE_AND_PINS_VALID, no network, 168 hours, 64 unchanged base cases plus stress');return
 if dt.datetime.now(UTC)<AFTER:raise SystemExit('TARGET_NOT_COMPLETE_NO_ACCESS')
 out=args.output;assert out is not None;out.mkdir(mode=0o700,parents=True,exist_ok=False)
 manifest=[];errors=[];results=[];coverage=[];checks=0;db=sqlite3.connect(out/'oos-ledger-private.sqlite');db.execute('create table e(c text,t integer,k text,body text,primary key(c,t,k))')
 for a in ASSETS:
  try:data,rates=acquire(a,out,manifest)
  except Exception as ex:errors.append({'asset':a,'status':'HOLD_DATA','error_type':type(ex).__name__});continue
  # Separate frozen comparison; no tuning or ranking-driven selection.
  for arm,mult in [('base',D(1)),('cost_stress_2x',D(2))]:
   mem=sqlite3.connect(':memory:');mem.execute('create table e(c text,t integer,k text,body text,primary key(c,t,k))')
   try:
    for cap in E.CAPS:
     for mode in ('relative','absolute'):
      for pol in E.POLICIES:
       case=f'{a}-{cap}-{mode}-{pol}'
       try:
        r,new,dup,n=E.run(mem,a,data,{k:v*mult for k,v in cost.items()},cap,mode,pol)
        assert dup==0
        records=mem.execute('select t,k,body from e where c=? order by t,k',(case,)).fetchall()
        assert len(records)==new and r['status']=='L1_PRICE_PROXY_COMPLETE'
        refrows=R.prepare(records,TIMES,{t:F(data['mark'][t]['close']) for t in TIMES},{t:F(v) for t,v in rates.items()})
        met,funding,ind=R.run(F(cap),refrows,'row_t')
        assert math.isclose(float(met['return']),r['net_return_proxy'],rel_tol=1e-12,abs_tol=1e-12)
        assert math.isclose(float(met['drawdown']),r['sampled_mark_drawdown'],rel_tol=1e-12,abs_tol=1e-12)
        assert math.isclose(float(funding/F(cap)),r['funding_over_cap'],rel_tol=1e-12,abs_tol=1e-12)
        # Conservative sampled adverse-mark envelope; not true intrahour path.
        cash=F(cap);lower_equity=F(cap);max_exposure_upper=F(0);min_mm_surplus=F(cap);unknown_path=False
        for t,before,q,delta,px,fee,mark,r0,r1 in refrows:
         if delta:cash-=delta*px+fee
         prev_cash=cash;cash-=q*r0
         lo=F(data['mark'][t]['low']);hi=F(data['mark'][t]['high'])
         lower=min(cash,prev_cash)+q*lo;upper=q*hi
         lower_equity=min(lower_equity,lower);min_mm_surplus=min(min_mm_surplus,lower-upper*F('0.01'))
         if lower>0:max_exposure_upper=max(max_exposure_upper,upper/lower)
         else:unknown_path=True
        assert cash==F(cap)*(1+met['return'])
        risk={'sampled_lower_equity_over_cap':float(lower_equity/F(cap)),'max_conservative_exposure_upper':float(max_exposure_upper),'one_percent_hypothetical_mm_surplus_over_cap':float(min_mm_surplus/F(cap)),'intrahour_path_truth':'UNKNOWN','lower_bound_nonpositive':unknown_path}
        db.executemany('insert into e values(?,?,?,?)',[(arm+':'+case,t,k,b) for t,k,b in records]);db.commit()
        results.append({'case_id':case,'arm':arm,'scope':'UNTOUCHED_PROSPECTIVE_PRICE_PROXY','summary':r,'metrics':metric_record(met),'adverse_mark_diagnostic':risk,'independent_checks':ind+4,'eligibility':'HOLD'})
        checks+=ind+4
       except Exception as ex:
        errors.append({'case_id':case,'arm':arm,'status':'FAILED_OR_HOLD','error_type':type(ex).__name__})
   finally:mem.close()
  coverage+=analytics(a,out,manifest,cost)
 db.close()
 summary={'status':'ACTUAL_PROSPECTIVE_SCOPED_RESULT' if results else 'HOLD_NO_RESULT','target_start_utc':START.isoformat(),'target_end_utc':END.isoformat(),'planned_cases':128,'actual_completed':len(results),'independent_checks':checks,'cases':results,'failure_or_hold':errors,'cost_calibration':coverage,'source_manifest':manifest,'qualification':'HOLD','raw_rows_public':0,'real_orders':0,'qualified_strategies':0,'scope':'Independent future sample, unchanged proxy policies/fees and cost-stress arm. No actual execution/qualification, no new parameter search or future contamination. All failures retained.'}
 (out/'summary-private.json').write_text(json.dumps(summary,sort_keys=True,indent=2))
 print(json.dumps({'status':summary['status'],'completed':len(results),'failed_or_hold':len(errors),'checks':checks,'eligible':0,'real_orders':0}))
if __name__=='__main__':main()
