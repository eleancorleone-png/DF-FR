"""Migration check of ONE pre-existing Jan-Mar 2026 development price proxy.
Exact prior private archive only, no new strategy search, no market network,
no future/frozen OOS. Reuse shared fast_proxy numerical recurrence; select the
first already stored candidate index 0, never rank or enumerate outcomes.
Historical availability unknown; retrospective timing proxy not real execution.
"""
import csv,hashlib,io,json,sqlite3,zipfile
from decimal import Decimal
from datetime import datetime,timezone
from .historical_archive import _fixed_archive,HEADER,_decimal,_integer,HistoricalError
from .fast_proxy import _numpy_result
from .contract import digest

class HistoricalFastError(ValueError):pass
H=3600000;M=60000
LO=1767225600000;HI=1775001600000;WARMUP=1764547200000
REF_SHA='ac335cea231f0fcc39cd2e8f9ddb4e9092e6fa233ee161892b3d177d5371d6b0'
MINUTE_MANIFEST_SHA='e27115d7fc21565898a151063a2d05191c3f05379da81235e8f9ebdc3e2bfa59'
HOUR_MANIFEST_SHA='e14474143d01a782776fdde6e74b9958b97ed8549cbdeb474bf40e49f6cf2b97'
HOUR_DB_SHA='4f523a9b6370e1b5cd0269de98f2e8067c3ba2bc084417a03ee23afa7d9bc541'
FUND_DB_SHA='46977856a5687283a2859eca68514b171a95971919868fd2dee405b3cd54954e'
FUND_JSON_SHA='f44d75d82d5ef1123e2a17a957ed18ad59072893de12e95256454e84b9e4955b'
MONTHS={'2025-12':(1764547200000,1767225600000),'2026-01':(1767225600000,1769904000000),'2026-02':(1769904000000,1772323200000),'2026-03':(1772323200000,1775001600000)}
SOURCE='research/l1-real-minute-fast-load-20261226/minute-fast-load-arrow.py@dcc9cb192104456d12b4a0d0c0ff65990520ffa4'

def _sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,reason):
    if not ok:raise HistoricalFastError(reason)
def pinned(z,name,h):
    raw=z.read(name);need(_sha(raw)==h,'FIXED_ARCHIVE_MEMBER_HASH_MISMATCH');return raw

def _column(raw,month,step,column):
    lo,hi=MONTHS[month]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist();need(len(members)==1 and members[0].filename.endswith('.csv') and members[0].file_size<=20*1024*1024,'INNER_ARCHIVE_SHAPE')
        with z.open(members[0]) as csvraw:
            reader=csv.reader(io.TextIOWrapper(csvraw,encoding='utf-8',newline=''));need(tuple(next(reader,[]))==HEADER,'ARCHIVE_HEADER')
            out={}
            for i,row in enumerate(reader):
                need(len(row)==12,'ARCHIVE_ROW_SHAPE');t=_integer(row[0]);c=_integer(row[6]);need(t==lo+i*step and c==t+step-1 and c<hi,'ARCHIVE_TIME_SCOPE')
                v=_decimal(row[column]);need(v>0,'NONPOSITIVE_PRICE');out[t]=v
    need(len(out)==(hi-lo)//step,'ARCHIVE_COVERAGE');return out

def _sql(raw,query,params):
    db=sqlite3.connect(':memory:')
    try:
        db.deserialize(raw);db.execute('PRAGMA query_only=ON');return db.execute(query,params).fetchall()
    finally:db.close()

def load_inputs(path):
    p=_fixed_archive(path)
    with zipfile.ZipFile(p) as z:
        minute=json.loads(pinned(z,'fixed-minute-manifest.json',MINUTE_MANIFEST_SHA));hour=json.loads(pinned(z,'fixed-hour-manifest.json',HOUR_MANIFEST_SHA));prices={'klines':{},'markPriceKlines':{}}
        need({(x['kind'],x['month']) for x in minute}=={(k,m) for k in prices for m in ('2026-01','2026-02','2026-03')} and len(minute)==6,'FIXED_MINUTE_MANIFEST_SCOPE')
        for x in minute:
            m=x['month'];k=x['kind'];raw=pinned(z,f'{k}-BTCUSDT-1m-{m}.zip',x['sha256']);rows=_column(raw,m,M,1);need(not(prices[k].keys()&rows.keys()) and len(rows)==x['rows'],'DUPLICATE_OR_COUNT');prices[k].update(rows)
        hrs={};need(len(hour)==4 and {x['month'] for x in hour}==set(MONTHS),'FIXED_HOUR_MANIFEST_SCOPE')
        for x in hour:
            m=x['month'];rows=_column(pinned(z,f'BTCUSDT-1h-{m}.zip',x['sha256']),m,H,4);need(not(hrs.keys()&rows.keys()),'DUPLICATE_HOUR');hrs.update(rows)
        observed={int(t):Decimal(str(c)) for t,c in _sql(pinned(z,'year-private.sqlite',HOUR_DB_SHA),'SELECT ts_ms,close FROM bar WHERE symbol=? ORDER BY ts_ms',('BTCUSDT',))};need(hrs==observed and list(sorted(hrs))==list(range(WARMUP,HI,H)),'HOURLY_CLOSE_BINDING')
        fund={int(t):(Decimal(str(r)),Decimal(str(p))) for t,r,p in _sql(pinned(z,'btc-year-funding-private.sqlite',FUND_DB_SHA),'SELECT ts_ms,rate,associated_mark FROM settlement ORDER BY ts_ms',())}
        fr=json.loads(pinned(z,'btc-funding-dev-jan-mar.json',FUND_JSON_SHA));f2={int(r['fundingTime']):(Decimal(str(r['fundingRate'])),Decimal(str(r['markPrice']))) for r in fr if r['symbol']=='BTCUSDT'}
        need(len(fr)==len(fund)==270 and fund==f2 and all(LO<=t<HI for t in fund),'FIXED_FUNDING_BINDING')
        reference=json.loads(pinned(z,'minute-fast-load-private-results-arrow.json',REF_SHA))
        # Reference choice is fixed before any metric access. Do not iterate or rank earlier outcomes.
        need(reference['candidate_indices'][0]==0 and reference['candidate_parameters'][0]==['trend',6,0.0],'FIXED_CANDIDATE_0_MISMATCH')
        fixed={k:[reference[k][arm][0] for arm in range(2)] for k in ('returns','drawdowns','virtual_order_counts')}
    times=list(range(LO,HI,M));need(set(times)==set(prices['klines'])==set(prices['markPriceKlines']),'FIXED_DEVELOPMENT_COVERAGE')
    # Same one original predetermined signal family: no search or grid loop.
    decisions={t:float(hrs[t-2*H])/float(hrs[t-8*H])-1>0.0 for t in times if t%H==0 and (t//H)%8!=0}
    data={'times':times,'trade_open':{t:str(prices['klines'][t]) for t in times},'mark_open':{t:str(prices['markPriceKlines'][t]) for t in times},'decisions':decisions,'funding':{t:(str(r),str(p)) for t,(r,p) in fund.items()},'capital':'1000','target_notional':'100','fees':['0.0005','0.0025'],'qty_scale':1000000}
    return data,fixed

def run(path):
    data,reference=load_inputs(path);actual=_numpy_result(data)
    er=max(abs(a-b) for a,b in zip(actual['return'],reference['returns']));ed=max(abs(a-b) for a,b in zip(actual['drawdown'],reference['drawdowns']))
    need(er<1e-8 and ed<1e-8 and actual['virtual_proxy_order_counts']==reference['virtual_order_counts'],'ORIGINAL_FIXED_CANDIDATE_MISMATCH')
    # Only aggregate comparison evidence; no raw prices, signals or actual returns/drawdowns published.
    return {'status':'PASS_SCOPED_FIXED_DEVELOPMENT_FAST_MIGRATION','scope':'PRIOR_EXPOSED_JAN_MAR_2026_RESEARCH_PROXY_ONLY','source_ref':SOURCE,'original_oracle_ref':'93acb7f615d1cb334b7bdaccfc0107c8adb8812f','original_private_reference_sha256':REF_SHA,'fixed_candidate_index':0,'fixed_candidate_descriptor':['trend',6,0.0],'candidate_selection':'PREDECLARED_EXISTING_FIRST_INDEX_NOT_RANKED','minute_price_pairs':len(data['times']),'funding_events':len(data['funding']),'events_per_fee_arm':len(data['times'])+len(data['funding']),'fee_arms':2,'virtual_quantity_changes_total':sum(actual['virtual_proxy_order_counts']),'order_counts_exact':True,'max_return_absolute_difference':er,'max_drawdown_absolute_difference':ed,'historical_available_time':'UNKNOWN','proxy_execution_only':True,'actual_fills':'NOT_ESTABLISHED','strategy_qualified':False,'independent_validation':False,'real_orders':0,'real_market_requests':0,'new_strategy_search':False,'raw_rows_public':0,'no_OOS_read':True}
