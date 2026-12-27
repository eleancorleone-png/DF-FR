"""W2-1 synthetic normalized market-observation catalog, no network path.
Reuse D2 timing/source-binding and D3 immutable provenance/deduplicated-bar
principles in same runtime DB. This adapter does not query or authenticate a
venue, read frozen data, synthesize missing availability or enable strategies.
"""
from decimal import Decimal, InvalidOperation
import re,json
from .contract import (canonical,digest,_pairs,_fields,_id,_integer,ContractError,LIMIT_BYTES,LIMIT_ROWS)
from .task_store import _open

class CatalogError(ValueError):pass
TABLES={'fixture_catalog_meta','fixture_sources','fixture_bars','fixture_observations'}
DEC=re.compile(r'(?:0|[1-9][0-9]{0,15})(?:\.[0-9]{1,12})?\Z')
MAX_US=4_102_444_800_000_000

def _dec(x):
    if type(x) is not str or not DEC.fullmatch(x):raise CatalogError('INVALID_DECIMAL')
    try:d=Decimal(x)
    except InvalidOperation as exc:raise CatalogError('INVALID_DECIMAL') from exc
    return d,format(d.normalize(),'f') if d else '0'

def normalize(raw):
    if len(raw)>LIMIT_BYTES:raise CatalogError('SOURCE_TOO_LARGE')
    try:o=json.loads(raw.decode('utf-8'),object_pairs_hook=_pairs,parse_constant=lambda x: (_ for _ in ()).throw(CatalogError('NONFINITE_JSON')))
    except (ContractError,CatalogError):raise
    except (ValueError,UnicodeError,RecursionError) as exc:raise CatalogError('INVALID_SOURCE_JSON') from exc
    _fields(o,('schema','classification','source_id','series','unit','rows','rows_sha256'),'SOURCE_FIELDS')
    if o['schema']!='df-fr/synthetic-bar-source/v0.1' or o['classification']!='SYNTHETIC_FIXTURE':raise CatalogError('SOURCE_NOT_ENABLED')
    source_id=_id(o['source_id'],'INVALID_SOURCE_ID');s=o['series'];_fields(s,('venue','instrument','interval_seconds'),'SERIES_FIELDS')
    v=_id(s['venue'],'INVALID_VENUE');instrument=_id(s['instrument'],'INVALID_INSTRUMENT')
    if not v.startswith('SYNTHETIC.') or not instrument.startswith('SYNTHETIC.'):raise CatalogError('MARKET_NOT_ENABLED')
    seconds=_integer(s['interval_seconds'],60,86400,'INVALID_INTERVAL');unit=o['unit']
    if unit not in ('ms','us'):raise CatalogError('UNIT_UNSUPPORTED')
    mul=1000 if unit=='ms' else 1;series=digest(s)
    rows=o['rows'];observations=[];previous=None
    if type(rows) is not list or not 1<=len(rows)<=LIMIT_ROWS:raise CatalogError('INVALID_ROW_COUNT')
    for ordinal,r in enumerate(rows):
        _fields(r,('open','close_inclusive','available_at','ohlcv'),'BAR_FIELDS')
        a=_integer(r['open'],0,MAX_US//mul,'INVALID_OPEN');b=_integer(r['close_inclusive'],0,MAX_US//mul-1,'INVALID_CLOSE')
        start=a*mul;end=(b+1)*mul
        if start% (seconds*1000000)!=0 or end-start!=seconds*1000000:raise CatalogError('BAR_TIME_INCONSISTENT')
        if previous is not None and start<=previous:raise CatalogError('BAR_TIME_NOT_STRICT')
        previous=start
        av=r['available_at'];available=None if av is None else _integer(av,0,MAX_US//mul,'INVALID_AVAILABILITY')*mul
        if available is not None and available<end:raise CatalogError('AVAILABILITY_BEFORE_CLOSE')
        vals=r['ohlcv']
        if type(vals) is not list or len(vals)!=5:raise CatalogError('INVALID_OHLCV')
        pairs=[_dec(x) for x in vals];op,high,low,cl,volume=[x[0] for x in pairs]
        if low<=0 or min(op,cl)<low or max(op,cl)>high or high<low or volume<0:raise CatalogError('OHLCV_INCONSISTENT')
        bar={'series':series,'venue':v,'instrument':instrument,'interval_seconds':seconds,'open_us':start,'end_exclusive_us':end,'ohlcv':[x[1] for x in pairs]}
        obs={'source_id':source_id,'ordinal':ordinal,'series':series,'open_us':start,'raw_unit':unit,'raw_open':a,'raw_close_inclusive':b,'available_us':available,'bar_sha256':digest(bar)}
        observations.append((bar,obs))
    if digest(rows)!=o['rows_sha256']:raise CatalogError('SOURCE_HASH_MISMATCH')
    return o,series,observations

def _tables(db):return {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}&TABLES

def _check(db):
    if _tables(db)!=TABLES:raise CatalogError('CATALOG_NOT_INITIALIZED_OR_INCOMPLETE')
    if db.execute('SELECT version FROM fixture_catalog_meta').fetchall()!=[(1,)]:raise CatalogError('CATALOG_VERSION_MISMATCH')

def init(path):
    with _open(path) as db:
        db.execute('BEGIN IMMEDIATE')
        if _tables(db):_check(db);status='ALREADY_INITIALIZED'
        else:
            db.execute('CREATE TABLE fixture_catalog_meta(version INTEGER PRIMARY KEY CHECK(version=1))');db.execute('INSERT INTO fixture_catalog_meta VALUES(1)')
            db.execute('CREATE TABLE fixture_sources(source_id TEXT PRIMARY KEY, source BLOB NOT NULL, source_sha TEXT NOT NULL)')
            db.execute('CREATE TABLE fixture_bars(series TEXT,open_us INTEGER, bar BLOB NOT NULL, bar_sha TEXT NOT NULL, PRIMARY KEY(series,open_us))')
            db.execute('''CREATE TABLE fixture_observations(source_id TEXT REFERENCES fixture_sources(source_id),ordinal INTEGER,series TEXT,open_us INTEGER,obs BLOB NOT NULL,obs_sha TEXT NOT NULL,
                      PRIMARY KEY(source_id,ordinal),FOREIGN KEY(series,open_us) REFERENCES fixture_bars(series,open_us))''')
            status='CATALOG_INITIALIZED'
        db.commit()
    return {'status':status,'classification':'SYNTHETIC_FIXTURE','real_market_requests':0,'real_orders':0}

def _audit(db):
    want_bars={};want_obs=[]
    sources=db.execute('SELECT source_id,source,source_sha FROM fixture_sources ORDER BY source_id').fetchall()
    for id,raw,h in sources:
        o,_,obs=normalize(raw)
        if o['source_id']!=id or digest(o)!=h or canonical(o)!=raw:raise CatalogError('STORED_SOURCE_MISMATCH')
        for bar,z in obs:
            key=(bar['series'],bar['open_us']);record=(canonical(bar),digest(bar))
            if key in want_bars and want_bars[key]!=record:raise CatalogError('STORED_BAR_CONFLICT')
            want_bars[key]=record;want_obs.append((id,z['ordinal'],*key,canonical(z),digest(z)))
    if db.execute('SELECT series,open_us,bar,bar_sha FROM fixture_bars ORDER BY series,open_us').fetchall()!=[(*key,*r) for key,r in sorted(want_bars.items())]:raise CatalogError('STORED_BAR_MISMATCH')
    if db.execute('SELECT source_id,ordinal,series,open_us,obs,obs_sha FROM fixture_observations ORDER BY source_id,ordinal').fetchall()!=want_obs:raise CatalogError('STORED_OBSERVATION_MISMATCH')
    return sources,want_bars,want_obs

def ingest(path,raw):
    o,series,observations=normalize(raw);sid=o['source_id'];raw=canonical(o);h=digest(o)
    with _open(path) as db:
        db.execute('BEGIN IMMEDIATE');_check(db);sources,bars,obs=_audit(db)
        found=db.execute('SELECT source,source_sha FROM fixture_sources WHERE source_id=?',(sid,)).fetchone()
        if found:
            if found!=(raw,h):raise CatalogError('SOURCE_ID_CONFLICT')
            status='REPLAY';added=0
        else:
            db.execute('INSERT INTO fixture_sources VALUES(?,?,?)',(sid,raw,h));added=0
            for bar,z in observations:
                key=(series,bar['open_us']);record=(canonical(bar),digest(bar))
                prior=db.execute('SELECT bar,bar_sha FROM fixture_bars WHERE series=? AND open_us=?',key).fetchone()
                if prior is None:
                    db.execute('INSERT INTO fixture_bars VALUES(?,?,?,?)',(*key,*record));added+=1
                elif prior!=record:raise CatalogError('BAR_CONFLICT')
                db.execute('INSERT INTO fixture_observations VALUES(?,?,?,?,?,?)',(sid,z['ordinal'],*key,canonical(z),digest(z)))
            _audit(db);status='COMMITTED'
        db.commit()
    return {'status':status,'source_id':sid,'source_sha256':h,'series':series,'new_canonical_bars':added,'real_market_requests':0,'real_orders':0}

def observe(path,series,decision_us):
    _integer(decision_us,0,MAX_US,'INVALID_DECISION_TIME')
    with _open(path,'ro') as db:
        db.execute('BEGIN');_check(db);source_rows,bars,observations=_audit(db)
        source_hashes={sid:h for sid,_,h in source_rows}
        result=[]
        for key,v in sorted(bars.items()):
            if key[0]!=series:continue
            available=[]
            for sid,ordinal,s,start,raw,h in observations:
                if (s,start)!=key:continue
                z=json.loads(raw);t=z['available_us']
                if t is not None and t<=decision_us:available.append({'source_id':sid,'ordinal':ordinal,'available_us':t,'evidence_sha256':h,'source_sha256':source_hashes[sid]})
            if available:result.append({'bar':json.loads(v[0]),'bar_sha256':v[1],'available_observations':available})
        # Do not expose even a count of not-yet-available bars in a causal view.
        return {'status':'RESEARCH_ONLY_SYNTHETIC_OBSERVATION','series':series,'decision_us':decision_us,'rows':result,'visible_bar_count':len(result),'eligible_strategy_count':0,'real_market_requests':0,'real_orders':0}
