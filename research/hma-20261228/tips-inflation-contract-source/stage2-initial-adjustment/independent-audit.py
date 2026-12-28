"""Independent TIPS Stage2 arithmetic check. Args: Stage1 source/ledger, Stage2 source/ledger/aggregate.
No raw values, identifiers, paths, URLs or newly fetched data emitted.
"""
import sys,json,pathlib,hashlib,stat,collections,re
from fractions import Fraction as F
LABELS={"cusip":"CUSIP","security_type":"Security Type","security_term":"Security Term","auction_date":"Auction Date","issue_date":"Issue Date","dated_date":"Dated Date","maturity_date":"Maturity Date","reopening":"Reopening","inflation_index_security":"Inflation Index Security","original_cusip":"Original CUSIP","original_issue_date":"Original Issue Date","original_dated_date":"Original Dated Date","original_security_term":"Original Security Term","unadj_price":"Unadjusted Price","adj_price":"Adjusted Price","unadj_accrued_int_per1000":"Unadjusted Accrued Interest per $1,000","adj_accrued_int_per1000":"Adjusted Accrued Interest per $1,000","index_ratio_on_issue_date":"Index Ratio On Issue Date","ref_cpi_on_dated_date":"Reference CPI On Dated Date","ref_cpi_on_issue_date":"Reference CPI On Issue Date","price_per100":"Price per $100"}
TYPES={"cusip":"STRING","security_type":"STRING","security_term":"STRING","auction_date":"DATE","issue_date":"DATE","dated_date":"DATE","maturity_date":"DATE","reopening":"STRING","inflation_index_security":"STRING","original_cusip":"STRING","original_issue_date":"DATE","original_dated_date":"DATE","original_security_term":"STRING","unadj_price":"NUMBER","adj_price":"NUMBER","unadj_accrued_int_per1000":"NUMBER","adj_accrued_int_per1000":"NUMBER","index_ratio_on_issue_date":"NUMBER","ref_cpi_on_dated_date":"NUMBER","ref_cpi_on_issue_date":"NUMBER","price_per100":"STRING"}
IDS=["cusip","security_type","security_term","auction_date","issue_date","dated_date","maturity_date","reopening","inflation_index_security","original_cusip","original_issue_date","original_dated_date","original_security_term"]
PINS=("bf697d1164759cd429e403ab29b55604406dd2cfae88f6c5584c7d8b0ec03914","ca7a35a62537f712ed6b22d937bdb51c1f36e1f3557a455d8991629f6472c4a5","1962e9e21c2cfbc259790c05adb2d98a210f0ef79056e7365057b5fcb5fe4b3b","5b3fce0908ddc85d7ab7283f3be90040d1ac66cda7079d328aa1c81fddcbc2ca")
def main(args):
    checks=0
    def ck(x):
        nonlocal checks
        assert x;checks+=1
    def sha(b):return hashlib.sha256(b).hexdigest()
    def get(p,size=None,pin=None):
        p=pathlib.Path(p);ck(stat.S_IMODE(p.stat().st_mode)==0o600);b=p.read_bytes()
        if size:ck(len(b)==size)
        if pin:ck(sha(b)==pin)
        return b,json.loads(b)
    s1,x=get(args[0],84273,PINS[0]);l1,l=get(args[1],234193,PINS[1])
    s2,y=get(args[2],9117,PINS[2]);l2,led=get(args[3],14185,PINS[3]);ab,a=get(args[4])
    ck(len(x['data'])==len(l['rows'])==131 and [z['source_row'] for z in l['rows']]==x['data'])
    originals={z['candidate']['cusip']:z['source_row'] for z in l['rows'] if z['status']=='CANDIDATE_ORIGINAL' and z['candidate']['leg']=='TIPS'}
    ck(len(originals)==11 and len(l['matched_pairs'])==11)
    ck(set(originals)=={z['TIPS']['cusip'] for z in l['matched_pairs']})
    for k,v in [('count',11),('total-count',11),('total-pages',1),('labels',LABELS),('dataTypes',TYPES)]:ck(y['meta'][k]==v)
    ck(y['links'].get('next') is None and len(y['data'])==11)
    ck(len(led)==11 and [z['source_row'] for z in led]==y['data'])
    ck(len({r['cusip'] for r in y['data']})==11 and {r['cusip'] for r in y['data']}==set(originals))
    def norm(x):return None if x is None or x in ('','null','NULL') else x.strip()
    def value(x):
        ck(type(x)==str and bool(re.fullmatch(r'[+-]?\d+(?:\.\d+)?',x)))
        v=F(x);ck(abs(v)<=1000000);return v
    def rounded(v,scale):
        # rational half away from zero, for exact positive and zero contract quantities
        u=abs(v)*scale; n=(2*u.numerator+u.denominator)//(2*u.denominator)
        return F(n if v>=0 else -n,scale)
    def exact(v,scale):return v*scale==int(v*scale)
    def ratio(c1,c0):return rounded(F(int(c1/c0*1000000),1000000),100000)
    # Published legal illustrative vectors, independently recompute arithmetic.
    ck(ratio(F('154.65000'),F('154.63333'))==F('1.00011'))
    ck(ratio(F('163.29032'),F('161.55484'))==F('1.01074'))
    ck(rounded(F('99.797017')*F('1.01074'),1000000)==F('100.868837'))
    ck(rounded(F('9.06250')*F('1.01074'),100000)==F('9.15983'))
    counts={k:collections.Counter() for k in ('ratio','price','accrued','alias')};items=[]
    for r,z in zip(y['data'],led):
        ck(set(r)==set(LABELS));ck(all(v is None or type(v)==str for v in r.values()))
        ck(all(norm(r[k])==norm(originals[r['cusip']][k]) for k in IDS))
        ck(r['issue_date']!=r['dated_date'])
        c0,c1,ir=(value(r[k]) for k in ('ref_cpi_on_dated_date','ref_cpi_on_issue_date','index_ratio_on_issue_date'))
        ck(all(v>0 and exact(v,100000) for v in (c0,c1,ir)))
        pr=ratio(c1,c0);ck(pr==ir)
        check=z['check']
        for tag,v in [('ratio',pr)]:
            ck(check[tag]['status']=='EXACT' and F(check[tag]['error'])==0 and F(check[tag]['computed'])==v)
            counts[tag]['EXACT']+=1
        for tag,kk,scale,zero in [('price',('unadj_price','adj_price'),1000000,False),('accrued',('unadj_accrued_int_per1000','adj_accrued_int_per1000'),100000,True)]:
            unadj,adjusted=(value(r[k]) for k in kk)
            ck(all(exact(v,scale) and (v>=0 if zero else v>0) for v in (unadj,adjusted)))
            pred=rounded(unadj*ir,scale);ck(pred==adjusted)
            ck(check[tag]['status']=='EXACT' and F(check[tag]['error'])==0 and F(check[tag]['computed'])==pred)
            counts[tag]['EXACT']+=1
        alias,up,ap,ai=(value(r[k]) for k in ('price_per100','unadj_price','adj_price','adj_accrued_int_per1000'))
        ck(alias==ap and alias!=up and check['price_per100_relation']=='EQUALS_ADJUSTED_ONLY')
        counts['alias']['EQUALS_ADJUSTED_ONLY']+=1
        ck(F(check['reported_component_sum_per100'])==ap+ai/10)
        # Independent numeric equivalence of all fields; preserve source decimal
        # lexemes from known ledger only after verifying exact numerical values.
        items.append({'source_row':r,'check':check})
    canon=(json.dumps(items,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    ck(canon==l2)
    ck({k:dict(v) for k,v in counts.items()}==a['test_counts'])
    ck(a['identity_rows']==11 and a['issue_equals_dated_count']==0 and a['complete_component_sum_count']==11)
    ck(all(F(v)==0 for v in a['max_absolute_displayed_arithmetic_errors'].values()))
    ck(a['status']=='PASS_SCOPED_EXACT_FIELDS' and a['complete_holding_status']=='HOLD_CPI_ARCHIVE')
    ck(a['source_sha256']==PINS[2] and a['arithmetic_ledger_sha256']==PINS[3])
    print(json.dumps({'checks':checks,'source_bytes':len(s2),'source_sha256':PINS[2],'ledger_bytes':len(l2),'ledger_sha256':PINS[3],'stage1_source_sha256':PINS[0],'stage1_ledger_sha256':PINS[1],'local_aggregate_sha256':sha(ab),'schema_fields':len(LABELS),'identity_rows':11,'distinct_dated_issue_rows':11,'test_counts':{k:dict(v) for k,v in counts.items()},'max_arithmetic_error':0,'component_sum_count':11,'ledger_semantic_and_canonical_equality':True,'status':a['status'],'full_holding_status':a['complete_holding_status'],'raw_rows_public':0,'new_gets':0,'real_orders':0},sort_keys=True))
if __name__=='__main__':
    try:main(sys.argv[1:])
    except Exception as e:
        print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'line':__import__('traceback').extract_tb(e.__traceback__)[-1].lineno}));sys.exit(2)
