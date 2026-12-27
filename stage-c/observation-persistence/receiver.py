"""Two-sample local closed artificial source only. No listener, control or trading."""
import argparse,hashlib,json,sqlite3,subprocess,time
from pathlib import Path
import c_profile as c
import sync_contract as sync
now=lambda:time.time_ns()//1_000_000
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def emit(v):print(json.dumps(v,sort_keys=True),flush=True)
def unknown(reason):return {'status':'UNKNOWN','reason':reason,'snapshot':None,'displayed_ms':now()}
def read(path,connected=True):
    if not connected:return unknown('DISCONNECTED')
    try:
        with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
            db.execute('PRAGMA query_only=ON')
            if db.execute('SELECT lineage,epoch,origin FROM display_binding').fetchone()!=(c.LINEAGE,c.EPOCH,c.ORIGIN):return unknown('LINEAGE_UNKNOWN')
            return sync.view(db,now())
    except (sqlite3.Error,OSError):return unknown('BACKEND_UNAVAILABLE')
def observe(work):
    p=work/'stage-c-packaged-observer-20261227'
    if sha(p/'wheelhouse/df_fr_c_mock-0.1.1-py3-none-any.whl')!=c.WHEEL_PIN:raise ValueError('WHEEL_PIN')
    cmd=[p/'venv/bin/df-fr-c-observe','--archive-root',work/'stage-c-observed-status-20261227/fixed-root',
         '--fixed-execution',work/'stage-c-mock-20261227/c_mock_demo.sqlite',
         '--fixed-unknown',work/'stage-c-mock-unknown-20261227/unknown-demo.sqlite',
         '--bound-artificial-ledger',work/'stage-c-ledger-binding-20261227/bound-demo.sqlite',
         '--effect-db',work/'stage-c-execution-effect-profile-20261227/effect-private.sqlite',
         '--effect-sha256','fea5aee7a6954ebe8b6ab123f0aebefb0a1b2698758e4505ae403c946ba2482d']
    q=subprocess.run(cmd,capture_output=True,timeout=45)
    if q.returncode:raise ValueError('OBSERVER_REFUSED')
    return q.stdout
def produce(work,path):
    if path.exists():raise ValueError('RECEIVER_ALREADY_EXISTS')
    # Prevalidate real sample before opening a new receiver; no invalid DB creation.
    for revision in (1,2):
        raw=observe(work);e=c.from_sample(raw,revision)
        with sqlite3.connect(path) as db:
            if revision==1:sync.initialize(db,c.LINEAGE,c.EPOCH,c.ORIGIN)
            v=sync.put(db,e,now())
        if v!='RECORDED_READ_ONLY':raise ValueError(v)
        emit({'revision':revision,'status':v,'observer_read_at':e['source_read_at'],
              'projection_sha256':e['projection_sha256'],'source_snapshot_sha256':e['content']['source_snapshot_sha256'],
              'content_sha256':e['content_sha256'],'real_orders':0})
        if revision==1:time.sleep(2)
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('produce');a.add_argument('workspace',type=Path);a.add_argument('db',type=Path)
    a=sub.add_parser('view');a.add_argument('db',type=Path);a.add_argument('--disconnect',action='store_true')
    x=p.parse_args()
    if x.action=='view':emit(read(x.db,not x.disconnect));return
    try:produce(x.workspace.resolve(),x.db.resolve())
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,subprocess.SubprocessError):
        emit({'status':'HOLD','reason':'LOCAL_OBSERVER_UNAVAILABLE','real_orders':0});return 2
if __name__=='__main__':raise SystemExit(main())
