"""Narrow deterministic candidate: projected mark/funding feed, not settlement."""
from dataclasses import dataclass
from decimal import Decimal
from bisect import bisect_left
from collections.abc import Iterable

@dataclass(frozen=True)
class MarkObservation:
    received_ns: int
    event_ms: int
    symbol: str
    mark: Decimal
    index: Decimal
    projected_funding: Decimal
    next_funding_ms: int
    def __post_init__(self):
        for v in (self.received_ns,self.event_ms,self.next_funding_ms):
            if type(v) is not int or v<=0:raise ValueError("INVALID_TIME")
        if type(self.symbol) is not str or not self.symbol:raise ValueError("INVALID_SYMBOL")
        for v in (self.mark,self.index,self.projected_funding):
            if not isinstance(v,Decimal) or not v.is_finite():raise ValueError("INVALID_DECIMAL")
        if self.mark<=0 or self.index<=0:raise ValueError("INVALID_PRICE")
        if self.next_funding_ms*10**6<=self.received_ns:raise ValueError("STALE_FUNDING_HORIZON")

@dataclass(frozen=True)
class ObservationDecision:
    status: str
    observation: MarkObservation|None
    age_ns: int|None

class MarkObservationSeries:
    def __init__(self,symbol:str,items:Iterable[MarkObservation]):
        self._symbol=symbol
        self._items=tuple(items)
        if any(type(o) is not MarkObservation or o.symbol!=symbol for o in self._items):raise ValueError("SYMBOL_OR_TYPE_MISMATCH")
        self._received=tuple(o.received_ns for o in self._items)
        if any(a>b for a,b in zip(self._received,self._received[1:])):raise ValueError("RECEIVE_ORDER")
    def asof(self,decision_ns:int,max_age_ns:int)->ObservationDecision:
        if type(decision_ns) is not int or decision_ns<=0 or type(max_age_ns) is not int or max_age_ns<0:raise ValueError("INVALID_CUTOFF")
        i=bisect_left(self._received,decision_ns)-1
        if i<0:return ObservationDecision("NO_PRIOR_OBSERVATION",None,None)
        o=self._items[i];age=decision_ns-o.received_ns
        if age>max_age_ns:return ObservationDecision("STALE_OBSERVATION",None,age)
        if o.next_funding_ms*10**6<=decision_ns:return ObservationDecision("FUNDING_HORIZON_EXPIRED",None,age)
        return ObservationDecision("OBSERVED_PROJECTED_RATE_ONLY",o,age)
    def settled_funding_input(self,*args,**kwargs):
        # This adapter has no settled-funding capability, ever. Existing FR050
        # actual settlement contract remains separate, no transfer by self-report.
        raise ValueError("PROJECTED_RATE_IS_NOT_SETTLED_FUNDING")
