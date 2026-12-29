"""Focused D/P R3 format-only controls, no source values."""
import hashlib,io,json,types,zipfile
from pathlib import Path
R2="650988952f890f18ad68b7a384dbe440f0ac27fe4a3e1763be21efaa3b46e820"
R3="e7edc55e16f53fcae7cfbf8626c6f7f68d4d8e521b3c930389ec69e4642de938"
ACTUAL_HEADER=["","<= 0","Lo 30","Med 40","Hi 30","Lo 20","Qnt 2","Qnt 3","Qnt 4","Hi 20","Lo 10","Dec 2","Dec 3","Dec 4","Dec 5","Dec 6","Dec 7","Dec 8","Dec 9","Hi 10"]
def run(r2,r3):
    sha=lambda x:hashlib.sha256(x).hexdigest()
    assert sha(r2)==R2 and sha(r3)==R3
    checks=[]
    def ck(k,v):
        assert v,k
        checks.append(k)
    restored=r3.replace(b'if left=="Value Weight Returns -- Monthly":found=True',b'if norm(left)=="averagevalueweightedreturnsmonthly":found=True').replace(b'"section":"Value Weight Returns -- Monthly"',b'"section":"Average Value Weighted Returns -- Monthly"')
    ck("reverse_exact_original_r2",restored==r2)
    t=types.ModuleType("r3");exec(compile(r3,"trial-r3.py","exec"),t.__dict__)
    ck("actual_metadata_unique_columns",t.columns(ACTUAL_HEADER)==[1,5,6,7,8,9])
    oldpath,oldsize=t.Path,t.ZIP_BYTES
    def fixture(title):
        b=io.BytesIO()
        fake=",".join(["1"]*19)
        with zipfile.ZipFile(b,"w") as z:z.writestr("fixture.csv",title+"\n"+",".join(ACTUAL_HEADER)+"\n195201,"+fake+"\n202412,"+fake+"\n")
        return b.getvalue()
    def parse(title):
        b=fixture(title);t.Path=lambda _:types.SimpleNamespace(read_bytes=lambda:b);t.ZIP_BYTES=len(b)
        return t.dataset("artificial",sha(b),[195201])
    try:
        rows,identity=parse("Value Weight Returns -- Monthly")
        ck("exact_actual_title_parser_and_receipt",rows=={195201:(.01,)*6} and identity["section"]=="Value Weight Returns -- Monthly")
        for bad in ("Average Value Weighted Returns -- Monthly","Equal Weight Returns -- Monthly"):
            try:parse(bad)
            except ValueError as e:ck("refuse_"+bad.split()[0].lower()+"_title",str(e)=="SOURCE_MONTHLY_SECTION")
            else:raise AssertionError("false section identity")
    finally:t.Path=oldpath;t.ZIP_BYTES=oldsize
    return {"status":"PASS_FOCUSED_FORMAT_CONTROL_ONLY","checks":checks,"passed":len(checks),"failed":0,"r2_sha256":R2,"r3_sha256":R3,"real_value_parse":0,"market_get":0,"scientific_run":0,"full_r2_controls_rerun":False}
if __name__=="__main__":
    import sys
    print(json.dumps(run(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes()),sort_keys=True,indent=2))
