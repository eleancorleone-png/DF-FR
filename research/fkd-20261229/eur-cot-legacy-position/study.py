#!/usr/bin/env python3
"""Fixed historic EUR noncommercial futures positioning and EURUSD reference marks; research only."""
import csv,datetime as dt,decimal,hashlib,io,json,math,os,statistics,sys,urllib.parse,urllib.request
from pathlib import Path
from fractions import Fraction
os.umask(0o077)
R=Path(__file__).resolve().parent
E=Path('/home/northstarlab/df-fr-fkd-ecb-price-action-20261229-private/captured/source.csv')
ESH='6ebf37467dd7c62846c361f7efbac7e0ca3d0b6afdf96fb42d59f1b47a0d801c'
D=dt.date; TD=dt.timedelta
FIELDS=('id','market_and_exchange_names','report_date_as_yyyy_mm_dd','contract_market_name','cftc_contract_market_code','cftc_market_code','open_interest_all','noncomm_positions_long_all','noncomm_positions_short_all','noncomm_postions_spread_all')
HOST='https://publicreporting.cftc.gov/resource/6dca-aqww.csv'
WHERE="cftc_contract_market_code = '099741' AND report_date_as_yyyy_mm_dd >= '2017-01-01T00:00:00' AND report_date_as_yyyy_mm_dd < '2023-01-01T00:00:00'"
URL=HOST+'?'+urllib.parse.urlencode({'$select':','.join(FIELDS),'$where':WHERE,'$order':'report_date_as_yyyy_mm_dd,id','$limit':400})
ARMS=('FOLLOW','REVERSE','PRICE_MOM4','BUY_HOLD','CASH')
FEES=(0,5,25)
PERIODS=(('DEV',D(2018,1,1),D(2019,12,31)),('OBS',D(2020,1,1),D(2022,12,31)))
SKIPS=((D(2018,12,24),D(2019,4,1)),(D(2020,12,21),D(2020,12,21)),(D(2021,6,15),D(2021,6,15)))
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,x):
    f=R/name
    with f.open('x',encoding='utf8') as z:json.dump(x,z,sort_keys=True,indent=2,allow_nan=False);z.write('\n');z.flush();os.fsync(z.fileno())
    return sha(f.read_bytes())
def require(v,k):
    if not v:raise ValueError(k)
def integer(x):
    d=decimal.Decimal(x);require(d.is_finite() and d>=0 and d==d.to_integral_value(),'INTEGER');return int(d)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k):return None
def parse_cot(raw):
    z=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline=''))
    require(tuple(z.fieldnames)==FIELDS,'SCHEMA')
    o={};ids=set();market=set()
    for r in z:
        require(set(r)==set(FIELDS) and all(v is not None for v in r.values()),'SHAPE')
        n=r['report_date_as_yyyy_mm_dd'];require(n[10:] in ('','T00:00:00','T00:00:00.000'),'DATE_ENCODING')
        d=D.fromisoformat(n[:10]);require(D(2017,1,1)<=d<D(2023,1,1) and d not in o,'DATE_SCOPE_DUP')
        require(r['id'] and r['id'] not in ids,'ID_DUP');ids.add(r['id'])
        require(r['cftc_contract_market_code']=='099741' and r['contract_market_name'].strip().upper()=='EURO FX' and r['market_and_exchange_names'].strip().upper()=='EURO FX - CHICAGO MERCANTILE EXCHANGE','IDENTITY')
        require(r['cftc_market_code'].strip(),'MARKET_ID');market.add(r['cftc_market_code'].strip())
        oi,l,s,sp=(integer(r[k]) for k in FIELDS[-4:]);require(oi>0 and l+sp<=oi and s+sp<=oi,'POSITION_DOMAIN')
        o[d]=Fraction(l-s,oi)
    require(250<=len(o)<400 and len(market)==1,'COVERAGE');return o
def parse_ecb(raw):
    require(sha(raw)==ESH,'ECB_PIN')
    r=csv.DictReader(io.StringIO(raw.decode('utf8-sig' if False else 'utf-8-sig')))
    required={'KEY','FREQ','CURRENCY','CURRENCY_DENOM','EXR_TYPE','EXR_SUFFIX','TIME_PERIOD','OBS_VALUE','OBS_STATUS','SOURCE_AGENCY'}
    require(required<=set(r.fieldnames) and len(set(r.fieldnames))==len(r.fieldnames),'ECB_SCHEMA')
    o={}
    for x in r:
        if x['CURRENCY']!='USD':continue
        require(x['FREQ']=='D' and x['CURRENCY_DENOM']=='EUR' and x['EXR_TYPE']=='SP00' and x['EXR_SUFFIX']=='A' and x['OBS_STATUS']=='A' and x['SOURCE_AGENCY']=='4F0','ECB_ID')
        d=D.fromisoformat(x['TIME_PERIOD']);value=decimal.Decimal(x['OBS_VALUE'])
        require(D(2017,1,1)<=d<D(2023,1,1) and value.is_finite() and value>0 and d not in o,'ECB_DATE_VALUE')
        o[d]=Fraction(value)
    require(len(o)==1537,'ECB_COUNT');return o
def acquire():
    require(not (R/'capture-attempt.json').exists(),'NO_RETRY')
    save('capture-attempt.json',{'status':'RESERVED_ONCE','url':URL,'max_bytes':300000,'utc':dt.datetime.now(dt.timezone.utc).isoformat()})
    try:
        q=urllib.request.Request(URL,headers={'Accept':'text/csv','Accept-Encoding':'identity','User-Agent':'DF-FR public historical research'})
        with urllib.request.build_opener(NoRedirect()).open(q,timeout=40) as f:
            require(f.status==200 and f.geturl()==URL,'HTTP_OR_REDIRECT')
            require(f.headers.get_content_type() in ('text/csv','application/csv','application/octet-stream'),'TYPE')
            b=f.read(300001);require(0<len(b)<=300000,'BYTES')
        with (R/'cot.private.csv').open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
        o=parse_cot(b);r={'status':'PASS','http_status':200,'bytes':len(b),'sha256':sha(b),'rows':len(o),'GETs':1,'retries':0,'url':URL}
    except Exception as e:r={'status':'HOLD_NO_RETRY','error_type':type(e).__name__,'http_status':getattr(e,'code',None),'reason':str(e) if type(e) is ValueError else 'REQUEST_OR_IO','GETs':1,'retries':0}
    save('capture-receipt.json',r);print(json.dumps(r));return r['status']=='PASS'
def fdate(d,n):return d+TD(days=n)
def cot_feature(f,c):
    # Friday f: latest eligible report label between f-24 and f-14 inclusive.
    # Wider than two weeks, excludes lagged shutdown labels. Never substitute
    # an earlier record when latest planned label lies within an exclusion.
    labels=[d for d in c if fdate(f,-24)<=d<=fdate(f,-14)]
    if not labels:return None,'COT_GAP'
    d=max(labels)
    if any(a<=d<=b for a,b in SKIPS) or any(a<=f<=b or a<=fdate(f,7)<=b for a,b in SKIPS):return None,'KNOWN_DELAY_EXCLUSION'
    return c[d],None
def build_period(start,end,c,e):
    f=fdate(start,(4-start.weekday())%7);o=[];g={};cal=0
    while fdate(f,7)<=end:
        cal+=1;v,why=cot_feature(f,c)
        keys=(f,fdate(f,7),fdate(f,-7),fdate(f,-35))
        if why is None and not all(k in e for k in keys):why='REFERENCE_GAP'
        if why:g[why]=g.get(why,0)+1
        else:
            ratio=e[keys[1]]/e[keys[0]]
            price=e[keys[2]]/e[keys[3]]
            targets=(int(v>0),int(v<0),int(price>1),1,0)
            o.append((f,ratio,targets, (v>0)-(v<0)))
        f=fdate(f,7)
    require(cal==len(o)+sum(g.values()),'COUNT')
    return o,{'calendar_weeks':cal,'common_eligible':len(o),'excluded':g}
def path(rows,arm,fee):
    # Preserve all eligible common weeks, no gap interpolation; each new segment starts cash.
    # Fixed 0/1 long-only reference mark. L1 including cash charges 2x each change.
    fee=Fraction(fee,10000);wealth=Fraction(1);peak=wealth;dd=Fraction(0);prior=0;last=None;segments=0;switches=0;turn=0;long=0
    numeric=1.;peakn=1.;dnum=0.;checks=0
    for f,ratio,t,_ in rows:
        if last is None or f!=fdate(last,7):prior=0;segments+=1
        w=t[arm];step=abs(w-prior);switches+=step;turn+=2*step;long+=w
        wealth*= (1-fee*2*step)*(ratio if w else 1);peak=max(peak,wealth);dd=min(dd,wealth/peak-1)
        numeric*= (1-float(fee)*2*step)*(float(ratio) if w else 1);peakn=max(peakn,numeric);dnum=min(dnum,numeric/peakn-1)
        require(abs(float(wealth)-numeric)<=1e-10*max(1,numeric) and abs(float(dd)-dnum)<1e-10,'INDEPENDENT_ARITHMETIC');checks+=2
        prior=w;last=f
    return {'net_log_sum_segment_reference':math.log(float(wealth)),'max_drawdown_marked_spliced_segments':float(dd),'segments_reset_cash':segments,'gross_L1':turn,'switches':switches,'long_intervals':long},checks
def score():
    b=(R/'cot.private.csv').read_bytes();r=json.loads((R/'capture-receipt.json').read_text())
    require(r['status']=='PASS' and r['sha256']==sha(b),'CAPTURE_PIN')
    c=parse_cot(b);e=parse_ecb(E.read_bytes());allout={};checks=0
    for ph,start,end in PERIODS:
        rows,n=build_period(start,end,c,e);require(len(rows)>=50,'WINDOW_COVERAGE')
        results={}
        for i,a in enumerate(ARMS):
            results[a]={}
            for f in FEES:
                res,k=path(rows,i,f);results[a][str(f)]=res;checks+=k
        gross={str(k):[math.log(float(ratio)) for _,ratio,_,sgn in rows if sgn==k] for k in (-1,0,1)}
        means={k:{'count':len(v),'mean_gross_reference_log':statistics.mean(v) if v else None} for k,v in gross.items()}
        n.update({'arms':results,'conditional_reference_log':means,'primary_follow_minus_price_mom4_25bp':results['FOLLOW']['25']['net_log_sum_segment_reference']-results['PRICE_MOM4']['25']['net_log_sum_segment_reference']})
        allout[ph]=n
    o={'status':'EXPOSED_HISTORICAL_DESCRIPTIVE_ONLY','source_attribution':['Commodity Futures Trading Commission Legacy Futures Only; government public domain','Source: ECB statistics; USD per EUR reference rates, not tradable'], 'phases':allout,'arithmetic_checks':checks,'rows_cot':len(c),'ECB_USD_labels':len(e),'formal_qualification':'NOT_EVALUATED','independent_financial_evidence':'NOT_ESTABLISHED','market_GETs':1,'real_orders':0,'raw_values_published':0}
    save('economic-summary.json',o);print(json.dumps(o))
def controls():
    f=D(2019,3,29)
    assert cot_feature(f,{fdate(f,-17):Fraction(1,2)})[1]=='KNOWN_DELAY_EXCLUSION'
    f=D(2022,3,4)
    assert cot_feature(f,{fdate(f,-7):Fraction(1),fdate(f,-16):Fraction(-1,2)})[0]==Fraction(-1,2)
    assert cot_feature(f,{fdate(f,-13):Fraction(0)})[1]=='COT_GAP'
    a=[(f,Fraction(11,10),(1,0,0,1,0),1),(fdate(f,7),Fraction(9,10),(0,1,0,1,0),-1),(fdate(f,21),Fraction(2),(1,0,0,1,0),1)]
    m,k=path(a,0,25);assert m['gross_L1']==6 and m['segments_reset_cash']==2 and m['long_intervals']==2
    assert abs(m['net_log_sum_segment_reference']-math.log(float(Fraction(199,200)**3*Fraction(11,10)*2)))<1e-12
    q,k=path(a,4,25);assert q['net_log_sum_segment_reference']==0 and q['gross_L1']==0
    print(json.dumps({'status':'PASS_SYNTHETIC','checks':6,'market_GETs':0}))
if __name__=='__main__':
    if sys.argv[1:]==['controls']:controls()
    elif sys.argv[1:]==['capture']:sys.exit(0 if acquire() else 2)
    elif sys.argv[1:]==['score']:score()
    else:sys.exit(2)

