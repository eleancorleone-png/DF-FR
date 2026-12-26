# Independent stdlib audit of fixed source identities and scope, no P0 import.
import pathlib,sys,json,gzip,base64,hashlib,collections
repo=pathlib.Path(sys.argv[1]);p=pathlib.Path(__file__).parent
raw=(p/"result1.json").read_bytes();assert raw==(p/"result2.json").read_bytes()
x=json.loads(raw);q=json.loads(gzip.decompress(base64.b64decode((repo/"research/df-fr-r25-p3b-20261226/result.json.gz.b64").read_bytes())))
group=collections.defaultdict(list)
for row in q["baseline"]:
    assert row["research_only"] and not row["real_execution_authorized"]
    group[row["decision"]["candidate"]].append(row["decision"]["action"])
assert len(group)==31 and sum(map(len,group.values()))==93
assert set(group)=={r["candidate"] for r in x["candidate_results"]}
for r in x["candidate_results"]:
    assert r["research_decisions"]==group[r["candidate"]] and r["qualification"]=="UNBOUND" and r["virtual_selection"]=="ABSTAIN"
assert x["eligible_strategy_count"]==x["D7_strategy_eligible"]==x["real_orders"]==x["real_requests"]==0 and x["cash_control_only"]=="ALLOW_CASH" and x["formal_stage_A"]==x["formal_P3"]=="HOLD"
assert x["controls"]=={"fixed_cash":"ALLOW_CASH","real_mode":"SCOPE","future":"FUTURE","capital":"CAPACITY","sub_minute":"FREQUENCY","no_review":"REVIEW","self_report_real":"LIVE","stale":"STALE","revoked":"REVOKED","cycle":"BROKEN","missing_parent":"BROKEN"}
print(json.dumps({"status":"PASS_INDEPENDENT_RECEIPT_ORACLE","candidates":len(group),"decisions":sum(map(len,group.values())),"controls":len(x["controls"]),"sha256":hashlib.sha256(raw).hexdigest()},sort_keys=True))
