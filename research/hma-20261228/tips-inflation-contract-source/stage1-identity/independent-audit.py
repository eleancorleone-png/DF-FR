"""Independent local identity-only cold audit. Args: raw source, identity ledger, local aggregate.
No raw rows, identity, paths or external request emitted.
"""
import sys, pathlib, hashlib, json, datetime as d, re, collections, stat, itertools
LABELS={"record_date":"Record Date","cusip":"CUSIP","security_type":"Security Type","security_term":"Security Term","auction_date":"Auction Date","announcemt_date":"Announcement Date","issue_date":"Issue Date","dated_date":"Dated Date","maturity_date":"Maturity Date","reopening":"Reopening","inflation_index_security":"Inflation Index Security","original_cusip":"Original CUSIP","original_issue_date":"Original Issue Date","original_dated_date":"Original Dated Date","original_security_term":"Original Security Term","first_int_payment_date":"First Interest Payment Date","int_payment_frequency":"Frequency Of Interest Payments","first_int_period":"First Interest Period","cpi_base_reference_period":"CPI Base Reference Period","callable":"Callable","floating_rate":"Floating Rate","back_dated":"Back Dated","back_dated_date":"Back Dated Date"}
TYPES={"record_date":"DATE","cusip":"STRING","security_type":"STRING","security_term":"STRING","auction_date":"DATE","announcemt_date":"DATE","issue_date":"DATE","dated_date":"DATE","maturity_date":"DATE","reopening":"STRING","inflation_index_security":"STRING","original_cusip":"STRING","original_issue_date":"DATE","original_dated_date":"DATE","original_security_term":"STRING","first_int_payment_date":"DATE","int_payment_frequency":"STRING","first_int_period":"STRING","cpi_base_reference_period":"STRING","callable":"STRING","floating_rate":"STRING","back_dated":"STRING","back_dated_date":"DATE"}
PINS=("bf697d1164759cd429e403ab29b55604406dd2cfae88f6c5584c7d8b0ec03914","ca7a35a62537f712ed6b22d937bdb51c1f36e1f3557a455d8991629f6472c4a5")
def main(args):
    count=0
    def ck(x):
        nonlocal count
        assert x;count+=1
    def sha(x):return hashlib.sha256(x).hexdigest()
    def read(p,size=None,pin=None):
        p=pathlib.Path(p);ck(stat.S_IMODE(p.stat().st_mode)==0o600)
        b=p.read_bytes()
        if size:ck(len(b)==size)
        if pin:ck(sha(b)==pin)
        return b
    raw=read(args[0],84273,PINS[0]);ledger=read(args[1],234193,PINS[1]);a=read(args[2]);actual=json.loads(a)
    x=json.loads(raw);l=json.loads(ledger);rows=x['data'];m=x['meta']
    for key,value in [('count',131),('total-count',131),('total-pages',1),('labels',LABELS),('dataTypes',TYPES)]:ck(m[key]==value)
    ck(len(rows)==131 and x['links'].get('next') is None)
    def norm(v):return None if v is None or v in ('','null','NULL') else v.strip() or None
    def date(v):return None if norm(v) is None else d.date.fromisoformat(norm(v))
    def valid_cip(s):
        s=norm(s)
        if not s or not re.fullmatch('[A-Z0-9]{8}[0-9]',s):return False
        return sum(sum(map(int,str(int(c,36)*(1+i%2)))) for i,c in enumerate(s))%10==0
    classified=[];pre=[];allkeys=collections.Counter()
    for r in rows:
        ck(set(r)==set(LABELS));ck(all(v is None or type(v)==str for v in r.values()))
        x=norm(r['cusip']);ck(valid_cip(x));dt={k:date(r[k]) for k,t in TYPES.items() if t=='DATE'}
        auc,ann,iss,dated,mat=[dt[k] for k in ('auction_date','announcemt_date','issue_date','dated_date','maturity_date')]
        ck(d.date(2010,1,1)<=auc<=d.date(2019,12,31) and mat<=d.date(2024,12,31) and norm(r['security_term'])=='5-Year')
        allkeys[x,iss]+=1
        status=None; c=None
        if norm(r['reopening'])=='Yes':status='REOPENING_EXCLUDED'
        else:
            ck(norm(r['reopening'])=='No')
            leg='TIPS' if norm(r['inflation_index_security'])=='Yes' and norm(r['security_type']) in ('Note','TIPS') else 'NOMINAL'
            ck(leg=='TIPS' or (norm(r['inflation_index_security'])=='No' and norm(r['security_type'])=='Note'))
            ck(norm(r['callable']) in (None,'No') and norm(r['floating_rate']) in (None,'No'))
            ck(ann<=auc<=iss<mat and dated<=iss)
            ck(norm(r['original_security_term']) in (None,'5-Year'))
            for k,v in [('original_cusip',x),('original_issue_date',iss.isoformat()),('original_dated_date',dated.isoformat())]:ck(norm(r[k]) in (None,v))
            try:anniv=d.date(dated.year+5,dated.month,dated.day)
            except ValueError:status='HOLD_DATED_LEAP_AMBIGUITY'
            if status is None:
                ck(abs((mat-anniv).days)<=31);ck(norm(r['back_dated']) in (None,'Yes','No'))
                first=dt['first_int_payment_date']
                flags={'first_interest_date_valid':first is not None and dated<first<=mat,'frequency_present':norm(r['int_payment_frequency']) is not None,'first_period_present':norm(r['first_int_period']) is not None,'cpi_base_reference_period_present':norm(r['cpi_base_reference_period']) is not None,'original_cusip_present':norm(r['original_cusip']) is not None,'original_issue_date_present':norm(r['original_issue_date']) is not None,'original_dated_date_present':norm(r['original_dated_date']) is not None,'original_term_present':norm(r['original_security_term']) is not None,'callable_flag_explicit_no':norm(r['callable'])=='No','floating_flag_explicit_no':norm(r['floating_rate'])=='No'}
                c={'leg':leg,'cusip':x,'auction_date':auc.isoformat(),'issue_date':iss.isoformat(),'maturity_date':mat.isoformat(),'dated_date':dated.isoformat(),'auction_month':auc.isoformat()[:7],'contract_flags':flags}
                status='CANDIDATE_ORIGINAL';pre.append(c)
        classified.append({'status':status,'source_row':r,'candidate':c})
    cc=collections.Counter(c['cusip'] for c in pre)
    ck(all(cc[c['cusip']]==1 and allkeys[c['cusip'],date(c['issue_date'])]==1 for c in pre))
    ck(classified==l['rows'])
    statuses=dict(collections.Counter(z['status'] for z in classified));legs=dict(collections.Counter(z['leg'] for z in pre))
    ck(statuses==actual['row_status_counts']=={'CANDIDATE_ORIGINAL':123,'REOPENING_EXCLUDED':6,'HOLD_DATED_LEAP_AMBIGUITY':2})
    ck(legs==actual['original_candidate_counts']=={'TIPS':11,'NOMINAL':112})
    edges=[]
    for t,n in itertools.product([c for c in pre if c['leg']=='TIPS'],[c for c in pre if c['leg']=='NOMINAL']):
        if t['auction_month']!=n['auction_month']:continue
        g,h=(abs((date(t[k])-date(n[k])).days) for k in ('issue_date','maturity_date'))
        if g<=31 and h<=31:edges.append((g,h,t['cusip'],n['cusip'],t,n))
    used=set();pairs=[]
    for g,h,t,n,tc,nc in sorted(edges,key=lambda e:e[:4]):
        if t in used or n in used:continue
        used.update((t,n));pairs.append({'TIPS':tc,'NOMINAL':nc,'issue_gap_days':g,'maturity_gap_days':h})
    unmatched=sorted(set(cc)-used)
    ck(pairs==l['matched_pairs']);ck(unmatched==l['unmatched_original_cusips'])
    ck(len(pairs)==actual['matched_pairs']==11 and len(unmatched)==actual['unmatched_originals']==101)
    ck(len(used)+len(unmatched)==len(pre))
    months={}
    for c in pre:months.setdefault(c['auction_month'],{'TIPS':0,'NOMINAL':0,'pairs':0})[c['leg']]+=1
    for p in pairs:months[p['TIPS']['auction_month']]['pairs']+=1
    ck(months==actual['monthly_counts'])
    for key in ('auction_date','issue_date','maturity_date'):
        v=[c[key] for c in pre];ck([min(v),max(v)]==actual[key+'_range'])
    for k,expected in [('issue_gap_days',[0,3]),('maturity_gap_days',[15,16])]:
        v=[p[k] for p in pairs];ck([min(v),max(v)]==actual[k+'_range']==expected)
    for leg in legs:
        cs=[c for c in pre if c['leg']==leg]
        for k in cs[0]['contract_flags']:ck(sum(c['contract_flags'][k] for c in cs)==actual['contract_field_presence_counts'][leg][k])
    canonical=(json.dumps({'rows':classified,'matched_pairs':pairs,'unmatched_original_cusips':unmatched},sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    ck(canonical==ledger);ck(actual['source_sha256']==PINS[0] and actual['identity_ledger_sha256']==PINS[1])
    ck(actual['initial_settlement_economic_fields']=='NOT_REQUESTED' and actual['coupon_cashflow_status']=='HOLD_NOT_ACQUIRED')
    print(json.dumps({'checks':count,'source_sha256':PINS[0],'source_bytes':len(raw),'ledger_sha256':PINS[1],'ledger_bytes':len(ledger),'local_aggregate_sha256':sha(a),'schema_fields':len(LABELS),'rows':131,'status_counts':statuses,'legs':legs,'matched_pairs':len(pairs),'eligible_edges':len(edges),'unmatched':len(unmatched),'issue_gap_range':[0,3],'maturity_gap_range':[15,16],'ledger_byte_equal':True,'raw_rows_public':0,'new_gets':0,'status':'PASS_SCOPED_IDENTITY_ONLY'},sort_keys=True))
if __name__=='__main__':
    try:main(sys.argv[1:])
    except Exception as e:
        print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'line':__import__('traceback').extract_tb(e.__traceback__)[-1].lineno}));sys.exit(2)
