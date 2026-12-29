"""Independent synthetic contract controls for D/P R2. No market bytes."""
import hashlib,io,json,math,types,zipfile
from pathlib import Path
TRIAL_SHA="650988952f890f18ad68b7a384dbe440f0ac27fe4a3e1763be21efaa3b46e820"
KERNEL_SHA="8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697"
def run(trial_bytes,kernel_bytes):
    def digest(b):return hashlib.sha256(b).hexdigest()
    assert digest(trial_bytes)==TRIAL_SHA and digest(kernel_bytes)==KERNEL_SHA
    t=types.ModuleType("trial_r2");k=types.ModuleType("pinned_kernel")
    exec(compile(trial_bytes,"trial-r2.py","exec"),t.__dict__)
    exec(compile(kernel_bytes,"kernel.py","exec"),k.__dict__)
    checks=[]
    def ck(tag,ok):
        assert ok,tag
        checks.append(tag)
    def rejected(tag,fn,expected):
        try:fn()
        except ValueError as e:ck(tag,str(e)==expected)
        else:raise AssertionError(tag)
    ck("twelve_unique_structural_identities",len(t.SUPPORT)==12 and len({tuple(t.weight(x)) for x in t.SUPPORT})==12)
    ck("six_sleeves_nonnegative_unit_weights",all(len(t.weight(x))==6 and min(t.weight(x))>=0 and sum(t.weight(x))==1 for x in t.SUPPORT))
    date=t.DEV1+t.DEV2
    calls=[0]
    def counted(*args,**kwargs):
        calls[0]+=1
        return k.step(*args,**kwargs)
    dev_flat=t.develop(counted,{m:(0.,)*6 for m in date})
    ck("flat_actual_step_count",calls[0]==4*4*len(date)==8256)
    ck("flat_all_cash",all(x=="CASH" for x in dev_flat["selected"].values()))
    ck("flat_no_formal_elimination",all(v["research_pool"]=="RETAINED_NO_FORMAL_ELIMINATION" for arm in dev_flat["candidate_development"].values() for v in arm.values()))
    ck("flat_observation_coverage_unknown",all(v["observation_label"]=="UNKNOWN_NOT_SCHEDULED_IN_ARM" for arm in dev_flat["candidate_development"].values() for v in arm.values()))
    calls[0]=0
    dev_pos=t.develop(counted,{m:(.002,)*6 for m in date})
    ck("positive_actual_step_count",calls[0]==8256)
    ck("all_four_arm_distinct_offer_slots",all(len(v)==len(set(v))==4 for v in dev_pos["offers"].values()))
    ck("shared_uniform_slate_and_initial",dev_pos["offers"]["RNG"]==dev_pos["offers"]["ECON"] and dev_pos["offers"]["CULTIVATE"][:2]==dev_pos["offers"]["RNG"][:2])
    ck("first_half_second_half_continuation_full_summary",all(v["development_half1"]["months"]==276 and v["development_half2_continuation"]["months"]==240 and v["development_full"]["months"]==516 for arm in dev_pos["candidate_development"].values() for v in arm.values()))
    ck("positive_no_cash_and_considered_ids",all(x!="CASH" and dev_pos["decisions"][a]["considered_id"]==x for a,x in dev_pos["selected"].items()))
    ck("positive_blind_selection_is_first_offer",dev_pos["selected"]["RNG"]==dev_pos["offers"]["RNG"][0])
    ck("positive_economic_selection_full_dev",all(dev_pos["selected"][a]==min(dev_pos["candidate_development"][a],key=lambda x:(-dev_pos["candidate_development"][a][x]["development_full"]["annual_net_log"],x)) for a in ("ECON","KNOW","CULTIVATE")))
    cu=dev_pos["offers"]["CULTIVATE"];cl=dev_pos["candidate_development"]["CULTIVATE"]
    parent=min(cu[:2],key=lambda x:(-cl[x]["development_half1"]["annual_net_log"],x))
    ck("cultivation_parent_same_half_and_two_new_children",len(set(cu))==4 and all(cl[x]["lineage"]["parent_id"]==parent and cl[x]["lineage"]["role"]=="DEVELOPMENT_HALF1_NEIGHBOR" for x in cu[2:]))
    ck("identity_arm_multiplicity_and_retention",sum(dev_pos["offer_identity_arm_counts"].values())==16 and dev_pos["unique_support"]==len(set().union(*map(set,dev_pos["offers"].values()))) and all(v["research_pool"]=="RETAINED_NO_FORMAL_ELIMINATION" for arm in dev_pos["candidate_development"].values() for v in arm.values()))
    # Faber first risk entry, exact drift, second fee and net arithmetic.
    w=[.5,.5];c=.0025
    net,T,drift=k.step(w,None,[.1,-.2],c,True)
    ck("faber_first_entry_net",abs(net-((1-c)*.95-1))<1e-14 and T==1)
    ck("faber_first_drift",max(abs(a-b) for a,b in zip(drift,[.55/.95,.4/.95]))<1e-14)
    n2,T2,d2=k.step(w,drift,[.02,.01],c,False)
    expected_T=abs(.5-.55/.95)+abs(.5-.4/.95)
    ck("faber_next_drift_cost",abs(T2-expected_T)<1e-14 and abs(n2-((1-c*expected_T)*1.015-1))<1e-14 and abs(sum(d2)-1)<1e-14)
    header=["","D/P=0","Lo 30","Med 40","Hi 30","Lo 20","Qnt 2","Qnt 3","Qnt 4","Hi 20","Lo 10"]
    ck("strict_header_unique",t.columns(header)==[1,5,6,7,8,9])
    rejected("strict_header_ambiguous",lambda:t.columns(header+["Qnt 2"]),"HEADER_D_P_QUINTILE_IDENTITY")
    rejected("strict_header_missing",lambda:t.columns(header[:-2]),"HEADER_D_P_QUINTILE_IDENTITY")
    # The original scientific file remains unchanged. Patch only in-memory path/size
    # for bounded artificial input; all parser/CRC/date/value controls are original.
    old_path,old_size=t.Path,t.ZIP_BYTES
    def fixture(first,future):
        b=io.BytesIO()
        header=",".join(["","D/P=0","Lo 20","Qnt 2","Qnt 3","Qnt 4","Hi 20"])
        with zipfile.ZipFile(b,"w") as z:
            z.writestr("fixture.csv","Average Value Weighted Returns -- Monthly\n"+header+"\n195201,"+first+"\n202412,"+future+"\n")
        return b.getvalue()
    def parsed(raw,dates):
        t.Path=lambda _:types.SimpleNamespace(read_bytes=lambda:raw)
        t.ZIP_BYTES=len(raw)
        return t.dataset("synthetic-only",digest(raw),dates)
    try:
        good=fixture("1,1,1,1,1,1","garbage,garbage,garbage,garbage,garbage,garbage")
        rr,_=parsed(good,[195201])
        ck("later_values_not_converted_in_development_parser",rr=={195201:(.01,)*6})
        rejected("missing_sentinel_reject",lambda:parsed(fixture("-99.99,1,1,1,1,1","1,1,1,1,1,1"),[195201]),"MISSING_OR_RETURN_DOMAIN")
        rejected("required_common_month_missing",lambda:parsed(good,[195201,195202]),"REQUIRED_COMMON_MONTHS")
    finally:t.Path=old_path;t.ZIP_BYTES=old_size
    # Tiny 12-month artificial observation only, not full experiment dates.
    saved_eval=t.EVAL;t.EVAL=t.months(2000,2000)
    try:
        lock={"selection":dev_pos,"source":{"synthetic":True},"code_sha256":TRIAL_SHA,"protocol_sha256":"SYNTHETIC_CONTROL"}
        result=t.evaluate(k,{m:(.001,)*6 for m in t.EVAL},lock)
        cov=result["observation_coverage"]
        ck("observation_nominated_slot_count",cov["candidate_slots"]==16 and cov["nominee_slots_evaluated"]==4 and cov["unselected_slots_not_run_in_arm"]==12)
        ck("observation_unknown_identity_overlap_separate",all(v["label"]==("EVALUATED_THIS_ARM_NOMINEE" if x==dev_pos["selected"][a] else "UNKNOWN_NOT_RUN_THIS_ARM") and isinstance(v["same_identity_observed_in_other_arms_or_benchmarks"],list) for a,d in cov["per_arm"].items() for x,v in d.items()))
        ck("identical_artificial_observation_no_primary_gain",result["status"]=="NOT_SUPPORTED_SCOPED_HISTORICAL")
    finally:t.EVAL=saved_eval
    return {"status":"PASS_SYNTHETIC_CONTRACT_ONLY","checks":checks,"passed":len(checks),"failed":0,"real_data_reads":0,"market_get":0,"primary_real_score":0,"trial_sha256":TRIAL_SHA,"kernel_sha256":KERNEL_SHA,"artificial_dev_runs":2,"artificial_dev_step_calls_each":8256,"artificial_observation_months":12,"full_observation_run":False}
if __name__=="__main__":
    import sys
    print(json.dumps(run(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes()),sort_keys=True,indent=2))
