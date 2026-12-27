"""Descriptive-only paired historical dependence audit, no strategy or inference.
Uses exact private development catalog already audited. No raw rows printed.
Unknown publication time remains unknown. No external data or model fitting.
"""
import json,hashlib,sqlite3,time,sys
from pathlib import Path
import numpy as np
PIN='73c1baf21c7eb69ffaa441952edfc21dea1534d1aba6698071a8ce9609c5b13e'
START_US=1767225600000000;END_US=1769904000000000;STEP_US=60000000;HOUR_US=3600000000;N=44640

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def corr(a,b):
 assert len(a)==len(b) and len(a)>1 and np.isfinite(a).all() and np.isfinite(b).all()
 ac=a-a.mean();bc=b-b.mean();den=np.sqrt(np.dot(ac,ac)*np.dot(bc,bc));assert den>0
 return float(np.dot(ac,bc)/den)
def describe(x):return {'n':len(x),'lag1_paired_n':len(x)-1,'lag1_pearson':corr(x[:-1],x[1:])}

def main():
 p=Path(sys.argv[1]).resolve();begin=time.perf_counter();assert sha(p)==PIN
 data={}
 with sqlite3.connect(p.as_uri()+'?mode=ro',uri=True) as db:
  db.execute('BEGIN')
  m=dict(db.execute('SELECT key,value FROM archive_meta'));assert m['scope']=='PRIVATE_EXACT_DEVELOPMENT_ARCHIVE_ONLY' and m['instrument']=='BTCUSDT_USD_M'
  for kind in ('TRADE_KLINES','MARK_PRICE_KLINES'):
   closes=[];ends=[]
   for ordinal,op,end,avail,raw,h in db.execute('SELECT ordinal,open_us,end_exclusive_us,historical_available_us,raw_row,row_sha FROM historical_bars WHERE kind=? ORDER BY ordinal',(kind,)):
    assert ordinal==len(closes) and op==START_US+ordinal*STEP_US and end==op+STEP_US and avail is None and hashlib.sha256(raw).hexdigest()==h
    row=json.loads(raw);v=float(row[4]);assert np.isfinite(v) and v>0;closes.append(v);ends.append(end)
   assert len(closes)==N and ends[-1]==END_US;data[kind]=(np.asarray(ends,dtype=np.int64),np.log(np.asarray(closes,dtype=np.float64)))
 assert sha(p)==PIN
 t,trade=data['TRADE_KLINES'];m,mark=data['MARK_PRICE_KLINES'];assert np.array_equal(t,m)
 tt=np.diff(trade);mt=np.diff(mark);rolling_t=trade[60:]-trade[:-60];rolling_m=mark[60:]-mark[:-60]
 hour=t%HOUR_US==0;non_t=np.diff(trade[hour]);non_m=np.diff(mark[hour]);basis=np.abs((trade-mark)*10000)
 out={'status':'SCOPED_ACTUAL_DEVELOPMENT_DEPENDENCE_DESCRIPTION','source_db_sha256':PIN,'source':'Binance Vision BTCUSDT USD-M Jan2026 existing private development archive; CC BY-NC-SA4.0','historical_available':'UNKNOWN','source_rows_each':N,'missing_or_imputed':0,'same_clock_one_minute':{'trade':describe(tt),'mark':describe(mt),'same_clock_paired_n':len(tt),'trade_mark_pearson':corr(tt,mt),'absolute_log_basis_bps_median':float(np.median(basis)),'absolute_log_basis_bps_p95':float(np.quantile(basis,.95))},'rolling_60m_step_1m':{'trade':describe(rolling_t),'mark':describe(rolling_m),'cross_source_paired_n':len(rolling_t),'trade_mark_pearson':corr(rolling_t,rolling_m),'adjacent_shared_minute_differences':59,'window_minute_differences':60},'fixed_UTC_hour_nonoverlap_60m':{'trade':describe(non_t),'mark':describe(non_m),'cross_source_paired_n':len(non_t),'trade_mark_pearson':corr(non_t,non_m),'adjacent_shared_minute_differences':0},'limitations':['descriptive only; pre-exposed development source, not independent sample or prediction/efficacy','overlapping 60m windows mechanically share 59/60 minute increments even in IID, not intrinsic market predictability','same product trade and mark are correlated views, not independent markets; no effective N, p values or CI','historical available time UNKNOWN, no actual executable price or fill inference'], 'raw_rows_public':0,'real_market_requests':0,'real_orders':0,'new_strategy_search':False,'no_OOS_read':True,'elapsed_seconds':time.perf_counter()-begin}
 print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))
if __name__=='__main__':main()
