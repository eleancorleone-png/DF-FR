"""Directed contract tests using only locally generated synthetic fixtures."""
import sys
import pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import rules_fixture as m
from dataclasses import replace
import json
import ast
import subprocess

n=0
def ck(x):
    global n
    if not x:
        raise AssertionError("synthetic control failed: "+str(n+1))
    n+=1

def case(mutate=None, wanted=None, calls=None, reads=None):
    p,v,t=m.make_fixture()
    if mutate:
        p,v,t=mutate(p,v,t)
    r=m.run_fixture(p,v,t)
    if wanted: ck(r.technical_receipt["status"]==wanted)
    if calls is not None: ck(len(t.calls)==calls)
    if reads is not None: ck(v.reads==reads)
    ck(r.technical_receipt["actual_network_requests"]==r.technical_receipt["actual_credential_reads"]==r.technical_receipt["actual_account_reads"]==r.technical_receipt["actual_orders"]==0)
    ck(r.technical_receipt["sensitive_fields_output"]==0)
    if not r.technical_receipt["status"].startswith("PASS"):
        ck(r.snapshot is None)
    return p,v,t,r

def alter_permission(key,value):
    def f(p,v,t):
        t.data[(*m.ATTEST,None)][key]=value
        return p,v,t
    return f

def delete_permission(key):
    def f(p,v,t):
        del t.data[(*m.ATTEST,None)][key]
        return p,v,t
    return f

def alter_rule(key, mutate):
    def f(p,v,t):
        mutate(t.data[key])
        return p,v,t
    return f

def override_response(key, response):
    def f(p,v,t):
        t.next_override[key]=response
        return p,v,t
    return f

# Native entrypoint uses mocked credential and provider; local output never printed.
p,v,t,r=case(wanted="PASS_SYNTHETIC_PROJECTION_CONTRACT_ONLY",calls=9,reads=1)
ck(t.calls[0]==m.Request(*m.ATTEST,"GET"))
ck(all(q.method=="GET" and q.host in (m.SPOT,m.UM,m.CM) and (q.host,q.path) in m.ROUTES for q in t.calls))
ck(r.snapshot["scope"]=={"read_only":True,"ip_restricted":True})
ck(r.snapshot["products"]["UM"]["tiers"]["tierUnit"]=="QUOTE_NOTIONAL")
ck(r.snapshot["products"]["CM"]["tiers"]["tierUnit"]=="BASE_ASSET_QUANTITY")
ck(r.snapshot["products"]["UM"]["tiers"]["notionalCoef"]=="1.25")
ck(r.snapshot["products"]["CM"]["mode"]["symbolMarginConfig"].startswith("HOLD_"))
ck(set(r.snapshot["products"]["UM"]["accountConfig"])=={"feeTier","dualSidePosition","multiAssetsMargin","updateTime"})
ck("canWithdraw" not in json.dumps(r.snapshot) and "tradeGroupId" not in json.dumps(r.snapshot) and "canDeposit" not in json.dumps(r.snapshot))
tech=json.dumps(r.technical_receipt)
ck(not any(x in tech for x in ("FICTLINEAR","FICTSPOT","0.001","feeTier","maxNotionalValue",m.ALIAS)))
# Scope attestation: each toggled or missing write permission must fail BEFORE any rules.
for f in sorted(m.WRITE_FLAGS):
    case(alter_permission(f,True),"WRITE_SCOPE_OR_UNKNOWN_HOLD",1,1)
    case(delete_permission(f),"WRITE_SCOPE_OR_UNKNOWN_HOLD",1,1)
case(alter_permission("enableReading",False),"READONLY_PERMISSION_HOLD",1,1)
case(alter_permission("enableOtherProductTrading",True),"PERMISSION_SCHEMA_HOLD",1,1)
case(alter_permission("enableFutures","false"),"WRITE_SCOPE_OR_UNKNOWN_HOLD",1,1)
case(alter_permission("ipRestrict","false"),"READONLY_PERMISSION_HOLD",1,1)
case(alter_permission("enableFixReadOnly",None),"PERMISSION_SCHEMA_HOLD",1,1)
# Read-only without fixed IP is not falsely called trade permission; no real admission exists.
_,_,_,r=case(alter_permission("ipRestrict",False),"PASS_SYNTHETIC_PROJECTION_CONTRACT_ONLY",9,1)
ck(r.snapshot["scope"]["ip_restricted"] is False)
case(lambda p,v,t:(replace(p,eligibility="UNKNOWN"),v,t),"PRODUCT_ELIGIBILITY_HOLD",0,0)
case(lambda p,v,t:(replace(p,clock_qualified=False),v,t),"PRODUCT_ELIGIBILITY_HOLD",0,0)
case(lambda p,v,t:(replace(p,tls_preflight=False),v,t),"PRODUCT_ELIGIBILITY_HOLD",0,0)
case(lambda p,v,t:(replace(p,products=("PM",),scope_symbols={"PM":"FICT"}),v,t),"PRODUCT_ELIGIBILITY_HOLD",0,0)
case(lambda p,v,t:(p,replace(v,alias="SYNTHETIC-DEMO-ALIAS"),t),"CREDENTIAL_SCOPE_HOLD",0,1)
case(lambda p,v,t:(p,replace(v,available=False),t),"CREDENTIAL_SCOPE_HOLD",0,1)
# Exact route guard denies write methods, trading or data beyond minimum, alias domains, redirects.
for req in (
    m.Request(m.UM,"/fapi/v1/leverageBracket","POST","FICT"),
    m.Request("fapi.binance.com.evil.invalid","/fapi/v1/leverageBracket","GET","FICT"),
    m.Request("demo-fapi.binance.com","/fapi/v1/leverageBracket","GET","FICT"),
    m.Request(m.UM,"/fapi/v1/order","GET","FICT"),
    m.Request(m.UM,"/fapi/v1/order","POST","FICT"),
    m.Request(m.CM,"/dapi/v1/account","GET"),
    m.Request(m.UM,"/fapi/v2/account","GET"),
    m.Request(m.CM,"/dapi/v1/positionRisk","GET","FICT"),
    m.Request(m.CM,"/dapi/v1/leverageBracket","GET","FICT"),
    m.Request(m.SPOT,"/api/v3/account","GET"),
    m.Request(m.SPOT,"/sapi/v1/account/apiRestrictions","GET","FICT"),
    m.Request(m.UM,"/fapi/v1/symbolConfig","GET"),
    m.Request(m.UM,"/fapi/v1/symbolConfig?symbol=FICT","GET","FICT"),
    m.Request(m.UM,"/fapi/v1/symbolConfig","GET","FICT\n"),
):
    try: m.check_route(req)
    except m.Hold as e: ck(str(e)=="ROUTE_REJECTED")
    else: ck(False)
k=(*m.ATTEST,None)
for resp,reason in (
    (m.Response(m.SPOT,m.ATTEST[1],403,False,True,b'{"detail":"do not print"}',1),"HTTP_REJECTED_HOLD"),
    (m.Response(m.SPOT,m.ATTEST[1],200,True,True,b'{}',1),"TRANSPORT_HOLD"),
    (m.Response("other.invalid",m.ATTEST[1],200,False,True,b'{}',1),"TRANSPORT_HOLD"),
    (m.Response(m.SPOT,m.ATTEST[1],200,False,False,b'{}',1),"TRANSPORT_HOLD"),
    (m.Response(m.SPOT,m.ATTEST[1],200,False,True,b'{"code":-2015,"msg":"never output"}',1),"UNSUPPORTED_READONLY_OR_PRODUCT_HOLD"),
    (m.Response(m.SPOT,m.ATTEST[1],200,False,True,b'{"enableReading":true,"enableReading":false}',1),"RESPONSE_SCHEMA_HOLD"),
    (m.Response(m.SPOT,m.ATTEST[1],200,False,True,b'{"v":NaN}',1),"RESPONSE_SCHEMA_HOLD"),
    (m.Response(m.SPOT,m.ATTEST[1],200,False,True,b'<html>not json</html>',1),"RESPONSE_SCHEMA_HOLD"),
    (m.Response(m.SPOT,m.ATTEST[1],200,False,True,b'{}',0),"SOURCE_ORDER_HOLD"),
):
    case(override_response(k,resp),reason,1,1)
u=(m.UM,"/fapi/v1/leverageBracket","FICTLINEAR")
case(alter_rule(u,lambda o:o.update(symbol="WRONG")),"SYMBOL_BINDING_HOLD",3,1)
case(alter_rule(u,lambda o:o["brackets"][1].update(notionalFloor=99)),"BRACKET_SEQUENCE_HOLD",3,1)
case(alter_rule(u,lambda o:o["brackets"][1].update(initialLeverage=8)),"BRACKET_SEQUENCE_HOLD",3,1)
case(alter_rule(u,lambda o:o["brackets"][1].update(maintMarginRatio=0.002)),"BRACKET_SEQUENCE_HOLD",3,1)
case(alter_rule(u,lambda o:o["brackets"][1].update(cum="-1")),"RESPONSE_SCHEMA_HOLD",3,1)
case(alter_rule(u,lambda o:o["brackets"][1].pop("cum")),"RESPONSE_SCHEMA_HOLD",3,1)
case(alter_rule(u,lambda o:o.update(notionalCoef=0)),"RESPONSE_SCHEMA_HOLD",3,1)
rate=(m.UM,"/fapi/v1/commissionRate","FICTLINEAR")
case(alter_rule(rate,lambda o:o.update(takerCommissionRate="NaN")),"RESPONSE_SCHEMA_HOLD",4,1)
case(alter_rule(rate,lambda o:o.pop("makerCommissionRate")),"RESPONSE_SCHEMA_HOLD",4,1)
case(alter_rule(rate,lambda o:o.update(takerCommissionRate=True)),"RESPONSE_SCHEMA_HOLD",4,1)
case(override_response(rate,m.Response(m.UM,rate[1],200,False,True,b'{"code":-2015,"msg":"permission"}',4)),"UNSUPPORTED_READONLY_OR_PRODUCT_HOLD",4,1)
case(override_response(rate,m.Response(m.UM,rate[1],200,False,True,b'{}',2)),"SOURCE_ORDER_HOLD",4,1)
def unavailable(p,v,t):
    del t.data[rate]
    return p,v,t
case(unavailable,"UNSUPPORTED_READONLY_OR_PRODUCT_HOLD",4,1)
acc=(m.UM,"/fapi/v1/accountConfig",None)
case(alter_rule(acc,lambda o:o.update(canTrade=False)),"PRODUCT_ELIGIBILITY_HOLD",6,1)
case(alter_rule(acc,lambda o:o.update(multiAssetsMargin="false")),"RESPONSE_SCHEMA_HOLD",6,1)
# Local minimization: allowed field is selected, random response extras never emitted.
_,_,_,r=case(alter_rule(acc,lambda o:o.update(extra_private_balance="SYNTH_PRIVATE_TEST_MARKER")),"PASS_SYNTHETIC_PROJECTION_CONTRACT_ONLY",9,1)
ck("SYNTH_PRIVATE_TEST_MARKER" not in json.dumps(r.snapshot))
# R2 directed corrections: prehash type checks, fixed local directory, raw UM/CM tier projections.
for req in (
    m.Request([], "/fapi/v1/leverageBracket", "GET", "FICTLINEAR"),
    m.Request(m.UM, {}, "GET", "FICTLINEAR"),
    m.Request(m.UM, "/fapi/v1/leverageBracket", ["GET"], "FICTLINEAR"),
    m.Request(m.UM, "/fapi/v1/leverageBracket", "GET", ["FICTLINEAR"]),
    m.Request(m.UM, "/fapi/v1/leverageBracket", "GET", "FICTLINEAR&x=1"),
    m.Request(m.UM, "/fapi/v1/leverageBracket", "GET", "FICTLINEAR/"),
    m.Request(m.UM, "/fapi/v1/leverageBracket", "GET", "FICTLINEAR%26x"),
    m.Request(m.UM, "/fapi/v1/leverageBracket", "GET", "FICTLINEAR?"),
    m.Request(m.UM, "/fapi/v1/leverageBracket", "GET", "FICTLINEAR#"),
    m.Request(m.UM, "/fapi/v1/leverageBracket", "GET", "FICTLINEAR:"),
    m.Request(m.UM, "/fapi/v1/leverageBracket", "GET", "FICTLINEAR+"),
    m.Request(m.UM, "/fapi/v1/leverageBracket", "GET", "FICTSPOT"),
    m.Request(m.UM, "/fapi/v1/leverageBracket", "GET", "FICTOTHER"),
):
    try: m.check_route(req)
    except m.Hold as e: ck(str(e)=="ROUTE_REJECTED")
    else: ck(False)
m.check_route(m.Request(m.UM,"/fapi/v1/leverageBracket","GET","FICTLINEAR")); ck(True)
case(lambda p,v,t:(replace(p,products=("UM",),scope_symbols={"UM":"FICTOTHER"}),v,t),"PRODUCT_ELIGIBILITY_HOLD",0,0)
case(lambda p,v,t:(replace(p,products=("UM",),scope_symbols={"UM":"FICTLINEAR&x=1"}),v,t),"PRODUCT_ELIGIBILITY_HOLD",0,0)
case(lambda p,v,t:(replace(p,products=([],),scope_symbols={}),v,t),"PRODUCT_ELIGIBILITY_HOLD",0,0)
_,_,_,r=case(wanted="PASS_SYNTHETIC_PROJECTION_CONTRACT_ONLY",calls=9,reads=1)
ck(r.snapshot["products"]["CM"]["tiers"]["notionalCoef"]=="1.5")
for product in ("UM","CM"):
    tier=r.snapshot["products"][product]["tiers"]
    ck(tier["economicsAdmission"].startswith("HOLD_PROJECTION_ONLY"))
    ck(tier["notionalCoefSemantics"].startswith("HOLD_"))
    ck(tier["cumSemantics"].startswith("HOLD_"))
ck(r.snapshot["economicsAdmission"].startswith("HOLD_PROJECTION_ONLY"))
ck(r.technical_receipt["economicsAdmission"].startswith("HOLD_PROJECTION_ONLY"))
cm=(m.CM,"/dapi/v2/leverageBracket","FICTINVERSE")
_,_,_,r=case(alter_rule(cm,lambda o:o[0].pop("notionalCoef")),"PASS_SYNTHETIC_PROJECTION_CONTRACT_ONLY",9,1)
ck(r.snapshot["products"]["CM"]["tiers"]["notionalCoef"] is None)
case(alter_rule(cm,lambda o:o[0].update(notionalCoef=0)),"RESPONSE_SCHEMA_HOLD",7,1)
case(alter_rule(cm,lambda o:o[0].update(notionalCoef=True)),"RESPONSE_SCHEMA_HOLD",7,1)
# Deliberately wrong raw cumulative deduction does NOT imply economically valid tiers:
# projection keeps this counterexample traceable, but admission to economics is always HOLD.
_,_,_,r=case(alter_rule(u,lambda o:o["brackets"][1].update(cum=12345)),"PASS_SYNTHETIC_PROJECTION_CONTRACT_ONLY",9,1)
ck(r.snapshot["products"]["UM"]["tiers"]["brackets"][1]["cum"]=="12345")
ck(r.snapshot["products"]["UM"]["tiers"]["cumSemantics"].startswith("HOLD_"))
ck(r.snapshot["economicsAdmission"].startswith("HOLD_PROJECTION_ONLY"))
# CLI success and no-arguments/live attempt fail: process only technical receipt, no actual action.
src=pathlib.Path(m.__file__)
for args,code,status in (
    (["--synthetic-fixture"],0,"PASS_SYNTHETIC_PROJECTION_CONTRACT_ONLY"),
    ([],2,"HOLD_NO_LIVE_ENTRYPOINT"),
    (["--actual"],2,"HOLD_NO_LIVE_ENTRYPOINT"),
):
    x=subprocess.run([sys.executable,"-B",str(src),*args],capture_output=True,text=True,check=False)
    ck(x.returncode==code and not x.stderr)
    o=json.loads(x.stdout)
    ck(o["status"]==status and o["actual_network_requests"]==0 and o["actual_credential_reads"]==0)
    ck(not any(a in x.stdout for a in ("FICTLINEAR","FICTSPOT","0.001","SYNTH_PRIVATE_TEST_MARKER",m.ALIAS)))
# No transport, signing or vault import in source. This is source-only by construction.
tree=ast.parse(src.read_text("utf-8"))
mods={a.name.split(".")[0] for p in ast.walk(tree) if isinstance(p,ast.Import) for a in p.names}
mods|={p.module.split(".")[0] for p in ast.walk(tree) if isinstance(p,ast.ImportFrom)}
ck(not (mods & {"requests","urllib","http","socket","ssl","hmac","keyring","win32cred","os","subprocess","ctypes"}))
print(json.dumps({"status":"PASS_SYNTHETIC_DIRECTED_CONTROLS","assertions":n,"actual_network_requests":0,"actual_credential_reads":0,"actual_account_reads":0,"actual_orders":0,"live_admission":"HOLD_NOT_IMPLEMENTED"},sort_keys=True))

