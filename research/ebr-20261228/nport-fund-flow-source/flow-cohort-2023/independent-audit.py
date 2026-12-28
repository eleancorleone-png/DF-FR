"""Independent N-PORT cohort audit, private archive reads, no raw records emitted.
Arguments: Q1 archive, Q3 archive, aggregate receipt. No extraction, original runner, or GET.
"""
import sys, pathlib, hashlib, zipfile, io, csv, json, re, datetime as dt, collections as C, time, resource, math
from fractions import Fraction as F
from decimal import Decimal as D, localcontext
PINS=((480447687,'3c970127ca2315ac35ec7e6fc2f8c1eed0dadb64a8bfb760dc6f0609d540ca87'),(457209257,'d27b2645f282b1230ca998a2fe759eca3547542f0e25c568046509152a5ad21e'))
def main(args):
    t0=time.monotonic();cpu=time.process_time();checks=0;maxgap=0.
    def ck(x):
        nonlocal checks
        assert x;checks+=1
    def digest(p):
        h=hashlib.sha256()
        with p.open('rb') as f:
            while (b:=f.read(4*1024*1024)):h.update(b)
        return h.hexdigest()
    def pin(p,s):
        ck(p.is_file() and not p.is_symlink() and p.stat().st_size==s[0]);ck(digest(p)==s[1])
    q1,q3=map(pathlib.Path,args[:2]);pin(q1,PINS[0]);pin(q3,PINS[1])
    raw=pathlib.Path(args[2]).read_bytes();actual=json.loads(raw)
    def table(z,name,fields,counts):
        ck(sum(i.filename==name for i in z.infolist())==1)
        ck(z.getinfo(name).file_size<=1300000000)
        with z.open(name) as f,io.TextIOWrapper(f,encoding='utf-8-sig',newline='') as s:
            it=csv.reader(s,delimiter='\t',strict=True);head=next(it)
            ck(len(set(head))==len(head) and set(fields)<=set(head));ix=[head.index(k) for k in fields];n=0
            for row in it:
                ck(len(row)==len(head));n+=1
                yield tuple(row[i] for i in ix)
            counts[name]=n
    def date(s):return dt.datetime.strptime(s,'%d-%b-%Y').date()
    def index(z,target,start,end,c,feature):
        sub={}
        for a,fd,rd,typ,last in table(z,'SUBMISSION.tsv',('ACCESSION_NUMBER','FILING_DATE','REPORT_DATE','SUB_TYPE','IS_LAST_FILING'),c):
            if not rd:c['blank_report_date']+=1;continue
            if date(rd)!=target:continue
            if not fd:c['matching_blank_filing_date']+=1;continue
            dd=date(fd)
            if not start<=dd<=end:c['matching_outside_filing_window']+=1;continue
            ck(bool(re.fullmatch(r'[0-9]{10}-[0-9]{2}-[0-9]{6}',a)) and a not in sub)
            if typ not in ('NPORT-P','NPORT-P/A','NT NPORT-P'):c['matching_other_sub_type']+=1;continue
            sub[a]=(typ,last,dd.isoformat());c['matching_'+typ]+=1
        regs={}
        for a,cik in table(z,'REGISTRANT.tsv',('ACCESSION_NUMBER','CIK'),c):
            if a in sub:ck(a not in regs);regs[a]=cik
        fund={}
        cols=('ACCESSION_NUMBER','SERIES_ID')+ (('NET_ASSETS','SALES_FLOW_MON1','SALES_FLOW_MON2','SALES_FLOW_MON3','REDEMPTION_FLOW_MON1','REDEMPTION_FLOW_MON2','REDEMPTION_FLOW_MON3') if feature else ())
        for a,sid,*economic in table(z,'FUND_REPORTED_INFO.tsv',cols,c):
            if a not in sub:continue
            ck(a not in fund);fund[a]=(sid,economic if feature and sub[a][0]=='NPORT-P' else ())
        groups=C.defaultdict(list)
        for a,(typ,last,fd) in sub.items():
            cik=regs.get(a,'');sid=fund.get(a,('',()))[0]
            if not re.fullmatch('[0-9]{1,10}',cik) or int(cik)<=0 or not re.fullmatch(r'S[0-9]{9}',sid):
                c['identity_missing_'+typ]+=1;continue
            groups[(str(int(cik)),sid)].append((a,typ,last,fd))
        return groups,fund
    def retmap(z,pool,c):
        cls=C.defaultdict(lambda:C.defaultdict(list)); ids=C.defaultdict(set);bad=set()
        for a,pk,k,*v in table(z,'MONTHLY_TOTAL_RETURN.tsv',('ACCESSION_NUMBER','MONTHLY_TOTAL_RETURN_ID','CLASS_ID','MONTHLY_TOTAL_RETURN1','MONTHLY_TOTAL_RETURN2','MONTHLY_TOTAL_RETURN3'),c):
            if a not in pool:continue
            if not re.fullmatch('[0-9]+',pk) or pk in ids[a]:bad.add(a)
            ids[a].add(pk)
            if not re.fullmatch('C[0-9]{9}',k):c['return_nonclass_row']+=1;continue
            cls[a][k].append(v)
        return cls,bad
    def getret(m,bad,a,k=None):
        if a in bad:return 'RETURN_PK_INVALID',None,None
        choices=m.get(a,{})
        if not choices:return 'NO_CLASS',None,None
        k=k if k is not None else sorted(choices)[0]
        if k not in choices:return 'LOCKED_CLASS_ABSENT',k,None
        if len(choices[k])!=1:return 'CLASS_AMBIGUOUS',k,None
        vals=choices[k][0]
        if any(x.strip().upper() in ('','N/A','NA') for x in vals):return 'CLASS_RETURN_MISSING_OR_NA',k,None
        try:
            f=list(map(F,vals))
            if min(f)<-100:raise ValueError()
            return 'OK',k,math.prod(1+x/100 for x in f)-1
        except (ValueError,ZeroDivisionError):return 'CLASS_RETURN_INVALID',k,None
    c1=C.Counter();c3=C.Counter()
    with zipfile.ZipFile(q1) as z:
        groups,fund=index(z,dt.date(2022,12,31),dt.date(2023,1,1),dt.date(2023,2,28),c1,True)
        pool={}
        for key,items in groups.items():
            c1['feature_keys_total']+=1
            originals=[i for i in items if i[1]=='NPORT-P']
            if len(originals)!=1:c1['feature_HOLD_original_count_'+str(len(originals))]+=1;continue
            a,_,last,fd=originals[0]
            if last!='N':c1['feature_HOLD_terminal_or_unknown']+=1;continue
            pool[a]=(key,fd,len(items)-1)
        returns,bad=retmap(z,pool,c1)
        # Only accession, holding key, percentage, category, issuer type, country,
        # payoff are projected. Stream; never retain security IDs or other fields.
        h=C.defaultdict(lambda:[D(0),0,False,0]);seen=C.defaultdict(set)
        with localcontext() as ctx:
            ctx.prec=60
            for a,hid,percentage,asset,issuer,country,profile in table(z,'FUND_REPORTED_HOLDING.tsv',('ACCESSION_NUMBER','HOLDING_ID','PERCENTAGE','ASSET_CAT','ISSUER_TYPE','INVESTMENT_COUNTRY','PAYOFF_PROFILE'),c1):
                if a not in pool:continue
                r=h[a];r[3]+=1
                if not re.fullmatch('[0-9]+',hid) or hid in seen[a]:r[2]=True
                seen[a].add(hid)
                try:
                    p=D(percentage)
                    if not p.is_finite():raise ValueError()
                except Exception:r[1]+=1;continue
                if not asset or profile not in ('Long','Short','N/A') or (asset=='EC' and (not issuer or not re.fullmatch('[A-Z]{2}',country))):r[1]+=1;continue
                if (asset,issuer,country,profile)==('EC','CORP','US','Long'):
                    if p<0:r[2]=True
                    else:r[0]+=p
        del seen
        cohort=[]
        for a,(key,fd,other) in sorted(pool.items()):
            r=h.get(a)
            if not r or r[1] or r[2]:c1['feature_HOLD_holding_unknown_or_invalid']+=1;continue
            if not 80<=r[0]<=120:c1['feature_OUTSIDE_equity_domain']+=1;continue
            status,cl,prior=getret(returns,bad,a)
            if status!='OK':c1['feature_HOLD_'+status]+=1;continue
            try:
                nav,*v=map(F,fund[a][1])
                if nav<=0 or min(v)<0:raise ValueError()
                flow=(sum(v[:3])-sum(v[3:]))/nav
            except (ValueError,ZeroDivisionError):c1['feature_HOLD_flow_or_nav']+=1;continue
            cohort.append({'key':key,'class':cl,'feature_accession':a,'prior':prior,'nav':nav,'flow':flow,'other':other})
        c1['feature_cohort']=len(cohort);c1['feature_cohort_other_filing_present']=sum(r['other']>0 for r in cohort)
    ck(dict(c1)==actual['feature_counts']);ck(len(cohort)==actual['cohort'])
    def quantile(v,p):
        a=sorted(v);return a[math.ceil(len(a)*p)-1]
    sz=[quantile([r['nav'] for r in cohort],p) for p in (F(1,3),F(2,3))]
    pr=[quantile([r['prior'] for r in cohort],p) for p in (F(1,3),F(2,3))]
    blocks=C.defaultdict(list)
    for r in cohort:
        b=(sum(r['nav']>x for x in sz),sum(r['prior']>x for x in pr));r['block']=b;blocks[b].append(r)
    for b,rs in blocks.items():
        lo,hi=(quantile([r['flow'] for r in rs],p) for p in (F(1,4),F(3,4)))
        for r in rs:r['group']='HIGH' if r['flow']>hi else 'LOW' if r['flow']<lo else 'MIDDLE_TIES'
    # Independently immutable in-memory selection identity before opening target archive.
    def selection_digest():
        x=[(r['key'],r['class'],r['feature_accession'],r['block'],r['group']) for r in cohort]
        return hashlib.sha256(json.dumps(x,separators=(',',':')).encode()).hexdigest()
    locked=selection_digest()
    del fund,groups,returns,bad,pool,h
    with zipfile.ZipFile(q3) as z:
        groups,_=index(z,dt.date(2023,6,30),dt.date(2023,7,1),dt.date(2023,9,30),c3,False)
        targets={}
        for r in cohort:
            items=groups.get(r['key'],[]);o=[x for x in items if x[1]=='NPORT-P']
            r['amendments']=sum(x[1]=='NPORT-P/A' for x in items);r['terminated']=any(x[2]=='Y' for x in items)
            r['target']=None;r['target_status']='NO_ORIGINAL_TARGET' if not o else 'AMBIGUOUS_ORIGINAL_TARGET'
            if len(o)==1:targets[o[0][0]]=r
        m,bad=retmap(z,targets,c3)
        for a,r in targets.items():r['target_status'],_,r['target']=getret(m,bad,a,r['class'])
    ck(selection_digest()==locked);ck(dict(c3)==actual['target_counts'])
    def mean(v):return sum(v,F(0))/len(v) if v else None
    def complete(rs):return [r['target'] for r in rs if r['target'] is not None]
    def summary(rs):
        v=complete(rs)
        return {'initial':len(rs),'complete':len(v),'missing':len(rs)-len(v),'coverage':float(F(len(v),len(rs))) if rs else None,
                'mean_target_decimal_return':float(mean(v)) if v else None,'negative_complete':sum(x<0 for x in v),
                'target_status':dict(C.Counter(r['target_status'] for r in rs)),'target_amendment_present':sum(r['amendments']>0 for r in rs),
                'target_termination_observed':sum(r['terminated'] for r in rs)}
    def compare(x,y):
        nonlocal maxgap
        if isinstance(x,dict):
            ck(set(x)==set(y))
            for k in x:compare(x[k],y[k])
        elif isinstance(x,list):
            ck(len(x)==len(y))
            for a,b in zip(x,y):compare(a,b)
        elif isinstance(x,float):gap=abs(x-y);ck(gap<1e-12);maxgap=max(maxgap,gap)
        else:ck(x==y)
    gs={g:[r for r in cohort if r['group']==g] for g in ('HIGH','LOW','MIDDLE_TIES')}
    compare({k:summary(v) for k,v in gs.items()},actual['groups']);compare(summary(cohort),actual['all'])
    weighted=F(0);bresults=[]
    for i in range(3):
        for j in range(3):
            rs=blocks[i,j];hi=[r for r in rs if r['group']=='HIGH'];lo=[r for r in rs if r['group']=='LOW']
            a,b=complete(hi),complete(lo);diff=mean(a)-mean(b);w=F(len(rs),len(cohort))
            enough=len(a)>=3 and len(b)>=3 and F(len(a),len(hi))>=F(4,5) and F(len(b),len(lo))>=F(4,5)
            ck(enough);weighted+=w*diff
            bresults.append({'size_bin':i,'prior_bin':j,'initial':len(rs),'weight':float(w),'high':summary(hi),'low':summary(lo),'difference':float(diff),'coverage_ok':enough})
    compare(bresults,actual['blocks'])
    rawdiff=mean(complete(gs['HIGH']))-mean(complete(gs['LOW']))
    prior_diff=mean(complete([r for r in cohort if r['block'][1]==2]))-mean(complete([r for r in cohort if r['block'][1]==0]))
    compare(float(weighted),actual['primary_fixed_weight_high_minus_low']);compare(float(rawdiff),actual['raw_high_minus_low']);compare(float(prior_diff),actual['prior_return_tercile_difference'])
    compare(len({r['key'][0] for r in cohort}),actual['registrant_cik_count']);ck(actual['status']==('SUPPORTED_DESCRIPTIVE_POSITIVE_MATERIAL' if weighted>=F(5,1000) else 'DESCRIPTIVE_NEGATIVE_MATERIAL' if weighted<=-F(5,1000) else 'NOT_SUPPORTED_MATERIAL_DESCRIPTIVE'))
    pin(q1,PINS[0]);pin(q3,PINS[1])
    print(json.dumps({'checks':checks,'max_abs_difference':maxgap,'source_q1':{'bytes':PINS[0][0],'sha256':PINS[0][1]},'source_q3':{'bytes':PINS[1][0],'sha256':PINS[1][1]},'local_aggregate_sha256':hashlib.sha256(raw).hexdigest(),'independent_selection_digest':locked,'cohort':len(cohort),'complete':len(complete(cohort)),'registrant_cik_count':len({r['key'][0] for r in cohort}),'all_nine_coverage':True,'feature_counts':dict(c1),'target_counts':dict(c3),'groups':actual['groups'],'primary_fixed_weight_high_minus_low':float(weighted),'raw_high_minus_low':float(rawdiff),'prior_return_tercile_difference':float(prior_diff),'status':actual['status'],'wall_seconds':time.monotonic()-t0,'cpu_seconds':time.process_time()-cpu,'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'raw_rows_public':0,'new_gets':0},sort_keys=True))
if __name__=='__main__':
    try:main(sys.argv[1:])
    except Exception as e:
        print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'line':__import__('traceback').extract_tb(e.__traceback__)[-1].lineno}));sys.exit(2)
