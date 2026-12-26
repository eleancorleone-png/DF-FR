import pathlib,json,hashlib
from decimal import Decimal as D
import native_i2 as N
import ir
p=pathlib.Path(__file__).parent
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(p/"freeze.json").read_bytes();assert sha(raw)=="3889d12dac561b429d1f25d7bba8cb8633d55dc0895b2d7e6e4e3d35a278044c"
f=json.loads(raw)
for n,pin in [("native_i2.py",f["native_sha"]),("panel.json",f["panel_sha"]),("ir.py",f["ir_sha"]),("bounded_ast.py",f["ast_sha"])]:assert sha((p/n).read_bytes())==pin
panel=json.loads((p/"panel.json").read_bytes())
out=[]
for case in panel["cases"]:
    try:ir.activate(case["compiled"])
    except ValueError as e:assert str(e)=="COMPILER_CANNOT_GRANT_QUALIFICATION"
    else:raise AssertionError("ACTIVATION")
    try:
        r=N.run_case(case,panel["rows"],panel["depths"])
        rawr=json.dumps(r,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
        (p/(case["arm"]+".json")).write_bytes(rawr)
        info={"arm":case["arm"],"candidate":case["candidate"],"status":r["status"],"sha256":sha(rawr),"metrics":r.get("metrics"),"error":r.get("error")}
    except Exception as e:info={"arm":case["arm"],"status":"HOLD_EXCEPTION","error":type(e).__name__+":"+str(e)[:200]}
    out.append(info)
    if info["status"]!="PASS_SCOPED":break
print(json.dumps({"status":"PASS_SCOPED" if len(out)==3 and all(x["status"]=="PASS_SCOPED" for x in out) and out[-1]["metrics"]["submitted_orders"]==0 else "HOLD","arms":out,"actual_native_cases":len(out),"formal_activation":False,"real_orders":0},sort_keys=True))
