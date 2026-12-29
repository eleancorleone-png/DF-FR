#!/usr/bin/env python3
"""Single fixed DF-FR factor: lagged position change AND prior matched price change.
No source download, no actual execution; reuse verified original binary mark/path.
"""
import datetime as dt,hashlib,importlib.util,json,math,os,statistics,sys
from pathlib import Path
from fractions import Fraction
os.umask(0o077);sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=Path('/home/northstarlab/df-fr-fkd-eur-cot-legacy-20261229-private')
ECB=Path('/home/northstarlab/df-fr-fkd-ecb-price-action-20261229-private/captured/source.csv')
PINS={'study.py':'ba931fda13a402202a47695cb222b20d04511dac2f98d17715221f0fcdc04dab','protocol.md':'a19623a12329708e56752b5f5462adc39b8f35a485ce7bb90d8ff2e2e1822d1f','cot.private.csv':'8096ae4dfafebe47eecbe437cc36589023a93e4a2aa3589dc1c45953420742e4','capture-receipt.json':'098fa7237f3260207db56a85ca41ef6e1fdd754956736e6896428e80682c2876','economic-summary.json':'02e73f67705920f1a063b5b9e27b75efe223542b7bd473ac500ab58d592fec9e'}
ECB_PIN='6ebf37467dd7c62846c361f7efbac7e0ca3d0b6afdf96fb42d59f1b47a0d801c'
D=dt.date;TD=dt.timedelta
PERIODS=(('DEV',D(2018,1,1),D(2019,12,31)),('OBS',D(2020,1,1),D(2022,12,31)))
SKIPS=((D(2018,12,24),D(2019,4,1)),(D(2020,12,21),D(2020,12,21)),(D(2021,6,15),D(2021,6,15)))
ARMS=('AND_CONFIRM','POS_CHANGE_ONLY','MATCH_PRICE_ONLY','LEGACY_LEVEL','LEGACY_MOM4','BUY_HOLD','CASH')
FEES=(0,5,25)
def require(v,msg):
    if not v:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,x):
    with (HERE/name).open('x',encoding='utf8') as f:json.dump(x,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def load_old():
    for f,h in PINS.items():
        require((OLD/f).is_file() and not (OLD/f).is_symlink() and sha((OLD/f).read_bytes())==h,'OLD_PIN')
    require(ECB.is_file() and not ECB.is_symlink() and sha(ECB.read_bytes())==ECB_PIN,'ECB_PIN')
    spec=importlib.util.spec_from_file_location('old_cot',OLD/'study.py');o=importlib.util.module_from_spec(spec);spec.loader.exec_module(o);return o
def add(d,n):return d+TD(days=n)
def contains(d):return any(a<=d<=b for a,b in SKIPS)
def overlap(a,b):return any(lo<=b and a<=hi for lo,hi in SKIPS)
def previous_price(d,e):
    labels=[add(d,-n) for n in range(1,5) if add(d,-n) in e]
    return max(labels) if labels else None
def feature(f,c,e):
    eligible=[d for d in c if add(f,-24)<=d<=add(f,-14)]
    if not eligible:return None,'COT_LABEL_GAP'
    d=max(eligible)
    if contains(d) or overlap(f,add(f,7)):return None,'KNOWN_DELAY_EXCLUSION'
    previous=[p for p in c if p<d]
    if not previous:return None,'COT_PREVIOUS_GAP'
    d0=max(previous)
    if not 6<=(d-d0).days<=8:return None,'COT_PREVIOUS_GAP'
    if overlap(d0,d):return None,'KNOWN_DELAY_EXCLUSION'
    p0,p1=previous_price(d0,e),previous_price(d,e)
    if p0 is None or p1 is None:return None,'MATCH_PRICE_GAP'
    require(p0<p1<d<=add(f,-14) and p0<d0,'CLOCK_ORDER')
    keys=(f,add(f,7),add(f,-7),add(f,-35))
    if not all(k in e for k in keys):return None,'LEGACY_REFERENCE_GAP'
    a,b=c[d]>c[d0],e[p1]>e[p0]
    targets=(int(a and b),int(a),int(b),int(c[d]>0),int(e[keys[2]]>e[keys[3]]),1,0)
    return (f,e[keys[1]]/e[f],targets,(int(a),int(b)),d,d0,p1,p0),None
def build(start,end,c,e):
    f=add(start,(4-start.weekday())%7);rows=[];excluded={};cal=0
    while add(f,7)<=end:
        cal+=1;x,reason=feature(f,c,e)
        if reason:excluded[reason]=excluded.get(reason,0)+1
        else:rows.append(x)
        f=add(f,7)
    require(len(rows)+sum(excluded.values())==cal and len(rows)>=50,'COMMON_COVERAGE')
    return rows,{'calendar_weeks':cal,'common_eligible':len(rows),'excluded':excluded}
def evaluate(o,rows,meta):
    # old binary economic path expects (f,ratio,targets,cot_sign); pass group as unused fourth.
    lanes=[r[:4] for r in rows];out={};checks=0
    for i,a in enumerate(ARMS):
        out[a]={}
        for fee in FEES:
            v,k=o.path(lanes,i,fee);out[a][str(fee)]=v;checks+=k
    cells={}
    for a in (0,1):
        for b in (0,1):
            vals=[math.log(float(r[1])) for r in rows if r[3]==(a,b)]
            cells[f'{a}{b}']={'count':len(vals),'sum_gross_reference_log':math.fsum(vals),'mean_gross_reference_log':math.fsum(vals)/len(vals) if vals else None}
    means={k:z['mean_gross_reference_log'] for k,z in cells.items()}
    interaction=(means['11']-means['10']-means['01']+means['00']) if all(v is not None for v in means.values()) else None
    # Pure arithmetic exposure-matched null diagnostic, not an investable or fitted benchmark.
    gross=[math.log(float(r[1])) for r in rows]
    n_long=sum(r[2][0] for r in rows);candidate_sum=math.fsum(v for v,r in zip(gross,rows) if r[2][0])
    expected_same_count=n_long*math.fsum(gross)/len(rows)
    require(abs(candidate_sum-out['AND_CONFIRM']['0']['net_log_sum_segment_reference'])<1e-10,'CANDIDATE_GROSS_CHECK')
    comparisons={}
    for baseline in ARMS[1:]:
        k=ARMS.index(baseline);aa=[r[2][0] for r in rows];bb=[r[2][k] for r in rows]
        j=sum(x==1 and y==1 for x,y in zip(aa,bb));union=sum(x==1 or y==1 for x,y in zip(aa,bb))
        m={str(f):out['AND_CONFIRM'][str(f)]['net_log_sum_segment_reference']-out[baseline][str(f)]['net_log_sum_segment_reference'] for f in FEES}
        comparisons[baseline]={'net_log_diff_by_fee':m,'cost_contrib_diff_25bp_vs_0bp':m['25']-m['0'],'gross_L1_diff':out['AND_CONFIRM']['25']['gross_L1']-out[baseline]['25']['gross_L1'],'long_count_diff':sum(aa)-sum(bb),'equal_targets':sum(x==y for x,y in zip(aa,bb)),'active_intersection':j,'active_union':union,'jaccard':j/union if union else None}
    return {**meta,'arms':out,'conditional_2x2':cells,'four_cell_mean_interaction_descriptive':interaction,'exposure_null_arithmetic_only':{'candidate_long_weeks':n_long,'candidate_gross_reference_log':candidate_sum,'expected_equal_count_uniform_assignment_gross_reference_log':expected_same_count,'excess_gross_vs_same_exposure_null':candidate_sum-expected_same_count,'all_week_mean_reference_log':math.fsum(gross)/len(rows),'active_week_mean_reference_log':candidate_sum/n_long if n_long else None},'candidate_ablation_vs_each':comparisons},checks
def controls():
    f=D(2022,3,4);d=add(f,-17);d0=add(d,-7);e={f:Fraction(3,2),add(f,7):Fraction(8,5),add(f,-7):Fraction(13,10),add(f,-35):Fraction(12,10),add(d,-1):Fraction(6,5),add(d0,-1):Fraction(11,10),d:Fraction(99)}
    c={d:Fraction(1,5),d0:Fraction(1,10),add(f,-7):Fraction(10)}
    r,s=feature(f,c,e);require(s is None and r[2]==(1,1,1,1,1,1,0),'AND_CLOCK')
    require(r[6]==add(d,-1) and r[7]==add(d0,-1),'BEFORE_ASOF')
    e[add(d,-1)]=Fraction(1);r,s=feature(f,c,e);require(r[2][:3]==(0,1,0),'ABLATE_PRICE')
    c[d]=Fraction(0);r,s=feature(f,c,e);require(r[2][:3]==(0,0,0),'NO_POS')
    require(feature(f,{d:Fraction(0)},e)[1]=='COT_PREVIOUS_GAP','GAP')
    require(feature(D(2019,3,29),{D(2019,3,12):Fraction(1)},e)[1]=='KNOWN_DELAY_EXCLUSION','DELAY')
    print(json.dumps({'status':'PASS_SYNTHETIC_FACTOR_CONTROLS','checks':6,'market_GETs':0}))
def main():
    require(not (HERE/'economic-summary.json').exists(),'NO_RERUN')
    o=load_old();c=o.parse_cot((OLD/'cot.private.csv').read_bytes());e=o.parse_ecb(ECB.read_bytes())
    require(len(c)==313 and len(e)==1537,'SOURCE_SHAPE')
    phases={};checks=0
    for p,s,t in PERIODS:
        rows,m=build(s,t,c,e);v,k=evaluate(o,rows,m);phases[p]=v;checks+=k
    z={'status':'EXPOSED_HISTORICAL_EXPLORATORY_ONLY','factor_id':'DF-FR-AND-COT-POSCHANGE-MATCHED-PREASOF-PRICE-v1','source_rows_cot':len(c),'source_rows_ecb_usd':len(e),'phases':phases,'arithmetic_cross_checks':checks,'market_GETs':0,'real_orders':0,'raw_values_published':0,'independent_financial_evidence':'NOT_ESTABLISHED','formal_qualification':'NOT_EVALUATED','source_attribution':['CFTC Legacy Futures Only official government data','Source: ECB statistics; reference, not tradable']}
    save('economic-summary.json',z)
    print(json.dumps({'status':z['status'],'checks':checks,'common':{p:v['common_eligible'] for p,v in phases.items()},'summary_sha256':sha((HERE/'economic-summary.json').read_bytes()),'market_GETs':0}))
if __name__=='__main__':
    if sys.argv[1:]==['controls']:controls()
    elif sys.argv[1:]==['score']:main()
    else:sys.exit(2)

