"""Independent EBR07 review; arguments: contract d1a calendar selected year2013..2016 holding_module actual_aggregate. No private rows emitted."""
import sys, hashlib, json, re, datetime as D, collections, statistics as S, bisect, math, random, pathlib, time, resource
from fractions import Fraction as F
import xlrd
sys.dont_write_bytecode=True
def main(args):
    t0=time.monotonic(); cpu=time.process_time()
    keys=['contract','d1a','calendar','selected','2013','2014','2015','2016']
    hashes=['4f01c92429fac670d4705f70bc369c0a133651556ba0a3904731c03bc5ffef27','b8c5e51912124758a82e98ad42e3fc9f0a5bea84cd6fdfed490d2e59ab3fad8a','0b3741609f37adf9d1bd2d2f322e7dc494f1594f937c2dda7283c539695f2e6a','7a0f4e103d99ddc050816ee31d1e6368d518374ebbe161256154dfd85ce6366c','39d74ea51de60e1279fe47c30470b2e39dd9152d5e2cc1d4e7aa192e72f0eb58','a9e081b5c33decb22347f3d5c5f080bfe0fe85e793c9a967f94dcb7897994685','1653e2566577bbfe5ad3ad1ec58536729f75be7daefc350d74f8a3c0671c2069','6e00b4dd3be2b45440b82e42db286c3402ea7526dbd5a16d0bcdae51ef5a6127']
    keys.append('holding_module');hashes.append('c4dcbfaa4dc82b5795f3588e232b55ed4bcf0f15731df586684030457dade053')
    pins=dict(zip(keys,hashes)); paths=dict(zip(keys,args[:9]))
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
    raw('contract');raw('holding_module') # identity only, no runner import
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
        ck(due==ex);matmap[ident]=(maturity,coupon,cycle,val(ps.cell(init[ident],8)))
    ck(len(matmap)==33 and exclude==5);db.release_resources()
    fixed={k:v for k,v in matmap.items() if v[0]>stop};ck(len(fixed)==24)
    ordered=sorted(fixed,key=lambda x:(fixed[x][3],x));groups={'SHORT':ordered[:12],'LONG':ordered[12:]};ck(all(fixed[x][3]>0 for x in fixed))
    def move(d,n):
        step=1 if n>0 else -1
        for _ in range(abs(n)):
            d+=D.timedelta(days=step)
            while start<=d<=stop and not business(d):d+=D.timedelta(days=step)
            if not start<=d<=stop:raise ValueError('calendar')
        return d
    def roll(d):
        if not start<=d<=stop:raise ValueError('calendar')
        return d if business(d) else move(d,1)
    byweek={}
    for d in dates:byweek[d.isocalendar()[:2]]=d
    signals=list(byweek.values());plans=[];needed=set()
    for s,nexts in zip(signals,signals[1:]):
        split='DEV' if D.date(2013,4,1)<=s<=D.date(2013,11,30) else 'EVAL' if D.date(2014,1,1)<=s<=D.date(2016,11,30) else None
        if split is None:continue
        f=move(s,-2);o20=move(f,-20);o60=move(f,-60);e=move(s,2);x=move(nexts,2)
        ck(o60<o20<f<s<e<x and move(f,1)<s and move(e,1)<move(x,1))
        plans.append((split,s,f,o20,o60,e,x));needed.update((f,o20,o60,e,x))
    ck(collections.Counter(p[0] for p in plans)=={'DEV':35,'EVAL':152})
    ep=[p for p in plans if p[0]=='EVAL'];dp=[p for p in plans if p[0]=='DEV']
    ck(move(dp[-1][-1],3)<ep[0][1])
    obs={};bad=collections.Counter()
    for y in range(2013,2017):
        if y!=2013:pb,ps=sheet(str(y))
        seen=set(); dayset=set()
        for i in range(5,ps.nrows-3):
            d=day(pb,ps.cell(i,3))
            if d is None:continue
            ck(d.year==y);dayset.add(d)
            if d not in needed:continue
            ident=code(ps.cell(i,1))
            if ident not in fixed:continue
            ck((d,ident) not in seen);seen.add((d,ident))
            v=val(ps.cell(i,7))
            if day(pb,ps.cell(i,2))!=fixed[ident][0] or v is None or abs(v)>100:bad['yield_or_maturity']+=1;continue
            obs[d,ident]=(v,tuple(val(ps.cell(i,j)) for j in (4,5,6)))
        ck(dayset=={d for d in dates if d.year==y});pb.release_resources()
    import functools
    reasons=collections.Counter();counts=collections.Counter()
    @functools.lru_cache(None)
    def mark(d,ident):
        if (d,ident) not in obs:return None
        clean,dirty,ai=obs[d,ident][1];m,c,cycle,_=fixed[ident]
        if None in (clean,dirty,ai) or clean<=0 or dirty<=0:return None
        try:
            settle=move(d,1)
            sched=sorted(D.date(y,m,k) for y in range(settle.year-1,settle.year+2) for m,k in cycle)
            p=max(z for z in sched if z<=settle);n=min(z for z in sched if z>settle)
            ex=move(roll(n),-7)
        except ValueError:reasons['mark_calendar_outside']+=1;return None
        predicted=q(c/2*(F((settle-p).days,(n-p).days)-int(settle>ex)),1000000)
        if not 1<=(n-ex).days<=20 or max(abs(clean-q(clean,100)),abs(predicted-ai),abs(q(clean+ai,1000000)-dirty),abs(q(clean+predicted,1000000)-dirty))>F(1,1000000):reasons['mark_arithmetic']+=1;return None
        return dirty
    costs=(0,5,10,25)
    @functools.lru_cache(None)
    def ticket(e,x,ident):
        aa=mark(e,ident);zz=mark(x,ident)
        if aa is None or zz is None:return None
        m,c,cy,_=fixed[ident];es=move(e,1);xs=move(x,1);ck(es<xs<m)
        paid=rec=0
        try:
            for y in range(es.year,xs.year+2):
                for mo,dd in cy:
                    due=D.date(y,mo,dd)
                    if due<es or due>xs+D.timedelta(days=20):continue
                    pay=roll(due);ex=move(pay,-7)
                    ck(1<=(due-ex).days<=20)
                    if es<=ex<xs:
                        if pay<=xs:paid+=1
                        else:rec+=1
        except ValueError:reasons['ticket_calendar_outside']+=1;return None
        counts['coupon_cash_events']+=paid;counts['coupon_receivable_events']+=rec
        return tuple(float((zz-aa+(paid+rec)*c/2-F(bp,10000)*(aa+zz))/aa) for bp in costs)
    def basket(e,x):
        out={}
        for n,ids in groups.items():
            vv=[ticket(e,x,i) for i in ids]
            if None in vv:return None
            out[n]=[math.fsum(z[k] for z in vv)/12 for k in range(4)]
        return out
    def level(d,ids):return S.median(obs[d,x][0] for x in ids) if all((d,x) in obs for x in ids) else None
    def slope(d):
        a,b=(level(d,groups[k]) for k in ('LONG','SHORT'));return None if a is None or b is None else a-b
    rows=[]
    for split,s,f,o20,o60,e,x in plans:
        l=[level(d,ordered) for d in (f,o20,o60)];sl=[slope(d) for d in (f,o20,o60)]
        r20=basket(o20,f);r60=basket(o60,f)
        fv=None if None in l+sl or r20 is None or r60 is None else [float(l[0]-l[1]),float(l[0]-l[2]),float(sl[0]-sl[1]),float(sl[0]-sl[2]),r20['LONG'][0]-r20['SHORT'][0],r60['LONG'][0]-r60['SHORT'][0]]
        rows.append({'split':split,'signal':s.isoformat(),'latest_feature':f.isoformat(),'entry_mark':e.isoformat(),'exit_mark':x.isoformat(),'features':fv,'returns':basket(e,x)})
    holder=basket(ep[0][-2],ep[-1][-1])
    # Independently diagnose null without extending or altering fixed calendar.
    hold_entry,hold_exit=ep[0][-2],ep[-1][-1]
    hold_missing_entry=sum(mark(hold_entry,i) is None for i in fixed)
    hold_missing_exit=sum(mark(hold_exit,i) is None for i in fixed)
    panel={'schema':'ebr07-weekly-duration-panel-v1','source_sha256':pins,'fixed_members':24,'basket_counts':{'SHORT':12,'LONG':12},'planned_weeks':{'DEV':35,'EVAL':152},'fixed_holder_return':holder,'coupon_event_counts_unique_computed_tickets':dict(counts),'invalid_quote_counts':dict(bad),'rows':rows}
    digest=sha(json.dumps(panel,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii'))
    rawactual=pathlib.Path(args[9]).read_bytes();actual=json.loads(rawactual)
    ck(digest==actual['panel_sha256'])
    dev=[r for r in rows if r['split']=='DEV'];ev=[r for r in rows if r['split']=='EVAL']
    def complete(r):return r['features'] is not None and r['returns'] is not None
    good=[r for r in dev if complete(r)];ck(len(good)==35 and sum(map(complete,ev))==137)
    def action(ast,f):
        if ast is None:return 'CASH'
        if f is None:return None
        v=[f[i]*sgn for i,sgn in zip(ast[::2],ast[1::2])]
        if all(x>0 for x in v):return 'LONG'
        if all(x<0 for x in v):return 'SHORT'
        return 'CASH'
    def score(ast,r,k):
        a=action(ast,r['features']);return 0. if a=='CASH' else r['returns'][a][k]
    import itertools
    universe=[(i,s) for i in range(6) for s in (-1,1)]+[(i,s,j,t) for i,j in itertools.combinations(range(6),2) for s,t in itertools.product((-1,1),repeat=2)]
    prior=[(0,-1),(1,-1),(2,-1),(3,-1),(0,-1,2,-1),(1,-1,3,-1)]
    cache={};chosen={'KNOWLEDGE':[],'UNIFORM':[]};history=[]
    maxgap=0
    def compare(a,b):
        nonlocal maxgap
        if isinstance(a,dict):
            ck(set(a)==set(b))
            for k in a:compare(a[k],b[k])
        elif isinstance(a,(list,tuple)):
            ck(len(a)==len(b))
            for x,y in zip(a,b):compare(x,y)
        elif isinstance(a,float):gap=abs(a-b);ck(gap<1e-10);maxgap=max(gap,maxgap)
        else:ck(a==b)
    for seed in range(20261228070,20261228078):
        candidates=universe[:];random.Random(seed).shuffle(candidates)
        for arm,ls in [('KNOWLEDGE',prior+[x for x in candidates if x not in prior][:6]),('UNIFORM',candidates[:12])]:
            ck(len(set(ls))==12)
            for x in ls:
                if x not in cache:cache[x]=S.mean(score(x,r,1) for r in good)
            ranked=sorted(ls,key=lambda x:(-cache[x],x));nom=ranked[0] if cache[ranked[0]]>0 else None
            chosen[arm].append(nom)
            history.append({'seed':seed,'arm':arm,'attempts':12,'distinct_dev_behavior':len({tuple(action(x,r['features']) for r in dev) for x in ls}),'selected':list(nom) if nom else None,'selected_dev_net5':cache[nom] if nom else 0.})
    same_nom=sum(a==b for a,b in zip(*chosen.values()))
    same_actions=all(action(a,r['features'])==action(b,r['features']) for a,b in zip(*chosen.values()) for r in ev)
    compare({'slots':history,'union_unique_structures':len(cache),'actual_cached_dev_scores':len(cache),'same_nominee_replicates':same_nom,'all_eval_actions_same_per_seed':same_actions},actual['discovery'])
    def rev(x):return None if x is None else tuple(v if i%2==0 else -v for i,v in enumerate(x))
    names=('KNOWLEDGE','UNIFORM','REVERSE_KNOWLEDGE','SHORT','LONG','EQUAL','CASH')
    def pct(v,p):
        a=sorted(v);z=(len(a)-1)*p;j=int(z);return a[j]+(a[min(j+1,len(a)-1)]-a[j])*(z-j)
    results={};delta={}
    for k,c in enumerate(costs):
        vectors={n:[] for n in names}
        for r in ev:
            if complete(r):
                s,l=r['returns']['SHORT'][k],r['returns']['LONG'][k]
                row=[S.mean(score(x,r,k) for x in chosen['KNOWLEDGE']),S.mean(score(x,r,k) for x in chosen['UNIFORM']),S.mean(score(rev(x),r,k) for x in chosen['KNOWLEDGE']),s,l,(s+l)/2,0.]
            else:row=[None]*7
            for n,v in zip(names,row):vectors[n].append(v)
        stats={}
        for n,vec in vectors.items():
            v=[x for x in vec if x is not None];stats[n]={'mean':S.mean(v),'q05':pct(v,.05),'worst':min(v),'negative_weeks':sum(x<0 for x in v),'complete_weeks':len(v)}
        results[str(c)]=stats;delta[str(c)]=[None if a is None else a-b for a,b in zip(vectors['KNOWLEDGE'],vectors['UNIFORM'])]
    compare(results,actual['results']['weekly_reset_reference'])
    l1={}
    for arm,nom in chosen.items():
        ts=[]
        for x in nom:
            seq=['CASH']+[action(x,r['features']) for r in ev]+['CASH']
            if None in seq:ts.append(None)
            else:ts.append(sum(0 if a==b else 1 if 'CASH' in (a,b) else 2 for a,b in zip(seq,seq[1:])))
        mu=S.mean(ts) if None not in ts else None
        l1[arm]={'mean':mu,'valid_sequences':sum(x is not None for x in ts),'hypothetical_total_target_change_cost_fraction':{str(c):mu*c/10000 if mu is not None else None for c in costs}}
    compare(l1,actual['results']['target_L1_diagnostic'])
    rng=random.Random(202612280704);boot={k:[] for k in delta}
    # Common circular blocks over fixed 152 slots; sum and count separately.
    blocks={k:[(math.fsum(v[(s+i)%152] for i in range(8) if v[(s+i)%152] is not None),sum(v[(s+i)%152] is not None for i in range(8))) for s in range(152)] for k,v in delta.items()}
    for _ in range(2000):
        starts=[rng.randrange(152) for _ in range(19)]
        for k,b in blocks.items():
            n=sum(b[j][1] for j in starts)
            ck(n>0);boot[k].append(math.fsum(b[j][0] for j in starts)/n)
    contrast={k:{'mean':S.mean(x for x in v if x is not None),'ci95':[pct(boot[k],.025),pct(boot[k],.975)]} for k,v in delta.items()}
    support=contrast['5']['mean']>=.0005 and contrast['5']['ci95'][0]>0 and contrast['0']['mean']>0
    compare({'contrast':'KNOWLEDGE_MINUS_UNIFORM','all_costs':contrast,'material_fraction_per_week':.0005,'support':support},actual['primary'])
    ck(not support and actual['status']=='NOT_SUPPORTED_SCOPED_DESCRIPTIVE' and holder==actual['fixed_holder_reference'])
    print(json.dumps({'checks':checks,'max_abs_difference':maxgap,'actual_sha256':sha(rawactual),'panel_sha256':digest,'source_sha256':pins,'initial_contracts':33,'members':24,'basket_counts':{'SHORT':12,'LONG':12},'planned':{'dev':35,'eval':152},'complete':{'dev':35,'eval':137},'coupon_counts':dict(counts),'invalid_quotes':dict(bad),'invalid_mark_and_ticket_reasons':dict(reasons),'fixed_holder_null':holder is None,'holder_missing_entry_marks':hold_missing_entry,'holder_missing_exit_marks':hold_missing_exit,'unique_cached':len(cache),'same_nominees':same_nom,'primary':actual['primary'],'status':actual['status'],'wall_seconds':time.monotonic()-t0,'cpu_seconds':time.process_time()-cpu,'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'raw_rows_public':0,'new_gets':0},sort_keys=True))
if __name__=='__main__':
    try:main(sys.argv[1:])
    except Exception as e:
        print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'line':__import__('traceback').extract_tb(e.__traceback__)[-1].lineno}))
        sys.exit(2)
