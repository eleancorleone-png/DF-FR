"""D2 offline fixture qualification. No network path; no real-data authorization."""
from datetime import date,datetime,timezone,timedelta
from decimal import Decimal
from pathlib import Path
import ast,hashlib,json,re,sys
ROOT=Path(__file__).resolve().parent
BOUNDARY=date(2025,1,1); MIN_US=60_000_000
ZERO=datetime(1970,1,1,tzinfo=timezone.utc)
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(v):return hashlib.sha256(canonical(v)).hexdigest()
def need(b,why):
    if not b:raise ValueError(why)
def ms_utc(d):return (datetime.combine(d,datetime.min.time(),tzinfo=timezone.utc)-ZERO)//timedelta(milliseconds=1)
def inherited(start):
    x=json.loads((ROOT/'fr009.json').read_bytes())['source']
    raw=x['probe'].encode()
    need(hashlib.sha256(raw).hexdigest()==x['sha256']=='caec1dce386a62527f20166d74fa86a0af5cfc14d5bf9d4e3741b8de3f1bbd87','PARSER_PIN')
    wanted={'Hold','need','intv','dec','parse'}
    tree=ast.parse(raw)
    nodes=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in wanted]
    need(len(nodes)==5,'PARSER_AST')
    ns={'Decimal':Decimal,'re':re,'START':start}
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'FR009-pinned-pure-parser','exec'),ns)
    return ns
FIELDS={'fixture_id','kind','market','dataset','interval','source','archive_day','rest_header','unit','start_ms','end_exclusive_ms','rows_sha256'}
def qualify(m):
    need(type(m)is dict and set(m)==FIELDS,'PROFILE_FIELDS')
    need(m['kind']=='SYNTHETIC' and m['market']=='spot' and m['dataset']=='klines' and m['interval']=='1m','SCOPE')
    start,end=m['start_ms'],m['end_exclusive_ms']
    need(type(start)is int and type(end)is int and start%60000==end%60000==0 and 0<start<end and end-start<=120000,'RANGE')
    if m['source']=='vision_daily_spot':
        need(m['rest_header'] is None,'ARCHIVE_HEADER')
        day=m['archive_day']
        need(type(day)is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',day) is not None,'ARCHIVE_DAY')
        try:d=date.fromisoformat(day)
        except ValueError:raise ValueError('ARCHIVE_DAY') from None
        need(ms_utc(d)<=start<end<=ms_utc(d+timedelta(days=1)),'ARCHIVE_DAY_RANGE')
        unit='us' if d>=BOUNDARY else 'ms'
    elif m['source']=='spot_rest':
        need(m['archive_day'] is None,'REST_ARCHIVE_DAY')
        need(m['rest_header'] in (None,'MICROSECOND'),'REST_HEADER')
        unit='us' if m['rest_header']=='MICROSECOND' else 'ms'
    else:raise ValueError('SOURCE')
    need(type(m['unit'])is str and m['unit']==unit,'UNIT_MISMATCH')
    need(type(m['rows_sha256'])is str and re.fullmatch(r'[0-9a-f]{64}',m['rows_sha256']) is not None,'DIGEST_FORMAT')
    return unit
# Artificial 2-row fixtures; same post-regime interval for both REST modes.
DEFINITIONS=[
 ('ARCHIVE_PRE','vision_daily_spot','2024-12-31',None,'ms',1735689480000),
 ('ARCHIVE_POST','vision_daily_spot','2025-01-01',None,'us',1735689600000),
 ('REST_DEFAULT','spot_rest',None,None,'ms',1735689600000),
 ('REST_MICROS','spot_rest',None,'MICROSECOND','us',1735689600000)]
def fixture(d):
    id,source,day,header,unit,start=d; mul=1000 if unit=='us' else 1
    rows=[[(start+i*60000)*mul,'10','12','9','11','3',(start+(i+1)*60000)*mul-1,'30',7,'1','10','0'] for i in range(2)]
    m={'fixture_id':id,'kind':'SYNTHETIC','market':'spot','dataset':'klines','interval':'1m','source':source,'archive_day':day,'rest_header':header,'unit':unit,'start_ms':start,'end_exclusive_ms':start+120000,'rows_sha256':digest(rows)}
    return m,rows
FIXTURES={d[0]:fixture(d) for d in DEFINITIONS}
def normalize(m,rows):
    unit=qualify(m)
    need(type(m['fixture_id'])is str and m['fixture_id'] in FIXTURES,'UNPINNED_FIXTURE')
    expected,_=FIXTURES[m['fixture_id']]
    need(canonical(m)==canonical(expected),'MANIFEST_BIND')
    need(digest(rows)==m['rows_sha256'],'PAYLOAD_BIND')
    return parse_validated(m,rows,unit)
def parse_validated(m,rows,unit):
    # The pinned original parser validates exact row schema, precision, continuity and OHLC relation.
    ns=inherited(m['start_ms']);mul=1000 if unit=='us' else 1
    try:q=ns['parse'](rows,mul,(m['end_exclusive_ms']-m['start_ms'])//60000)
    except ns['Hold'] as e:raise ValueError(e.code) from None
    f=1 if unit=='us' else 1000
    out=[]
    for r,(open_ms,values) in zip(rows,q.items()):
        o,c=ns['intv'](r[0]),ns['intv'](r[6])
        start=o*f;end=(c+1)*f
        need(start==open_ms*1000 and end-start==MIN_US,'CANONICAL_TIME')
        out.append({'fixture_id':m['fixture_id'],'provenance_sha256':digest(m),'raw_unit':unit,'raw_open':o,'raw_close_inclusive':c,'open_us':start,'end_exclusive_us':end,'available_us':None,'values':[str(x) if type(x) is Decimal else x for x in values]})
    return out
def eligible(row,decision_us,available_us):
    # This helper accepts independently supplied SYNTHETIC availability, never imputes historical availability.
    if type(decision_us)is not int or type(available_us)is not int:return False
    return row['end_exclusive_us']<=available_us<=decision_us
def main():
    if sys.argv[1:]!=['fixtures']:return 2
    out={k:normalize(*v) for k,v in FIXTURES.items()}
    print(json.dumps({'status':'PASS_SCOPED_SYNTHETIC_UNIT_FIXTURES','units':{k:v[0]['raw_unit'] for k,v in out.items()},'manifests':{k:digest(v[0]) for k,v in FIXTURES.items()},'normalized_sha256':digest(out),'rows':8,'real_market_requests':0},sort_keys=True));return 0
if __name__=='__main__':sys.exit(main())
