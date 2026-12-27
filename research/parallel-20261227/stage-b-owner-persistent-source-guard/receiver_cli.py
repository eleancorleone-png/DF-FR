"""Local one-shot receiver/read boundary. No service or research task."""
import argparse,hashlib,json,sqlite3,time
from pathlib import Path
import sync_contract as c
LINEAGE=hashlib.sha256(b'df-fr-owner-local-persistent-archive-059').hexdigest()
EPOCH=1
now=lambda:time.time_ns()//1_000_000
def emit(x):print(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True))
def read(path,connected):
    if not connected:return {'status':'UNKNOWN','reason':'DISCONNECTED','snapshot':None,'displayed_ms':now()}
    try:
        with sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True) as db:
            db.execute('PRAGMA query_only=ON')
            v=c.view(db,now(),True)
            if v.get('snapshot') and (v['snapshot']['lineage'],v['snapshot']['epoch'])!=(LINEAGE,EPOCH):
                return {'status':'UNKNOWN','reason':'LINEAGE_UNKNOWN','snapshot':None,'displayed_ms':now()}
            return v
    except (sqlite3.Error,OSError):return {'status':'UNKNOWN','reason':'BACKEND_UNAVAILABLE','snapshot':None,'displayed_ms':now()}
def main():
    p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True)
    a=sp.add_parser('record');a.add_argument('db');a.add_argument('projection')
    a=sp.add_parser('view');a.add_argument('db');a.add_argument('--disconnect',action='store_true')
    x=p.parse_args()
    if x.cmd=='view':emit(read(x.db,not x.disconnect));return
    raw=Path(x.projection).read_bytes()
    # This receiver is only for the fixed 0.5.9 archive; reject before opening SQLite.
    if hashlib.sha256(raw).hexdigest()!=c.PROJECTION_SHA_059:
        emit({'status':'REFUSED_FIXED_SOURCE_MISMATCH','database_opened':False})
        return 2
    e=c.from_projection(raw,LINEAGE,EPOCH,1)
    if e['runtime_version']!=c.RUNTIME_VERSION_059:
        emit({'status':'REFUSED_FIXED_RUNTIME_MISMATCH','database_opened':False})
        return 2
    with sqlite3.connect(x.db) as db:
        c.initialize(db,LINEAGE,EPOCH,'ARCHIVE_ONLY')
        result=c.put(db,e,now())
        emit({'status':result,'projection_sha256':e['projection_sha256'],'content_sha256':e['content_sha256'],'lineage':LINEAGE})
if __name__=='__main__':raise SystemExit(main())
