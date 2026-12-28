"""Bounded persistent observation cursor for the exact pre-freeze metadata index.
No live market, prices, book replay, strategy admission, new DB or service.
"""
from collections import Counter
from pathlib import Path
import hashlib,json,os,re,tempfile
from . import capture_index as source

INDEX_PIN='e1b1fc3da3e4cb5a05c302a25dc2f582784483eaa58b6fb9a04ad8e494e44f99'
VERSION='df-fr/capture-progress/v0.1'
MAX_PAGES=1024
NAMES=re.compile(r'progress-([0-9]{6})\.json\Z')
ASSETS=tuple(sorted(source.ASSETS))
def require(ok):
    if not ok:raise ValueError('CAPTURE_PROGRESS_REJECTED')
def encode(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def zero():return {a:0 for a in ASSETS}
def valid_counts(x):return isinstance(x,dict) and set(x)==set(ASSETS) and all(type(v) is int and v>=0 for v in x.values())
def add(a,b):return {k:a[k]+b[k] for k in ASSETS}
def load(dir):
    require(dir.is_dir() and not dir.is_symlink())
    seq=[];prev=None;last=-1;cutoff=-1;receive=None;tot=zero();last_page=None
    for p in dir.iterdir():
        m=NAMES.fullmatch(p.name)
        # Any unclassified artifact (including interrupted temp publication) is unknown.
        require(m and p.is_file() and not p.is_symlink())
        seq.append((int(m[1]),p))
    require(len(seq)<=MAX_PAGES);seq.sort()
    for j,(n,p) in enumerate(seq,1):
        require(n==j and p.stat().st_size<=16384)
        raw=p.read_bytes();r=source.decode(raw.decode());require(encode(r)==raw)
        require(set(r)=={'version','index_sha256','source_archive_sha256','seq','previous_sha256','cutoff_ns','last_ordinal','last_receive_ns','messages','book_records_by_asset','page','scope'})
        require(r['version']==VERSION and r['index_sha256']==INDEX_PIN and r['source_archive_sha256']==source.ARCHIVE_PIN and r['scope']==source.SCOPE and r['seq']==j and r['previous_sha256']==prev)
        require(type(r['cutoff_ns']) is int and cutoff<=r['cutoff_ns']<source.FREEZE_NS)
        pg=r['page'];require(set(pg)=={'first_ordinal','last_ordinal','messages','book_records_by_asset','message_identity_sha256'} and valid_counts(pg['book_records_by_asset']))
        nmsg=pg['messages'];require(type(nmsg) is int and 0<=nmsg<=8192 and re.fullmatch('[0-9a-f]{64}',pg['message_identity_sha256']) is not None)
        if nmsg:
            require(pg['first_ordinal']==last+1 and pg['last_ordinal']==last+nmsg)
            last+=nmsg;receive_new=r['last_receive_ns'];require(type(receive_new) is int and (receive is None or receive_new>=receive) and receive_new<=r['cutoff_ns'])
            receive=receive_new
        else:
            require(pg['first_ordinal'] is None and pg['last_ordinal'] is None and pg['book_records_by_asset']==zero() and r['cutoff_ns']>cutoff and pg['message_identity_sha256']==sha(encode([])))
        tot=add(tot,pg['book_records_by_asset'])
        require(r['last_ordinal']==last and r['last_receive_ns']==receive and r['messages']==last+1 and r['book_records_by_asset']==tot)
        cutoff=r['cutoff_ns'];prev=sha(raw);last_page=pg
    return {'seq':len(seq),'previous_sha256':prev,'last_ordinal':last,'last_receive_ns':receive,'cutoff_ns':cutoff,'messages':last+1,'book_records_by_asset':tot,'last_page':last_page}
def observed_counts(db,last):
    counts=dict(db.execute('SELECT asset,count(*) FROM book_record WHERE ordinal<=? GROUP BY asset',(last,)))
    return {a:counts.get(a,0) for a in ASSETS}
def _verify_loaded(db,prev):
    manifest=json.loads(db.execute("SELECT value FROM metadata WHERE key='manifest'").fetchone()[0])
    require(manifest.get('source_archive_sha256')==source.ARCHIVE_PIN and manifest.get('source_member_sha256')==source.MEMBER_PIN and manifest.get('no_prices_or_payloads') is True)
    lo,hi=db.execute('SELECT min(receive_ns),max(receive_ns) FROM message').fetchone()
    # Recheck restored watermark against immutable metadata source, not merely checkpoint claims.
    last=prev['last_ordinal']
    require(db.execute('SELECT count(*) FROM message WHERE ordinal<=?',(last,)).fetchone()[0]==prev['messages'] and observed_counts(db,last)==prev['book_records_by_asset'])
    if last>=0:require(db.execute('SELECT receive_ns FROM message WHERE ordinal=?',(last,)).fetchone()==(prev['last_receive_ns'],))
    # The newest checkpoint has no child digest to bind its page identity:
    # verify that bounded page directly against the immutable source on reopen.
    tail=prev['last_page']
    if tail and tail['messages']:
        identity=db.execute('SELECT ordinal,receive_ns,message_type,raw_sha256 FROM message WHERE ordinal BETWEEN ? AND ? ORDER BY ordinal',(tail['first_ordinal'],tail['last_ordinal'])).fetchall()
        tail_counts=dict(db.execute('SELECT asset,count(*) FROM book_record WHERE ordinal BETWEEN ? AND ? GROUP BY asset',(tail['first_ordinal'],tail['last_ordinal'])))
        require(len(identity)==tail['messages'] and sha(encode(identity))==tail['message_identity_sha256'] and {a:tail_counts.get(a,0) for a in ASSETS}==tail['book_records_by_asset'])
    return lo,hi

def consume(index,directory,cutoff_ns,pin,max_messages=4096):
    require(type(cutoff_ns) is int and 0<=cutoff_ns<source.FREEZE_NS and pin==INDEX_PIN and type(max_messages) is int and 1<=max_messages<=8192)
    directory=Path(directory)
    # Validate authorized bytes before touching checkpoint state.
    source._verify_index_pin(index,pin)
    prev=load(directory);require(cutoff_ns>=prev['cutoff_ns'])
    db=source.open_readonly(index)
    try:
        db.execute('BEGIN')
        lo,hi=_verify_loaded(db,prev)
        last=prev['last_ordinal']
        rows=db.execute('SELECT ordinal,receive_ns,message_type,raw_sha256 FROM message WHERE ordinal>? AND receive_ns<=? ORDER BY ordinal LIMIT ?',(last,cutoff_ns,max_messages)).fetchall()
        require(all(r[0]==last+i for i,r in enumerate(rows,1)))
        end=rows[-1][0] if rows else last
        page_counts=dict(db.execute('SELECT asset,count(*) FROM book_record WHERE ordinal>? AND ordinal<=? GROUP BY asset',(last,end)))
        page_counts={a:page_counts.get(a,0) for a in ASSETS}
        more=db.execute('SELECT 1 FROM message WHERE ordinal>? AND receive_ns<=? LIMIT 1',(end,cutoff_ns)).fetchone() is not None
        covered='BEFORE_CAPTURE' if cutoff_ns<lo else 'AFTER_CAPTURE' if cutoff_ns>hi else 'WITHIN_CAPTURE'
    finally:db.close()
    source._verify_index_pin(index,pin)
    # A repeated fully consumed cutoff does not advance state. An advanced cutoff
    # with no observed rows records the observation horizon, not a market gap/freshness claim.
    status='NO_NEW_OBSERVATIONS' if not rows else 'MORE_AT_CUTOFF' if more else 'CUTOFF_COMPLETE'
    page={'first_ordinal':rows[0][0] if rows else None,'last_ordinal':rows[-1][0] if rows else None,'messages':len(rows),'book_records_by_asset':page_counts,'message_identity_sha256':sha(encode(rows))}
    checkpoint=prev['previous_sha256'];sequence=prev['seq'];committed=False
    if rows or cutoff_ns>prev['cutoff_ns']:
        require(sequence<MAX_PAGES);sequence+=1
        r={'version':VERSION,'index_sha256':pin,'source_archive_sha256':source.ARCHIVE_PIN,'seq':sequence,'previous_sha256':checkpoint,'cutoff_ns':cutoff_ns,'last_ordinal':end,'last_receive_ns':rows[-1][1] if rows else prev['last_receive_ns'],'messages':prev['messages']+len(rows),'book_records_by_asset':add(prev['book_records_by_asset'],page_counts),'page':page,'scope':source.SCOPE}
        raw=encode(r);checkpoint=sha(raw)
        # Same-filesystem no-overwrite commit; there is no distributed writer election.
        fd,tmp=tempfile.mkstemp(prefix='.progress-',suffix='.tmp',dir=directory)
        try:
            with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
            os.chmod(tmp,0o600);os.link(tmp,directory/f'progress-{sequence:06d}.json')
            committed=True
        finally:os.unlink(tmp)
    return {'status':status,'committed':committed,'seq':sequence,'checkpoint_sha256':checkpoint,'cutoff_ns':cutoff_ns,'last_ordinal':end,'messages':prev['messages']+len(rows),'book_records_by_asset':add(prev['book_records_by_asset'],page_counts),'page':page,'coverage':covered,'scope':source.SCOPE,'source_completeness':'UNKNOWN_NOT_INFERRED','freshness':'NOT_CURRENT_ARCHIVE_ONLY','real_market_requests':0,'decision_eligible':False,'real_orders':0}

def read_progress(index,directory,pin):
    """Read and verify existing progress; never call consume or create a checkpoint."""
    require(pin==INDEX_PIN)
    directory=Path(directory)
    source._verify_index_pin(index,pin)
    prev=load(directory)
    db=source.open_readonly(index)
    try:
        db.execute('BEGIN')
        lo,hi=_verify_loaded(db,prev)
        if prev['seq']:
            cutoff=prev['cutoff_ns'];last=prev['last_ordinal']
            coverage='BEFORE_CAPTURE' if cutoff<lo else 'AFTER_CAPTURE' if cutoff>hi else 'WITHIN_CAPTURE'
            remaining=db.execute('SELECT count(*) FROM message WHERE ordinal>? AND receive_ns<=?',(last,cutoff)).fetchone()[0]
        else:coverage=None;remaining=None
    finally:db.close()
    source._verify_index_pin(index,pin)
    # If publication occurred during the read, refuse the ambiguous view rather than
    # silently blending two different checkpoints; caller may make a new read later.
    require(load(directory)==prev)
    recorded=bool(prev['seq'])
    return {'state':'ARCHIVE_WATERMARK_RECORDED' if recorded else 'NOT_RECORDED',
            'checkpoint_count':prev['seq'] if recorded else None,
            'checkpoint_sha256':prev['previous_sha256'],
            'last_ordinal':prev['last_ordinal'] if recorded else None,
            'last_receive_ns':str(prev['last_receive_ns']) if prev['last_receive_ns'] is not None else None,
            'cutoff_ns':str(prev['cutoff_ns']) if recorded else None,
            'messages':prev['messages'] if recorded else None,
            'book_records_by_asset':prev['book_records_by_asset'] if recorded else None,
            'remaining_at_recorded_cutoff':remaining,'coverage':coverage,
            'scope':source.SCOPE,'source_completeness':'UNKNOWN_NOT_INFERRED',
            'freshness':'NOT_CURRENT_ARCHIVE_ONLY','decision_eligible':False,'real_orders':0}

def inventory(index,directory,pin):
    """Existing Owner seven-domain row contract, independent historical metadata source."""
    from datetime import datetime,timezone
    from .projection import row
    v=read_progress(index,directory,pin)
    sid='capture-archive-progress'
    stamp=datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
    state='OBSERVED_HISTORICAL_SCOPED' if v['state']=='ARCHIVE_WATERMARK_RECORDED' else 'NOT_INITIALIZED'
    source_meta={'source_type':'PRIVATE_PRE_FREEZE_CAPTURE_METADATA_CHECKPOINT','schema_version':VERSION,
        'scope':v['scope'],'source_archive_sha256':source.ARCHIVE_PIN,'index_sha256':pin,
        'checkpoint_sha256':v['checkpoint_sha256'],'read_at':stamp,'state':v['state'],
        'recorded_receive_ns':v['last_receive_ns'],'recorded_cutoff_ns':v['cutoff_ns'],
        'coverage':v['coverage'],'book_records_by_asset':v['book_records_by_asset'],
        'freshness':v['freshness'],'source_completeness':v['source_completeness'],
        'decision_eligible':False,'execution_eligible':False,'real_orders':0}
    domains={'resources':[
        row('capture-progress-checkpoints','历史采集已存水位凭证',v['checkpoint_count'],sid,'项',state),
        row('capture-progress-messages','历史已记录消息元数据',v['messages'],sid,'条',state),
        row('capture-progress-book-records','历史已记录订单簿元数据',sum(v['book_records_by_asset'].values()) if v['book_records_by_asset'] is not None else None,sid,'条',state),
        row('capture-progress-ordinal','历史已存末序号',v['last_ordinal'],sid,'',state),
        row('capture-progress-remaining','历史指定截止内未消费元数据',v['remaining_at_recorded_cutoff'],sid,'条',state)],
        'attention':[
        row('capture-progress-state','历史采集水位状态',v['state'],sid,status=state),
        row('capture-progress-freshness','来源时效（非当前市场）',v['freshness'],sid,status='HISTORICAL_ONLY'),
        row('capture-progress-completeness','原始市场覆盖完整性',v['source_completeness'],sid,status='UNKNOWN'),
        row('capture-progress-decision','历史采集元数据执行资格','REFUSED_ARCHIVE_METADATA_ONLY',sid,status='HOLD')]}
    return {'sources':{sid:source_meta},'domains':domains}
