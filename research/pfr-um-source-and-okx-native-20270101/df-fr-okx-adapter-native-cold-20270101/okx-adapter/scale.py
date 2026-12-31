"""Isolated synthetic shared-stream catalog and demux. NO network or persistence.
Bridge contract: one serialized application receive; exact existing parser; each
key's writer must still durably witness independently before next recv. This
candidate only validates the planning/dispatch contract, not that writer bridge.
"""
import json, re, math, time, tracemalloc
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from collections import defaultdict, deque
from typing import Optional

class ScaleError(ValueError): pass
def need(ok, code):
    if not ok: raise ScaleError(code)
def finite(x):
    if type(x) not in (str,int): return None
    try:
        d=Decimal(x)
        return str(d) if d.is_finite() and d>0 else None
    except InvalidOperation: return None
SYM=re.compile(r'[A-Z0-9_-]{1,96}', re.ASCII)
ROUTES={'SPOT':('SPOT','MARKET_DATA_ONLY',1024,5),
        'USDM_PERPETUAL':('UM','MARKET',1024,10),
        'USDM_DELIVERY':('UM','MARKET',1024,10)}
FROZEN_BASE=frozenset({'BTC','ETH','SOL'}) # unchanged isolation scope for pilot
@dataclass(frozen=True)
class Instrument:
    product:str; symbol:str; base:Optional[str]; quote:Optional[str]
    settlement:Optional[str]; multiplier:Optional[str]; expiry:Optional[int]
    status:str; tick:Optional[str]; step:Optional[str]; onboard:Optional[int]
    underlying:Optional[str]; strike:Optional[str]; side:Optional[str]
    borrow: str
    eligible: bool
    reason: str
    @property
    def key(self): return (self.product,self.symbol)
    @property
    def route(self): return ROUTES[self.product][:2] if self.product in ROUTES else None
    @property
    def stream(self): return self.symbol.lower()+'@kline_1m'

def catalog(source, rows, now_ms):
    """Normalize documented metadata only. Missing semantics never guessed."""
    need(source in ('SPOT','UM','CM','OPTION','MARGIN'),'SOURCE')
    seen=set(); out=[]
    for row in rows:
        need(type(row)is dict and isinstance(row.get('symbol'),str) and 0<len(row['symbol'])<=96,'SYMBOL')
        s=row['symbol']; product=source; status=row.get('status','UNKNOWN')
        base=row.get('baseAsset'); quote=row.get('quoteAsset')
        settle=row.get('marginAsset') if source in ('UM','CM') else quote if source=='SPOT' else row.get('settleAsset')
        mult=None; expires=None; underlying=None; strike=None; side=None
        borrow='UNKNOWN'
        if source=='SPOT':
            # margin enabled flag isn't an available loan, keep UNKNOWN.
            product='SPOT'
        elif source in ('UM','CM'):
            ct=row.get('contractType')
            product=({'UM':'USDM_','CM':'COINM_'}[source]+
                ('PERPETUAL' if ct=='PERPETUAL' else 'DELIVERY' if ct in ('CURRENT_QUARTER','NEXT_QUARTER','CURRENT_MONTH','NEXT_MONTH') else 'UNKNOWN'))
            if source=='CM': status=row.get('contractStatus','UNKNOWN'); mult=finite(row.get('contractSize'))
            if product.endswith('DELIVERY'): expires=row.get('deliveryDate')
        elif source=='OPTION':
            product='OPTION'; underlying=row.get('underlying');strike=finite(row.get('strikePrice'));side=row.get('side')
            mult=finite(row.get('unit'));expires=row.get('expiryDate')
        else: product='MARGIN'
        need(s not in seen,'DUPLICATE_SOURCE_SYMBOL');seen.add(s)
        fs=row.get('filters',[]);need(type(fs)is list and all(type(f)is dict and isinstance(f.get('filterType'),str) for f in fs),'FILTERS')
        dic={f['filterType']:f for f in fs};need(len(dic)==len(fs),'DUPLICATE_FILTER')
        tick=finite(dic.get('PRICE_FILTER',{}).get('tickSize'))
        step=finite(dic.get('LOT_SIZE',{}).get('stepSize'))
        reason='ELIGIBLE_REFERENCE_INPUT_ONLY'
        if not SYM.fullmatch(s):reason='HOLD_UNSUPPORTED_SYMBOL_ENCODING'
        elif isinstance(base,str) and base in FROZEN_BASE: reason='HOLD_PILOT_FROZEN_SCOPE'
        elif product not in ROUTES: reason='HOLD_PRODUCT_ADAPTER_UNVERIFIED'
        elif status!='TRADING': reason='HOLD_STATUS'
        elif not (isinstance(base,str) and base and isinstance(quote,str) and quote and settle==quote and tick and step):reason='HOLD_METADATA_SEMANTICS'
        elif source=='SPOT' and row.get('isSpotTradingAllowed') is not True:reason='HOLD_SPOT_STATUS'
        elif product.endswith('DELIVERY') and (type(expires)is not int or expires<=now_ms):reason='HOLD_EXPIRED_OR_UNKNOWN'
        out.append(Instrument(product,s,base,quote,settle,mult,expires,status,tick,step,row.get('onboardDate'),underlying,strike,side,borrow,reason.startswith('ELIGIBLE'),reason))
    return tuple(out)

def plan(instruments, load_cap, stream_budget):
    """Bounded plan from measured cap (argument); no IO or automatic reconnect."""
    need(type(load_cap)is int and load_cap>0 and type(stream_budget)is int and stream_budget>=0,'BUDGET')
    groups=defaultdict(list); keys=set(); names=set(); deferred=[]
    eligible=[i for i in instruments if i.eligible]; allocated=0
    for i in sorted(eligible,key=lambda i:i.key):
        need(i.key not in keys and (i.route,i.stream) not in names,'ROUTE_ID_COLLISION')
        keys.add(i.key);names.add((i.route,i.stream))
        if allocated>=stream_budget: deferred.append(i.key);continue
        groups[i.route].append(i);allocated+=1
    shards=[]
    for route,seq in sorted(groups.items()):
        cap=min(load_cap,1024)
        for k in range(0,len(seq),cap):shards.append((route,tuple(seq[k:k+cap])))
    return shards,deferred

class ControlWindow:
    """Synthetic planner budget. Count every outbound frame including pong;
    keep an explicit reserve for mandatory pong; transport IO not implemented."""
    def __init__(self, route):
        self.max=5 if route[0]=='SPOT' else 10
        self.times=deque(); self.last=-1
    def allow(self, now_ns, kind):
        need(type(now_ns)is int and now_ns>=self.last and kind in ('CONTROL','PONG','PING'),'CONTROL_CLOCK_OR_KIND')
        self.last=now_ns
        while self.times and self.times[0]<=now_ns-1_000_000_000:self.times.popleft()
        top=self.max if kind=='PONG' else self.max-1
        if len(self.times)>=top:return False
        self.times.append(now_ns);return True

class AttemptWindow:
    """Conservative local connection-attempt policy, shared all shards, not
    an assertion of IP-wide enforcement across independently running programs."""
    def __init__(self, limit=30):
        need(type(limit)is int and 0<limit<=300,'ATTEMPT_LIMIT')
        self.limit=limit;self.times=deque();self.last=-1
    def reserve(self,now_ns):
        need(type(now_ns)is int and now_ns>=self.last,'ATTEMPT_CLOCK');self.last=now_ns
        while self.times and self.times[0]<=now_ns-300_000_000_000:self.times.popleft()
        if len(self.times)>=self.limit:return False
        self.times.append(now_ns);return True

@dataclass(frozen=True)
class SyntheticCatalogProof:
    """Caller-supplied synthetic metadata only; NOT actual catalog admission.
    Both complete snapshots must share source epoch, exact monotonic age bound,
    and unique symbol. Actual independent metadata custody remains HOLD."""
    clock_id:str
    um_symbols:frozenset
    cm_symbols:frozenset
    um_received_ns:int
    cm_received_ns:int
    max_age_ns:int
    um_complete:bool
    cm_complete:bool
    def unique_um(self,symbol,now_ns,clock_id):
        return (self.um_complete is True and self.cm_complete is True and
                type(clock_id)is str and len(clock_id)>0 and type(self.clock_id)is str and clock_id==self.clock_id and
                type(symbol)is str and SYM.fullmatch(symbol) is not None and
                type(now_ns)is int and now_ns>=0 and
                type(self.max_age_ns)is int and self.max_age_ns>0 and
                type(self.um_symbols)is frozenset and type(self.cm_symbols)is frozenset and
                all(type(s)is str and SYM.fullmatch(s) is not None for members in (self.um_symbols,self.cm_symbols) for s in members) and
                all(type(v)is int and v>=0 and 0<=now_ns-v<=self.max_age_ns for v in (self.um_received_ns,self.cm_received_ns)) and
                symbol in self.um_symbols and symbol not in self.cm_symbols)

@dataclass
class SyntheticState:
    last_label:Optional[int]=None; last_event:Optional[int]=None
    epoch:int=0; segment_count:int=0; index:int=0
    seen:int=0; closed:int=0; gap:int=0; held:bool=False; fingerprint:Optional[str]=None

class Demux:
    def __init__(self, route, instruments, parser, strict_json):
        self.route=route;self.by_stream={i.stream:i for i in instruments}
        need(len(self.by_stream)==len(instruments) and all(i.route==route and i.eligible for i in instruments),'SHARD_BIND')
        self.parser=parser; self.strict_json=strict_json
        self.states={s:SyntheticState() for s in self.by_stream}
        self.last_mono=-1; self.epoch=0;self.confirmed=set();self.shard_hold=False; self.proof=None;self.clock_id=None
    def begin(self,connected_ns,connected_wall_ns,lock_wall_ns,clock_id=None,proof=None):
        need(not self.shard_hold and all(type(v)is int and v>=0 for v in (connected_ns,connected_wall_ns,lock_wall_ns)) and connected_ns>self.last_mono and lock_wall_ns<=connected_wall_ns,'EPOCH_CLOCK_OR_HOLD')
        need(proof is None or isinstance(proof,SyntheticCatalogProof),'PROOF_TYPE')
        self.last_mono=connected_ns;self.epoch+=1;self.confirmed.clear()
        self.cn=connected_ns;self.cw=connected_wall_ns;self.lw=lock_wall_ns
        self.clock_id=clock_id;self.proof=proof
    def ack(self,names):
        # called only by adapter for independently confirmed subscription list,
        # ACK metadata in synthetic tests; no assumed actual exchange acceptance.
        need(self.epoch>0 and not self.shard_hold and type(names) in (tuple,list,set,frozenset) and all(type(n)is str for n in names) and set(names)<=set(self.by_stream),'ACK_SCOPE')
        self.confirmed.update(names)
    def accept(self,wire,rx_wall,rx_mono):
        if self.shard_hold:return 'SHARD_HOLD'
        if self.epoch==0:return 'SHARD_NOT_BEGUN'
        if type(rx_mono)is not int or rx_mono<=self.last_mono:
            self.shard_hold=True;return 'SHARD_HOLD_CLOCK'
        self.last_mono=rx_mono
        try:
            wrapper=self.strict_json(wire);need(type(wrapper)is dict and set(wrapper)=={'stream','data'},'ENVELOPE')
            s=wrapper['stream'];need(type(s)is str and s in self.by_stream and s in self.confirmed,'UNBOUND_STREAM')
            raw=wrapper['data'];need(type(raw)is dict,'PAYLOAD')
        except Exception:
            self.shard_hold=True;return 'SHARD_HOLD_UNBOUND_OR_INVALID'
        state=self.states[s];i=self.by_stream[s]
        if state.held:return 'SYMBOL_HOLD'
        state.seen+=1
        try:
            if self.route[0]=='UM':
                # Current official kline schema may omit st, unlike aggTrade.
                # Missing st is not evidence UM; avoid advancing until uniquely
                # bound to fresh complete UM+CM catalogs with a new epoch.
                if 'st' in raw:
                    need(type(raw['st']) is int and raw['st']==1,'UM_PRODUCT_MISMATCH')
                elif not (self.proof and self.proof.unique_um(i.symbol,rx_mono,self.clock_id)):
                    state.held=True;return 'SYMBOL_HOLD_UNKNOWN_PRODUCT'
            inner=json.dumps(raw,separators=(',',':'),allow_nan=False)
            row,_=self.parser(i.symbol,inner,rx_wall,rx_mono,self.cw,self.cn,1,self.lw)
            if row is None:return 'UNCLOSED'
            label=row['open_ms'];event=row['event_ms']
            fingerprint=json.dumps(raw['k'],sort_keys=True,separators=(',',':'),allow_nan=False)
            if label==state.last_label:
                need(fingerprint==state.fingerprint,'LABEL_CONFLICT')
                return 'DUPLICATE'
            if state.last_label is not None:
                need(label>state.last_label and event>state.last_event,'SOURCE_ORDER')
            gap=(state.last_label is not None and label!=state.last_label+60000)
            if state.epoch!=self.epoch or gap:
                state.segment_count+=1;state.index=0;state.epoch=self.epoch
            if gap:state.gap+=1
            state.index+=1;state.closed+=1;state.last_label=label;state.last_event=event;state.fingerprint=fingerprint
            return 'SYNTHETIC_DISPATCHED' # NOT a persisted journal receipt/witness
        except Exception:
            state.held=True;return 'SYMBOL_HOLD_CONTRACT'
