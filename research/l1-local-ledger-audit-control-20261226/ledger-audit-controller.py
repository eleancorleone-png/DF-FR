"""Local bounded ledger verification controller over existing 100-task receipts.
No arbitrary commands, network service, trading, or external controls."""
import json,sqlite3,hashlib,gzip
from pathlib import Path
P=Path(__file__).resolve().parent
R=P/"precise-hundred-private"
class Controller:
    def __init__(self,path):
        summary=json.loads((R/"summary.json").read_text());raw=(R/"receipts.jsonl").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==summary["private_receipts_sha256"]
        self.known={x["task_id"]:x for x in map(json.loads,raw.splitlines()) if x["status"]=="COMPLETE"}
        assert len(self.known)==100
        self.db=sqlite3.connect(path,timeout=5,isolation_level=None)
        self.db.execute("pragma synchronous=FULL")
        self.db.execute("create table if not exists job(id text primary key, ledger_task text not null, status text not null, result_sha text, checked_events integer)")
    def enqueue(self,id,task):
        if task not in self.known or id not in ("local-audit-0","local-audit-1"):raise ValueError("UNKNOWN_TEST_JOB_OR_TASK")
        self.db.execute("begin immediate")
        try:
            old=self.db.execute("select ledger_task,status from job where id=?",(id,)).fetchone()
            if old:
                if old[0]!=task:raise ValueError("JOB_CONFLICT")
                new=False
            else:self.db.execute("insert into job values (?,?,'PENDING',null,null)",(id,task));new=True
            self.db.execute("commit");return new
        except Exception:self.db.execute("rollback");raise
    def cancel(self,id):
        # Pending cancellation only, not pretend interruption of running worker.
        return self.db.execute("update job set status='CANCELLED' where id=? and status='PENDING'",(id,)).rowcount==1
    def run(self,id):
        self.db.execute("begin immediate")
        row=self.db.execute("select ledger_task,status from job where id=?",(id,)).fetchone()
        if not row or row[1]!="PENDING":self.db.execute("rollback");return False
        self.db.execute("update job set status='RUNNING' where id=? and status='PENDING'",(id,));self.db.execute("commit")
        task=row[0];expected=self.known[task];f=R/(task+".ndjson.gz")
        try:
            dig=hashlib.sha256();count=0
            with gzip.open(f,"rb") as h:
                for line in h:dig.update(line);count+=1
            digest=dig.hexdigest();assert count==expected["events"] and digest==expected["ledger_sha256"]
            assert self.db.execute("update job set status='COMPLETE',result_sha=?,checked_events=? where id=? and status='RUNNING'",(digest,count,id)).rowcount==1
        except Exception:
            self.db.execute("update job set status='FAILED' where id=? and status='RUNNING'",(id,));raise
        return True
    def status(self):return self.db.execute("select id,ledger_task,status,result_sha,checked_events from job order by id").fetchall()
    def close(self):self.db.close()
def main():
    out=P/"ledger-audit-control-private.sqlite";assert not out.exists()
    c=Controller(out);a,b=sorted(c.known)[:2]
    assert c.enqueue("local-audit-0",a) and not c.enqueue("local-audit-0",a)
    assert c.enqueue("local-audit-1",b)
    controls=0
    try:c.enqueue("local-audit-0",b)
    except ValueError:controls+=1
    else:raise AssertionError("changed identity accepted")
    try:c.enqueue("local-audit-1","unknown-task")
    except ValueError:controls+=1
    else:raise AssertionError("unknown task accepted")
    assert c.cancel("local-audit-1") and not c.cancel("local-audit-1")
    assert not c.run("local-audit-1")
    assert c.run("local-audit-0") and not c.run("local-audit-0") and not c.cancel("local-audit-0")
    before=c.status();c.close()
    c=Controller(out);assert c.status()==before and not c.run("local-audit-0") and not c.run("local-audit-1")
    after=c.status();c.close();assert before==after and after[0][2]=="COMPLETE" and after[1][2]=="CANCELLED"
    print(json.dumps(dict(status="L1_LOCAL_ACTUAL_RESEARCH_JOB_CONTROL",actual_audit_job_complete=1,actual_checked_events=after[0][4],pending_job_cancelled=1,unknown_or_conflict_rejected=controls,reopen_state_exact=True,duplicate_job_execution=0,external_control=False,real_orders=0,raw_rows_public=0,scope="Local controller executes actual existing-ledger SHA/row check, pending cancellation, no arbitrary commands or remote service. Not complete M11 UI authorization, running cancellation, or formal product acceptance."),sort_keys=True,indent=2))
if __name__=="__main__":main()
