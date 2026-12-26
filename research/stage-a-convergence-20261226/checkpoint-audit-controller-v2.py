"""Extended local bounded audit controller; no network, credentials or arbitrary job execution."""
import argparse, hashlib,json,sqlite3,time,zipfile,os
from pathlib import Path
P=Path(__file__).resolve().parent
PANEL=P/"native-100-panel-completed-private.zip"
PIN="44c1a9bc9970d6f6b3293ea603b90ed11d32eedb019a14f7d90128674d31027a"
SHA=lambda b:hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def connect(path):
    db=sqlite3.connect(path,timeout=8,isolation_level=None)
    db.execute("pragma synchronous=FULL")
    db.executescript("""create table if not exists jobs(id text primary key,template text not null,n integer not null,state text not null,version integer not null,cursor integer not null);
    create table if not exists outputs(job text not null,idx integer not null,payload text not null,primary key(job,idx));
    create table if not exists commands(id text primary key,payload text not null,outcome text not null);
    create table if not exists events(seq integer primary key autoincrement,job text not null,event text not null,state text not null,cursor integer not null);""")
    return db
TEMPLATES={"synthetic-checkpoint":64,"native-panel-audit":100}
JOBS={"synthetic-pause":"synthetic-checkpoint","synthetic-stop":"synthetic-checkpoint","actual-panel-pause":"native-panel-audit","synthetic-crash":"synthetic-checkpoint"}
def row(db,job):
    return db.execute("select template,n,state,version,cursor from jobs where id=?",(job,)).fetchone()
def event(db,job,e,state,cursor):
    db.execute("insert into events(job,event,state,cursor) values(?,?,?,?)",(job,e,state,cursor))
def initialize(db,job,template):
    if JOBS.get(job)!=template:raise ValueError("UNKNOWN_BOUND_JOB")
    db.execute("begin immediate")
    try:
        old=row(db,job)
        if old:
            if old[0:2]!=(template,TEMPLATES[template]):raise ValueError("IDENTITY_CONFLICT")
            db.execute("commit");return False
        db.execute("insert into jobs values (?, ?, ?, 'PENDING', 0, 0)",(job,template,TEMPLATES[template]))
        event(db,job,"ENQUEUED","PENDING",0);db.execute("commit");return True
    except Exception:db.execute("rollback");raise
def status(db,job,subject,project):
    if subject!="synthetic-owner" or project!="DF-FR" or job not in JOBS:return {"status":"DENIED_NO_DATA"}
    r=row(db,job)
    if not r:return {"status":"UNKNOWN"}
    return {"template":r[0],"total":r[1],"status":r[2],"version":r[3],"committed":r[4]}
def command(db,job,action,key,expected_version,subject="synthetic-owner",project="DF-FR"):
    # Synthetic caller binding for local test only; no real identity/permission service.
    if subject!="synthetic-owner" or project!="DF-FR" or job not in JOBS or action not in {"PAUSE","RESUME","TERMINATE"}:
        return {"status":"DENIED_NO_CHANGE"}
    p=canon([job,action,expected_version,subject,project])
    db.execute("begin immediate")
    try:
        old=db.execute("select payload,outcome from commands where id=?",(key,)).fetchone()
        if old:
            out=json.loads(old[1]) if old[0]==p else {"status":"COMMAND_CONFLICT"}
            db.execute("commit");return out
        r=row(db,job)
        target=None
        if not r:out={"status":"UNKNOWN_NO_CHANGE"}
        elif expected_version!=r[3]:out={"status":"STALE_NO_CHANGE"}
        else:
            st=r[2]
            if action=="PAUSE" and st=="RUNNING":target="PAUSE_REQUESTED"
            if action=="RESUME" and st=="PAUSED":target="PENDING"
            if action=="TERMINATE" and st=="RUNNING":target="TERMINATE_REQUESTED"
            if action=="TERMINATE" and st in {"PENDING","PAUSED"}:target="TERMINATED"
            if target is not None:
                db.execute("update jobs set state=?,version=version+1 where id=?",(target,job))
                event(db,job,action,target,r[4])
                out={"status":"REQUEST_ACCEPTED","requested_state":target,"version":r[3]+1}
            else:out={"status":"STATE_NO_CHANGE"}
        db.execute("insert into commands values(?,?,?)",(key,p,canon(out)))
        db.execute("commit");return out
    except Exception:db.execute("rollback");raise
class Input:
    def __init__(self,template):
        self.template=template;self.z=None
        if template=="native-panel-audit":
            assert SHA(PANEL.read_bytes())==PIN
            self.z=zipfile.ZipFile(PANEL)
            self.names=sorted(n for n in self.z.namelist() if n.startswith("native-100-job-panel-private/") and n.endswith(".json"));assert len(self.names)==100
    def close(self):
        if self.z:self.z.close()
    def chunk(self,i):
        if self.template=="synthetic-checkpoint":
            b=bytes(((i*17+k*7)%256 for k in range(16384)));return {"sha":SHA(b),"bytes":len(b)}
        raw=self.z.read(self.names[i]);x=json.loads(raw);r=x["result"]
        assert x["status"]=="AUDITED" and r["dense_book_count"]==120804
        return {"sha":SHA(raw),"book":r["dense_book_count"],"orders":len(r["orders"]),"fills":len(r["fills"])}
def settle_request(db,job,r):
    states={"PAUSE_REQUESTED":"PAUSED","TERMINATE_REQUESTED":"TERMINATED"}
    target=states.get(r[2])
    if target:
        db.execute("update jobs set state=?,version=version+1 where id=?",(target,job))
        event(db,job,"CHECKPOINT_ACK",target,r[4]);return True
    return False
def worker(db,job,delay=.025,synthetic_fail_after=None):
    if synthetic_fail_after is not None and (job!="synthetic-crash" or not 1<=synthetic_fail_after<64):raise ValueError("FAILURE_TEST_SCOPE")
    db.execute("begin immediate")
    r=row(db,job)
    if not r or r[2]!="PENDING":db.execute("rollback");return False
    db.execute("update jobs set state='RUNNING',version=version+1 where id=?",(job,));event(db,job,"WORKER_STARTED","RUNNING",r[4]);db.execute("commit")
    source=None
    try:
        source=Input(r[0])
        while True:
            # No irreversible work outside a transaction; reading a file may be discarded.
            db.execute("begin immediate");r=row(db,job)
            if settle_request(db,job,r):db.execute("commit");return True
            assert r[2]=="RUNNING"
            i=r[4]
            if i==r[1]:
                db.execute("update jobs set state='COMPLETE',version=version+1 where id=?",(job,))
                event(db,job,"COMPLETE","COMPLETE",i);db.execute("commit");return True
            db.execute("commit")
            result=source.chunk(i)
            # Bounded deliberate delay solely to exercise running controls, not a throughput test.
            time.sleep(delay)
            db.execute("begin immediate");r=row(db,job)
            if settle_request(db,job,r):db.execute("commit");return True
            assert r[2]=="RUNNING" and r[4]==i
            db.execute("insert into outputs values(?,?,?)",(job,i,canon(result)))
            db.execute("update jobs set cursor=cursor+1 where id=?",(job,))
            db.execute("commit")
            if synthetic_fail_after is not None and i+1==synthetic_fail_after:os._exit(71)
    except Exception:
        if db.in_transaction:db.execute("rollback")
        db.execute("begin immediate");r=row(db,job)
        if r and r[2] in {"RUNNING","PAUSE_REQUESTED","TERMINATE_REQUESTED"}:
            db.execute("update jobs set state='FAILED',version=version+1 where id=?",(job,));event(db,job,"FAILED","FAILED",r[4])
        db.execute("commit");raise
    finally:
        if source is not None:source.close()
def reconcile_owned_exit(db,job,process):
    # Local supervisor must hold its own subprocess handle; this is not an Owner API.
    args=process.args
    current_db=db.execute("pragma database_list").fetchone()[2]
    if not isinstance(args,(list,tuple)) or len(args)<4 or Path(args[1]).resolve()!=Path(__file__).resolve() or Path(args[2]).resolve()!=Path(current_db).resolve() or args[3]!=job:return False
    code=process.poll()
    if code is None:return False
    db.execute("begin immediate")
    try:
        r=row(db,job)
        if not r or r[2] not in {"RUNNING","PAUSE_REQUESTED","TERMINATE_REQUESTED"}:
            db.execute("commit");return False
        db.execute("update jobs set state='UNKNOWN',version=version+1 where id=?",(job,))
        event(db,job,"WORKER_EXIT_WITHOUT_TERMINAL_ACK","UNKNOWN",r[4]);db.execute("commit");return True
    except Exception:db.execute("rollback");raise
def main():
    a=argparse.ArgumentParser();a.add_argument("db",type=Path);a.add_argument("job",choices=JOBS);a.add_argument("--synthetic-fail-after",type=int);args=a.parse_args()
    db=connect(args.db)
    try:worker(db,args.job,synthetic_fail_after=args.synthetic_fail_after)
    finally:db.close()
if __name__=="__main__":main()
