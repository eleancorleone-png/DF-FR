"""Shared data-only typed arithmetic conversion for three fixed formalized assets.

Reuses exact R31/FR015 primitive registry and numeric AST evaluator. The small
wrapper permits named declared numeric ports and same-unit add/sub/abs plus
bounded mean. No arbitrary eval, arbitrary source load, general DSL or orders.
Original HOLD assets remain HOLD for actual market/causal inference.
"""
import json,types,sys,re
from decimal import Decimal as D,localcontext
from fractions import Fraction
from knowledge_pilot import canon,digest,sha,git_blob,parse,pairs

SCOPE="SYNTHETIC_TYPED_NUMERIC_FORMULA_ONLY"
BATCH_PINS={
 "B2":"0a19f13a228f408937977fad4ff99d9def25416f35d98afc210efb197da61fc2",
 "B7":"e9c5958e13911e677e6203fb70ea3bc7757ab73b00ca041c2126358948420057",
 "B12":"5fbd08507cad69e3ea766c887801a93d7a86e0e266cb6630770ce6a9fdec3996",
}
SOURCE_PINS={
 "core":("research/df-fr-r31-e01-20261226/bounded_ast.py","6f767aece5fe0c38108c7c150bc4ac2c7a86a3f2","2332e393dced8df2590ffc925d4eda48d2a453729524505bb063c99cacfb0857","cf731a1518bec7b00236562b2bbc4bb14fb03f0e"),
 "er02":("research/df-fr-er02-alpha-causal-net-envelope-20261226.md","f8d8b0a211c04abf75fa980cc1f06f8fd84245c8","917646f3889a34b7e7c3c9e6509cfab74ab2c6fcdbcc8388b40cafc3d7177a7f","c1b15e1eedde08013477981c3d44ff0b68739480"),
 "sr03":("research/sr03-20261227/run.py","6f767aece5fe0c38108c7c150bc4ac2c7a86a3f2","c38e442c4f61c29e69e5ec7599eba36f767e3c469c54c7e8806fcb845326b328","e76fe411b6058936631494b22666e7b61bac1b1b"),
 "r18":("research/df-fr-r18-scientific-discovery-causal-inference-20261226.md","e3f2f8a81adae4eb4a8749d716f9d26f72fa4651","f179bd7352e65a3600b05d4f626aba23a35947202eda75e2a0af9867089f42a9","95665b3b61949494813e626bf7d34fe8f6c09b66"),
}
RECIPE_BYTES_SHA="dc6484738e4997c40dba06972a891a39833a6ffcb466c5f7ceb4d0360fec99c5"
CORE_OPS={"add","sub","abs"}
UNITS={"return_fraction","utility","utility_same_units"}
EXPECTED_REGISTRY={"add":("n",["n","n"]),"sub":("n",["n","n"]),"abs":("n",["n"]),"gt":("b",["n","n"]),"lt":("b",["n","n"]),"and":("b",["b","b"]),"or":("b",["b","b"]),"not":("b",["b"])}
class Hold(ValueError):pass
def need(v,why):
 if not v:raise Hold(why)
def decode(raw):
 def bad(_):raise Hold("HOLD_NONFINITE_JSON")
 need(type(raw)is bytes and len(raw)<=131072,"HOLD_BYTES")
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
def bind(batches,recipe_raw,sources):
 need(type(batches)is dict and set(batches)==set(BATCH_PINS),"HOLD_BATCH_SET")
 need(type(recipe_raw)is bytes and sha(recipe_raw)==RECIPE_BYTES_SHA,"HOLD_RECIPE_PIN")
 recipes=decode(recipe_raw)
 need(recipes.get("scope")==SCOPE and recipes.get("schema_version")==1 and type(recipes.get("recipes"))is list,"HOLD_RECIPE_ENVELOPE")
 ids=[r["id"] for r in recipes["recipes"]];need(len(ids)==len(set(ids)),"HOLD_RECIPE_IDENTITY")
 by=[]
 for k,b in batches.items():
  need(sha(b)==BATCH_PINS[k],"HOLD_BATCH_PIN")
  by.extend(c for c in decode(b)["components"] if c["id"] in ids)
 cs=parse(canon({"schema_version":1,"components":by}))["components"];comps={c["id"]:c for c in cs}
 need(set(comps)==set(ids),"HOLD_COMPONENT_SET")
 need(type(sources)is dict and set(sources)==set(SOURCE_PINS),"HOLD_SOURCE_SET")
 for k,b in sources.items():
  p,ref,h,g=SOURCE_PINS[k];need(type(b)is bytes and sha(b)==h and git_blob(b)==g,"HOLD_SOURCE_PIN")
 # Actual existing bounded evaluator source is exact and pure; no recipe code executes.
 core=types.ModuleType("fixed_r31_numeric_core");sys.modules[core.__name__]=core
 exec(compile(sources["core"],SOURCE_PINS["core"][0],"exec"),core.__dict__)
 need(core.PRIM==EXPECTED_REGISTRY,"HOLD_PRIMITIVE_REGISTRY")
 plans={}
 for r in recipes["recipes"]:
  c=comps[r["id"]];p,ref,h,g=SOURCE_PINS[r["source_key"]]
  need(c["status"]=="hold" and c["kind"]=="evaluation" and c["dependencies"]==[] and c["parameters"]=={} and digest(c)==r["component_sha256"],"HOLD_COMPONENT_BINDING")
  need(any(q=={"path":p,"ref":ref,"blob":g} for q in c["provenance"]),"HOLD_PROVENANCE")
  body=validate_recipe(c,r,core)
  body["original_status"]="hold";body["synthetic_only"]=True
  body["recipe_batch_sha256"]=RECIPE_BYTES_SHA;body["source_sha256"]=h;body["core_sha256"]=SOURCE_PINS["core"][2]
  plans[r["id"]]={"plan_sha256":digest(body),**body}
 return core,plans,comps,recipes

def inspect_tree(x,ports,core,depth=0):
 need(type(x)is list and x and depth<=4,"HOLD_AST_DEPTH")
 if x[0]=="term":
  need(len(x)==3 and x[1]=="n" and type(x[2])is str and x[2] in ports,"HOLD_PORT_TERMINAL")
  return ports[x[2]]["unit"],1,{x[2]}
 op=x[0];need(type(op)is str and op in CORE_OPS and op in core.PRIM,"HOLD_UNSUPPORTED_OPERATOR")
 ret,arity=core.PRIM[op]
 need(ret=="n" and arity==["n"]*len(arity) and len(x)==len(arity)+1,"HOLD_AST_ARITY")
 rs=[inspect_tree(y,ports,core,depth+1) for y in x[1:]]
 unit=rs[0][0];need(all(a[0]==unit for a in rs),"HOLD_DIMENSION_MISMATCH")
 n=1+sum(a[1] for a in rs);need(n<=31,"HOLD_AST_SIZE")
 return unit,n,set().union(*(a[2] for a in rs))

def validate_recipe(c,r,core):
 need(type(r)is dict and set(r)=={"id","version","component_sha256","source_key","input_mode","context","constraints","outputs"},"HOLD_RECIPE_FIELDS")
 need(r["id"]==c["id"] and r["version"]==c["version"] and r["component_sha256"]==digest(c),"HOLD_COMPONENT_BINDING")
 mode=r["input_mode"];need(mode in ("scalar","series") and type(r["context"])is str and r["context"],"HOLD_INPUT_MODE")
 ports={p["name"]:p for p in c["inputs"]};out={p["name"]:p for p in c["outputs"]}
 need(len(ports)==len(c["inputs"]) and 1<=len(ports)<=16 and len(out)==len(c["outputs"]) and set(out)==set(r["outputs"]),"HOLD_PORT_CARDINALITY")
 need(all(p["type"]==mode and p["unit"] in UNITS and p["timeframe_seconds"] is None and p["available_at"]=="matured" for p in ports.values()),"HOLD_INPUT_SIGNATURE")
 need(all(p["type"]=="scalar" and p["unit"] in UNITS and p["timeframe_seconds"] is None and p["available_at"]=="matured" for p in out.values()),"HOLD_OUTPUT_SIGNATURE")
 need(type(r["constraints"])is list and len(r["constraints"])<=len(ports),"HOLD_CONSTRAINTS")
 for q in r["constraints"]:
  need(type(q)is dict and set(q)=={"port","rule"} and q["port"] in ports and q["rule"]=="nonnegative","HOLD_CONSTRAINT")
 specs={};used=set()
 for name,v in r["outputs"].items():
  need(type(v)is dict and set(v)=={"reduce","trees"} and v["reduce"] in ("identity","mean"),"HOLD_REDUCTION")
  trees=v["trees"];need(type(trees)is list and 1<=len(trees)<=8,"HOLD_TREE_COUNT")
  if v["reduce"]=="identity":need(mode=="scalar" and len(trees)==1,"HOLD_IDENTITY_SHAPE")
  checked=[inspect_tree(x,ports,core) for x in trees]
  need(all(a[0]==out[name]["unit"] for a in checked),"HOLD_OUTPUT_UNIT")
  for a in checked:used.update(a[2])
  specs[name]={"unit":out[name]["unit"],"reduce":v["reduce"],"trees":trees,"nodes":sum(a[1] for a in checked)}
 need(used==set(ports),"HOLD_UNCONSUMED_DECLARED_PORT")
 return {"scope":SCOPE,"component_id":c["id"],"version":c["version"],"component_sha256":digest(c),"input_mode":mode,
         "context":r["context"],"ports":ports,"outputs":specs,"constraints":r["constraints"],"recipe_sha256":digest(r)}

def number(s):
 need(type(s)is str and re.fullmatch(r"-?(?:0|[1-9][0-9]{0,6})(?:\.[0-9]{1,16})?",s) is not None,"HOLD_NUMERIC_VALUE")
 v=D(s);need(v.is_finite() and abs(v)<=1000000,"HOLD_NUMERIC_BOUND");return v
def envelope(plan,rows,cutoff=100):
 # Test helper: synthetic logical scenario IDs, not actual market availability.
 out=[]
 for i,values in enumerate(rows):
  scenario="SCENARIO_%d"%i;stream="STREAM_%d"%i
  cells={k:{"value":v,"unit":plan["ports"][k]["unit"],"matured":10,"observed":11,"recorded":12,"scenario":scenario,"stream":stream} for k,v in values.items()}
  out.append({"scenario":scenario,"stream":stream,"cells":cells})
 return {"scope":SCOPE,"context":plan["context"],"clock":"SYNTHETIC_LOGICAL_EPISODE","capital":"SYNTHETIC_COMMON","horizon":"SYNTHETIC_COMMON","cutoff":cutoff,"rows":out}

def _evaluate(plan,env,core,trusted_plans):
 need(type(plan)is dict and plan.get("component_id") in trusted_plans and canon(plan)==canon(trusted_plans[plan["component_id"]]),"HOLD_PLAN_NOT_BOUND")
 need(plan.get("plan_sha256")==digest({k:v for k,v in plan.items() if k!="plan_sha256"}),"HOLD_PLAN_INTEGRITY")
 need(type(env)is dict and set(env)=={"scope","context","clock","capital","horizon","cutoff","rows"},"HOLD_INPUT_ENVELOPE")
 need(env["scope"]==SCOPE and env["context"]==plan["context"] and env["clock"]=="SYNTHETIC_LOGICAL_EPISODE" and env["capital"]==env["horizon"]=="SYNTHETIC_COMMON","HOLD_CONTEXT")
 cut=env["cutoff"];need(type(cut)is int and cut>0,"HOLD_CUT")
 rows=env["rows"];need(type(rows)is list and 1<=len(rows)<=64 and (plan["input_mode"]!="scalar" or len(rows)==1),"HOLD_ROWS")
 cols=[];sc=set();streams=set()
 for row in rows:
  need(type(row)is dict and set(row)=={"scenario","stream","cells"},"HOLD_PAIR_ROW")
  a=row["scenario"];b=row["stream"];need(type(a)is str and a and type(b)is str and b and a not in sc and b not in streams,"HOLD_PAIR_IDENTITY")
  sc.add(a);streams.add(b);cells=row["cells"];need(type(cells)is dict and set(cells)==set(plan["ports"]),"HOLD_CELL_PORTS")
  values={}
  for k,x in cells.items():
   need(type(x)is dict and set(x)=={"value","unit","matured","observed","recorded","scenario","stream"},"HOLD_CELL_FIELDS")
   need(x["scenario"]==a and x["stream"]==b,"HOLD_PAIR_BINDING")
   need(x["unit"]==plan["ports"][k]["unit"],"HOLD_CELL_UNIT")
   mm,oo,rr=x["matured"],x["observed"],x["recorded"]
   need(all(type(t)is int and t>=0 for t in (mm,oo,rr)) and mm<=oo<=rr<cut,"HOLD_INFORMATION_NOT_MATURE")
   values[k]=number(x["value"])
  for q in plan["constraints"]:need(values[q["port"]]>=0,"HOLD_NEGATIVE_COST_BOUND")
  cols.append(values)
 result={}
 with localcontext() as d:
  d.prec=64
  for name,o in plan["outputs"].items():
   values=[core.evaluate(tree,v) for v in cols for tree in o["trees"]]
   need(all(type(x)is D and x.is_finite() for x in values),"HOLD_NON_NUMERIC_EVALUATION")
   num=values[0] if o["reduce"]=="identity" else sum(values,D(0))/D(len(values))
   need(num.is_finite() and abs(num)<=1000000,"HOLD_OUTPUT_BOUND")
   result[name]={"value":format(num,"f"),"unit":o["unit"],"numeric_evaluations":len(values)}
 return {"status":"SYNTHETIC_TYPED_EVALUATION_ONLY","plan_sha256":plan["plan_sha256"],"input_sha256":digest(env),"values":result,
         "paired_rows":len(cols),"core_evaluator":True,"real_market_conversion":"HOLD","formal_qualification":"NOT_EVALUATED"}

def evaluate(plan,env,core,trusted_plans):
 # Local fixed-run identity only. trusted_plans must be the result of bind().
 try:return _evaluate(plan,env,core,trusted_plans)
 except Hold as e:return {"status":"HOLD","reason":str(e),"values":None}
 except (ValueError,TypeError,KeyError,ArithmeticError):return {"status":"HOLD","reason":"HOLD_EVALUATOR_REJECT","values":None}
