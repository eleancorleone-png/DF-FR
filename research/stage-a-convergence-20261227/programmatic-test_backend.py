import backend as B
import sys,json,time,threading,urllib.request,urllib.parse,urllib.error,hashlib,sqlite3
from pathlib import Path
P=Path(__file__).resolve().parent
db=P/(sys.argv[1] if len(sys.argv)>1 else 'actual-pipeline-private.sqlite')
assert not db.exists()
app=B.App(db);sv=B.HTTP.server(app);threading.Thread(target=sv.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{sv.server_address[1]}'
def request(path,cookie=True,form=None):
    headers={'Accept':'application/json'}
    if cookie:headers['Cookie']='df_fr_test_session='+app.session
    data=urllib.parse.urlencode(form).encode() if form else None
    try:
        with urllib.request.urlopen(urllib.request.Request(base+path,data=data,headers=headers),timeout=8) as r:return r.status,r.read()
    except urllib.error.HTTPError as e:return e.code,e.read()
def status():
    code,b=request('/api/status');assert code==200;return json.loads(b)
def wait(j,p,secs=60):
    end=time.monotonic()+secs
    while time.monotonic()<end:
        x=status()[j]
        if p(x):return x
        if x['status'] in ('FAILED','UNKNOWN'):raise RuntimeError(str(x))
        time.sleep(.035)
    raise TimeoutError(j)
def cmd(j,a,v,key,csrf=None,cookie=True):
    return request('/control',cookie,{'job':j,'action':a,'key':key,'version':v,'csrf':app.csrf if csrf is None else csrf})
def logical_snapshot(path):
    d=sqlite3.connect(f'file:{path}?mode=ro',uri=True)
    try:return d.execute('select job,idx,payload from outputs order by job,idx').fetchall()
    finally:d.close()
try:
    start=time.monotonic()
    assert all(x['status']=='PENDING' and x['committed']==0 for x in status().values())
    assert request('/api/status',False)[0]==403
    assert cmd('research-btc','TERMINATE',0,'bad-identity',cookie=False)[0]==403
    assert cmd('research-btc','TERMINATE',0,'bad-csrf',csrf='wrong')[0]==403
    assert cmd('unknown','TERMINATE',0,'bad-job')[0]==409
    assert request('/')[1].count(b'<section>')==7
    assert app.launch('research-btc') and app.launch('research-eth')
    x=wait('research-btc',lambda t:t['status']=='RUNNING' and 1<=t['committed']<32)
    # A new controller without the running worker handle must report UNKNOWN and refuse.
    foreign=B.App(db);fs=foreign.statuses()['research-btc'];assert fs['status']=='UNKNOWN' and fs['last_recorded_status']=='RUNNING'
    assert foreign.cmd({'job':'research-btc','action':'TERMINATE','key':'foreign','version':fs['version']})['status']=='UNKNOWN_NO_CHANGE'
    assert cmd('research-btc','PAUSE',x['version'],'pause-once')[0]==200
    pa=wait('research-btc',lambda t:t['status']=='PAUSED')
    time.sleep(.22);pb=status()['research-btc'];assert pa==pb
    assert 0<pa['committed']<32
    # Real duplicate command returns original outcome and no further writes.
    assert cmd('research-btc','PAUSE',x['version'],'pause-once')[0]==200
    assert status()['research-btc']==pa
    app.procs['research-btc'].wait(timeout=8)
    assert cmd('research-btc','RESUME',pa['version']-1,'stale-resume')[0]==409
    assert status()['research-btc']==pa
    assert cmd('research-btc','RESUME',pa['version'],'resume-once')[0]==200
    finA=wait('research-btc',lambda t:t['status']=='COMPLETE')
    finB=wait('research-eth',lambda t:t['status']=='COMPLETE')
    assert finA['committed']==finB['committed']==32
    for p in app.procs.values():assert p.wait(timeout=8)==0
    records=logical_snapshot(db);assert len(records)==64
    assert len({json.loads(x[2])['case_id'] for x in records})==64
    assert sum(json.loads(x[2])['event_count'] for x in records)==22752
    assert sum(json.loads(x[2])['engine_checks'] for x in records)==44256
    assert all(json.loads(x[2])['qualification']=='HOLD' for x in records)
    d=B.M.connect(db)
    try:
        transitions=d.execute('select job,event,state,cursor from events order by seq').fetchall()
        command_count=d.execute('select count(*) from commands').fetchone()[0]
    finally:d.close()
    full=request('/')[1];assert full.count(b'<section>')==7 and b'64/64' in full and b'22752' in full
    assert request('/api/status',False)[0]==403
    # Reopen real SQLite backend, no changes or relaunch.
    other=B.App(db);assert other.statuses()==status();assert logical_snapshot(db)==records
    assert other.render().count('<section>')==7
    neg=B.S.neg_controls()
    out={'scope':'Actual local integration, synthetic test session only; two previously observed fixed programs; no new OOS, no market truth or formal M11 claim.', 'jobs':[finA,finB], 'actual_case_count':len(records),'ledger_events':sum(json.loads(x[2])['event_count'] for x in records),'engine_checks':sum(json.loads(x[2])['engine_checks'] for x in records),'independent_checks':sum(json.loads(x[2])['independent_checks'] for x in records),'logical_output_sha256':hashlib.sha256(json.dumps(records,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'paused_at':pa['committed'],'pause_stable':True,'resumed_complete':True,'duplicate_and_stale_no_change':True,'negative_controls':neg,'unauthorized_cookie_and_csrf_denied':True,'wrong_job_denied':True,'seven_regions_actual_http':True,'reopen_exact':True,'unowned_running_projection_unknown':True,'command_count':command_count,'transitions':transitions,'wall_seconds_observed':time.monotonic()-start,'real_orders':0,'qualified_strategies':0}
    (P/(db.stem+'-summary.json')).write_text(json.dumps(out,sort_keys=True,indent=2))
    print(json.dumps({k:v for k,v in out.items() if k not in ('jobs','transitions')},indent=2))
finally:
    sv.shutdown();sv.server_close();app.close()
