C=[]
def check(n,fn,err=None):
 try:
  z=fn()
  if err:raise AssertionError("accepted "+n)
  assert z is True,n
 except Hold as e:
  if str(e)!=err:raise
 C.append(n)
conv,env,policy=bind(raws,sources)
rows=fixture();known=rows[:12];t=rows[12]["month"]
plan=rank_plan(conv,env,policy,known,t,[],None)
check("original_hold_preserved",lambda:all(c["original_status"]=="hold" for c in conv["original_components"]) and conv["real_market_conversion"]=="HOLD")
for k in raws:
 bad=dict(raws);bad[k]+=b" "
 check("bad_batch_"+k,lambda:bind(bad,sources),"HOLD_BATCH_PIN")
for k in sources:
 bad=dict(sources);bad[k]+=b" "
 check("bad_source_"+k,lambda:bind(raws,bad),"HOLD_SOURCE_PIN")
check("missing_prior",lambda:rank_plan(conv,env,policy,known[1:],t,[],None),"HOLD_EXACT_TWELVE_PRIOR")
wrong=copy.deepcopy(known);wrong[-1]=copy.deepcopy(wrong[-2])
check("duplicate_prior",lambda:rank_plan(conv,env,policy,wrong,t,[],None),"HOLD_DUPLICATE_MONTH")
wrong=copy.deepcopy(known);wrong[-1]=copy.deepcopy(rows[12])
check("current_label_not_visible",lambda:rank_plan(conv,env,policy,wrong,t,[],None),"HOLD_NOT_AVAILABLE_BEFORE_DECISION")
wrong=copy.deepcopy(known);wrong[-1]["published_at"]=instant(t,3)
check("late_publication",lambda:rank_plan(conv,env,policy,wrong,t,[],None),"HOLD_PUBLICATION_CLOCK")
wrong=copy.deepcopy(known);wrong[-1]["unit"]="UNKNOWN"
check("wrong_unit",lambda:rank_plan(conv,env,policy,wrong,t,[],None),"HOLD_SOURCE_OR_UNITS")
wrong=copy.deepcopy(known);wrong[-1]=record(advance(known[0]["month"],-1),[0]*10)
check("noncontiguous_calendar",lambda:rank_plan(conv,env,policy,wrong,t,[],None),"HOLD_PRIOR_CALENDAR_GAP")
wrong=copy.deepcopy(known);wrong[0]["return_bps"][0]=None
check("unknown_return_not_zero",lambda:rank_plan(conv,env,policy,wrong,t,[],None),"HOLD_RETURN_DOMAIN")
check("bad_initial_incumbent",lambda:rank_plan(conv,env,policy,known,t,[0,1,2],None),"HOLD_INITIAL_STATE")
check("bad_prior_state_month",lambda:rank_plan(conv,env,policy,known,t,[0,1,2],advance(t,-2)),"HOLD_INCUMBENT_STATE")
check("bad_duplicate_state",lambda:rank_plan(conv,env,policy,known,t,[0,0,2],advance(t,-1)),"HOLD_INCUMBENT_STATE")
check("earlier_decision_time",lambda:prior_returns(known,t,instant(t,0)),"HOLD_DECISION_CLOCK")
wrong=copy.deepcopy(plan);wrong["weights"]["TOP3"]=["1/10"]*10
check("plan_mutated_with_original_hash_reject",lambda:settle(wrong,rows[12],"TOP3",None,F(25,10000),env),"HOLD_PLAN_IDENTITY")
check("wrong_outcome_month",lambda:settle(plan,rows[13],"TOP3",None,F(25,10000),env),"HOLD_OUTCOME_CLOCK")
# Future/current outcome changes never enter the plan function; settlement must respond.
p2=rank_plan(conv,env,policy,copy.deepcopy(known),t,[],None)
mutated=record(t,[900]*10)
x,_=settle(plan,rows[12],"TOP3",None,F(25,10000),env);y,_=settle(p2,mutated,"TOP3",None,F(25,10000),env)
check("fixed_prior_plan_outcome_change",lambda:plan==p2 and x["net"]!=y["net"])
a=run(raws,sources)
check("stateful_hold5_diff",lambda:len(a["stateful_membership_difference_months"])>0)
check("same_fixed_interval_budget",lambda:a["equal_interval_budget"] and all(v["intervals"]==20 for v in a["summary"].values()))
check("first_entry_once_per_arm",lambda:all(sum(r["first_entry"] for r in p)==1 and p[0]["gross_drift_l1"]=="1" for p in a["reference_economic_ledgers"].values()))
print(canon({"controls":C,"result":a}).decode())
