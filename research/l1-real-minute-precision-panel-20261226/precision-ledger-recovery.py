"""Local owned-workspace crash-recovery experiment on actual virtual proxy ledgers.
No external target, actual order, network, privileged operation or production change.
"""
import importlib.util,sys,json,hashlib,gzip,os,time
from pathlib import Path
from multiprocessing import get_context
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("precise",P/"precise-minute-parallel.py")
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);sys.modules["precise"]=p
root=P/"precise-recovery-private"
TASKS={"precommit":(0,0),"postcommit":(250,1),"unaffected":(500,0)}
def name(task):return f"candidate-{task[0]:04d}-fee-{task[1]}"
def receipt(folder,record):
    f=folder/"receipt.json"
    data=json.dumps(record,sort_keys=True,separators=(",",":")).encode()
    if f.exists():
        assert f.read_bytes()==data
        return False
    with f.open("xb") as h:h.write(data);h.flush();os.fsync(h.fileno())
    return True
def child(kind,folder):
    task=TASKS[kind]
    if kind=="precommit":
        # Child-local failpoint: worker wrote a complete temp trace and checked it,
        # but crashes before its final atomic file publication.
        p.os.replace=lambda source,destination:os._exit(72)
    r=p.worker((*task,str(folder)))
    if kind=="postcommit":os._exit(71) # final ledger durable file exists, no parent receipt
    receipt(folder,dict(status="COMPLETE",task_id=r["task_id"],ledger_sha256=r["ledger_sha256"],events=r["events"]))
def verify(path,expected):
    dig=hashlib.sha256();count=0
    with gzip.open(path,"rb") as f:
        for line in f:dig.update(line);count+=1
    assert count==129870 and dig.hexdigest()==expected
    return count
def recover_pre(folder,expected):
    base=folder/(name(TASKS["precommit"])+".ndjson.gz")
    tmp=Path(str(base)+".tmp");abandoned=folder/"uncommitted-original.ndjson.gz"
    assert not base.exists() and tmp.exists() and not (folder/"receipt.json").exists()
    verify(tmp,expected)
    os.replace(tmp,abandoned) # retain failed/uncommitted evidence, not overwritten
    r=p.worker((*TASKS["precommit"],str(folder)))
    assert r["ledger_sha256"]==expected
    rec=dict(status="RECOVERED_PRECOMMIT",task_id=r["task_id"],ledger_sha256=expected,events=verify(base,expected))
    assert receipt(folder,rec) and not receipt(folder,rec)
    assert abandoned.exists()
    return rec
def recover_post(folder,expected):
    f=folder/(name(TASKS["postcommit"])+".ndjson.gz")
    assert f.exists() and not Path(str(f)+".tmp").exists()
    rec=dict(status="RECOVERED_POSTCOMMIT_ACK_LOSS",task_id=name(TASKS["postcommit"]),ledger_sha256=expected,events=verify(f,expected))
    first=receipt(folder,rec);second=receipt(folder,rec)
    return first,second
def main():
    root.mkdir(mode=0o700,exist_ok=False)
    old=json.loads((P/"precise-minute-panel-private/w1-receipt.json").read_text())
    expected={r["task_id"]:r["ledger_sha256"] for r in old["tasks"]}
    p.GLOBAL["data"]=p.load()
    ctx=get_context("fork");procs={}
    for kind in TASKS:
        folder=root/kind;folder.mkdir(mode=0o700)
        proc=ctx.Process(target=child,args=(kind,folder));proc.start();procs[kind]=proc
    for proc in procs.values():proc.join(120)
    codes={k:v.exitcode for k,v in procs.items()}
    assert codes=={"precommit":72,"postcommit":71,"unaffected":0}
    assert not (root/"postcommit"/"receipt.json").exists()
    pre=recover_pre(root/"precommit",expected[name(TASKS["precommit"])])
    first,second=recover_post(root/"postcommit",expected[name(TASKS["postcommit"])]);assert first and not second
    normal=root/"unaffected";f=normal/(name(TASKS["unaffected"])+".ndjson.gz")
    assert json.loads((normal/"receipt.json").read_text())["status"]=="COMPLETE"
    verify(f,expected[name(TASKS["unaffected"])])
    assert len(list(root.glob("*/receipt.json")))==3
    print(json.dumps(dict(status="L1_ACTUAL_LEDGER_CRASH_RECOVERY",exit_codes=codes,precommit_recovery="ONE_REEXECUTION_AND_ONE_RECEIPT",postcommit_recovery="NO_REEXECUTION_ONE_RECEIPT",repeat_recovery_no_new_receipts=True,unaffected_sibling_complete=True,committed_ledger_files=3,events_per_ledger=129870,exact_known_reference_digests=3,uncommitted_original_retained=True,real_orders=0,raw_rows_public=0,scope="Injected local process crash at publication/ack boundaries on previously fixed virtual proxy workload; not full queue implementation, power-loss proof or formal M8."),sort_keys=True,indent=2))
if __name__=="__main__":main()
