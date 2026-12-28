"""Independent AEMO VIC1 signed hourly demand/price review.
Args: Jan CSV, Jul CSV, local capture aggregate, local evaluation aggregate.
Private input only; no original panel/runner, GET, source values, paths or predictions emitted.
"""
import sys,csv,io,json,pathlib,datetime as dt,hashlib,math,random,statistics as S,collections as C,time,resource
from decimal import Decimal as D,localcontext
from fractions import Fraction as F
import numpy as np
MONTHS=('2024-01','2024-07')
PINS=((408883,'2adc1fb2e0c605be8d473a600a9885c9c54f04594e5b711274dcfba9981d25e0'),(412875,'81dcaf0aa8014060aac0a8567dc96525b133e2cf4839e47a362fbc0c22375adc'))
HEADER=['REGION','SETTLEMENTDATE','TOTALDEMAND','RRP','PERIODTYPE']
def main(args):
    checks=0;maxgap=0.;t0=time.monotonic();cpu=time.process_time()
    def ck(x):
        nonlocal checks
        assert x;checks+=1
    def compare(x,y):
        nonlocal maxgap
        if isinstance(x,dict):
            ck(set(x)==set(y))
            for k in x:compare(x[k],y[k])
        elif isinstance(x,list):
            ck(len(x)==len(y))
            for a,b in zip(x,y):compare(a,b)
        elif isinstance(x,float):gap=abs(x-y);ck(gap<1e-8);maxgap=max(maxgap,gap)
        else:ck(x==y)
    def sha(b):return hashlib.sha256(b).hexdigest()
    cap=json.loads(pathlib.Path(args[2]).read_bytes());acb=pathlib.Path(args[3]).read_bytes();actual=json.loads(acb)
    private={'schema':'AEMO.VIC1.HOURLY.2024.JAN_JUL.v1','timezone':'+10:00','header':HEADER,'sources':{},'hours':{}}
    features={};counts={}
    for m,path,(size,pin) in zip(MONTHS,args[:2],PINS):
        raw=pathlib.Path(path).read_bytes();ck(len(raw)==size and sha(raw)==pin)
        clock=dt.datetime.fromisoformat(m+'-01');grid={}
        reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
        ck(reader.fieldnames==HEADER)
        c=C.Counter({'expected_intervals':8928,'expected_hours':744})
        for row in reader:
            ck(set(row)==set(HEADER) and all(isinstance(v,str) for v in row.values()))
            ck(row['REGION']=='VIC1')
            end=dt.datetime.fromisoformat(row['SETTLEMENTDATE'].replace('/','-'))
            sec=(end-clock).total_seconds()
            ck(sec%300==0 and 0<sec<=8928*300)
            slot=int(sec//300)-1;ck(slot not in grid);grid[slot]=None;c['source_rows']+=1
            if row['PERIODTYPE']!='TRADE':c['non_trade']+=1;continue
            try:
                d,p=(D(row[k]) for k in ('TOTALDEMAND','RRP'))
                if not d.is_finite() or not p.is_finite() or d<0:raise ValueError()
            except Exception:c['invalid_numeric']+=1;continue
            grid[slot]=(d,p);c['valid_intervals']+=1;c['negative_rrp_intervals']+=p<0;c['zero_rrp_intervals']+=p==0
        c['absent_intervals']=8928-len(grid)
        hours=[];hour_values=[]
        with localcontext() as ctx:
            ctx.prec=40
            for i in range(744):
                vals=[grid.get(12*i+j) for j in range(12)]
                stamp=(clock+dt.timedelta(hours=i)).isoformat(timespec='minutes')
                if None in vals:hours.append([stamp,None,None]);hour_values.append(None);continue
                # Exact rational averages for independent numerical validation;
                # Decimal original display precision only to reconstruct canonical public identity.
                rational=[sum(F(v[k]) for v in vals)/12 for k in (0,1)]
                decimal=[sum(v[k] for v in vals)/D(12) for k in (0,1)]
                for x,y in zip(rational,decimal):ck(abs(float(x)-float(y))<=1e-12)
                hours.append([stamp,*map(str,decimal)])
                hour_values.append(tuple(map(float,rational)));c['valid_hours']+=1
        c['absent_or_invalid_hours']=744-c['valid_hours']
        fields=('expected_intervals','source_rows','valid_intervals','negative_rrp_intervals','zero_rrp_intervals','non_trade','invalid_numeric','absent_intervals','valid_hours','expected_hours','absent_or_invalid_hours')
        cc={k:c[k] for k in fields};counts[m]=cc
        compare(cc,cap['sources'][m]['counts'])
        private['sources'][m]={'url':cap['sources'][m]['url'],'bytes':size,'sha256':pin,'counts':cc}
        private['hours'][m]=hours
        # Construct via fixed signed interval labels and calendar index; gap t-1 unused.
        feat=[]
        for i in range(3,744):
            if any(hour_values[k] is None for k in (i,i-2,i-3)):continue
            h=clock+dt.timedelta(hours=i);d,p=hour_values[i-2]
            feat.append((h.day-1,h.hour,int(h.weekday()>=5),p,d,d-hour_values[i-3][0],hour_values[i][1]))
        features[m]=np.asarray(feat,dtype=float)
    panel=sha((json.dumps(private,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('ascii'))
    ck(panel==cap['panel']['sha256']==actual['panel_sha256'])
    train,test=(features[m] for m in MONTHS)
    ck(len(train)==len(test)==741)
    mean=train[:,3:6].mean(axis=0);sd=train[:,3:6].std(axis=0);ck(np.all(sd>1e-12))
    def design(a,n):
        c=np.column_stack((np.ones(len(a)),*(a[:,1]==h for h in range(1,24)),a[:,2]))
        return np.column_stack((c,((a[:,3:6]-mean)/sd)[:,:n]))
    predictions={'PERSISTENCE':test[:,3]};ranks={}
    for name,n in [('CALENDAR',0),('BASELINE',1),('DEMAND_AUGMENTED',3)]:
        a=design(train,n);b=design(test,n)
        beta,res,rank,s=np.linalg.lstsq(a,train[:,6],rcond=None)
        ck(rank==a.shape[1]);ranks[name]=int(rank);predictions[name]=b@beta
    metrics={};y=test[:,6]
    for k,p in predictions.items():
        e=p-y;metrics[k]={'mae_aud_per_mwh':float(np.mean(abs(e))),'rmse_aud_per_mwh':float(np.sqrt(np.mean(e**2))),'bias_aud_per_mwh':float(np.mean(e))}
    compare(metrics,actual['metrics'])
    d=abs(predictions['BASELINE']-y)-abs(predictions['DEMAND_AUGMENTED']-y)
    day_lists=[list(d[test[:,0]==i]) for i in range(31)];ck(all(day_lists))
    day_total=[math.fsum(v) for v in day_lists];day_n=[len(v) for v in day_lists]
    # Independently aggregate four full seven-day blocks plus final three days.
    rng=random.Random(20240107);boot=[]
    for _ in range(2000):
        starts=[rng.randrange(31) for _ in range(5)]
        sample=[(s+j)%31 for s,n in zip(starts,(7,7,7,7,3)) for j in range(n)]
        ck(len(sample)==31 and sum(day_n[i] for i in sample)>0)
        boot.append(math.fsum(day_total[i] for i in sample)/sum(day_n[i] for i in sample))
    boot.sort();ci=[boot[49],boot[1949]]
    delta=float(np.mean(d));rel=delta/metrics['BASELINE']['mae_aud_per_mwh']
    compare(ci,actual['paired_calendar_block_interval_aud_per_mwh']);compare(delta,actual['mae_reduction_aud_per_mwh']);compare(rel,actual['relative_mae_reduction'])
    compare(int((y<0).sum()),actual['eval_target_negative_hours']);compare(int((y==0).sum()),actual['eval_target_zero_hours'])
    ck(rel<.05 and ci[0]<0 and actual['status']=='NOT_SUPPORTED')
    for k,v in [('train_common_rows',len(train)),('eval_common_rows',len(test)),('potential_each',741),('eval_days_observed',31),('block_days',7),('bootstrap_draws',2000),('bootstrap_seed',20240107)]:compare(v,actual[k])
    compare(1.,actual['train_coverage']);compare(1.,actual['eval_coverage'])
    print(json.dumps({'checks':checks,'max_abs_difference':maxgap,'numpy_version':np.__version__,'independent_ols_solver':'numpy.linalg.lstsq','design_ranks':ranks,'panel_sha256':panel,'actual_sha256':sha(acb),'source_counts':counts,'source_sha256':dict(zip(MONTHS,[s[1] for s in PINS])),'metrics':metrics,'mae_reduction_aud_per_mwh':delta,'relative_mae_reduction':rel,'paired_calendar_block_interval_aud_per_mwh':ci,'train_rows':len(train),'eval_rows':len(test),'eval_negative_hours':int((y<0).sum()),'eval_zero_hours':int((y==0).sum()),'status':'NOT_SUPPORTED','wall_seconds':time.monotonic()-t0,'cpu_seconds':time.process_time()-cpu,'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'raw_rows_public':0,'new_gets':0,'real_orders':0},sort_keys=True))
if __name__=='__main__':
    try:main(sys.argv[1:])
    except Exception as e:
        print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'line':__import__('traceback').extract_tb(e.__traceback__)[-1].lineno}));sys.exit(2)
