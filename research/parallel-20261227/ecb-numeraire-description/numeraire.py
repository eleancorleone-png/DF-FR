"""DF-FR ECB numeraire description; frozen protocol 99f2cc1... only.
Usage: python -B numeraire.py <pinned-reference.csv> <pinned-ecb_clock.py>.
No raw output, fitting, trades or network.
"""
import datetime as dt, hashlib, importlib.util, json, math, statistics, sys
from pathlib import Path
def need(ok,why):
    if not ok: raise ValueError(why)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def cov(a,b):
    if len(a)<2: return None
    ma=statistics.fmean(a); mb=statistics.fmean(b)
    return math.fsum((x-ma)*(y-mb) for x,y in zip(a,b))/(len(a)-1)
def corr(a,b):
    if len(a)<2:return None
    aa=cov(a,a);bb=cov(b,b)
    if aa<=0 or bb<=0:return None
    return cov(a,b)/math.sqrt(aa*bb)
def calculate(rows):
    x,y,z=([r[j] for r in rows] for j in (2,3,4))
    u=[a-c for a,c in zip(x,z)];v=[b-c for b,c in zip(y,z)]
    a,b=corr(x,y),corr(u,v);delta=None if a is None or b is None else b-a
    xy,xz,yz,zz,uv=cov(x,y),cov(x,z),cov(y,z),cov(z,z),cov(u,v)
    pred=None if xy is None else xy-xz-yz+zz
    residual=None if pred is None else uv-pred
    errors=[abs((a-b)-(c-d)) for a,b,c,d in zip(x,y,u,v)]
    maxerr=max(errors,default=0.)
    need(maxerr<=1e-12,'ROW_IDENTITY')
    if residual is not None: need(abs(residual)<=1e-12,'COVARIANCE_IDENTITY')
    # independent aggregate implementation via installed NumPy for cross-check only
    if len(x)>1:
        import numpy as np
        q=np.cov(np.array([x,y,z,u,v]),ddof=1)
        for aa,bb,value in [(0,1,xy),(0,2,xz),(1,2,yz),(2,2,zz),(3,4,uv)]:
            need(abs(float(q[aa,bb])-value)<=1e-12,'INDEPENDENT_COV')
        for ii,jj,value in [(0,1,a),(3,4,b)]:
            if value is not None:need(abs(float(q[ii,jj]/math.sqrt(q[ii,ii]*q[jj,jj]))-value)<=1e-12,'INDEPENDENT_CORR')
    return {'n':len(rows),'cross_year_intervals':sum(r[0].year!=r[1].year for r in rows),'one_day_intervals':sum((r[1]-r[0]).days==1 for r in rows),'corr_eur':a,'corr_usd':b,'delta_usd_minus_eur':delta,'abs_delta_ge_0_20':None if delta is None else abs(delta)>=.20,'covariance_terms':{'cov_xy':xy,'cov_xz':xz,'cov_yz':yz,'var_z':zz,'cov_usd_actual':uv,'cov_usd_identity':pred,'residual':residual},'max_row_identity_error':maxerr}
def run(input_path,reader_path):
    need(sha(input_path)=='6ebf37467dd7c62846c361f7efbac7e0ca3d0b6afdf96fb42d59f1b47a0d801c','RAW_PIN')
    need(sha(reader_path)=='d3caea6148d666bed7fcd47484834f6893b91e12a0e18a6df038a9b3837fca0b','READER_PIN')
    spec=importlib.util.spec_from_file_location('pinned_ecb_clock',reader_path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    obs=mod.read(input_path)
    dates=sorted(obs['GBP'])
    need(len(dates)==1537 and all(sorted(obs[k])==dates for k in ('GBP','JPY','USD')),'STRICT_COMMON_DATES')
    rows=[]
    for a,b in zip(dates,dates[1:]):
        need(a<b,'NONPOS_INTERVAL')
        x,y,z=[math.log(obs[k][b])-math.log(obs[k][a]) for k in ('GBP','JPY','USD')]
        rows.append((a,b,x,y,z))
    periods={}
    for lo,hi,label in [(2017,2019,'2017-2019'),(2020,2022,'2020-2022')]:
        r=[z for z in rows if lo<=z[1].year<=hi]
        periods[label]={'all':calculate(r),'one_day':calculate([z for z in r if (z[1]-z[0]).days==1])}
    years={str(y):calculate([r for r in rows if r[1].year==y]) for y in range(2017,2023)}
    need(sum(p['all']['n'] for p in periods.values())==sum(p['n'] for p in years.values())==1536,'COUNT')
    return {'status':'SCOPED_ECB_NUMERAIRE_DESCRIPTION','protocol_commit':'99f2cc1bbdce6585715586488e69c370f70f2c38','protocol_blob':'b450387ee8d85b821a1a87ae27a2c8cbc26616d7','input_sha256':sha(input_path),'reader_sha256':sha(reader_path),'source':'Source: ECB statistics; DF-FR-derived calculations, original data and metadata unmodified','observations_per_series':len(dates),'common_intervals':len(rows),'cross_year_intervals_total':sum(a.year!=b.year for a,b,*_ in rows),'periods':periods,'by_ending_year':years,'independent_aggregate_arithmetic_check':'NumPy sample covariance and derived correlation agree with centered math.fsum implementation within 1e-12','first_availability':'UNKNOWN','original_vintage':'UNKNOWN','prior_exposure':'UNKNOWN','qualification':False,'real_orders':0,'raw_rows_public':0,'model_training':False,'no_frozen_oos_read':True,'limits':['reference rates and algebraic cross-rates are not executable quotes or independent observations','periods and currency changes not independent; no prediction or causal inference','correlation sensitivity is a descriptive measurement effect, not evidence of economic performance']}
if __name__=='__main__':
    need(len(sys.argv)==3,'ARGS')
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2,allow_nan=False))
