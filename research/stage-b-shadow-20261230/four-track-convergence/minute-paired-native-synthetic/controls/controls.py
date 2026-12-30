"""Isolated actual-disk synthetic integration and rejection controls."""
import sys,os,json,sqlite3,math,copy,hashlib
from pathlib import Path
from decimal import Decimal
R=Path(__file__).resolve().parent
UP=Path.home()/"df-fr-online-durable-20261230-private"
sys.path.insert(0,str(UP))
import checkpoint as cp
import paired as p
def yes(v):
    global checks
    assert v
    checks+=1
def rejects(fn,msg):
    try: fn()
    except ValueError as e: yes(msg in str(e))
    else: raise AssertionError("not refused:"+msg)
checks=0
b=cp.bundle();binding,rows=cp.fixture(b);step=p.step_loader(UP/"economic.txt")
scope={"source":"SYNTHETIC_V3_FIXED_SOURCE","session":"SYNTHETIC_SESSION", "cadence_seconds":86400,"product":"SYNTHETIC_SPOT_LONG_CASH","evidence":"SYNTHETIC_ONLY"}
s=p.new(scope,b[3].COST,1,3031);owner=None;prev=None;locks={}
dbpath=R/"paired-synthetic.sqlite"
assert not dbpath.exists()
q=sqlite3.connect(dbpath)
q.execute("PRAGMA journal_mode=WAL");q.execute("PRAGMA synchronous=FULL")
q.execute("create table checkpoint (step integer primary key, body text not null)")
q.commit()
for k in range(19):
    owner,rec=cp.advance(b,k,prev,owner)
    op=rec["operation"]
    if "settlement" in op:
        sf=op["settlement"];i=sf["origin_index"];a,z=rows[i+1],rows[i+2]
        d=locks[i];o={"scope":scope,"origin":i,"lock_id":sf["lock_id"],"start":sf["reference_start"],"end":sf["reference_end"],
        "start_receive_mono_ns":a["received_mono_ns"],"end_receive_mono_ns":z["received_mono_ns"],"mature_mono_ns":sf["mature_mono_ns"],
        "movement":float(Decimal(z["ohlc"][3])/Decimal(a["ohlc"][3])-1),"adaptive_net":sf["net"],"adaptive_turn":sf["turn"],"fee":s["fee"],"cap":s["cap"]}
        if k==2:
            for field,value,msg in [("lock_id","f"*64,"OUTCOME_BIND"),("start_receive_mono_ns",d["commit_mono_ns"],"OUTCOME_CLOCK"),("fee",.123,"OUTCOME_SCOPE_COST_RISK"),("adaptive_net",sf["net"]+.01,"ADAPTIVE_PARITY"),("origin",i-1,"SETTLE_SEQUENCE")]:
                bad=copy.deepcopy(o);bad[field]=value;rejects(lambda:p.settle(s,bad,step),msg)
        s,r=p.settle(s,o,step)
        yes(r["arms"]["cash"]["net"]==0.)
        yes(math.isclose(r["arms"]["adaptive"]["net"],sf["net"],abs_tol=1e-12))
        yes(r["arms"]["adaptive"]["turn"]==sf["turn"])
        yes(math.isclose(r["arms"]["static"]["net"],step([1.,0.],[0.,1.] if k==2 else [1.,0.],[o["movement"],0.],o["fee"],first=False)[0],abs_tol=1e-12))
        rejects(lambda:p.settle(s,o,step),"SETTLE_SEQUENCE")
    if "decision" in op:
        u=op["decision"]["lock"];i=u["origin_index"]
        yes(cp.dig({k:v for k,v in u.items() if k!="id"})==u["id"])
        d={"scope":scope,"origin":i,"lock_id":u["id"],"commit_mono_ns":u["commit_mono_ns"],"target":u["target"],"plans":{cid:v["signal"] for cid,v in u["plans"].items()},"fee":s["fee"],"cap":s["cap"]}
        s,a=p.lock(s,d);locks[i]=d
        yes(a["lock_id"]==u["id"] and a["targets"]["adaptive"]==int(u["target"]))
        rejects(lambda:p.lock(s,d),"LOCK_SEQUENCE")
    body=p.canon(s).decode()
    # Simulate transaction abort before the fixture checkpoint is committed.
    if k==10:
        q.execute("insert into checkpoint values (?,?)",(k,body));q.rollback()
        yes(q.execute("select count(*) from checkpoint where step=?",(k,)).fetchone()==(0,))
    q.execute("insert into checkpoint values (?,?)",(k,body));q.commit();q.close()
    q=sqlite3.connect(dbpath);saved=q.execute("select body from checkpoint where step=?",(k,)).fetchone()[0]
    yes(p.canon(json.loads(saved))==body.encode());s=json.loads(saved);prev=rec
yes(q.execute("pragma integrity_check").fetchone()==("ok",))
yes(q.execute("select count(*) from checkpoint").fetchone()==(19,));q.close()
rep=p.report(s);yes(rep["closed_decisions"]==17 and rep["pending"]==0)
yes(rep["all_arm_paired_prefix"]+rep["unpaired_tail"]==17)
# Independent missing-vs-zero control: first fixed candidate unavailable later means
# pair prefix ends; known cash remains zero, full adaptive history continues.
z=p.new(scope,.0025,.25,44)
for i in range(3):
    cid="1"*64;did="2"*64
    d={"scope":scope,"origin":i,"lock_id":p.digest(i),"commit_mono_ns":i+1,"target":False,
       "plans":{cid:True if i!=1 else None,did:False},"fee":.0025,"cap":.25}
    z,pl=p.lock(z,d)
    o={"scope":scope,"origin":i,"lock_id":d["lock_id"],"start":i+1,"end":i+2,
       "start_receive_mono_ns":i+101,"end_receive_mono_ns":i+102,"mature_mono_ns":i+103,
       "movement":.02,"adaptive_turn":0.,"adaptive_net":0.,"fee":.0025,"cap":.25}
    z,r=p.settle(z,o,step)
    yes(r["arms"]["cash"]["net"]==0.)
    if i>=1:yes(r["arms"]["fixed"] is None)
rr=p.report(z);yes(rr["all_arm_paired_prefix"]==1 and rr["unpaired_tail"]==2)
yes(z["arms"]["adaptive"]["count"]==3 and z["arms"]["fixed"]["count"]==1)
# Verify split actual-write path; empty plans are legitimate, fixed unknown.
z=p.new(scope,.0025,1.,44);cid="1"*64
for i in range(3):
    d={"scope":scope,"origin":i,"lock_id":p.digest(i),"target":False,"plans":{} if i==0 else {cid:True},"fee":.0025,"cap":1.}
    z,pl=p.prepare_lock(z,d);yes(pl["commit_mono_ns"] is None and pl["first_next_receive_mono_ns"] is None)
    o={"scope":scope,"origin":i,"lock_id":d["lock_id"],"start":i+1,"end":i+2,"start_receive_mono_ns":i*100+20,"end_receive_mono_ns":i*100+30,"mature_mono_ns":i*100+40,"movement":.02,"adaptive_turn":0.,"adaptive_net":0.,"fee":.0025,"cap":1.}
    rejects(lambda:p.settle(z,o,step),"OUTCOME_CLOCK")
    rejects(lambda:p.witness_lock(z,i,d["lock_id"],o["start_receive_mono_ns"],o["start_receive_mono_ns"]),"WITNESS_CLOCK")
    rejects(lambda:p.witness_lock(z,i,"f"*64,i*100+10,o["start_receive_mono_ns"]),"WITNESS_BIND")
    z,w=p.witness_lock(z,i,d["lock_id"],i*100+10,o["start_receive_mono_ns"])
    rejects(lambda:p.witness_lock(z,i,d["lock_id"],i*100+10,o["start_receive_mono_ns"]),"WITNESS_BIND")
    bad={**o,"start_receive_mono_ns":o["start_receive_mono_ns"]+1};rejects(lambda:p.settle(z,bad,step),"OUTCOME_CLOCK")
    z,row=p.settle(z,o,step);yes(row["arms"]["fixed"] is None)
r=p.report(z);yes(r["all_arm_paired_prefix"]==0 and r["pairwise"]["cash"]["paired_prefix"]==3 and r["pairwise"]["fixed"]["paired_prefix"]==0)
yes(r["pairwise"]["static"]["paired_prefix"]==3 and r["pairwise"]["random"]["paired_prefix"]==3)
yes("pairs" not in z and all("returns" not in a for a in z["arms"].values()))
# Private synthetic reports local, narrow technical counters only.
with (R/"synthetic-report.private.json").open("x") as f:
    json.dump(rep,f,sort_keys=True,allow_nan=False);f.flush();os.fsync(f.fileno())
out={**p.technical(s),"checks":checks,"synthetic_db_checkpoints":19,"fixture_only":True,"restart_roundtrips":19,"transaction_abort_control":True}
with (R/"technical.json").open("x") as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())
print(json.dumps(out,sort_keys=True))
