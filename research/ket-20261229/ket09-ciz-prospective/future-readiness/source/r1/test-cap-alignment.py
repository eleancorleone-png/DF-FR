"""Targeted R1 cap alignment with V2 compiler. No HTTP, data or filesystem writes."""
import argparse,datetime as dt,io,json,pathlib,zipfile
def checks(G):
    t=dt.datetime(2027,1,28,12,tzinfo=dt.timezone.utc)
    results=[]
    assert G["CAP"]==G["INNER_CAP"]==10_000_000;results.append("EXACT_COMPILER_CAPS")
    def reject(name,b):
        try:G["source_metadata"](b,"TARGET",202702,t)
        except ValueError as e:assert str(e)=="ZIP_CONTRACT";results.append(name)
        else:raise AssertionError(name+"_ACCEPTED")
    reject("COMPRESSED_SIZE_ABOVE_10000000",b"PK\x03\x04"+b"x"*(10_000_001-4))
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_DEFLATED) as z:z.writestr("10_Industry_Portfolios.csv",b"x"*10_000_001)
    assert len(b.getvalue())<G["CAP"]
    reject("INNER_SIZE_ABOVE_10000000",b.getvalue())
    return {"status":"PASS_SCOPED_R1_CAP_ALIGNMENT_SYNTHETIC_ONLY","count":len(results),"checks":results,"actual_gets":0,"score_calls":0,"filesystem_writes":0,"jan_source_access":False,"prior_controls_reexecuted":False}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=pathlib.Path,required=True);a=p.parse_args()
    G={"__name__":"future_capture_test"};exec(compile(a.source.read_bytes(),str(a.source),"exec"),G)
    print(json.dumps(checks(G),sort_keys=True))
