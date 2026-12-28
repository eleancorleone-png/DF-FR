"""R2 targeted custody controls, synthetic metadata only, no source values."""
import argparse,datetime as dt,io,json,pathlib,zipfile
def checks(G):
    Z=dt.timezone.utc
    def raw(start,end,skip=None):
        dates=[];d=start
        while d<=end:
            if d!=skip:dates.append(d)
            d=G["shift"](d,1)
        buf=io.BytesIO();s=G["SECTION"]+"\n,"+",".join(G["COLS"])+"\n"+"\n".join(str(d)+","+",".join(["NOT_PARSED"]*10) for d in dates)+"\n"
        with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:z.writestr("10_Industry_Portfolios.csv",s)
        return buf.getvalue()
    passed=[]
    def ck(k,x):
        if not x:raise AssertionError(k)
        passed.append(k)
    def reject(k,b,phase,target,t,reason):
        try:G["source_metadata"](b,phase,target,t)
        except ValueError as e:ck(k,str(e)==reason)
        else:raise AssertionError(k)
    # Valid January reception with old October vintage is not a February target,
    # but remains a valid source observation. No values read or target built.
    t=dt.datetime(2027,1,20,tzinfo=Z)
    a=G["source_metadata"](raw(202411,202610),"TARGET",202702,t)
    ck("TARGET_CUTOFF_MISSING_RECEIPT_RETAINED",a["latest_month"]==202610 and a["required_cutoff_month"]==202611 and a["fixed_feature_window_available_labels"] is False)
    b=G["source_metadata"](raw(202411,202611),"TARGET",202702,t)
    ck("TARGET_COMPLETE_FEATURE_FLAG",b["latest_month"]==202611 and b["fixed_feature_window_available_labels"] is True)
    # Oct and Nov outcome availability stays present even when Dec is absent.
    f1=G["source_metadata"](raw(202501,202711),"FINAL_CATCHUP",None,dt.datetime(2028,1,20,tzinfo=Z))
    f2=G["source_metadata"](raw(202501,202712),"FINAL_CATCHUP",None,dt.datetime(2028,2,20,tzinfo=Z))
    ck("INCOMPLETE_FINAL_PRESERVES_EARLIER_OUTCOME",f1["latest_month"]==202711 and f1["final_cohort_coverage_complete"] is False and f1["fixed_feature_window_available_labels"] is False)
    ck("FIRST_ELIGIBLE_OBSERVATION_NOT_DISCARDED",next(i for i,x in enumerate((f1,f2)) if x["latest_month"]>=202711)==0)
    ck("FINAL_COMPLETE_LABEL_FLAG",f2["latest_month"]==202712 and f2["final_cohort_coverage_complete"] is True and f2["fixed_feature_window_available_labels"] is False)
    reject("MALFORMED_GAP_STILL_HOLD",raw(202501,202711,skip=202705),"FINAL_CATCHUP",None,dt.datetime(2028,1,20,tzinfo=Z),"DATE_CONTIGUITY")
    reject("TARGET_INCOMPLETE_CALENDAR_MONTH_STILL_HOLD",raw(202411,202701),"TARGET",202702,t,"FUTURE_OR_INCOMPLETE_MONTH")
    reject("FINAL_BEFORE_COHORT_END_STILL_HOLD",raw(202501,202711),"FINAL_CATCHUP",None,dt.datetime(2027,12,20,tzinfo=Z),"FINAL_CATCHUP_CLOCK")
    return {"status":"PASS_SCOPED_R2_SOURCE_CUSTODY_SYNTHETIC_ONLY","checks":passed,"count":len(passed),"actual_gets":0,"target_locks":0,"score_calls":0,"filesystem_writes":0,"jan_source_access":False,"prior_controls_reexecuted":False,"boundary":"Metadata preserves eligibility chronology only; actual outcome reader/first observation custody not executed"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=pathlib.Path,required=True);a=p.parse_args()
    G={"__name__":"future_capture_test"};exec(compile(a.source.read_bytes(),str(a.source),"exec"),G)
    print(json.dumps(checks(G),sort_keys=True))
