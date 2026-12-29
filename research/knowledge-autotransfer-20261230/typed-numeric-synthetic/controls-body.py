C=[]
def check(n,fn,err=None):
 try:
  z=fn()
  if err:raise AssertionError("accepted "+n)
  assert z is True,n
 except Hold as e:
  if str(e)!=err:raise
 C.append(n)
core,plans,components,recipes=bind(batches,recipe_raw,sources)
rmap={r["id"]:r for r in recipes["recipes"]}
fixtures={
 "conditional_net_cost_envelope":[{"gross_reference":"0.0010","fixed_additive_cost":"0.0003","max_deterioration":"0.0006","max_incremental_cost":"0.0004"}],
 "generator_evaluator_fourcell":[{"a_J00":"1","b_J01":"3","c_J10":"4","d_J11":"9"}],
 "paired_simulator_factorial_effect_scope":[{"outcome_00":"1","outcome_01":"3","outcome_10":"4","outcome_11":"9"},{"outcome_00":"2","outcome_01":"6","outcome_10":"3","outcome_11":"5"},{"outcome_00":"0","outcome_01":"1","outcome_10":"1","outcome_11":"5"},{"outcome_00":"4","outcome_01":"4","outcome_10":"4","outcome_11":"4"}]}
inputs={k:envelope(plans[k],rows) for k,rows in fixtures.items()}
results={k:evaluate(plans[k],inputs[k],core,plans) for k in inputs}
oracle={"conditional_net_cost_envelope":{"net_lower":Fraction(-3,10000),"net_upper":Fraction(7,10000)},
        "generator_evaluator_fourcell":{"generator_main":Fraction(9,2),"evaluator_main":Fraction(7,2),"interaction":Fraction(3)},
        "paired_simulator_factorial_effect_scope":{"paired_interaction":Fraction(1)}}
for k,ref in oracle.items():
 check("hand_fraction_oracle_"+k,lambda:results[k]["status"]=="SYNTHETIC_TYPED_EVALUATION_ONLY" and all(Fraction(results[k]["values"][n]["value"])==v for n,v in ref.items()))
check("original_hold_preserved",lambda:all(p["original_status"]=="hold" for p in plans.values()))
check("recipe_bytes_tamper",lambda:bind(batches,recipe_raw+b" ",sources),"HOLD_RECIPE_PIN")
for k in batches:
 bad=dict(batches);bad[k]+=b" "
 check("batch_tamper_"+k,lambda:bind(bad,recipe_raw,sources),"HOLD_BATCH_PIN")
for k in sources:
 bad=dict(sources);bad[k]+=b" "
 check("source_tamper_"+k,lambda:bind(batches,recipe_raw,bad),"HOLD_SOURCE_PIN")
key="conditional_net_cost_envelope";c=components[key];r=rmap[key];base=inputs[key]
bad=copy.deepcopy(r);bad["outputs"]["net_lower"]["trees"]=[["mul",["term","n","gross_reference"],["term","n","fixed_additive_cost"]]]
check("unsupported_mul",lambda:validate_recipe(c,bad,core),"HOLD_UNSUPPORTED_OPERATOR")
bad=copy.deepcopy(r);bad["outputs"]["net_lower"]["trees"]=[["term","n","not_a_port"]]
check("unknown_terminal",lambda:validate_recipe(c,bad,core),"HOLD_PORT_TERMINAL")
bad=copy.deepcopy(r);bad["outputs"]["net_lower"]["trees"]=[["sub",["term","n","gross_reference"]]]
check("bad_arity",lambda:validate_recipe(c,bad,core),"HOLD_AST_ARITY")
bad=copy.deepcopy(c);bad["inputs"][1]["unit"]="utility";br=copy.deepcopy(r);br["component_sha256"]=digest(bad)
check("different_units_in_ast",lambda:validate_recipe(bad,br,core),"HOLD_DIMENSION_MISMATCH")
bad=copy.deepcopy(c);bad["outputs"][0]["unit"]="utility";br=copy.deepcopy(r);br["component_sha256"]=digest(bad)
check("wrong_output_unit",lambda:validate_recipe(bad,br,core),"HOLD_OUTPUT_UNIT")
bad=copy.deepcopy(c);bad["inputs"][0]["timeframe_seconds"]=86400;br=copy.deepcopy(r);br["component_sha256"]=digest(bad)
check("wrong_time_axis",lambda:validate_recipe(bad,br,core),"HOLD_INPUT_SIGNATURE")
bad=copy.deepcopy(c);bad["inputs"][0]["available_at"]="closed";br=copy.deepcopy(r);br["component_sha256"]=digest(bad)
check("wrong_availability_contract",lambda:validate_recipe(bad,br,core),"HOLD_INPUT_SIGNATURE")
bad=copy.deepcopy(r);bad["outputs"]["net_lower"]["trees"]=[["term","n","gross_reference"]]
check("ignored_input_port",lambda:validate_recipe(c,bad,core),"HOLD_UNCONSUMED_DECLARED_PORT")
def hold(name,p,e,reason):
 z=evaluate(p,e,core,plans);check(name,lambda:z=={"status":"HOLD","reason":reason,"values":None})
for name,port,field,value,reason in [
 ("negative_cost","fixed_additive_cost","value","-0.1","HOLD_NEGATIVE_COST_BOUND"),
 ("wrong_record_unit","gross_reference","unit","utility","HOLD_CELL_UNIT"),
 ("unknown_numeric","gross_reference","value",None,"HOLD_NUMERIC_VALUE"),
 ("nonfinite_numeric","gross_reference","value","NaN","HOLD_NUMERIC_VALUE"),
 ("matured_late","gross_reference","matured",101,"HOLD_INFORMATION_NOT_MATURE"),
 ("recorded_equal_cutoff","gross_reference","recorded",100,"HOLD_INFORMATION_NOT_MATURE"),
 ("wrong_scenario","gross_reference","scenario","OTHER","HOLD_PAIR_BINDING"),
 ("wrong_stream","gross_reference","stream","OTHER","HOLD_PAIR_BINDING")]:
 e=copy.deepcopy(base);e["rows"][0]["cells"][port][field]=value;hold(name,plans[key],e,reason)
e=copy.deepcopy(base);del e["rows"][0]["cells"]["gross_reference"];hold("missing_port",plans[key],e,"HOLD_CELL_PORTS")
e=copy.deepcopy(base);e["context"]="DIFFERENT";hold("wrong_context",plans[key],e,"HOLD_CONTEXT")
e=copy.deepcopy(inputs["paired_simulator_factorial_effect_scope"]);e["rows"].append(copy.deepcopy(e["rows"][0]));hold("duplicate_paired_row",plans["paired_simulator_factorial_effect_scope"],e,"HOLD_PAIR_IDENTITY")
p=copy.deepcopy(plans[key]);p["outputs"]["net_lower"]["trees"]=[["term","n","gross_reference"]];p["plan_sha256"]=digest({k:v for k,v in p.items() if k!="plan_sha256"})
hold("forged_rehashed_plan",p,base,"HOLD_PLAN_NOT_BOUND")
print(canon({"scope":SCOPE,"controls":C,"plans":plans,"synthetic_inputs":inputs,"results":results,"source_pins":SOURCE_PINS,"recipe_bytes_sha256":RECIPE_BYTES_SHA,
 "prior_HOLD_retained":True,"data_only_recipes":3,"generic_evaluator_count":1,"new_primitive_operators":0,"bounded_reductions":["identity","mean"],
 "hand_fraction_oracle":{k:{n:str(v) for n,v in o.items()} for k,o in oracle.items()},"historical_reads":0,"market_requests":0,"actual_market_components":0,"real_orders":0,"worker_admission":False}).decode())
