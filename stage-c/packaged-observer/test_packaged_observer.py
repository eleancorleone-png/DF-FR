"""Exercise new installed wrapper against completed artificial fixtures only."""
import argparse,base64,datetime,hashlib,importlib.metadata as md,json,pathlib,subprocess,zipfile
p=argparse.ArgumentParser()
p.add_argument("--workspace",required=True,type=pathlib.Path)
p.add_argument("--candidate",required=True,type=pathlib.Path)
p.add_argument("--wheel",required=True,type=pathlib.Path)
a=p.parse_args()
w=a.workspace.resolve();root=a.candidate.resolve()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
h=lambda b:hashlib.sha256(b).hexdigest()
normal=w/"stage-c-mock-20261227/c_mock_demo.sqlite"
unknown=w/"stage-c-mock-unknown-20261227/unknown-demo.sqlite"
bound=w/"stage-c-ledger-binding-20261227/bound-demo.sqlite"
effect=w/"stage-c-execution-effect-profile-20261227/effect-private.sqlite"
dbs=[normal,unknown,bound,effect];before={p.name:sha(p) for p in dbs}
assert before[effect.name]=="fea5aee7a6954ebe8b6ab123f0aebefb0a1b2698758e4505ae403c946ba2482d"
old=w/"stage-c-mock-package-20261227"
src=old/"package/src/df_fr_c"
newsrc=root/"package/src/df_fr_c"
old_pins={p.name:sha(p) for p in src.glob("*.py")}
assert len(old_pins)==7 and old_pins=={p.name:sha(p) for p in newsrc.glob("*.py")}
with zipfile.ZipFile(a.wheel) as z:
    names=set(z.namelist());record=next(n for n in names if n.endswith(".dist-info/RECORD"))
    import csv,io
    rows=list(csv.reader(io.StringIO(z.read(record).decode())))
    assert names=={row[0] for row in rows} and len(rows)==len(names)
    for path,digest,size in rows:
        if path==record:assert not digest and not size;continue
        b=z.read(path);assert int(size)==len(b) and digest=="sha256="+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).rstrip(b"=").decode()
    files={str(p.relative_to(root/"package/src")):sha(p) for p in newsrc.rglob("*.py")}
    assert all(h(z.read(n))==d for n,d in files.items())
    assert all(n in files or n.startswith("df_fr_c_mock-0.1.1.dist-info/") for n in names)
new=root/"venv/bin";oldbin=old/"venv/bin"
identity='''import importlib.metadata as m,json,pathlib,sys,hashlib
d=m.distribution("df-fr-c-mock");r=pathlib.Path(d.locate_file("df_fr_c"))
print(json.dumps({"version":d.version,"requires":d.requires or [],"venv":sys.prefix!=sys.base_prefix,"entry_points":sorted([e.name,e.value] for e in d.entry_points),"source_hashes":{str(p.relative_to(r.parent)):hashlib.sha256(p.read_bytes()).hexdigest() for p in r.rglob("*.py")}}))'''
calls=[]
def call(label,cmd,parse=True):
    r=subprocess.run([str(x) for x in cmd],capture_output=True,timeout=50)
    item={"case":label,"exit":r.returncode,"stdout_sha256":h(r.stdout),"stderr_present":bool(r.stderr)}
    if parse:item["result"]=json.loads(r.stdout)
    calls.append(item);return r,item.get("result")
r,idd=call("installed_identity",[new/"python","-I","-B","-c",identity]);assert r.returncode==0 and idd["version"]=="0.1.1" and idd["venv"] and not idd["requires"] and idd["source_hashes"]==files
assert idd["entry_points"]==[["df-fr-c","df_fr_c.effect_profile:main"],["df-fr-c-observe","df_fr_c.observation.entry:main"]]
oldh,_=call("old_help",[oldbin/"df-fr-c","--help"],False);newh,_=call("new_legacy_help",[new/"df-fr-c","--help"],False);assert oldh.returncode==newh.returncode==0 and oldh.stdout==newh.stdout
oldr,ov=call("old_effect_reconcile",[oldbin/"df-fr-c","reconcile",effect]);newr,nv=call("new_legacy_reconcile",[new/"df-fr-c","reconcile",effect]);assert oldr.returncode==newr.returncode==0 and oldr.stdout==newr.stdout
args=["--archive-root",w/"stage-c-observed-status-20261227/fixed-root","--fixed-execution",normal,"--fixed-unknown",unknown,"--bound-artificial-ledger",bound]
base=[new/"df-fr-c-observe",*args]
r,legacy=call("installed_three_partitions",base);assert r.returncode==0 and h(r.stdout)=="cb110ff4f1393ee59457cf16b2260dc6daf5efb4956d3545d12d44bcad822093"
opts=lambda db,pin:["--effect-db",db,"--effect-sha256",pin]
r,full=call("installed_four_partitions",base+opts(effect,before[effect.name]))
assert r.returncode==0 and all(full["partitions"][k]==legacy["partitions"][k] for k in legacy["partitions"])
sample=full["partitions"]["fixed_c0_effect"]
assert sample["status"]=="CONSISTENT_SCOPED" and sample["source_version"]=="0.1.0" and sample["source_fact_time"]==sample["execution_state"]==sample["source_currentness"]==sample["observer_process_alive"]=="UNKNOWN" and sample["execution_authorized"] is False
assert tuple(sample["observations"][k] for k in ("source_facts","ledger_events","posting_rows","cash_paper_ticks","holding_coupon_ticks","reserve_paper_ticks","fee_paper_ticks"))==(5,2,9,949,2,0,1)
absent=root/"absent-effect.sqlite";assert not absent.exists()
for label,db,pin in [("missing_effect",absent,before[effect.name]),("wrong_effect_pin",effect,"0"*64),("wrong_effect_app",bound,before[bound.name])]:
    rr,v=call(label,base+opts(db,pin));e=v["partitions"]["fixed_c0_effect"];assert rr.returncode==2 and e["status"]=="HOLD" and "observations" not in e
assert not absent.exists()
bad,_=call("explicit_interpreter_option_refused",base+["--effect-python",new/"python"],False);assert bad.returncode==2
clock='''import datetime,json,sys
from df_fr_c.observation.observe_c0 import read_side
x=json.loads(sys.argv[1]); t=datetime.datetime.fromisoformat(x["observer_read_at"])
print(json.dumps([read_side(x,t+datetime.timedelta(seconds=61)),read_side(x,t-datetime.timedelta(seconds=1)),read_side(x,t)]))'''
rr,v=call("installed_read_side_clock",[new/"python","-I","-B","-c",clock,json.dumps(sample)])
assert rr.returncode==0 and [x["status"] for x in v]==["HOLD","HOLD","CONSISTENT_SCOPED"] and all("observations" not in x for x in v[:2])
after={p.name:sha(p) for p in dbs};assert before==after and old_pins=={p.name:sha(p) for p in src.glob("*.py")}
print(json.dumps({"status":"PASS_SCOPED_PACKAGED_C0_OBSERVER","wheel_sha256":sha(a.wheel),"wheel_bytes":a.wheel.stat().st_size,"unchanged_kernel_hashes":old_pins,"packaged_source_hashes":files,"calls":calls,"db_hashes_before":before,"db_hashes_after":after,"missing_db_created":False,"new_lifecycle_runs":0,"real_orders":0,"real_funds":False,"external_dispatches":0},indent=2,sort_keys=True))
