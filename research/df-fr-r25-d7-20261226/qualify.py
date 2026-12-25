import json, hashlib, re, copy, pathlib
from decimal import Decimal as D
from importlib.metadata import version
from nautilus_trader.model import (OrderBook, OrderBookDelta, OrderBookDeltas, BookOrder, BookType,
    BookAction, OrderSide, RecordFlag, InstrumentId, Price, Quantity)
P=pathlib.Path(__file__).resolve().parent
def sha(b): return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x: raise ValueError(msg)
def pairs(p):
    d={}
    for k,v in p:
        need(k not in d,"DUPLICATE_KEY");d[k]=v
    return d
def keys(x,k):
    need(type(x) is dict and set(x)==set(k.split()),"SCHEMA")
def num(x):
    need(type(x) is int and 0<=x<=10**12,"INTEGER")
    return x
def fixed(x,n,positive=False):
    need(type(x) is str and re.fullmatch(r"(?:0|[1-9][0-9]{0,5})\.[0-9]{"+str(n)+r"}",x) is not None,"DECIMAL")
    d=D(x);need(not positive or d>0,"PRICE");return d
def validate(raw):
    v=json.loads(raw,object_pairs_hook=pairs)
    keys(v,"profile instrument snapshot updates")
    need(v["profile"]=="SYNTHETIC_USDM_DEPTH_V1" and v["instrument"]=="SYNTH.BINANCE","SCOPE")
    s=v["snapshot"];keys(s,"lastUpdateId event_ms observed_ms bids asks")
    need(type(v["updates"]) is list and len(v["updates"])==2,"FIXTURE_COUNT")
    result=[];prev=num(s["lastUpdateId"]);last_obs=-1
    for i,e in enumerate([s]+v["updates"]):
        if i:
            keys(e,"U u pu event_ms observed_ms bids asks")
            U,u,pu=map(num,(e["U"],e["u"],e["pu"]))
            need(U<=u and u>prev and (U<=prev<=u if i==1 else pu==prev),"SEQUENCE")
            prev=u
        t,o=num(e["event_ms"]),num(e["observed_ms"])
        need(o>=t and o>last_obs,"TIME");last_obs=o
        levels=[]
        for side in ("bids","asks"):
            need(type(e[side]) is list,"LEVELS")
            seen=set()
            for pair in e[side]:
                need(type(pair) is list and len(pair)==2,"LEVEL")
                p,q=pair
                d,z=fixed(p,2,True),fixed(q,6)
                need(d not in seen and (i or z>0),"LEVEL_CONFLICT");seen.add(d)
                levels.append((side,p,q))
        need(bool(levels),"EMPTY_EVENT")
        result.append((e,prev,t,o,levels))
    return result
def native(raw,pin):
    need(sha(raw)==pin,"RAW_PIN")
    src=validate(raw)
    ins=InstrumentId.from_str("SYNTH.BINANCE")
    book=OrderBook(ins,BookType.L2_MBP)
    rows=[]
    for i,(e,seq,t,o,levels) in enumerate(src):
        ds=[]
        if i==0: ds.append(OrderBookDelta.clear(ins,seq,t*10**6,o*10**6))
        for j,(side,p,q) in enumerate(levels):
            fl=(RecordFlag.F_SNAPSHOT.value if not i else 0) | (RecordFlag.F_LAST.value if j==len(levels)-1 else 0)
            act=BookAction.ADD if not i else BookAction.DELETE if D(q)==0 else BookAction.UPDATE
            order=BookOrder(OrderSide.BUY if side=="bids" else OrderSide.SELL,Price.from_str(p),Quantity.from_str(q),0)
            need(order.price.as_decimal()==D(p) and order.size.as_decimal()==D(q),"NATIVE_PRECISION")
            ds.append(OrderBookDelta(ins,act,order,fl,seq,t*10**6,o*10**6))
        group=OrderBookDeltas(ins,ds)
        need(group.sequence==seq and group.ts_event==t*10**6 and group.ts_init==o*10**6,"NATIVE_METADATA")
        need(group.flags&128 and group.is_snapshot==(i==0),"NATIVE_FLAGS")
        book.apply_deltas(group)
        def view(side):
            return sorted([[str(D(str(k))),str(D(str(v)))] for k,v in side.items()])
        rows.append({"identity":{k:e[k] for k in ("lastUpdateId","U","u","pu") if k in e},
          "event_ns":group.ts_event,"observed_ns":group.ts_init,"sequence":group.sequence,
          "flags":[d.flags for d in ds],"bids":view(book.bids_to_dict()),"asks":view(book.asks_to_dict()),
          "historical_available":None,"strategy_eligible":False})
    return rows
def main():
    raw=(P/"fixture.json").read_bytes()
    pin="b6abc4e06fdb5cc2969947a4fe4def7123d0aaffe0f5d41de71cce0fdcc53559"
    need(version("nautilus-trader")=="2.0.0rc11","VERSION")
    rows=native(raw,pin)
    expected=[([("1000.00","2")],[("1000.10","3")]),([("1000.00","1.5")],[("1000.20","4.25")]),([("1000.00","1.234567")],[("1000.20","4.25")])]
    for row,(b,a) in zip(rows,expected,strict=True):
        norm=lambda s:[tuple(map(D,p)) for p in s]
        need(norm(row["bids"])==norm(b) and norm(row["asks"])==norm(a),"LITERAL_ORACLE")
    base=json.loads(raw)
    checks=[]
    def reject(name,mut,why):
        v=copy.deepcopy(base);mut(v);b=json.dumps(v).encode()
        try:native(b,sha(b))
        except ValueError as ex:need(str(ex)==why,name+":"+str(ex));checks.append(name)
        else:raise AssertionError(name)
    reject("missing_U",lambda v:v["updates"][0].pop("U"),"SCHEMA")
    reject("missing_observed",lambda v:v["updates"][0].pop("observed_ms"),"SCHEMA")
    reject("wrong_profile",lambda v:v.update(profile="real"),"SCOPE")
    reject("gap",lambda v:v["updates"][1].update(pu=100),"SEQUENCE")
    reject("replay",lambda v:v["updates"].__setitem__(1,copy.deepcopy(v["updates"][0])),"SEQUENCE")
    reject("bad_overlap",lambda v:v["updates"][0].update(U=101),"SEQUENCE")
    reject("pre_event_observed",lambda v:v["updates"][0].update(observed_ms=999),"TIME")
    reject("float",lambda v:v["snapshot"]["bids"][0].__setitem__(0,1000.0),"DECIMAL")
    reject("excess_precision",lambda v:v["updates"][1]["bids"][1].__setitem__(1,"1.2345678"),"DECIMAL")
    reject("duplicate_level",lambda v:v["updates"][1]["bids"].append(["1000.00","2.000000"]),"LEVEL_CONFLICT")
    reject("empty_event",lambda v:v["updates"][1].update(bids=[]),"EMPTY_EVENT")
    reject("normalized_rows",lambda v:v.pop("snapshot"),"SCHEMA")
    for b,why,n in [(raw+b" ","RAW_PIN","raw_mutation"),(raw.replace(b'"u":101',b'"u":101,"u":101'),"DUPLICATE_KEY","duplicate_key")]:
        try:native(b,pin if why=="RAW_PIN" else sha(b))
        except ValueError as ex:need(str(ex)==why,n);checks.append(n)
        else:raise AssertionError(n)
    print(json.dumps({"status":"PASS_SCOPED_SYNTHETIC","raw_sha256":pin,"rows":rows,"rejections":checks,"real_requests":0,"real_orders":0,"formal_acceptance":"HOLD"},sort_keys=True,separators=(",",":")))
if __name__=="__main__":main()
