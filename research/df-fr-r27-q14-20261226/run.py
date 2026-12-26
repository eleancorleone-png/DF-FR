import sys,pathlib,json,collections,datetime as dt,hashlib,shutil,tempfile
import pyarrow.parquet as pq
from settled_candidate import PublishedAppliedCandidate,FIXED,UTC
root=pathlib.Path(sys.argv[1]);mark=pathlib.Path(sys.argv[2])
with mark.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()=="06596ac8e40f6c3e6f46e5ad572a8fa2e1c33cd9203b5d5fa0266c4c86265b0e"
series={}
controls=0
def reject(fn,why):
 global controls
 try:fn()
 except ValueError as e:assert str(e)==why;controls+=1
 else:raise AssertionError("FAIL_OPEN")
for symbol in FIXED:
    s=PublishedAppliedCandidate(root,symbol);series[symbol]=s
    statuses=collections.Counter(s.exact_status(t) for t in s.times())
    assert len(s.times())==577 and statuses=={"CANDIDATE_MISSING_SETTLEMENT_MARK":200,"COMPLETE_CANDIDATE_NOT_AUTHORIZED":377}
    for t in s.times():reject(lambda:s.settlement_input(t),s.exact_status(t))
    # A timestamp between adjacent covered events or in a multi-year gap is not a rate.
    mid=s.times()[0]+dt.timedelta(hours=4)
    assert s.exact_status(mid)=="MISSING_EXACT_EVENT"
    reject(lambda:s.settlement_input(mid),"MISSING_EXACT_EVENT")
    reject(lambda:s.exact_status(dt.datetime(2026,1,1)),"UTC_REQUIRED")
    reject(lambda:s.settlement_input(s.times()[-1],authenticated=True,source_status="PASS"),"COMPLETE_CANDIDATE_NOT_AUTHORIZED")
# Wrong-symbol, actual pinned-byte tamper, no source payload exported.
reject(lambda:PublishedAppliedCandidate(root,"SOLUSDT"),"UNBOUND_SYMBOL")
with tempfile.TemporaryDirectory() as t:
    temp=pathlib.Path(t)
    for symbol,(name,_,_) in FIXED.items():
        dest=temp/name;shutil.copyfile(root/name,dest)
        with dest.open("r+b") as f:b=f.read(1);f.seek(0);f.write(bytes([b[0]^1]))
        reject(lambda:PublishedAppliedCandidate(temp,symbol),"SOURCE_HASH")
# Real Q10 mark observations at Q11 exact two minute cutoffs: settlement horizon is never used as publication time.
mr=pq.read_table(mark,columns=["symbol","received_time","next_funding_time"]).to_pylist()
base=int(dt.datetime(2026,12,4,23,tzinfo=UTC).timestamp())*10**9
target_matches=0
for cut in [base+60*10**9,base+120*10**9]:
    eligible=[r for r in mr if r["symbol"]=="BTCUSDT" and r["received_time"]<cut]
    assert eligible
    target=dt.datetime(1970,1,1,tzinfo=UTC)+dt.timedelta(milliseconds=eligible[-1]["next_funding_time"])
    assert target==dt.datetime(2026,12,5,0,tzinfo=UTC)
    reject(lambda:series["BTCUSDT"].settlement_input(target),"MISSING_EXACT_EVENT")
    target_matches+=1
print(json.dumps({"status":"PASS_SCOPED_EXACT_BOUNDARY_REFUSAL","actual_publisher_candidate_events":1154,"candidate_missing_mark":400,"candidate_complete_but_unauthorized":754,"all_candidate_ledger_inputs_refused":1154,"actual_q11_mark_boundaries_checked":target_matches,"actual_q11_settlement_inputs":"MISSING_EXACT_EVENT","total_expected_rejections":controls,"raw_exported":False,"formal_m4":"HOLD"},sort_keys=True))
