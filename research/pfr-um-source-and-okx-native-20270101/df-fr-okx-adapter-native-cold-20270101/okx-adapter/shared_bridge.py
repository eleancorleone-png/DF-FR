"""Isolated combined-frame receive bridge candidate, no transport creation.
Retains exact outer wire for committed closed rows in existing journal envelope.
Open/unclosed, refused and duplicate frames keep existing journal semantics.
Actual market source identity and per-source lock/DB durability NOT qualified.
"""
import json,time
from dataclasses import dataclass

class BridgeError(ValueError): pass
def require(ok,code):
    if not ok: raise BridgeError(code)

@dataclass(frozen=True)
class BoundRoute:
    shard_id:str
    market_key:tuple
    source:str
    symbol:str
    stream:str
    parser:object
    strict_json:object
    identity_guard:object
    def __post_init__(self):
        require(type(self.shard_id)is str and len(self.shard_id)>0 and type(self.market_key)is tuple and len(self.market_key)==2 and all(type(x)is str and len(x)>0 for x in self.market_key),'IDENTITY')
        require(type(self.symbol)is str and self.market_key[1]==self.symbol and type(self.stream)is str and self.stream==self.symbol.lower()+'@kline_1m','STREAM_BINDING')
        require(type(self.source)is str and 0<len(self.source)<=1024 and all(callable(x) for x in (self.parser,self.strict_json,self.identity_guard)),'SOURCE_BINDING')
    def unwrap(self,outer):
        wrapped=self.strict_json(outer)
        require(type(wrapped)is dict and set(wrapped)=={'stream','data'} and wrapped['stream']==self.stream and type(wrapped['data'])is dict,'COMBINED_ENVELOPE')
        raw=wrapped['data']
        # Caller supplies independently source-bound product guard. Never
        # infer actual UM/CM product identity from this shard name.
        require(self.identity_guard(raw) is True,'PRODUCT_IDENTITY_HOLD')
        return raw
    def validate(self,outer,rx_wall,rx_mono,connected_wall,connected_mono,index,lock_wall):
        raw=self.unwrap(outer)
        inner=json.dumps(raw,separators=(',',':'),allow_nan=False)
        row,strict=self.parser(self.symbol,inner,rx_wall,rx_mono,connected_wall,connected_mono,index,lock_wall)
        if row is not None:
            require(type(row)is dict and row.get('payload')==raw and row.get('wire_text')==inner and 'combined_wire_text' not in row,'PARSER_CONTRACT')
            # Exact original text. The inner canonicalized parser string alone
            # is not the source wire. Stored only with admitted closed rows.
            row=dict(row);row['combined_wire_text']=outer
        return row,strict
    def writer(self,journal,path,connected_mono,connected_wall,lock_wall):
        return journal.Writer(path,connected_mono,connected_wall,lock_wall,source=self.source,validator_fn=self.validate)

@dataclass(frozen=True)
class Lane:
    route:BoundRoute
    writer:object
    advance:object

class SharedReceiveBridge:
    """One serial recv call per shard; no socket, thread or unbounded queue."""
    KNOWN_NO_CONSUMER=frozenset({'UNCLOSED_NOT_STORED','REPLAY_NO_RECOMPUTE'})
    LOCAL_CLOSED_HOLD=frozenset({'HOLD_SOURCE_CONTRACT','HOLD_SOURCE_LABEL_CONFLICT','HOLD_SOURCE_ORDER','HOLD_CAPACITY_NO_PRUNE'})
    def __init__(self,lanes,strict_json,*,mono=time.monotonic_ns,wall=time.time_ns):
        require(type(lanes) in (tuple,list) and len(lanes)>0 and all(type(x)is Lane for x in lanes),'LANES')
        require(all(callable(x) for x in (strict_json,mono,wall)),'CLOCK_OR_PARSER')
        self.lanes={};keys=set();sources=set();paths=set();shards=set();epochs=set()
        for l in lanes:
            r=l.route;w=l.writer
            require(type(r)is BoundRoute and callable(l.advance) and r.strict_json is strict_json,'LANE_BIND')
            require(w.source==r.source and w.valid==r.validate and w.fd is not None and type(w.generation)is int and w.generation>=1,'WRITER_NOT_BOUND_OR_ACTIVE')
            epoch=(w.cn,w.cw,w.lw)
            require(all(type(v)is int and v>=0 for v in epoch) and w.lw<=w.cw,'WRITER_EPOCH')
            epochs.add(epoch)
            path=str(w.path.resolve())
            require(r.stream not in self.lanes and r.market_key not in keys and r.source not in sources and path not in paths,'DUPLICATE_LANE')
            self.lanes[r.stream]=l;keys.add(r.market_key);sources.add(r.source);paths.add(path);shards.add(r.shard_id)
        require(len(shards)==1 and len(epochs)==1,'SHARD_SCOPE_OR_EPOCH')
        self.strict_json=strict_json;self.mono=mono;self.wall=wall
        self.blocked=set();self.stopped=False;self.busy=False;self.last_done=next(iter(epochs))[0]
    def hold(self,code):
        self.stopped=True
        return {'status':code,'writer_called':False}
    def receive_once(self,recv):
        """recv is the existing observed feed bound by the caller; no new IO route.
        Any uncertain commit/witness or shard clock loss stops this instance.
        Known local source failures fence that symbol only. No automatic rebind.
        """
        if self.stopped:return {'status':'SHARD_ALREADY_HELD','writer_called':False}
        if self.busy:return self.hold('SHARD_HOLD_REENTRANT')
        self.busy=True
        try:
            try:outer=recv()
            except Exception:
                self.stopped=True
                raise # outer supervisor retains existing transport classifier
            if self.stopped:return {'status':'SHARD_HOLD_REENTRANT','writer_called':False}
            rx_mono=self.mono();rx_wall=self.wall()
            if type(rx_mono)is not int or rx_mono<=self.last_done or type(rx_wall)is not int or rx_wall<0:
                return self.hold('SHARD_HOLD_RECEIVE_CLOCK')
            try:
                wrapped=self.strict_json(outer)
                require(type(wrapped)is dict and set(wrapped)=={'stream','data'} and type(wrapped['stream'])is str and wrapped['stream'] in self.lanes,'UNBOUND_COMBINED_FRAME')
                stream=wrapped['stream']
            except Exception:
                return self.hold('SHARD_HOLD_UNBOUND_COMBINED_FRAME')
            if stream in self.blocked:
                self.last_done=rx_mono
                return {'status':'SKIP_BLOCKED_SYMBOL','writer_called':False}
            lane=self.lanes[stream]
            try:out=lane.writer.observe(outer,rx_wall,rx_mono,lane.advance)
            except Exception:
                self.stopped=True
                return {'status':'SHARD_HOLD_WRITER_OUTCOME_UNKNOWN','writer_called':True}
            done=self.mono()
            if self.stopped or type(done)is not int or done<=rx_mono or type(out)is not dict:
                self.stopped=True
                return {'status':'SHARD_HOLD_WRITER_OUTCOME_UNKNOWN','writer_called':True}
            self.last_done=done
            st=out.get('status')
            if st=='COMMITTED_SHARED_OBSERVATION_AND_CONSUMER':
                if out.get('consumer_called') is True and out.get('witness_persisted') is True:
                    return {'status':st,'writer_called':True,'witness_persisted':True}
            elif type(st)is str and st in self.KNOWN_NO_CONSUMER and out.get('consumer_called') is False:
                return {'status':st,'writer_called':True}
            elif type(st)is str and st in self.LOCAL_CLOSED_HOLD and out.get('consumer_called') is False:
                self.blocked.add(stream)
                return {'status':st,'writer_called':True}
            self.stopped=True
            return {'status':'SHARD_HOLD_WRITER_OR_WITNESS_UNKNOWN','writer_called':True}
        finally:self.busy=False
