C=[]
def control(name,fn,except_message=None):
    try:
        v=fn()
        if except_message is not None:raise AssertionError("accepted "+name)
        need(v is True,"CONTROL_ASSERT_"+name)
    except ValueError as e:
        if except_message is None or str(e)!=except_message:raise
    C.append(name)
def mutate(idx,k,v):
    o=copy.deepcopy(b);o["components"][idx][k]=v;return o
def held(o,reason):
    a,h=compiled(validate(o),sources)
    return any(x["reason"]==reason for x in h)
control("duplicate_json",lambda:parse(b'{"schema_version":1,"schema_version":1,"components":[]}'),"DUPLICATE_JSON_KEY")
o=copy.deepcopy(b);o["components"].append(copy.deepcopy(o["components"][0]))
control("duplicate_component",lambda:validate(o),"DUPLICATE_COMPONENT")
control("missing_dependency",lambda:validate(mutate(0,"dependencies",[{"id":"not_here","version":1}])),"MISSING_DEPENDENCY")
o=mutate(0,"dependencies",[{"id":"supertrend_tv_10_3","version":1}]);o["components"][1]["dependencies"]=[{"id":"rsi2","version":1}]
control("cycle",lambda:validate(o),"DEPENDENCY_CYCLE")
o=copy.deepcopy(b);del o["components"][2]["reason"]
control("hold_reason",lambda:validate(o),"HOLD_REASON")
control("unknown_adapter_held",lambda:held(mutate(0,"rule",{"adapter":"arbitrary_name","args":{}}),"ADAPTER_NOT_IMPLEMENTED"))
o=copy.deepcopy(b);del o["components"][0]["rule"];o["components"][0]["expression"]=["unsupported","close"]
control("ast_not_executed",lambda:held(o,"ADAPTER_NOT_IMPLEMENTED"))
o=copy.deepcopy(b);o["components"][0]["inputs"][0]["unit"]="return_fraction"
control("wrong_unit_held",lambda:held(o,"UNIT_TIME_SIGNATURE_NOT_SUPPORTED"))
o=copy.deepcopy(b);o["components"][5]["inputs"][0]["available_at"]="closed"
control("early_net_held",lambda:held(o,"UNIT_TIME_SIGNATURE_NOT_SUPPORTED"))
o=copy.deepcopy(b);o["components"][0]["provenance"][0]["ref"]="0"*40
control("wrong_source_ref_held",lambda:held(o,"PRIMARY_SOURCE_NOT_FIXED"))
o=copy.deepcopy(b);o["components"][0]["rule"]["args"]={"period":14}
control("unreviewed_rsi_period_held",lambda:held(o,"ADAPTER_ARGS_NOT_SUPPORTED"))
s=dict(sources);s["rsi2"]+=b" "
control("tampered_source",lambda:compiled(b,s),"UPSTREAM_BYTES")
s=dict(sources);s["conditional_net_mean"]+=b" "
control("tampered_sr_source",lambda:compiled(b,s),"SR01_SOURCE_PIN")
control("zero_support_unknown",lambda:evaluate([{"ledger":[{"target":"0","net":"-1/100"}]}])["conditional_mean"] is None)
control("hold_has_no_adapter",lambda:all(x["id"] not in {c["id"] for c,a,e in compiled(b,sources)[0].values()} for x in b["components"] if x["status"]!="executable"))
o=copy.deepcopy(b);o["components"][0]["provenance"][0]["blob"]="0"*40
control("wrong_blob_held",lambda:held(o,"PRIMARY_SOURCE_NOT_FIXED"))
o=copy.deepcopy(b);del o["components"][0]["provenance"][0]["blob"]
control("missing_blob_held",lambda:held(o,"PRIMARY_SOURCE_NOT_FIXED"))
o=copy.deepcopy(b);o["components"][1]["provenance"][1]["blob"]="0"*40
control("contradicting_secondary_blob_held",lambda:held(o,"PRIMARY_SOURCE_NOT_FIXED"))
o=copy.deepcopy(b);o["components"][0]["outputs"][0]["type"]="scalar"
control("wrong_output_type_held",lambda:held(o,"UNIT_TIME_SIGNATURE_NOT_SUPPORTED"))
o=copy.deepcopy(b);o["components"][0]["outputs"][0]["available_at"]="future"
control("wrong_output_time_held",lambda:held(o,"UNIT_TIME_SIGNATURE_NOT_SUPPORTED"))
o=copy.deepcopy(b);o["components"][0]["outputs"][0]["name"]="not_rsi"
control("wrong_output_name_held",lambda:held(o,"UNIT_TIME_SIGNATURE_NOT_SUPPORTED"))
o=copy.deepcopy(b);o["components"][0]["outputs"].append(dict(o["components"][0]["outputs"][0],name="extra"))
control("extra_output_port_held",lambda:held(o,"UNIT_TIME_SIGNATURE_NOT_SUPPORTED"))
o=copy.deepcopy(b);o["components"][0]["parameters"]={"period":{"min":2,"max":14,"default":2,"mutable":True}}
control("ignored_mutable_parameter_held",lambda:held(o,"PARAMETERS_NOT_CONSUMED_BY_FIXED_ADAPTER"))
o=copy.deepcopy(b);o["components"][0]["kind"]="strategy"
control("wrong_component_kind_held",lambda:held(o,"UNIT_TIME_SIGNATURE_NOT_SUPPORTED"))
q=evaluate([{"ledger":[{"target":"1/4","net":"1/100"},{"target":"0","net":"-1/200"}]}])
control("gated_calendar_vs_complete_path",lambda:q["conditional_mean"]=="1/100" and q["calendar_mean"]=="1/200" and q["complete_path_calendar_mean"]=="1/400" and q["coverage"]=="1/2")
z=run(b,sources)
p=z["daily_generation_trials"][0]
pa=[{"id":k,"operator":op} for k,op in zip(p["adaptive_child"]["parents"],["RSI_LOW","ST_UP"])]
invalid=copy.deepcopy(p["parent_dev"]);invalid[pa[0]["id"]]["wealth"]="2"
control("bad_feedback_wealth",lambda:offspring(pa,invalid,[]),"FEEDBACK_WEALTH")
invalid=copy.deepcopy(p["parent_dev"]);invalid[pa[0]["id"]]["ledger"][-1]["mature_open"]=43
control("bad_feedback_maturity",lambda:offspring(pa,invalid,[]),"FEEDBACK_MATURITY")
print(canon({"controls":C,"result":z}).decode())
