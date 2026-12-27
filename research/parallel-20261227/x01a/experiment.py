"""X01a: one predeclared historical descriptive comparison, no fitted model.
Only existing authorized six minute close members; no old strategy results/funding.
"""
import argparse,hashlib,json,math,sys,time,zipfile
from pathlib import Path
import numpy as np
LO=1767225600000;MID=1772323200000;HI=1775001600000;M=60000;H=3600000
OUTER='55fbdfd727db75861681a9a6bb6ed72c818651fd28c02f89faa6c8a3fe702acf'
MANIFEST='e27115d7fc21565898a151063a2d05191c3f05379da81235e8f9ebdc3e2bfa59'
FAST_BLOB='f17dece9243ddf220683067f27723fbec54756df'; ARCH_BLOB='c5315ad4f37f816873a72cfa518ab179baf64acb'
KINDS=('klines','markPriceKlines');MONTHS=('2026-01','2026-02','2026-03');BLOCKS=(72,24,168);SEED=2026122701;REPS=2000;TOL=.1
def need(ok,reason):
 if not ok:raise ValueError(reason)
def git_blob(path):
 b=Path(path).read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def load(path):
 from df_fr_runtime import historical_archive as a,historical_fast_check as f
 need(git_blob(a.__file__)==ARCH_BLOB and git_blob(f.__file__)==FAST_BLOB,'PIN_READER_SOURCE')
 need(hashlib.sha256(Path(f.__file__).read_bytes()).hexdigest()=='b7b98d119a29aeee9cc77bc5bbf68252d0020ab0865225ed3222abb8257e4330' and hashlib.sha256(Path(a.__file__).read_bytes()).hexdigest()=='b96287d1e949bd0435a78cfd464ac5a1bfc2073176c1738c52c36cf15fa2e1e9','PIN_READER_SHA256')
 need(f.MINUTE_MANIFEST_SHA==MANIFEST and f.LO==LO and f.HI==HI and f.M==M,'PIN_READER_CONSTANTS')
 p=a._fixed_archive(path);need(a._file_sha(p)==OUTER,'OUTER_PIN');prices={k:{} for k in KINDS};source=[]
 with zipfile.ZipFile(p) as z:
  manifest=json.loads(f.pinned(z,'fixed-minute-manifest.json',MANIFEST));need(len(manifest)==6 and {(x['kind'],x['month']) for x in manifest}=={(k,m) for k in KINDS for m in MONTHS},'MANIFEST_SCOPE')
  for x in manifest:
   k=x['kind'];month=x['month'];member=f'{k}-BTCUSDT-1m-{month}.zip'
   need(x['status']=='VERIFIED' and x['missing_minutes']==0,'MANIFEST_COVERAGE')
   raw=f.pinned(z,member,x['sha256']);rows=f._column(raw,month,M,4)
   need(len(rows)==x['rows'] and not set(prices[k]).intersection(rows),'ROW_COUNT_OR_DUPLICATE');prices[k].update(rows);source.append({'kind':k,'month':month,'archive_sha256':x['sha256'],'rows':len(rows)})
 need(a._file_sha(p)==OUTER,'OUTER_POST_READ_PIN');times=np.arange(LO,HI,M,dtype=np.int64)
 need(all(list(sorted(prices[k]))==times.tolist() for k in KINDS),'COVERAGE_OR_ALIGNMENT')
 out={k:np.log(np.array([float(prices[k][int(t)]) for t in times],dtype=np.float64)) for k in KINDS};need(all(np.isfinite(v).all() for v in out.values()),'FINITE')
 return times,out,source
def summarize(times,panel):
 n=len(times);need(n==129600 and n%60==0 and np.array_equal(times,np.arange(LO,HI,M,dtype=np.int64)),'CLOCK_SCOPE')
 trade=panel['klines'];mark=panel['markPriceKlines'];need(len(trade)==len(mark)==n,'PANEL_LENGTH')
 end=times.reshape(-1,60)[:,-1]+M;need(np.array_equal(end,np.arange(LO+H,HI+H,H,dtype=np.int64)),'UTC_HOURS')
 close=trade.reshape(-1,60)[:,-1];r=np.full(len(end),np.nan);r[1:]=np.abs(np.diff(close))*10000
 b=np.median(np.abs(trade-mark).reshape(-1,60)*10000,axis=1)
 calibration=end<=MID-H;need(int(calibration.sum())==1415,'CALIBRATION_SCOPE');scale=np.median(b[calibration]);need(np.isfinite(scale) and scale>0,'BASIS_ZERO_OR_INVALID')
 idx=np.flatnonzero((end>=MID)&(end<HI));need(len(idx)==744 and idx[-1]+1<len(end) and idx[0]>=25,'MARCH_SCOPE')
 base=np.array([np.median(r[i-24:i]) for i in idx]);lag_basis=b[idx-1];y=r[idx+1]
 # Feature cutoff end[i-1], decision end[i], target ends end[i+1]. No fitted outcome coefficients.
 challenge=base*np.clip(1+.25*(lag_basis/scale-1),.75,1.25);need(all(np.isfinite(v).all() for v in (base,challenge,y)),'METRIC_FINITE')
 l0=np.abs(y-base);l1=np.abs(y-challenge);d=l0-l1;mae0=float(l0.mean());mae1=float(l1.mean());delta=float(d.mean());need(mae0>0,'ZERO_BASELINE_MAE')
 estimates={};rngs=np.random.SeedSequence(SEED).spawn(len(BLOCKS))
 for block,seed in zip(BLOCKS,rngs):
  rng=np.random.default_rng(seed);L=len(d);starts=rng.integers(0,L,(REPS,math.ceil(L/block)));indices=((starts[:,:,None]+np.arange(block))%L).reshape(REPS,-1)[:,:L];vals=d[indices].mean(axis=1);q=np.quantile(vals,[.025,.975]);estimates[str(block)]={'block_hours':block,'replicates':REPS,'delta_mae_ci95_descriptive':[float(q[0]),float(q[1])]}
 q=estimates['72']['delta_mae_ci95_descriptive'];sens=[estimates[str(k)]['delta_mae_ci95_descriptive'] for k in (24,168)]
 support=q[0]>TOL;oppose=q[1]<-TOL
 return {'status':'SCOPED_EXPOSED_HISTORICAL_DESCRIPTION','disposition':'FIXED_COMPARISON_SUPPORTED' if support else 'FIXED_COMPARISON_REVERSED' if oppose else 'UNRESOLVED','target_count':len(idx),'calibration_hour_count':int(calibration.sum()),'mae_baseline_bps':mae0,'mae_challenger_bps':mae1,'paired_delta_bps':delta,'relative_delta_fraction':delta/mae0,'block_sensitivity':estimates,'sensitivity_intervals_exclude_zero_same_direction':bool((q[0]>0 and all(v[0]>0 for v in sens)) or (q[1]<0 and all(v[1]<0 for v in sens))),'practical_tolerance_bps':TOL,'historical_first_availability':'UNKNOWN','coverage_missing_or_imputed':0,'limits':['all data previously exposed; March historical research evaluation not independent sample','no model fitting; one fixed deterministic rule, calibration descriptive feature median only, not reportable threshold','same product two source views not two independent markets','circular block intervals descriptive and dependent on approximate stationary assumption; 168h block has very few effective blocks','no causal or real predictive validity or execution implication']}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--execute',action='store_true');ap.add_argument('--freeze',type=Path);ap.add_argument('--freeze-sha256');ap.add_argument('--archive',type=Path);args=ap.parse_args()
 if not args.execute:
  need((HI-LO)//M==129600 and (HI-MID)//H==744 and (MID-H-LO)//H==1415,'TIME_ARITHMETIC');print(json.dumps({'status':'CONTRACT_ONLY_NOT_RUN','no_score':True}));return
 need(args.freeze is not None and args.freeze_sha256 is not None and args.archive is not None,'FROZEN_INPUTS_REQUIRED')
 raw=args.freeze.read_bytes();need(hashlib.sha256(raw).hexdigest()==args.freeze_sha256,'FREEZE_FILE_PIN');f=json.loads(raw)
 need(f['schema']=='DF_FR_X01A_HISTORICAL_DESCRIPTION_FREEZE_V1' and f['status']=='FROZEN_BEFORE_EXECUTION' and f['code_sha256']==hashlib.sha256(Path(__file__).read_bytes()).hexdigest() and f['outer_sha256']==OUTER and f['numpy_version']==np.__version__,'FREEZE_BINDING')
 began=time.perf_counter();times,panel,source=load(args.archive);result=summarize(times,panel);result.update({'source':'Binance Vision CC BY-NC-SA 4.0 attribution; existing private authorized historical development archive','outer_sha256':OUTER,'source_members':source,'freeze_sha256':args.freeze_sha256,'code_sha256':f['code_sha256'],'raw_rows_public':0,'model_training':False,'model_fitting':False,'real_orders':0,'new_search':False,'new_market_requests':0,'no_OOS_read':True,'esa_granted':False,'seconds':time.perf_counter()-began});print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
if __name__=='__main__':
 try:main()
 except Exception as ex:
  # Only error class, never raw private row content/traceback.
  print(json.dumps({'status':'REFUSED','error_type':type(ex).__name__}));sys.exit(2)
