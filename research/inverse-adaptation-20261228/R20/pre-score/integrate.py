"""R20 private one-run integration; fixed hashes, aggregate only, no network."""
import argparse,hashlib,importlib.util,json,os,stat,sys
from fractions import Fraction as F
from pathlib import Path
sys.dont_write_bytecode=True
ENGINE_SHA="1e8960c2d489bef6daf54cfed91c687d39989b89180ea0ccf31410411319a033"
PARSER_SHA="9e4b9aec5fe85d23a47076d2d8ffe098f1c57c7f1c2632fb9a99b28ea4bb2d52"
SOURCE_SHA="127c772f0fea8763391dbf2c1c7d3ecd3a07ca2b23f81ab47af58b529e2b5647"
def need(v,k):
    if not v:raise ValueError(k)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(o):return (json.dumps(o,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def module_at(path,pin,name):
    need(path.is_file() and not path.is_symlink() and sha(path.read_bytes())==pin,"MODULE_PIN")
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    need(sha(path.read_bytes())==pin,"MODULE_CHANGED")
    return mod
def assemble(returns):
    need(type(returns) is dict and set(returns)==set(range(1975,2026)) and all(type(y) is int for y in returns),"ASSEMBLY_CLOCK")
    rows={}
    for y,r in returns.items():
        need(type(r) in (list,tuple) and len(r)==3 and all(x is not None and type(x) is not bool for x in r),"THREE_RETURN_FIELDS")
        z=tuple(F(x) for x in r);need(all(x>=-1 for x in z),"RETURN_DOMAIN")
        rows[y]=z
    return rows
def check():
    rows={y:(F(1,10),F(1,20),F(-1,25)) for y in range(1975,2026)}
    v=assemble(rows)
    assert len(v)==51 and set(v)==set(range(1975,2026))
    assert all(x==(F(1,10),F(1,20),F(-1,25)) for x in v.values())
    try:assemble({k:v for k,v in rows.items() if k!=1975})
    except ValueError:pass
    else:raise AssertionError("CLOCK_NOT_REFUSED")
    rows[1980]=(F(1),F(1))
    try:assemble(rows)
    except ValueError:pass
    else:raise AssertionError("SHAPE_NOT_REFUSED")
    print(json.dumps({"status":"PASS_SYNTHETIC_INTEGRATION","checks":4,"actual_data_reads":0,"source_gets":0,"scientific_score_runs":0},sort_keys=True))
def private_input(path):
    need(path.is_file() and not path.is_symlink() and stat.S_IMODE(path.stat().st_mode)==0o600,"PRIVATE_INPUT")
    b=path.read_bytes();need(len(b)==656121 and sha(b)==SOURCE_SHA,"SOURCE_PIN")
def main(a):
    os.umask(0o077)
    need(a.out.is_dir() and not a.out.is_symlink() and stat.S_IMODE(a.out.stat().st_mode)==0o700 and not any(a.out.iterdir()),"FRESH_PRIVATE_OUT")
    need(os.geteuid()!=0,"ORDINARY_USER")
    private_input(a.source)
    parser=module_at(a.parser,PARSER_SHA,"r20_pinned_parser")
    engine=module_at(Path(__file__).with_name("r20.py"),ENGINE_SHA,"r20_pinned_engine")
    rows=assemble(parser.returns(a.source))
    result=engine.compute(rows)
    private_input(a.source)
    result["source_pins"]={"source":SOURCE_SHA,"parser":PARSER_SHA,"engine":ENGINE_SHA}
    result["actual_scoring_runs"]=1;result["source_gets"]=0
    raw=canonical(result)
    with (a.out/"aggregate.json").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
    need((a.out/"aggregate.json").read_bytes()==raw,"AGGREGATE_READBACK")
    print(json.dumps({"status":result["status"],"aggregate_sha256":sha(raw),"aggregate_bytes":len(raw),"scientific_score_runs":1,"source_gets":0},sort_keys=True))
    return 2 if result["status"].startswith("HOLD") else 0
if __name__=="__main__":
    p=argparse.ArgumentParser(allow_abbrev=False)
    g=p.add_mutually_exclusive_group(required=True);g.add_argument("--controls",action="store_true");g.add_argument("--execute-approved-local",action="store_true")
    for k in ("source","parser","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    try:
        if a.controls:
            need(not any((a.source,a.parser,a.out)),"CONTROL_NO_INPUT");check()
        else:
            need(all((a.source,a.parser,a.out)),"ACTUAL_ARGUMENTS");sys.exit(main(a))
    except Exception as e:
        print(json.dumps({"status":"HOLD_SOURCE_OR_INTEGRATION","error_type":type(e).__name__,"source_gets":0},sort_keys=True));sys.exit(2)
