"""Fixed new historical description of ECB reference-rate observation spacing.
No download, prediction, trading, model training or raw output. Reads one explicitly pinned CSV.
"""
import csv,datetime as dt,json,hashlib,math,sys
from pathlib import Path
import numpy as np
C=('USD','JPY','GBP')
LO=dt.date(2017,1,1);CUT=dt.date(2020,1,1);HI=dt.date(2023,1,1)
SCOPE='ECB_DAILY_REFERENCE_DESCRIPTIVE_CLOCK_ONLY'
def need(ok,why):
    if not ok:raise ValueError(why)
def read(path):
    obs={k:{} for k in C}
    with path.open('r',encoding='utf-8-sig',newline='') as handle:
        reader=csv.DictReader(handle)
        req={'FREQ','CURRENCY','CURRENCY_DENOM','EXR_TYPE','EXR_SUFFIX','TIME_PERIOD','OBS_VALUE'}
        need(req<=set(reader.fieldnames or ()),'FIELDS')
        for line in reader:
            c=line['CURRENCY'];need(c in C and line['FREQ']=='D' and line['CURRENCY_DENOM']=='EUR' and line['EXR_TYPE']=='SP00' and line['EXR_SUFFIX']=='A','SERIES_ID')
            d=dt.date.fromisoformat(line['TIME_PERIOD']);need(LO<=d<HI and d not in obs[c],'TIME_OR_DUPLICATE')
            v=float(line['OBS_VALUE']);need(v>0 and math.isfinite(v),'VALUE');obs[c][d]=v
    need(all(len(o)>1000 for o in obs.values()),'COVERAGE')
    return obs
def marks(o):
    d=sorted(o);out=[]
    for a,b in zip(d,d[1:]):
        gap=(b-a).days;need(gap>=1,'NONPOS_GAP')
        move=abs(math.log(o[b])-math.log(o[a]))
        out.append((b,gap,move,move/math.sqrt(gap)))
    return out
def group(x,t,u):
    n=len(x)
    if not n:return {'n':0,'raw_high':None,'sqrt_gap_high':None,'disagreed':None,'disagreement_fraction':None,'high_rate_diff':None}
    a=[m[2]>=t for m in x];b=[m[3]>=u for m in x]
    dis=sum(i!=j for i,j in zip(a,b))
    return {'n':n,'raw_high':sum(a),'sqrt_gap_high':sum(b),'disagreed':dis,'disagreement_fraction':dis/n,'high_rate_diff':(sum(a)-sum(b))/n}
def summarize(obs):
    out={};grids={}
    for c in C:
        rows=marks(obs[c]);cal=[x for x in rows if x[0]<CUT];test=[x for x in rows if x[0]>=CUT]
        need(len(cal)>500 and len(test)>500,'CALIBRATION_COVERAGE')
        t=float(np.quantile([x[2] for x in cal],.75,method='linear'));u=float(np.quantile([x[3] for x in cal],.75,method='linear'));need(t>0 and u>0,'THRESHOLD')
        def split(x):
            return {'all':group(x,t,u),'gap_1':group([a for a in x if a[1]==1],t,u),'gap_2plus':group([a for a in x if a[1]>=2],t,u)}
        pooled=split(test);need(pooled['gap_1']['n']>0 and pooled['gap_2plus']['n']>0,'GROUP_COVERAGE')
        diff=pooled['gap_2plus']['disagreement_fraction']-pooled['gap_1']['disagreement_fraction']
        out[c]={'obs_count':len(obs[c]),'calibration_moves':len(cal),'description_moves':len(test),'unfilled_calendar_days':sum(x[1]-1 for x in rows),'max_gap_days':max(x[1] for x in rows),'old_history':pooled,'gap_disagreement_2plus_minus_1':diff,'descriptive_abs_ge_5pp':abs(diff)>=.05,'by_year':{str(y):split([x for x in test if x[0].year==y]) for y in (2020,2021,2022)}}
        grids[c]={x[0]:x[1] for x in test}
    common=set(grids[C[0]]).intersection(*(set(grids[x]) for x in C[1:]))
    union=set().union(*(set(g) for g in grids.values()))
    return {'status':'SCOPED_ECB_REFERENCE_CLOCK_DESCRIPTION','source':'ECB statistics; derived calculations performed by DF-FR, original statistics unmodified','source_scope':SCOPE,'currency_summaries':out,'shared_description_dates':len(common),'union_description_dates':len(union),'shared_dates_same_gap':sum(len({g[d] for g in grids.values()})==1 for d in common),'prior_exposure':'UNKNOWN','historical_first_available_time':'UNKNOWN','original_vintage':'UNKNOWN','raw_rows_public':0,'thresholds_public':False,'model_training':False,'strategy_generation':False,'real_orders':0,'esa_granted':False,'no_frozen_OOS_read':True,'limits':['daily information-only reference rates are not market executions, bid/ask, or intraday quotes','three currencies share EUR benchmark and calendar, not independent markets','gap adjustment is a counterfactual measurement transformation, not diffusion truth or forecast','calendar gaps not imputed, not classified as missing observations or market closure without calendar verification','fixed q75 calibration then historical description, not independent OOS; no predictive effect or qualification']}
if __name__=='__main__':
    need(len(sys.argv)==4,'INPUTS')
    path=Path(sys.argv[1]);pin=sys.argv[2];freeze=Path(sys.argv[3]);need(hashlib.sha256(path.read_bytes()).hexdigest()==pin,'RAW_PIN')
    spec=json.loads(freeze.read_text());need(spec['source_sha256']==hashlib.sha256(Path(__file__).read_bytes()).hexdigest() and spec['numpy']==np.__version__,'FROZEN_CODE')
    result=summarize(read(path));result['input_sha256']=pin;result['freeze_sha256']=hashlib.sha256(freeze.read_bytes()).hexdigest();print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))
