"""Isolated synthetic source contract; intentionally has no live transport or vault implementation."""
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Mapping
from copy import deepcopy
import json
import sys
from types import MappingProxyType

ALIAS = "DF-FR-BINANCE-MAINNET-RULES-READONLY-HMAC"
ENV = "BINANCE_MAINNET_RULES_SYNTHETIC_ONLY"
VERSION = "R2"
SPOT = "api.binance.com"
UM = "fapi.binance.com"
CM = "dapi.binance.com"
# Fixed local synthetic directory, not a current exchange directory or global symbol policy.
FIXTURE_SYMBOLS = MappingProxyType({"SPOT":"FICTSPOT","UM":"FICTLINEAR","CM":"FICTINVERSE"})
FIXTURE_HOST_SYMBOL = MappingProxyType({SPOT:FIXTURE_SYMBOLS["SPOT"],UM:FIXTURE_SYMBOLS["UM"],CM:FIXTURE_SYMBOLS["CM"]})
ATTEST = (SPOT, "/sapi/v1/account/apiRestrictions")
# Exact GET routes; no generic arbitrary URL path parsing or request API.
ROUTES = {
    ATTEST: "no_symbol",
    (SPOT, "/api/v3/account/commission"): "symbol",
    (UM, "/fapi/v1/leverageBracket"): "symbol",
    (UM, "/fapi/v1/commissionRate"): "symbol",
    (UM, "/fapi/v1/symbolConfig"): "symbol",
    (UM, "/fapi/v1/accountConfig"): "no_symbol",
    (CM, "/dapi/v2/leverageBracket"): "symbol",
    (CM, "/dapi/v1/commissionRate"): "symbol",
    (CM, "/dapi/v1/positionSide/dual"): "no_symbol",
}
WRITE_FLAGS = frozenset({
 "enableWithdrawals", "enableInternalTransfer", "enableMargin",
 "enableFutures", "permitsUniversalTransfer", "enableVanillaOptions",
 "enableFixApiTrade", "enableSpotAndMarginTrading", "enablePortfolioMarginTrading"
})
ALLOWED_PERMISSION_FIELDS = WRITE_FLAGS | frozenset({"enableReading","ipRestrict","createTime","enableFixReadOnly"})

class Hold(Exception):
    """Whitelisted coarse reason, not raw exception or response details."""

def need(test, reason):
    if not test:
        raise Hold(reason)

def clean_symbol(s):
    # Scoped artificial identifiers only. Do not apply this ASCII subset to a live product directory.
    return type(s) is str and 0 < len(s) <= 96 and all(c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_" for c in s)

@dataclass(frozen=True)
class Request:
    host: str
    path: str
    method: str
    symbol: str | None = None

def check_route(r):
    need(type(r) is Request, "ROUTE_REJECTED")
    need(type(r.host) is str and type(r.path) is str and type(r.method) is str, "ROUTE_REJECTED")
    need(r.method == "GET" and (r.host,r.path) in ROUTES, "ROUTE_REJECTED")
    if ROUTES[(r.host,r.path)] == "no_symbol":
        need(r.symbol is None, "ROUTE_REJECTED")
    else:
        need(clean_symbol(r.symbol) and r.symbol == FIXTURE_HOST_SYMBOL[r.host], "ROUTE_REJECTED")

@dataclass(frozen=True)
class Response:
    host: str
    path: str
    status: int
    redirected: bool
    tls_verified: bool
    raw: bytes
    seq: int

@dataclass(frozen=True)
class FixturePolicy:
    # MOCK only. These flags are not actual authority or a real safety proof.
    eligibility: str
    products: tuple[str, ...]
    scope_symbols: Mapping[str, str]
    clock_qualified: bool = True
    tls_preflight: bool = True

@dataclass
class MockVault:
    """Returns only a synthetic receipt; never reads any actual credentials."""
    available: bool = True
    alias: str = ALIAS
    reads: int = 0
    def read_fixture_only(self, alias):
        self.reads += 1
        need(alias == ALIAS and self.alias == ALIAS and self.available is True, "CREDENTIAL_SCOPE_HOLD")
        return "SYNTHETIC_VAULT_RECEIPT"

@dataclass
class MockTransport:
    """Local dictionary only, never signs or contacts a host."""
    data: dict
    calls: list = field(default_factory=list)
    seq: int = 0
    next_override: dict = field(default_factory=dict)
    def get_fixture_only(self, r, receipt):
        check_route(r)
        need(receipt == "SYNTHETIC_VAULT_RECEIPT", "CREDENTIAL_SCOPE_HOLD")
        self.calls.append(r)
        self.seq += 1
        key=(r.host,r.path,r.symbol)
        need(key in self.data, "UNSUPPORTED_READONLY_OR_PRODUCT_HOLD")
        val=self.data[key]
        default=Response(r.host,r.path,200,False,True,json.dumps(val,ensure_ascii=True).encode("ascii"),self.seq)
        return self.next_override.get(key, default)

def unique_keys(pairs):
    ans={}
    for k,v in pairs:
        need(k not in ans, "RESPONSE_SCHEMA_HOLD")
        ans[k]=v
    return ans

def parse(r, resp, last):
    check_route(r)
    need(type(resp) is Response and resp.host==r.host and resp.path==r.path and type(resp.redirected) is bool and not resp.redirected and resp.tls_verified is True,"TRANSPORT_HOLD")
    need(type(resp.status) is int and resp.status==200,"HTTP_REJECTED_HOLD")
    need(type(resp.seq) is int and resp.seq > last, "SOURCE_ORDER_HOLD")
    need(type(resp.raw) is bytes and 0<len(resp.raw)<=2_000_000,"RESPONSE_SCHEMA_HOLD")
    try:
        obj=json.loads(resp.raw,object_pairs_hook=unique_keys,parse_constant=lambda _: (_ for _ in ()).throw(Hold("RESPONSE_SCHEMA_HOLD")))
    except Hold:
        raise
    except Exception:
        raise Hold("RESPONSE_SCHEMA_HOLD") from None
    if type(obj) is dict and ("code" in obj or "msg" in obj):
        raise Hold("UNSUPPORTED_READONLY_OR_PRODUCT_HOLD")
    return obj

def exact_bool_d(d,k):
    need(type(d) is dict and type(d.get(k)) is bool,"RESPONSE_SCHEMA_HOLD")
    return d[k]

def permission(obj):
    need(type(obj) is dict and not (set(obj)-ALLOWED_PERMISSION_FIELDS),"PERMISSION_SCHEMA_HOLD")
    need(obj.get("enableReading") is True and type(obj.get("ipRestrict")) is bool,"READONLY_PERMISSION_HOLD")
    need(all(obj.get(flag) is False for flag in WRITE_FLAGS),"WRITE_SCOPE_OR_UNKNOWN_HOLD")
    if "enableFixReadOnly" in obj:
        need(type(obj["enableFixReadOnly"]) is bool,"PERMISSION_SCHEMA_HOLD")
    if "createTime" in obj:
        need(type(obj["createTime"]) is int and obj["createTime"]>=0,"PERMISSION_SCHEMA_HOLD")
    return {"read_only":True,"ip_restricted":obj["ipRestrict"]}
    
def integer(d,k,minimum=0):
    v=d.get(k)
    need(type(v) is int and v>=minimum,"RESPONSE_SCHEMA_HOLD")
    return v

def dec(d,k,least=None,greatest=None):
    v=d.get(k)
    need(type(v) in (str,int,float) and not isinstance(v,bool) and len(str(v))<=64, "RESPONSE_SCHEMA_HOLD")
    try:
        v=Decimal(str(v))
    except InvalidOperation:
        raise Hold("RESPONSE_SCHEMA_HOLD") from None
    need(v.is_finite() and -100<=v.adjusted()<=100,"RESPONSE_SCHEMA_HOLD")
    if least is not None:
        need(v>=Decimal(str(least)),"RESPONSE_SCHEMA_HOLD")
    if greatest is not None:
        need(v<=Decimal(str(greatest)),"RESPONSE_SCHEMA_HOLD")
    return v

def row(o,s):
    if type(o) is list:
        need(len(o)==1,"RESPONSE_SCHEMA_HOLD")
        o=o[0]
    need(type(o) is dict and o.get("symbol")==s,"SYMBOL_BINDING_HOLD")
    return o

def rates(o,s,product):
    o=row(o,s)
    if product=="SPOT":
        # Fee structures are retained separately; no assumed discount applicability.
        fields=("standardCommission","specialCommission","taxCommission")
        out={}
        for f in fields:
            x=o.get(f)
            need(type(x) is dict,"RESPONSE_SCHEMA_HOLD")
            out[f]={name: str(dec(x,name,-1,1)) for name in ("maker","taker","buyer","seller")}
        d=o.get("discount")
        need(type(d) is dict and clean_symbol(d.get("discountAsset")),"RESPONSE_SCHEMA_HOLD")
        out["discount"]={"enabledForAccount":exact_bool_d(d,"enabledForAccount"),"enabledForSymbol":exact_bool_d(d,"enabledForSymbol"),"discountAsset":d["discountAsset"],"discount":str(dec(d,"discount",0,1))}
        return out
    out={k:str(dec(o,k,-1,1)) for k in ("makerCommissionRate","takerCommissionRate")}
    if "rpiCommissionRate" in o:
        need(product=="UM","RESPONSE_SCHEMA_HOLD")
        out["rpiCommissionRate"]=str(dec(o,"rpiCommissionRate",-1,1))
    return out

def brackets(o,s,product):
    o=row(o,s)
    seq=o.get("brackets")
    need(type(seq) is list and 0<len(seq)<=100,"RESPONSE_SCHEMA_HOLD")
    floor,cap=("notionalFloor","notionalCap") if product=="UM" else ("qtylFloor","qtyCap")
    out=[]
    prevcap=Decimal(0)
    prevlev=10**12
    prevmm=Decimal(0)
    for n,b in enumerate(seq,1):
        need(type(b) is dict and integer(b,"bracket",1)==n,"RESPONSE_SCHEMA_HOLD")
        lo,hi=dec(b,floor,0),dec(b,cap,0)
        lev=integer(b,"initialLeverage",1)
        mm=dec(b,"maintMarginRatio",0,1)
        cum=dec(b,"cum",0)
        need(lo==prevcap and hi>lo and lev<=prevlev and mm>=prevmm,"BRACKET_SEQUENCE_HOLD")
        out.append({"bracket":n,floor:str(lo),cap:str(hi),"initialLeverage":lev,"maintMarginRatio":str(mm),"cum":str(cum)})
        prevcap,prevlev,prevmm=hi,lev,mm
    # Documented UM and CM user bracket coefficient: raw optional scalar, no inferred
    # applicability, no second scaling of returned tiers. cum is only a raw documented
    # auxiliary/cumulative value, not a validated monetary deduction. In particular,
    # structural bracket continuity above is not proof of continuous economics.
    coef=None
    if "notionalCoef" in o:
        c=dec(o,"notionalCoef",0)
        need(c>0,"RESPONSE_SCHEMA_HOLD")
        coef=str(c)
    return {"tierUnit":"QUOTE_NOTIONAL" if product=="UM" else "BASE_ASSET_QUANTITY",
            "notionalCoef":coef,"notionalCoefSemantics":"HOLD_MULTIPLIER_APPLICATION_UNVERIFIED",
            "cumSemantics":"HOLD_RAW_CUM_UNIT_AND_ECONOMIC_CONTINUITY_UNVERIFIED",
            "economicsAdmission":"HOLD_PROJECTION_ONLY_REQUIRE_INDEPENDENT_TYPED_RULE_CHECK",
            "brackets":out}

def um_symbol(o,s):
    o=row(o,s)
    need(o.get("marginType") in ("CROSSED","ISOLATED"),"RESPONSE_SCHEMA_HOLD")
    maximum=dec(o,"maxNotionalValue",0)
    need(maximum>0,"RESPONSE_SCHEMA_HOLD")
    return {"marginType":o["marginType"],"isAutoAddMargin":exact_bool_d(o,"isAutoAddMargin"),"leverage":integer(o,"leverage",1),"maxNotionalValue":str(maximum)}

def um_account(o):
    need(type(o) is dict,"RESPONSE_SCHEMA_HOLD")
    # canTrade is ACCOUNT eligibility, not API key permission. Never change it or use it
    # to permit any order. If false/unknown the account-native fixture cannot qualify.
    need(exact_bool_d(o,"canTrade") is True,"PRODUCT_ELIGIBILITY_HOLD")
    return {"feeTier":integer(o,"feeTier"),"dualSidePosition":exact_bool_d(o,"dualSidePosition"),"multiAssetsMargin":exact_bool_d(o,"multiAssetsMargin"),"updateTime":integer(o,"updateTime")}

def cm_mode(o):
    return {"dualSidePosition":exact_bool_d(o,"dualSidePosition"),
            "symbolMarginConfig":"HOLD_NO_NARROW_DOCUMENTED_READONLY_ENDPOINT"}

@dataclass
class Result:
    """Private local synthetic result; only technical_receipt may be printed."""
    technical_receipt: dict
    snapshot: dict | None = None

def run_fixture(policy, vault, transport):
    seq,last,steps=0,0,[]
    # This module has no live entrypoint, signer, socket, requests, credential import, or persistence.
    # A caller-provided eligibility marker is synthetic only. It cannot authorize actual access.
    def request(host,path,symbol=None):
        nonlocal last
        r=Request(host,path,"GET",symbol)
        check_route(r)
        resp=transport.get_fixture_only(r,token)
        o=parse(r,resp,last)
        last=resp.seq
        steps.append((r,resp.seq))
        return o
    status="PASS_SYNTHETIC_PROJECTION_CONTRACT_ONLY"
    local=None
    try:
        need(type(policy) is FixturePolicy and type(vault) is MockVault and type(transport) is MockTransport, "SYNTHETIC_ONLY_HOLD")
        need(policy.eligibility=="FIXTURE_ELIGIBLE" and policy.clock_qualified is True and policy.tls_preflight is True, "PRODUCT_ELIGIBILITY_HOLD")
        need(type(policy.products) is tuple and policy.products and all(type(p) is str and p in FIXTURE_SYMBOLS for p in policy.products) and len(set(policy.products))==len(policy.products), "PRODUCT_ELIGIBILITY_HOLD")
        need(type(policy.scope_symbols) is dict and policy.scope_symbols=={p:FIXTURE_SYMBOLS[p] for p in policy.products},"PRODUCT_ELIGIBILITY_HOLD")
        token=vault.read_fixture_only(ALIAS)
        # Permission attestation is first logical request; no rule fetch before successful attestation.
        scope=permission(request(*ATTEST))
        private={}
        for p in policy.products:
            s=policy.scope_symbols[p]
            if p=="SPOT":
                private[p]={"symbol":s,"rates":rates(request(SPOT,"/api/v3/account/commission",s),s,p)}
            elif p=="UM":
                private[p]={"symbol":s,
                    "tiers":brackets(request(UM,"/fapi/v1/leverageBracket",s),s,p),
                    "rates":rates(request(UM,"/fapi/v1/commissionRate",s),s,p),
                    "symbolConfig":um_symbol(request(UM,"/fapi/v1/symbolConfig",s),s),
                    "accountConfig":um_account(request(UM,"/fapi/v1/accountConfig"))}
            else:
                private[p]={"symbol":s,
                    "tiers":brackets(request(CM,"/dapi/v2/leverageBracket",s),s,p),
                    "rates":rates(request(CM,"/dapi/v1/commissionRate",s),s,p),
                    "mode":cm_mode(request(CM,"/dapi/v1/positionSide/dual"))}
        local={"environment":ENV,"schema":VERSION,"scope":scope,"products":private,
               "sequence":last,"authority":"SYNTHETIC_NOT_VALID_FOR_REAL_ADMISSION",
               "economicsAdmission":"HOLD_PROJECTION_ONLY_REQUIRE_INDEPENDENT_TYPED_RULE_CHECK"}
    except Hold as e:
        status=str(e)
    except Exception:
        status="UNKNOWN_LOCAL_HOLD"  # never exception repr, response body, key or URLs
    receipt={"schema":VERSION,"environment":ENV,"status":status,
             "fixture_requests":len(transport.calls) if type(transport) is MockTransport else 0,
             "fixture_vault_reads":vault.reads if type(vault) is MockVault else 0,
             "validated_response_steps":len(steps),"local_snapshot_created":local is not None,
             "actual_network_requests":0,"actual_credential_reads":0,"actual_account_reads":0,
             "actual_orders":0,"live_admission":"HOLD_NOT_IMPLEMENTED",
             "economicsAdmission":"HOLD_PROJECTION_ONLY_REQUIRE_INDEPENDENT_TYPED_RULE_CHECK",
             "sensitive_fields_output":0}
    return Result(receipt,local)

def make_fixture():
    # Artificial identifiers and values only. Never replay a real response.
    syms=dict(FIXTURE_SYMBOLS)
    perm={k:False for k in WRITE_FLAGS}
    perm.update(enableReading=True,ipRestrict=True,enableFixReadOnly=False,createTime=1)
    r={"maker":"0.001","taker":"0.002","buyer":"0","seller":"0"}
    spot={"symbol":syms["SPOT"],"standardCommission":r.copy(),"specialCommission":r.copy(),"taxCommission":r.copy(),
           "discount":{"enabledForAccount":False,"enabledForSymbol":False,"discountAsset":"FICTFEE","discount":"0.2"}}
    ub={"symbol":syms["UM"],"notionalCoef":1.25,"brackets":[
       {"bracket":1,"initialLeverage":7,"notionalFloor":0,"notionalCap":100,"maintMarginRatio":0.009,"cum":0},
       {"bracket":2,"initialLeverage":4,"notionalFloor":100,"notionalCap":500,"maintMarginRatio":0.012,"cum":0.3}]}
    cb={"symbol":syms["CM"],"notionalCoef":1.5,"brackets":[{"bracket":1,"initialLeverage":3,"qtylFloor":0,"qtyCap":6,"maintMarginRatio":0.015,"cum":0}]}
    data={
       (*ATTEST,None):perm,
       (SPOT,"/api/v3/account/commission",syms["SPOT"]):spot,
       (UM,"/fapi/v1/leverageBracket",syms["UM"]):ub,
       (UM,"/fapi/v1/commissionRate",syms["UM"]):{"symbol":syms["UM"],"makerCommissionRate":"0.001","takerCommissionRate":"0.002","rpiCommissionRate":"0.001"},
       (UM,"/fapi/v1/symbolConfig",syms["UM"]):{"symbol":syms["UM"],"marginType":"ISOLATED","isAutoAddMargin":False,"leverage":4,"maxNotionalValue":"500"},
       (UM,"/fapi/v1/accountConfig",None):{"feeTier":1,"canTrade":True,"canDeposit":True,"canWithdraw":True,"dualSidePosition":False,"multiAssetsMargin":False,"updateTime":1,"tradeGroupId":-1},
       (CM,"/dapi/v2/leverageBracket",syms["CM"]):[cb],
       (CM,"/dapi/v1/commissionRate",syms["CM"]):{"symbol":syms["CM"],"makerCommissionRate":"0.001","takerCommissionRate":"0.002"},
       (CM,"/dapi/v1/positionSide/dual",None):{"dualSidePosition":False},
    }
    return FixturePolicy("FIXTURE_ELIGIBLE",("SPOT","UM","CM"),syms), MockVault(), MockTransport(data)

def main(args):
    if args!=["--synthetic-fixture"]:
        print(json.dumps({"status":"HOLD_NO_LIVE_ENTRYPOINT","actual_network_requests":0,"actual_credential_reads":0}))
        return 2
    result=run_fixture(*make_fixture())
    print(json.dumps(result.technical_receipt,sort_keys=True))
    return 0 if result.snapshot else 1

if __name__=="__main__":
    raise SystemExit(main(sys.argv[1:]))

