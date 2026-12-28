"""R17 US dual-source integration wrapper. No network. Actual scoring requires separate root release."""
import argparse,hashlib,importlib.util,json,os,stat,sys
from fractions import Fraction as F
from pathlib import Path
sys.dont_write_bytecode=True
ENGINE_SHA="5721b28e2fe369fe6ca16816bbbeef437738bee8d3c020fbb71423aa9ecaba99"
PARSER_SHA="04a6f6b9a8d91767f21531622e499e667268d86d991b1dc6edf268479987b7de"
STOCK_SHA="127c772f0fea8763391dbf2c1c7d3ecd3a07ca2b23f81ab47af58b529e2b5647"
CPI_SHA="7dcdcd53d05d3b24f6a1fb348480969bff29dcca7d24cf0823785ee33be1e925"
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
def assemble(returns,cpi_means):
    need(set(returns)==set(range(1971,2021)) and set(cpi_means)==set(range(1967,2019)),"ASSEMBLY_CLOCK")
    need(all(type(v) in (F,int) and v>0 for v in cpi_means.values()),"CPI_MEAN_TYPE")
    rows={}
    for y in range(1968,2019):
        rows[y]={"inflation_simple":F(cpi_means[y])/F(cpi_means[y-1])-1}
    for y,pair in returns.items():
        need(isinstance(pair,(tuple,list)) and len(pair)==2,"RETURN_PAIR")
        rows.setdefault(y,{}).update({"stockTR":F(pair[0]),"bondTR":F(pair[1])})
    return rows
def check():
    # Pure artificial annual means and return contracts; no source file or engine execution.
    rs={y:(F(1,10),F(1,20)) for y in range(1971,2021)}
    cp={y:F(100+y-1967) for y in range(1967,2019)}
    data=assemble(rs,cp)
    assert set(data)==set(range(1968,2021))
    assert data[1968]["inflation_simple"]==F(1,100)
    assert data[1969]["inflation_simple"]==F(1,101)
    assert data[1971]["stockTR"]==F(1,10) and data[2020]["bondTR"]==F(1,20)
    assert not ("inflation_simple" in data[2019] or "stockTR" in data[1970])
    try:assemble(rs,{k:v for k,v in cp.items() if k!=1967})
    except ValueError:pass
    else:raise AssertionError("CLOCK_NOT_REFUSED")
    print(json.dumps({"status":"PASS_SYNTHETIC_INTEGRATION","checks":6,"actual_data_reads":0,"source_gets":0,"scientific_score_runs":0},sort_keys=True))
def private_input(p,pin,size):
    need(p.is_file() and not p.is_symlink() and stat.S_IMODE(p.stat().st_mode)==0o600,"PRIVATE_INPUT")
    raw=p.read_bytes();need(len(raw)==size and sha(raw)==pin,"SOURCE_PIN")
def main(a):
    os.umask(0o077)
    need(a.out.is_dir() and not a.out.is_symlink() and stat.S_IMODE(a.out.stat().st_mode)==0o700 and not any(a.out.iterdir()),"FRESH_PRIVATE_OUT")
    need(os.geteuid()!=0,"ORDINARY_USER")
    private_input(a.stock,STOCK_SHA,656121);private_input(a.cpi,CPI_SHA,11683)
    parser=module_at(a.parser,PARSER_SHA,"r17_pinned_parser")
    engine=module_at(Path(__file__).with_name("r17.py"),ENGINE_SHA,"r17_pinned_engine")
    data=assemble(parser.returns(a.stock),parser.annual_cpi(a.cpi))
    result=engine.compute(data)
    private_input(a.stock,STOCK_SHA,656121);private_input(a.cpi,CPI_SHA,11683)
    result["source_pins"]={"stock":STOCK_SHA,"cpi":CPI_SHA,"parser":PARSER_SHA,"engine":ENGINE_SHA}
    result["actual_scoring_runs"]=1
    result["source_gets"]=0
    raw=canonical(result)
    with (a.out/"aggregate.json").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
    need((a.out/"aggregate.json").read_bytes()==raw,"AGGREGATE_READBACK")
    print(json.dumps({"status":result["status"],"aggregate_sha256":sha(raw),"aggregate_bytes":len(raw),"scientific_score_runs":1,"source_gets":0},sort_keys=True))
    return 2 if result["status"].startswith("HOLD") else 0
if __name__=="__main__":
    p=argparse.ArgumentParser(allow_abbrev=False)
    g=p.add_mutually_exclusive_group(required=True);g.add_argument("--controls",action="store_true");g.add_argument("--execute-approved-local",action="store_true")
    for k in ("stock","cpi","parser","out"):p.add_argument("--"+k,type=Path)
    a=p.parse_args()
    try:
        if a.controls:
            need(not any((a.stock,a.cpi,a.parser,a.out)),"CONTROL_NO_INPUT");check()
        else:
            need(all((a.stock,a.cpi,a.parser,a.out)),"ACTUAL_ARGUMENTS");sys.exit(main(a))
    except Exception as e:
        # Input errors never emit values, exception messages, paths or stack traces.
        print(json.dumps({"status":"HOLD_SOURCE_OR_INTEGRATION","error_type":type(e).__name__,"source_gets":0},sort_keys=True));sys.exit(2)
