"""Actual previously acquired, private development-only Binance archive adapter.
Only the two exact pinned January 2026 USD-M files from the prior research
archive are accepted. No network, current prices, forecasts, strategy decisions,
execution, model fitting, or raw public export. Separate historical catalog from
synthetic task/worker storage; exact archive version and unknown availability.
"""
from contextlib import contextmanager
import csv,hashlib,io,json,os,re,sqlite3,zipfile
from decimal import Decimal,InvalidOperation
from pathlib import Path
from .contract import canonical,digest

class HistoricalError(ValueError):pass

OUTER_SHA='55fbdfd727db75861681a9a6bb6ed72c818651fd28c02f89faa6c8a3fe702acf'
SOURCE_REF='research/stage-a-convergence-20261227/matched-fast-cold-warm-final-receipt.json@be73c0212dcc602a603d8818779ae25fa9f3bb37'
PROFILES={
 'TRADE_KLINES':{'file':'klines-BTCUSDT-1m-2026-01.zip','kind':'klines','sha256':'58e9c620a6acda209d25766b3cf4262f3104649f5c26f247d933e0da8bb7946f','bytes':1852279,'received_utc':'2026-12-26T06:36:28.419937+00:00','member_sha256':'3e1799541217121f07320e3b08771cf5b889cf8d29e1137c7cd51fb48ab08781','row_sequence_sha256':'a450cf607c70a539ddf37974e682f1bd88dc211379364ce937bc2b637cbbdc29'},
 'MARK_PRICE_KLINES':{'file':'markPriceKlines-BTCUSDT-1m-2026-01.zip','kind':'markPriceKlines','sha256':'aa48fc9892158909320230708e8d04d8750b1b7b97c936bc926144ad28ec9021','bytes':1034512,'received_utc':'2026-12-26T06:36:34.264799+00:00','member_sha256':'3528e5119bc6fbd4122d58fe78fd4a5503c16ec808ab7412cb090d3ff4105283','row_sequence_sha256':'2da0d827e4c04214989dd1958128295c3cd3bbb994b8245c0951141dd733b850'}
}
START=1767225600000;END=1769904000000;ROWS=44640;STEP=60000
HEADER=('open_time','open','high','low','close','volume','close_time','quote_volume','count','taker_buy_volume','taker_buy_quote_volume','ignore')
APP_ID=0x44465248;VERSION=1
DEC=re.compile(r'[0-9]+(?:\.[0-9]+)?\Z');INT=re.compile(r'[0-9]+\Z')
LICENSE='Binance Vision CC BY-NC-SA 4.0; authorized personal non-commercial historical research only; no model training, public raw export, or real execution.'

def _sha(data):return hashlib.sha256(data).hexdigest()
def _need(ok,reason):
    if not ok:raise HistoricalError(reason)
def _decimal(s):
    _need(type(s) is str and len(s)<=64 and DEC.fullmatch(s) is not None,'ARCHIVE_DECIMAL_FORMAT')
    try:v=Decimal(s)
    except InvalidOperation as exc:raise HistoricalError('ARCHIVE_DECIMAL_FORMAT') from exc
    _need(v.is_finite() and v>=0,'ARCHIVE_DECIMAL_RANGE');return v

def _integer(s):
    _need(type(s) is str and len(s)<=18 and INT.fullmatch(s) is not None,'ARCHIVE_INTEGER_FORMAT');return int(s)

def _reserve(path):
    try:fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    except FileExistsError as exc:raise HistoricalError('HISTORICAL_DEST_EXISTS') from exc
    except OSError as exc:raise HistoricalError('HISTORICAL_DEST_UNAVAILABLE') from exc

@contextmanager
def _open(path):
    try:db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=5)
    except sqlite3.Error as exc:raise HistoricalError('HISTORICAL_CATALOG_UNAVAILABLE') from exc
    try:
        _need(db.execute('PRAGMA application_id').fetchone()[0]==APP_ID and db.execute('PRAGMA user_version').fetchone()[0]==VERSION,'HISTORICAL_IDENTITY_MISMATCH')
        yield db
    except sqlite3.Error as exc:raise HistoricalError('HISTORICAL_CATALOG_ERROR') from exc
    finally:db.close()

def _file_sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def _pin(path,expected):
    _need(type(expected) is str and re.fullmatch('[a-f0-9]{64}',expected) is not None and _file_sha(path)==expected,'HISTORICAL_DATABASE_PIN_MISMATCH')

def _fixed_archive(path):
    # Only this small, prior approved private bundle: refuse anything before unzip.
    p=Path(path)
    _need(p.stat().st_size==9052264,'OUTER_ARCHIVE_SIZE_MISMATCH')
    _need(_file_sha(p)==OUTER_SHA,'OUTER_ARCHIVE_HASH_MISMATCH');return p

def _read_selected(outer,profile):
    meta=PROFILES[profile];raw=outer.read(meta['file'])
    _need(len(raw)==meta['bytes'] and _sha(raw)==meta['sha256'],'SOURCE_ARCHIVE_HASH_MISMATCH')
    with zipfile.ZipFile(io.BytesIO(raw)) as inner:
        members=inner.infolist();_need(len(members)==1 and not members[0].is_dir() and members[0].filename.endswith('.csv') and members[0].file_size<=20*1024*1024,'ARCHIVE_MEMBER_MISMATCH')
        body=inner.read(members[0]);member_name=members[0].filename
        _need(_sha(body)==meta['member_sha256'],'SOURCE_MEMBER_HASH_MISMATCH')
    return body,member_name

def _parse(body):
    try:stream=io.StringIO(body.decode('utf-8'),newline='')
    except UnicodeError as exc:raise HistoricalError('ARCHIVE_UTF8') from exc
    reader=csv.reader(stream);_need(tuple(next(reader,[]))==HEADER,'ARCHIVE_HEADER_MISMATCH')
    for ordinal,row in enumerate(reader):
        _need(len(row)==len(HEADER) and ordinal<ROWS,'ARCHIVE_ROW_SHAPE')
        start=_integer(row[0]);close=_integer(row[6]);_need(start==START+ordinal*STEP and close==start+STEP-1 and close<END,'ARCHIVE_TIME_RANGE_OR_GAP')
        op,hi,lo,cl,vol=[_decimal(x) for x in row[1:6]]
        _need(lo>0 and lo<=min(op,cl) and hi>=max(op,cl) and hi>=lo,'ARCHIVE_OHLC_RELATION')
        for k in (7,9,10):_decimal(row[k])
        _integer(row[8]);_need(len(row[11])<=64,'ARCHIVE_IGNORE_FIELD')
        yield ordinal,start,close,canonical(row),digest(row)

def import_dev(archive,destination):
    archive=_fixed_archive(archive);destination=Path(destination)
    with zipfile.ZipFile(archive) as outer:
        # Pin the original manifest facts, not a guessed data rights grant.
        manifest=json.loads(outer.read('fixed-minute-manifest.json'))
        for profile,meta in PROFILES.items():
            expected=[r for r in manifest if r['kind']==meta['kind'] and r['month']=='2026-01']
            _need(len(expected)==1 and expected[0]['sha256']==meta['sha256'] and expected[0]['received_utc']==meta['received_utc'] and expected[0]['rows']==ROWS and expected[0]['missing_minutes']==0 and expected[0]['status']=='VERIFIED','PINNED_MANIFEST_MISMATCH')
        _reserve(destination)
        db=sqlite3.connect(destination,isolation_level=None)
        try:
            db.execute('PRAGMA foreign_keys=ON');db.execute('PRAGMA synchronous=FULL');db.execute('BEGIN IMMEDIATE')
            db.execute(f'PRAGMA application_id={APP_ID}');db.execute(f'PRAGMA user_version={VERSION}')
            db.execute('''CREATE TABLE archive_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)''')
            db.execute('''CREATE TABLE historical_sources(kind TEXT PRIMARY KEY,member TEXT NOT NULL,archive_sha TEXT NOT NULL,member_sha TEXT NOT NULL,received_utc TEXT NOT NULL,source_url TEXT NOT NULL,row_count INTEGER NOT NULL,rows_digest TEXT NOT NULL,available_authority TEXT NOT NULL)''')
            db.execute('''CREATE TABLE historical_bars(kind TEXT REFERENCES historical_sources(kind),ordinal INTEGER,open_ms INTEGER,close_ms INTEGER,open_us INTEGER,end_exclusive_us INTEGER,historical_available_us INTEGER CHECK(historical_available_us IS NULL),raw_row BLOB NOT NULL,row_sha TEXT NOT NULL,PRIMARY KEY(kind,ordinal),UNIQUE(kind,open_ms))''')
            db.executemany('INSERT INTO archive_meta VALUES(?,?)',[('scope','PRIVATE_EXACT_DEVELOPMENT_ARCHIVE_ONLY'),('venue','BINANCE_VISION'),('instrument','BTCUSDT_USD_M'),('interval_seconds','60'),('outer_sha256',OUTER_SHA),('source_receipt',SOURCE_REF),('license',LICENSE),('real_execution_authorized','false')])
            for profile,meta in PROFILES.items():
                body,member=_read_selected(outer,profile);m=next(r for r in manifest if r['kind']==meta['kind'] and r['month']=='2026-01')
                row_hash=hashlib.sha256();count=0
                db.execute('INSERT INTO historical_sources VALUES(?,?,?,?,?,?,?,?,?)',(profile,member,meta['sha256'],_sha(body),meta['received_utc'],m['source'],ROWS,'PENDING','UNKNOWN_HISTORICAL_AVAILABILITY'))
                for ordinal,op,cl,raw,h in _parse(body):
                    row_hash.update(raw+b'\n');count+=1
                    db.execute('INSERT INTO historical_bars VALUES(?,?,?,?,?, ?,NULL,?,?)',(profile,ordinal,op,cl,op*1000,(cl+1)*1000,raw,h))
                _need(count==ROWS and row_hash.hexdigest()==meta['row_sequence_sha256'],'ARCHIVE_ROW_SEQUENCE_MISMATCH')
                db.execute('UPDATE historical_sources SET rows_digest=? WHERE kind=?',(row_hash.hexdigest(),profile))
            _need(db.execute('PRAGMA foreign_key_check').fetchall()==[],'HISTORICAL_FOREIGN_KEY')
            db.commit()
        finally:db.close()
    return inventory(destination)

def _metadata(db):
    m=dict(db.execute('SELECT key,value FROM archive_meta'))
    _need(m.get('scope')=='PRIVATE_EXACT_DEVELOPMENT_ARCHIVE_ONLY' and m.get('outer_sha256')==OUTER_SHA and m.get('real_execution_authorized')=='false','HISTORICAL_SCOPE_MISMATCH');return m

def inventory(path):
    initial_pin=_file_sha(path)
    with _open(path) as db:
        db.execute('BEGIN');_metadata(db)
        if db.execute('PRAGMA quick_check').fetchall()!=[('ok',)] or db.execute('PRAGMA foreign_key_check').fetchall():raise HistoricalError('HISTORICAL_INTEGRITY_FAILURE')
        sources=[]
        for kind,member,archive_sha,member_sha,received,url,count,row_digest,authority in db.execute('SELECT * FROM historical_sources ORDER BY kind'):
            _need(kind in PROFILES and archive_sha==PROFILES[kind]['sha256'] and received==PROFILES[kind]['received_utc'] and member_sha==PROFILES[kind]['member_sha256'] and row_digest==PROFILES[kind]['row_sequence_sha256'] and url==f"https://data.binance.vision/data/futures/um/monthly/{PROFILES[kind]['kind']}/BTCUSDT/1m/BTCUSDT-1m-2026-01.zip" and count==ROWS and authority=='UNKNOWN_HISTORICAL_AVAILABILITY','STORED_SOURCE_MISMATCH')
            h=hashlib.sha256();n=0
            for ordinal,op,cl,a,b,available,raw,row_sha in db.execute('SELECT ordinal,open_ms,close_ms,open_us,end_exclusive_us,historical_available_us,raw_row,row_sha FROM historical_bars WHERE kind=? ORDER BY ordinal',(kind,)):
                _need(ordinal==n and op==START+n*STEP and cl==op+STEP-1 and a==op*1000 and b==(cl+1)*1000 and available is None and _sha(raw)==row_sha,'STORED_ROW_MISMATCH')
                # Integrity is relative to the private fixed version, not historical publication proof.
                h.update(raw+b'\n');n+=1
            _need(n==ROWS and h.hexdigest()==row_digest,'STORED_ROWS_MISMATCH')
            sources.append({'kind':kind,'rows':n,'archive_sha256':archive_sha,'member_sha256':member_sha,'row_sequence_sha256':row_digest,'received_utc':received,'historical_available_rows':0,'measurement_role':'TRADE_AGGREGATE_CANDLE' if kind=='TRADE_KLINES' else 'MARK_REFERENCE_CANDLE; auxiliary fields not traded volume'})
        _need(len(sources)==2,'STORED_SOURCE_COUNT_MISMATCH')
        pairs=db.execute('SELECT COUNT(*) FROM historical_bars a JOIN historical_bars b ON a.open_ms=b.open_ms AND b.kind=? WHERE a.kind=?',('MARK_PRICE_KLINES','TRADE_KLINES')).fetchone()[0]
        _need(pairs==ROWS,'STORED_SOURCE_ALIGNMENT_MISMATCH')
    _pin(path,initial_pin)
    return {'database_sha256':initial_pin,'status':'PASS_SCOPED_ACTUAL_HISTORICAL_DEVELOPMENT_ARCHIVE','venue':'BINANCE_VISION','instrument':'BTCUSDT_USD_M','window_utc':'2026-01-01/2026-02-01 half-open','interval_seconds':60,'paired_open_times':pairs,'total_rows':ROWS*2,'sources':sources,'outer_archive_sha256':OUTER_SHA,'source_receipt':SOURCE_REF,'historical_availability':'UNKNOWN','decision_eligible':False,'qualified_strategies':0,'real_orders':0,'real_market_requests':0,'new_search':False,'raw_rows_public':0,'license':LICENSE}

def read_development_block(path,kind,start_ms,count,expected_db_sha256):
    _need(kind in PROFILES and type(start_ms) is int and type(count) is int and 1<=count<=1024 and START<=start_ms<END and (start_ms-START)%STEP==0 and start_ms+count*STEP<=END,'DEVELOPMENT_WINDOW_UNSUPPORTED')
    _pin(path,expected_db_sha256)
    with _open(path) as db:
        db.execute('BEGIN');_metadata(db)
        out=[]
        for op,cl,available,raw,h in db.execute('SELECT open_ms,close_ms,historical_available_us,raw_row,row_sha FROM historical_bars WHERE kind=? AND open_ms>=? AND open_ms<? ORDER BY open_ms',(kind,start_ms,start_ms+count*STEP)):
            _need(available is None and _sha(raw)==h,'STORED_ROW_MISMATCH');out.append({'open_us':op*1000,'end_exclusive_us':(cl+1)*1000,'historical_available_us':None,'source_row':json.loads(raw),'source_row_sha256':h,'decision_eligible':False})
        _need(len(out)==count,'DEVELOPMENT_BLOCK_MISSING')
    _pin(path,expected_db_sha256);return out

def decision_view(path):
    # Presence of archive data is explicitly not proof of historical visibility.
    with _open(path) as db:_metadata(db)
    raise HistoricalError('UNKNOWN_HISTORICAL_AVAILABILITY')


def read_status(path,expected_db_sha256):
    """Bounded read-model query of known immutable private development catalog.
    External pin must come from prior complete source/row audit. Do not redo full
    archive audit per polling request, never expose source prices or assume live time.
    """
    from datetime import datetime,timezone
    _pin(path,expected_db_sha256)
    with _open(path) as db:
        db.execute('BEGIN');m=_metadata(db)
        sources=[]
        for kind,n,archive_sha,member_sha,received,digest_,authority in db.execute('SELECT kind,row_count,archive_sha,member_sha,received_utc,rows_digest,available_authority FROM historical_sources ORDER BY kind'):
            _need(kind in PROFILES and n==ROWS and archive_sha==PROFILES[kind]['sha256'] and member_sha==PROFILES[kind]['member_sha256'] and digest_==PROFILES[kind]['row_sequence_sha256'] and received==PROFILES[kind]['received_utc'] and authority=='UNKNOWN_HISTORICAL_AVAILABILITY','STORED_SOURCE_MISMATCH')
            count,first,last,available=db.execute('SELECT COUNT(*),MIN(open_ms),MAX(close_ms),COUNT(historical_available_us) FROM historical_bars WHERE kind=?',(kind,)).fetchone()
            _need((count,first,last,available)==(ROWS,START,END-1,0),'STORED_STATUS_MISMATCH')
            sources.append({'kind':kind,'rows':count,'archive_sha256':archive_sha,'received_utc':received,'known_historical_available_rows':available})
        _need(len(sources)==2,'STORED_SOURCE_COUNT_MISMATCH')
    _pin(path,expected_db_sha256)
    return {'scope':'PRIVATE_PINNED_DEVELOPMENT_ARCHIVE_ONLY','database_sha256':expected_db_sha256,'window_utc':'2026-01-01/2026-02-01 half-open','instrument':'BTCUSDT_USD_M','venue':'BINANCE_VISION','historical_availability':'UNKNOWN','decision_eligible':False,'sources':sources,'source_receipt':m['source_receipt'],'read_at':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),'raw_rows_public':0,'real_orders':0}
