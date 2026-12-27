"""One-shot explicit LOCAL_FIXTURE_ONLY receiver. No service/producer scheduling."""
import argparse,json,sqlite3,time
from pathlib import Path
import sync_contract as c
now=lambda:time.time_ns()//1_000_000
def emit(x):print(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True))
def read(path,connected):
    if not connected:return {'status':'UNKNOWN','reason':'DISCONNECTED','snapshot':None,'displayed_ms':now()}
    try:
        with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True) as db:
            db.execute('PRAGMA query_only=ON')
            v=c.view(db,now(),True)
            s=v.get('snapshot')
            if s and (s['lineage']!=c.LOCAL_LINEAGE or s['epoch']!=1 or s['contract']!=c.VERSION_LOCAL):
                return {'status':'UNKNOWN','reason':'LINEAGE_UNKNOWN','snapshot':None,'displayed_ms':now()}
            return v
    except (sqlite3.Error,OSError):return {'status':'UNKNOWN','reason':'BACKEND_UNAVAILABLE','snapshot':None,'displayed_ms':now()}
def main():
    p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True)
    a=sp.add_parser('record');a.add_argument('db');a.add_argument('projection');a.add_argument('revision',type=int)
    a=sp.add_parser('view');a.add_argument('db');a.add_argument('--disconnect',action='store_true')
    x=p.parse_args()
    if x.cmd=='view':emit(read(x.db,not x.disconnect));return 0
    try:
        raw=Path(x.projection).read_bytes()
        e=c.from_local_fixture_projection(raw,c.LOCAL_LINEAGE,1,x.revision)
        c._check_envelope(e)
        if not 0<=now()-c.stamp(e['source_read_at'])<=c.TTL_MS:raise ValueError('STALE_LOCAL_SOURCE')
    except (OSError,ValueError,KeyError,TypeError):
        emit({'status':'REFUSED_LOCAL_SOURCE','database_opened':False});return 2
    target=Path(x.db)
    if target.exists():
        try:
            with sqlite3.connect(target.resolve().as_uri()+'?mode=ro',uri=True) as check:
                check.execute('PRAGMA query_only=ON')
                ok=check.execute('SELECT lineage,epoch,origin FROM display_binding').fetchall()==[(c.LOCAL_LINEAGE,1,'LOCAL_FIXTURE_ONLY')]
        except (sqlite3.Error,OSError):ok=False
        if not ok:emit({'status':'REFUSED_EXISTING_LINEAGE','database_write_opened':False});return 2
    try:
        with sqlite3.connect(target) as db:
            c.initialize(db,c.LOCAL_LINEAGE,1,'LOCAL_FIXTURE_ONLY')
            result=c.put(db,e,now())
            emit({'status':result,'projection_sha256':e['projection_sha256'],'content_sha256':e['content_sha256'],'lineage':e['lineage'],'revision':e['revision']})
    except (sqlite3.Error,ValueError,TypeError,KeyError):emit({'status':'REFUSED_LOCAL_RECEIVER'});return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
