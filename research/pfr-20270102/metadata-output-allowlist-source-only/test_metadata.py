"""Synthetic-only regression. No source discovery or actual data."""
from pathlib import Path
import hashlib,json,sqlite3,subprocess,sys,tempfile
import metadata as m

loc=m.HERE/"synthetic"
loc.mkdir(exist_ok=True,mode=0o700)
private="SYNTHETIC_SECRET_RAW_12345"
checks=0
def check(x):
    global checks
    assert x
    checks+=1
def run(kind,path,scope="synthetic"):
    p=subprocess.run([sys.executable,str(m.HERE/"metadata.py"),kind,scope,str(path)],capture_output=True,text=True,timeout=4)
    check(private not in p.stdout+p.stderr)
    check(not p.stderr)
    result=json.loads(p.stdout)
    check(result["raw_market_values_output"]==result["economic_values_output"]==0)
    check(p.returncode==(0 if result["status"]=="OK_METADATA_ONLY" else 78))
    return result
with tempfile.TemporaryDirectory(dir=loc) as directory:
    d=Path(directory)
    p=d/"fixture.sqlite"
    with sqlite3.connect(p) as c:
        c.executescript("""CREATE TABLE observations(witness_mono INTEGER,received_mono INTEGER,payload BLOB);
        CREATE TABLE sessions(state TEXT,secret BLOB);
        CREATE TABLE segments(state TEXT,consumer_state BLOB);
        CREATE TABLE quality(name TEXT,n);
        """)
        for row in [(3,2),(None,5),(3,5)]: c.execute("INSERT INTO observations VALUES(?,?,?)",(*row,private.encode()))
        for table in ("sessions","segments"):
            for s in m.STATES: c.execute("INSERT INTO "+table+" VALUES(?,?)",(s,private.encode()))
        for k in m.QUALITY: c.execute("INSERT INTO quality VALUES(?,?)",(k,0))
    digest=hashlib.sha256(p.read_bytes()).hexdigest()
    result=run("db",p)
    check(result["status"]=="OK_METADATA_ONLY")
    check(result["observations"]==3 and result["witnesses"]==2 and result["ordered_witnesses"]==1)
    check(result["segments"]==result["sessions"]==dict.fromkeys(m.STATES,1))
    check(result["quality"]==dict.fromkeys(m.QUALITY,0))
    check(hashlib.sha256(p.read_bytes()).hexdigest()==digest)
    def mutate(sql,args=()):
        with sqlite3.connect(p) as c:c.execute(sql,args)
    # Test unknown enum, invalid counter, extra quality key, duplicate key.
    mutate("UPDATE segments SET state=? WHERE state='ACTIVE'",(private,))
    check(run("db",p)==m.HOLD)
    mutate("UPDATE segments SET state='ACTIVE' WHERE state=?",(private,))
    mutate("UPDATE quality SET n=? WHERE name='duplicate'",(private.encode(),))
    check(run("db",p)==m.HOLD)
    mutate("UPDATE quality SET n=0 WHERE name='duplicate'")
    mutate("INSERT INTO quality VALUES(?,0)",(private,))
    check(run("db",p)==m.HOLD)
    mutate("DELETE FROM quality WHERE name=?",(private,))
    mutate("INSERT INTO quality VALUES('duplicate',0)")
    check(run("db",p)==m.HOLD)
    mutate("DELETE FROM quality WHERE rowid=(SELECT max(rowid) FROM quality)")
    check(run("db",p)["status"]=="OK_METADATA_ONLY")
    c=sqlite3.connect(p)
    c.execute("BEGIN EXCLUSIVE")
    try:check(run("db",p)==m.HOLD)
    finally:c.close()
    check(run("db",p,scope="not-a-scope")==m.HOLD)
    link=d/"link.sqlite";link.symlink_to(p)
    check(run("db",link)==m.HOLD)
    term=d/"terminal.json"
    def terminal(**extra):
        t={"attempt_count":1,"verified_101":True,"category":"TRANSPORT_TIMEOUT","would_exit":75,
           "consumer_state":private,"events":[private]}
        t.update(extra)
        term.write_text(json.dumps(t))
        return run("terminal",term)
    check(terminal()["status"]=="OK_METADATA_ONLY")
    check(terminal(category=private)==m.HOLD)
    check(terminal(verified_101=private)==m.HOLD)
    check(terminal(attempt_count=True)==m.HOLD)
    check(terminal(would_exit=99)==m.HOLD)
    check(terminal(category={"secret":private})==m.HOLD)
    term.write_text('{"category":"TRANSPORT_TIMEOUT","category":"'+private+'","attempt_count":1,"verified_101":true}')
    check(run("terminal",term)==m.HOLD)
    # Authorizer independently blocks consumer_state access even in a bad query.
    with sqlite3.connect(p) as c:
        c.set_authorizer(m.authorizer)
        try: c.execute("SELECT consumer_state FROM segments")
        except sqlite3.DatabaseError: check(True)
        else: check(False)
        try: c.execute("SELECT state FROM segments GROUP BY consumer_state")
        except sqlite3.DatabaseError: check(True)
        else: check(False)
print(json.dumps({"checks":checks,"fixture":"synthetic_only","actual_db_reads":0,"actual_network":0,"status":"PASS"}))

