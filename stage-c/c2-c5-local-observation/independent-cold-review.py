"""Independent C2-C5 historical observation cold readback.
Args: new C2 actual root,parent stdout,parent stderr,parent exit,source-pins file,old C5 actual root.
No candidate execution, no TTL sleep, no DB writes, no real data.
"""
import sys,pathlib,sqlite3,hashlib,json,datetime as dt
PIN='51f84359cbfe50f8dfb2400038fd53094ef2c34dea1cf8c82ead326c77f81fe6'
DB='af3c87efd0bfa825073868f2aa5346653253a374bfd20b52ddf90a3218ede0b2'
ACTUAL='258ce5b653a296e9eb93a63bb50b0f592216f59ad19ddef6a8b506d78bed2636'
ORDER=('unknown-waiting','unknown-postcommit','unknown-final')
FILES={'pool-final':'pool.sqlite','unknown-waiting':'unknown-waiting.sqlite','unknown-postcommit':'unknown-postcommit.sqlite','unknown-final':'unknown.sqlite'}
def main(args):
    root=pathlib.Path(args[0]);oldroot=pathlib.Path(args[5]);checks=0
    def ck(x):
        nonlocal checks
        assert x;checks+=1
    def sha(b):return hashlib.sha256(b).hexdigest()
    def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
    def h(x):return sha(canon(x))
    def rd(p,pin=None):
        p=pathlib.Path(p);ck(p.is_file() and not p.is_symlink());b=p.read_bytes()
        if pin:ck(sha(b)==pin)
        return b
    def ms(s):
        d=dt.datetime.fromisoformat(s);ck(d.utcoffset()==dt.timedelta(0));epoch=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc);delta=d-epoch
        return (delta.days*86400+delta.seconds)*1000+delta.microseconds//1000
    pins=json.loads(rd(args[4],PIN));source_pin=h([pins['c5_ref'],pins['projector_sha256'],PIN]);lineage=h(['C5_R1_CLOSED_HISTORICAL_READ_ONLY',source_pin])
    a=rd(root/'actual.json',ACTUAL);actual=json.loads(a);ck(rd(args[1])==a and len(a)==18532);ck(rd(args[2])==b'' and rd(args[3]).strip()==b'0')
    ck(actual['status']=='PASS_SCOPED_C2_C5_LOCAL_HISTORICAL_READ_ONLY' and actual['check_count']==37==len(actual['checks']) and actual['sample_count']==6 and actual['history_count']==3 and len(actual['calls'])==23)
    ck(actual['source_fact_time']==actual['source_currentness']=='UNKNOWN' and actual['actual_C5_feedback']=='NOT_RUN' and actual['controls']=='READ_ONLY')
    ck(all(actual[k] is False for k in ('live_service','owner_identity_verified','execution_authorized','real_funds')) and actual['real_orders']==0 and actual['source_db_unchanged'])
    oldpins={key:sha(rd(oldroot/name)) for key,name in FILES.items()};ck(oldpins==actual['source_db_pins']=={k:v['db_sha256'] for k,v in pins['snapshot_pins'].items()})
    out={};calls=actual['calls']
    for i,r in enumerate(calls):
        label=r['label'];ck(label not in out)
        ck(rd(root/(label+'.receipt'))==canon(r)+b'\n')
        s=rd(root/(label+'.stdout'));z=rd(root/(label+'.stderr'))
        ck(sha(s)==r['stdout_sha256'] and len(s)==r['stdout_bytes'] and sha(z)==r['stderr_sha256'] and len(z)==r['stderr_bytes']==0)
        ck(ms(r['started_utc'])<=ms(r['finished_utc']))
        if i:ck(ms(calls[i-1]['finished_utc'])<=ms(r['started_utc']))
        out[label]=(json.loads(s),s,r)
    ck(sum(r['exit']==2 for r in calls)==1 and sum(r['exit']==0 for r in calls)==22)
    dbfile=root/'display.sqlite';ck(sha(rd(dbfile))==DB==actual['closed_display_sha256'])
    ck(not any(pathlib.Path(str(dbfile)+s).exists() for s in ('-wal','-shm','-journal')))
    db=sqlite3.connect(dbfile.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
        ck(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)])
        ck(db.execute('SELECT name FROM sqlite_master WHERE type=\'table\' ORDER BY name').fetchall()==[('display_binding',),('display_snapshots',)])
        ck(db.execute('SELECT singleton,lineage,epoch,origin FROM display_binding').fetchall()==[(1,lineage,1,'C_LOCAL_OBSERVATION_ONLY')])
        history=db.execute('SELECT revision,envelope,envelope_sha,content_sha,source_ms,received_ms FROM display_snapshots ORDER BY revision').fetchall();ck(len(history)==3)
        ck([[r[0],r[2],r[4],r[5]] for r in history]==actual['history'])
        db.rollback()
    finally:db.close()
    ages=[];reserve=[]
    def check_sample(v,raw,label):
        p=pins['snapshot_pins'][label];b=v['evidence']
        ck(canon(v)+b'\n'==raw and h(b)==p['evidence_sha256']==v['evidence_sha256'])
        ck(b['source_db_sha256']==p['db_sha256'] and b['source_profile_ref']==p['source_profile_ref'] and b['source_package_sha256']==p['source_package_sha256'] and b['snapshot']==label and b['revision']==p['revision'] and b['summary']==p['summary'] and b['run_id']==pins['run_id'])
        ck(v['observer_state']=='CLOSED_LOCAL_READ_COMPLETED' and v['source_fact_time']=='UNKNOWN')
        ck(b['scope']['source_fact_time']==b['scope']['source_currentness']=='UNKNOWN' and b['scope']['real_execution_authorized'] is False and b['scope']['actual_execution_feedback']=='NOT_RUN')
        ck(b['scope']['real_funds'] is False and b['scope']['real_orders']==0 and b['scope']['esa_granted'] is False)
    for j,(rev,raw,eh,ch,source,received) in enumerate(history):
        label=ORDER[j];p,pr,_=out[f'source-{rev}-pool-final'];q,qr,_=out[f'source-{rev}-{label}'];check_sample(p,pr,'pool-final');check_sample(q,qr,label)
        e=json.loads(rd(root/f'envelope-{rev}.json'));ck(canon(e).decode()==raw and h(e)==eh and h(e['content'])==ch)
        ck(e['contract']=='df-fr/owner-c5-closed-observation-sync/v0.1' and e['source_version']=='C5_R1_HISTORICAL_CLOSED_ARTIFICIAL_OBSERVATION' and e['runtime_version']=='C5_R1_FIXED_PROJECTOR')
        ck(e['source_pin']==source_pin and e['lineage']==lineage and e['epoch']==1 and e['revision']==rev)
        ck(e['projection_sha256']==h([sha(pr),sha(qr)]))
        c=e['content'];ck(c=={'profile':'C5_R1_CLOSED_HISTORICAL_READ_ONLY','historical_selector':label,'selected_source_fact_time':'UNKNOWN','source_currentness':'UNKNOWN','combined_account':False,'execution_authorized':False,'samples':{'pool':p,'unknown':q}})
        ck(source==ms(p['observer_read_at'])==ms(e['source_read_at']) and source<=ms(q['observer_read_at'])<=received and received-source<=60000)
        if j:ck(source>history[j-1][4] and received>=history[j-1][5])
        ck(out[f'record-{rev}'][0]['status']=='RECORDED_READ_ONLY')
        v=out[f'reopen-read-{rev}'][0];ck(v['snapshot']==e and v['source_read_ms']==source and v['received_ms']==received and v['status']=='RECENT_C_OBSERVATION_NOT_LIVE' and v['real_execution_authorized'] is False and v['controls']=='READ_ONLY')
        ck(received<=v['displayed_ms']<=source+60000)
        w=out[f'render-{rev}'][0];ck(w==actual['actual_readviews'][j])
        ck(w['revision']==rev and w['historical_selector']==label and w['source_pins']=={'pool':oldpins['pool-final'],'unknown':oldpins[label]} and w['observer_read_ms']==source and w['received_ms']==received and w['displayed_ms']==v['displayed_ms'])
        ck(w['scope']=='C5_R1_LOCAL_CLOSED_HISTORICAL_READ_ONLY' and w['status']=='RECENT_C_OBSERVATION_NOT_LIVE' and w['source_fact_time']==w['source_currentness']==w['observer_process_alive']=='UNKNOWN' and w['controls']=='READ_ONLY' and w['combined_account'] is False and w['execution_authorized'] is False and w['real_orders']==0)
        rows={r['key']:(r['value'],r['status'],r['source'],r['unit']) for r in w['rows']};ck(len(rows)==len(w['rows'])==14)
        y=q['evidence']['summary'];x=p['evidence']['summary'];us='HOLD' if y['unknown'] else 'OBSERVED_SCOPED'
        expected={'c-mode':('固定人工历史闭库，仅只读','OBSERVED_SCOPED','c5-fixed-historical',''),
          'c-pool-unknown':('HOLD_EXTERNAL_UNKNOWN','HOLD','c5-pool-final',''),
          'c-pool-reserve':(78,'HOLD','c5-pool-final','PAPER ticks'),
          'c-pool-cash':(921,'OBSERVED_SCOPED','c5-pool-final','PAPER ticks'),
          'c-pool-version':('A:v2','OBSERVED_SCOPED','c5-pool-final',''),
          'c-unknown-selector':(label,'OBSERVED_SCOPED','c5-unknown-history',''),
          'c-unknown-state':(y['phase'],us,'c5-unknown-history',''),
          'c-unknown-reserve':(y['reserve'],us,'c5-unknown-history','PAPER ticks'),
          'c-unknown-remaining':(y['remaining'],us,'c5-unknown-history','COUPON ticks'),
          'c-unknown-effects':(y['ledger_events'],'OBSERVED_SCOPED','c5-unknown-history','项'),
          'c-unknown-history':(2,'OBSERVED_SCOPED','c5-unknown-history','项'),
          'c-observation-time':('UNKNOWN','UNKNOWN','c5-fixed-historical',''),
          'c-real-feedback':('NOT_RUN','HOLD','c5-fixed-historical',''),
          'c-recovery':('无','HOLD','c5-fixed-historical','')}
        ck(rows==expected);reserve.append(y['reserve']);ages.append(v['displayed_ms']-source)
    ck(reserve==[78,26,0])
    ck(out['exact-replay'][0]['status']=='ALREADY_RECORDED' and out['exact-replay'][0]['revision']==1)
    conflict=json.loads(rd(root/'conflict.json'));last=json.loads(history[-1][1])
    ck(conflict['revision']==last['revision']==3 and conflict['content_sha256']!=last['content_sha256'] and h(conflict['content'])==conflict['content_sha256'])
    for k in ('pool','unknown'):
        a=conflict['content']['samples'][k];b=last['content']['samples'][k];ck(a['evidence']==b['evidence'] and a['evidence_sha256']==b['evidence_sha256'] and ms(a['observer_read_at'])-ms(b['observer_read_at'])==1)
    ck(out['conflict-refuse'][0]['status']=='VERSION_CONFLICT_NO_CHANGE')
    wrong=json.loads(rd(root/'wrong-source.json'));ck(wrong['source_pin']=='0'*64 and out['wrong-source-refuse'][0]['status']=='HOLD_NO_CHANGE')
    for label,reason in [('render-wrong-source','BACKEND_OR_INTEGRITY_UNKNOWN'),('render-disconnect','DISCONNECTED'),('render-expired','EXPIRED')]:
        v=out[label][0];ck(v=={'scope':'C5_R1_LOCAL_CLOSED_HISTORICAL_READ_ONLY','status':'UNKNOWN','reason':reason,'rows':[],'source_fact_time':'UNKNOWN','source_currentness':'UNKNOWN','execution_authorized':False,'controls':'READ_ONLY'})
    ck(out['disconnect-read'][0]['snapshot'] is None and out['disconnect-read'][0]['reason']=='DISCONNECTED')
    expired=out['expired-read'][0];age=expired['displayed_ms']-history[-1][4]
    ck(expired['status']=='UNKNOWN' and expired['snapshot'] is None and expired['reason']=='EXPIRED' and age>60000)
    ck(0<=actual['actual_expiry_wait_s']<=61 and 60<=actual['elapsed_s'])
    ck(sha(rd(dbfile))==DB and oldpins=={k:sha(rd(oldroot/v)) for k,v in FILES.items()})
    print(json.dumps({'status':'PASS_SCOPED_C2_C5_INDEPENDENT_READONLY','checks':checks,'actual_sha256':ACTUAL,'display_sha256':DB,'source_db_unchanged':True,'source_db_hashes':oldpins,'verified_source_reads':6,'verified_calls':23,'author_checks':37,'verified_display_tables':2,'historical_revisions':3,'pool_hold_reserve':[78,78,78],'unknown_reserve':reserve,'fresh_ages_ms':ages,'expired_age_ms':age,'actual_expiry_wait_s':actual['actual_expiry_wait_s'],'real_orders':0,'real_funds':False,'currentness':'UNKNOWN','actual_C5_feedback':'NOT_RUN','no_lifecycle_or_ttl_rerun':True},sort_keys=True))
if __name__=='__main__':
    try:main(sys.argv[1:])
    except Exception as e:
        print(json.dumps({'status':'HOLD_INDEPENDENT','exception_type':type(e).__name__,'line':__import__('traceback').extract_tb(e.__traceback__)[-1].lineno}));sys.exit(2)
