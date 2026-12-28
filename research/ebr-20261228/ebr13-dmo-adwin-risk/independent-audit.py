"""Independent EBR13 cold calculation. No source rows emitted or persisted.
Arguments: contract d1a calendar selected year2013 year2014 year2015 year2016 RiverTarget actualAggregate
"""
import sys, hashlib, json, re, datetime as D, collections, statistics as S, bisect, math, random, pathlib, time, resource
from fractions import Fraction as F
import xlrd
sys.dont_write_bytecode=True
def main(args):
    t0=time.monotonic(); cpu=time.process_time()
    keys=['contract','d1a','calendar','selected','2013','2014','2015','2016']
    hashes=['4f01c92429fac670d4705f70bc369c0a133651556ba0a3904731c03bc5ffef27','b8c5e51912124758a82e98ad42e3fc9f0a5bea84cd6fdfed490d2e59ab3fad8a','0b3741609f37adf9d1bd2d2f322e7dc494f1594f937c2dda7283c539695f2e6a','7a0f4e103d99ddc050816ee31d1e6368d518374ebbe161256154dfd85ce6366c','39d74ea51de60e1279fe47c30470b2e39dd9152d5e2cc1d4e7aa192e72f0eb58','a9e081b5c33decb22347f3d5c5f080bfe0fe85e793c9a967f94dcb7897994685','1653e2566577bbfe5ad3ad1ec58536729f75be7daefc350d74f8a3c0671c2069','6e00b4dd3be2b45440b82e42db286c3402ea7526dbd5a16d0bcdae51ef5a6127']
    pins=dict(zip(keys,hashes)); paths=dict(zip(keys,args[:8]))
    checks=0; maxgap=0.
    def ck(ok):
        nonlocal checks
        assert ok; checks+=1
    def sha(b):return hashlib.sha256(b).hexdigest()
    def raw(k):
        b=pathlib.Path(paths[k]).read_bytes();ck(sha(b)==pins[k]);return b
    def sheet(k):
        b=xlrd.open_workbook(file_contents=raw(k),on_demand=True);ck(b.nsheets==1);return b,b.sheet_by_index(0)
    def day(b,c):
        if c.ctype==xlrd.XL_CELL_DATE:return xlrd.xldate_as_datetime(c.value,b.datemode).date()
        if c.ctype!=xlrd.XL_CELL_TEXT:return None
        for f in ('%d/%m/%Y','%d-%b-%Y','%d %b %Y','%Y-%m-%d'):
            try:return D.datetime.strptime(c.value.strip(),f).date()
            except ValueError:pass
    def code(c):
        s=str(c.value).strip().upper()
        if c.ctype!=xlrd.XL_CELL_TEXT or not re.fullmatch('GB[A-Z0-9]{9}[0-9]',s):return None
        digits=''.join(str(int(x,36)) if x.isalpha() else x for x in s)
        return s if sum(sum(map(int,str(int(v)*(1+(i%2))))) for i,v in enumerate(reversed(digits)))%10==0 else None
    def val(c):return F(str(c.value)) if c.ctype==xlrd.XL_CELL_NUMBER else None
    def q(x,n):
        s=1 if x>=0 else -1; y=abs(x)*n
        return F(s*((2*y.numerator+y.denominator)//(2*y.denominator)),n)
    raw('contract') # identity only, do not import previous or new runner
    start=D.date(2013,1,1); stop=D.date(2017,1,31); cob=D.date(2013,1,2); settle=D.date(2013,1,3)
    b,s=sheet('calendar'); holidays={day(b,s.cell(i,0)) for i in range(s.nrows)}; holidays={d for d in holidays if d and start<=d<=stop}; b.release_resources()
    ck(sorted(d.isoformat() for d in holidays)==json.loads(raw('selected')));ck(len(holidays)==33)
    def business(d):return d.weekday()<5 and d not in holidays
    dates=[start+D.timedelta(days=i) for i in range((D.date(2016,12,31)-start).days+1) if business(start+D.timedelta(days=i))]
    ck(len(dates)==1012 and dates[0]==cob)
    for y in range(2013,2017):ck(sum(x.year==y for x in dates)==253)
    db,ds=sheet('d1a');ck((ds.nrows,ds.ncols)==(97,9))
    conventional={};allid=set()
    for lo,hi in [(9,53),(54,70),(71,79),(80,83),(84,97)]:
        for i in range(lo,hi):
            ident=code(ds.cell(i,1))
            if ident:
                ck(ident not in allid);allid.add(ident)
                if lo==9:conventional[ident]=i
    ck(len(conventional)==38 and len(allid)==69)
    pb,ps=sheet('2013'); init={}
    for i in range(5,ps.nrows-3):
        if day(pb,ps.cell(i,3))==cob:
            x=code(ps.cell(i,1))
            if x:ck(x not in init);init[x]=i
    ck(len(init)==241 and allid<=set(init))
    matmap={};exclude=0
    glyph=dict(zip('½¼¾⅛⅜⅝⅞',[F(1,2),F(1,4),F(3,4),F(1,8),F(3,8),F(5,8),F(7,8)]))
    months={v:i+1 for i,v in enumerate('jan feb mar apr may jun jul aug sep oct nov dec'.split())}
    for ident,i in conventional.items():
        maturity,issue,ex=[day(db,ds.cell(i,j)) for j in (2,3,5)]
        ck(issue<=cob<settle<maturity and maturity==day(pb,ps.cell(init[ident],2)))
        name=' '.join(ds.cell_value(i,0).split())
        m=re.fullmatch(r'(.+?)\s*%\s+Treasury (?:Gilt|Stock)\s+(\d{4})',name,re.I)
        ck(bool(m) and int(m[2])==maturity.year)
        x=m[1].strip()
        if x[-1] in glyph:coupon=F(x[:-1].strip() or '0')+glyph[x[-1]]
        elif '/' in x:coupon=sum(map(F,x.split()))
        else:coupon=F(x)
        d=re.fullmatch(r'(\d{1,2})\s+([a-z]{3})\s*/\s*(?:(\d{1,2})\s+)?([a-z]{3})',' '.join(ds.cell_value(i,4).lower().split()))
        ck(d is not None);cycle=[(months[d[2]],int(d[1])),(months[d[4]],int(d[3] or d[1]))]
        ck((maturity.month,maturity.day) in cycle and (cycle[1][0]-cycle[0][0])%12==6)
        sched=sorted(D.date(y,m,dd) for y in (2012,2013,2014) for m,dd in cycle)
        prev=max(x for x in sched if x<=settle);nxt=min(x for x in sched if x>settle)
        if (prev-issue).days<366:exclude+=1;continue
        ck(prev<=ex<nxt and ex.weekday()<5 and 1<=(nxt-ex).days<=20)
        clean,dirty,accrued=[val(ps.cell(init[ident],j)) for j in (4,5,6)]
        model=q(coupon/2*(F((settle-prev).days,(nxt-prev).days)-int(settle>ex)),1000000)
        ck(clean>0 and dirty>0)
        for diff in [clean-q(clean,100),model-accrued,q(clean+accrued,1000000)-dirty,q(clean+model,1000000)-dirty]:ck(abs(diff)<=F(1,1000000))
        due=nxt
        while not business(due):due+=D.timedelta(days=1)
        n=7
        while n:
            due-=D.timedelta(days=1);n-=business(due)
        ck(due==ex);matmap[ident]=maturity
    ck(len(matmap)==33 and exclude==5);db.release_resources()
    fixed={k:v for k,v in matmap.items() if v>stop};ck(len(fixed)==24)
    obs={d:{} for d in dates};bad=0
    for y in range(2013,2017):
        if y!=2013:pb,ps=sheet(str(y))
        seen=set(); dayset=set()
        for i in range(5,ps.nrows-3):
            d=day(pb,ps.cell(i,3))
            if d is None:continue
            ck(d in obs and d.year==y);dayset.add(d)
            ident=code(ps.cell(i,1))
            if ident not in fixed:continue
            ck((d,ident) not in seen);seen.add((d,ident))
            v=val(ps.cell(i,7))
            if day(pb,ps.cell(i,2))!=fixed[ident] or v is None or abs(v)>100:bad+=1;continue
            obs[d][ident]=v
        ck(dayset=={d for d in dates if d.year==y});pb.release_resources()
    prior=None; values=[];full=0
    for d in dates:
        v=obs[d] if set(obs[d])==set(fixed) else None;full+=v is not None
        values.append(None if v is None or prior is None else float(S.median(abs(v[k]-prior[k])*100 for k in fixed)))
        prior=v
    ck(full==1012 and sum(v is not None for v in values)==1011 and bad==0)
    panel={'schema':'ebr13-dmo-yield-risk-panel-v1','source_sha256':pins,'initial_contracts':33,'maturity_buffer_members':24,'full_days':full,'valid_labels':1011,'invalid_member_rows':bad,'rows':[{'date':d.isoformat(),'risk_bp':v} for d,v in zip(dates,values)]}
    digest=sha(json.dumps(panel,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii'))
    actual_bytes=pathlib.Path(args[9]).read_bytes();actual=json.loads(actual_bytes);ck(digest==actual['panel_sha256'])
    sys.path.insert(0,args[8]);import river;from river import drift
    import importlib.metadata as md
    ck(pathlib.Path(river.__file__).resolve().is_relative_to(pathlib.Path(args[8]).resolve()))
    for pkg,ver in [('river','0.24.2'),('numpy','2.3.5'),('scipy','1.17.0'),('pandas','2.2.3')]:ck(md.version(pkg)==ver)
    cal=values[1:252];ordered=sorted(cal)
    def rank(x):return (bisect.bisect_left(ordered,x)+bisect.bisect_right(ordered,x))/502
    model=drift.ADWIN(delta=.002,clock=32,max_buckets=5,min_window_length=5,grace_period=10)
    warm=0
    for x in cal:model.update(rank(x));warm+=bool(model.drift_detected)
    names=('STATIC_CAL','ROLL20','ROLL60','EW_MEDIAN20','ADWIN_SWITCH','RANDOM_SWITCH')
    forecasts={k:[] for k in names}; alarms=randoms=fast_count=rand_count=0;end=rend=-1;width=[]
    for t in range(253,1012):
        if t>253:
            model.update(rank(values[t-2]))
            if model.drift_detected:alarms+=1;end=max(end,t+19)
            ticket=int.from_bytes(hashlib.sha256(('28132016|'+dates[t-2].isoformat()).encode()).digest()[:8],'big')
            if ticket*251<warm*2**64:randoms+=1;rend=max(rend,t+19)
        width.append(model.width);fast_count+=t<=end;rand_count+=t<=rend
        recent=values[t-61:t-1];ck(len(recent)==60 and len(values[t-21:t-1])==20)
        a=S.median(recent[-20:]);b=S.median(recent)
        # Independent weighted median via sorted indices and cumulative mass.
        w=[2**(i/20) for i in range(60)];order=sorted(range(60),key=recent.__getitem__)
        ew=next(recent[i] for j,i in enumerate(order) if math.fsum(w[k] for k in order[:j+1])*2>=math.fsum(w))
        for k,v in zip(names,(S.median(cal),a,b,ew,a if t<=end else b,a if t<=rend else b)):forecasts[k].append(v)
    ck(forecasts['ADWIN_SWITCH']==forecasts['RANDOM_SWITCH']==forecasts['ROLL60'])
    def compare(a,b):
        nonlocal maxgap
        if type(a)==dict:
            ck(set(a)==set(b))
            for k in a:compare(a[k],b[k])
        elif type(a)==list:
            ck(len(a)==len(b))
            for x,y in zip(a,b):compare(x,y)
        elif isinstance(a,float):gap=abs(a-b);ck(gap<1e-11);maxgap=max(maxgap,gap)
        else:ck(a==b)
    errors={};arms={}
    for k in names:
        e=[x-y for x,y in zip(forecasts[k],values[253:])];errors[k]=list(map(abs,e))
        a=sorted(errors[k]); z=F(len(a)-1)*F(19,20);j=int(z)
        arms[k]={'mae_bp':S.mean(a),'median_abs_error_bp':S.median(a),'q95_abs_error_bp':a[j]+float(z-j)*(a[j+1]-a[j]),'mean_error_bp':S.mean(e),'matched_days':len(e)}
    compare(arms,actual['arms'])
    compare({'calibration_warmup':warm,'evaluation_adwin':alarms,'evaluation_random':randoms,'missing_mature_updates':0,'adwin_fast_common_days':fast_count,'random_fast_common_days':rand_count,'mean_window_width':S.mean(width)},actual['alarms'])
    delta=[x-y for x,y in zip(errors['ROLL60'],errors['ADWIN_SWITCH'])];ck(len(delta)==759 and all(x==0 for x in delta))
    # All paired deltas zero => every possible nonempty fixed-calendar block mean zero.
    compare({'contrast':'ROLL60_MINUS_ADWIN_SWITCH_MAE','improvement_bp':0.,'relative_improvement':0.,'ci95_bp':[0.,0.]},actual['primary'])
    for k,v in {'members':24,'calibration_valid':251,'evaluation_label_valid':759,'forecast_common':759,'status':'NOT_SUPPORTED_SCOPED_DESCRIPTIVE','raw_rows_public':0,'real_orders':0,'esa':False,'independent_oos':False}.items():compare(v,actual[k])
    print(json.dumps({'checks':checks,'max_abs_difference':maxgap,'panel_sha256':digest,'actual_sha256':sha(actual_bytes),'source_sha256':pins,'full_days':full,'valid_labels':1011,'members':24,'initial_contracts':33,'calibration_valid':251,'matched':759,'alarms':actual['alarms'],'arm_mae_bp':{k:v['mae_bp'] for k,v in arms.items()},'primary':actual['primary'],'status':actual['status'],'wall_seconds':time.monotonic()-t0,'cpu_seconds':time.process_time()-cpu,'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'raw_rows_public':0,'new_gets':0},sort_keys=True))
if __name__=='__main__':
    try: main(sys.argv[1:])
    except Exception as e:
        print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'line':__import__('traceback').extract_tb(e.__traceback__)[-1].lineno}))
        sys.exit(2)
