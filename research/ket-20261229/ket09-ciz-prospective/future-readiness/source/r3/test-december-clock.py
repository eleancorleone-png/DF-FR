"""R3 focused December final observation timing, synthetic only."""
import argparse,datetime as dt,io,json,pathlib,zipfile
def checks(G):
    Z=dt.timezone.utc
    def raw(end):
        dates=[];d=202501
        while d<=end:
            dates.append(d);d=G["shift"](d,1)
        buf=io.BytesIO()
        s=G["SECTION"]+"\n,"+",".join(G["COLS"])+"\n"+"\n".join(str(d)+","+",".join(["NOT_PARSED"]*10) for d in dates)+"\n"
        with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:z.writestr("10_Industry_Portfolios.csv",s)
        return buf.getvalue()
    t=dt.datetime(2027,12,27,tzinfo=Z)
    a=G["source_metadata"](raw(202711),"FINAL_CATCHUP",None,t)
    assert a["latest_month"]==202711 and a["final_cohort_coverage_complete"] is False and a["fixed_feature_window_available_labels"] is False
    try:G["source_metadata"](raw(202712),"FINAL_CATCHUP",None,t)
    except ValueError as e:assert str(e)=="FUTURE_OR_INCOMPLETE_MONTH"
    else:raise AssertionError("DECEMBER_FUTURE_LABEL")
    return {"status":"PASS_SCOPED_R3_SYNTHETIC_ONLY","count":2,"checks":["DEC27_FINAL_OBSERVATION_AVAILABLE_NO_TARGET","DECEMBER_LABEL_FUTURE_REFUSED"],"actual_gets":0,"target_locks":0,"score_calls":0,"filesystem_writes":0,"jan_source_access":False,"prior_controls_reexecuted":False,"superseded":"R2 December before cohort end rejection replaced by December 1 lower bound; earlier months remain barred"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=pathlib.Path,required=True);a=p.parse_args()
    G={"__name__":"future_capture_test"};exec(compile(a.source.read_bytes(),str(a.source),"exec"),G)
    print(json.dumps(checks(G),sort_keys=True))
