"""Synthetic-only per-world displayed-level consumption sensitivity.
Not an exchange or execution engine, no market/trading endpoints, no account ledger.
"""
import json,pathlib,hashlib
POLICIES={"PERSIST","RESET_ON_SIZE_CHANGE","HALF_RECOVERY_ON_SIZE_CHANGE"}
PRICES={"bid":999,"ask":1001}
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
class World:
    def __init__(self,policy,state=None):
        if policy not in POLICIES:raise ValueError("POLICY")
        self.s=state if state is not None else {"policy":policy,"phase":"NO_SNAPSHOT","seq":0,"max_seq":0,"last_source_t":-1,"last_order_t":-60,"display":{"bid":0,"ask":0},"consumed":{"bid":0,"ask":0},"events":{},"orders":{},"notional_cents":0,"fee_millicents":0,"total_fill":0}
        if self.s["policy"]!=policy:raise ValueError("CHECKPOINT_WRONG_POLICY")
    def size(self,level,n):
        if type(n)is not int or n<0 or level not in PRICES:raise ValueError("LEVEL")
        d=self.s["display"];c=self.s["consumed"];old=d[level]
        if n==0 or old==0:c[level]=0
        elif n!=old:
            if self.s["policy"]=="RESET_ON_SIZE_CHANGE":c[level]=0
            elif self.s["policy"]=="HALF_RECOVERY_ON_SIZE_CHANGE":c[level]=(c[level]+1)//2
        d[level]=n
    def source(self,e):
        seq,t=e["seq"],e["t"]
        if type(seq)is not int or seq<1 or type(t)is not int:raise ValueError("SOURCE_TYPE")
        key=str(seq);h=digest(e)
        if key in self.s["events"]:
            if self.s["events"][key]==h:return {"status":"SOURCE_DUPLICATE_NO_EFFECT"}
            self.s["phase"]="HOLD_CONFLICT";return {"status":"SOURCE_CONFLICT_HOLD"}
        self.s["events"][key]=h
        previous_max=self.s["max_seq"];self.s["max_seq"]=max(seq,previous_max)
        if e["type"]=="resync":
            if seq<=previous_max or t<=self.s["last_source_t"] or self.s["phase"] not in {"HOLD_GAP","HOLD_CONFLICT"}:return {"status":"RESYNC_REJECT"}
            self.s["display"]={"bid":0,"ask":0};self.s["consumed"]={"bid":0,"ask":0}
        elif self.s["phase"]=="NO_SNAPSHOT":
            if e["type"]!="snapshot" or seq!=1:return {"status":"SOURCE_NO_INITIAL_SNAPSHOT"}
        elif self.s["phase"]!="READY":return {"status":"SOURCE_HELD"}
        elif seq!=self.s["seq"]+1 or t<self.s["last_source_t"]:
            self.s["phase"]="HOLD_GAP";return {"status":"SOURCE_GAP_HOLD"}
        if e["type"] in {"snapshot","resync"}:
            self.size("bid",e["bid"]);self.size("ask",e["ask"])
        elif e["type"]=="update":self.size(e["level"],e["size"])
        else:raise ValueError("EVENT_TYPE")
        self.s["seq"]=seq;self.s["last_source_t"]=t;self.s["phase"]="READY"
        return {"status":"SOURCE_APPLIED"}
    def order(self,e):
        key=e["id"];h=digest(e);t=e["t"]
        if key in self.s["orders"]:
            if self.s["orders"][key]==h:return {"id":key,"status":"DUPLICATE_NO_EFFECT","fill":0}
            return {"id":key,"status":"ORDER_CONFLICT","fill":0}
        self.s["orders"][key]=h
        if type(t)is not int or t-self.s["last_order_t"]<60:return {"id":key,"status":"CADENCE_REFUSED","fill":0}
        self.s["last_order_t"]=t
        if self.s["phase"]!="READY" or self.s["last_source_t"]>=t:
            return {"id":key,"status":"OBSERVATION_REFUSED","fill":0}
        if e["side"] not in {"BUY","SELL"} or type(e["qty"])is not int or e["qty"]<=0:raise ValueError("ORDER")
        level="ask" if e["side"]=="BUY" else "bid"
        d=self.s["display"][level];before=self.s["consumed"][level]
        avail=max(0,d-before);q=min(e["qty"],avail)
        self.s["consumed"][level]+=q
        assert q<=avail and self.s["consumed"][level]<=max(d,before)
        n=q*PRICES[level];self.s["total_fill"]+=q;self.s["notional_cents"]+=n;self.s["fee_millicents"]+=n
        return {"id":key,"status":"FILLED" if q==e["qty"] else "PARTIAL" if q else "NO_FILL","fill":q,"remaining":e["qty"]-q,"before_consumed":before,"display":d,"available":avail,"level":level,"notional_cents":n,"fee_millicents":n}
    def apply(self,e):return self.order(e) if e["type"]=="order" else self.source(e)
