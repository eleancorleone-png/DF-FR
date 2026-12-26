"""Exact-time research candidate; never a trusted settlement ledger source."""
import csv,pathlib,hashlib,datetime as dt
from decimal import Decimal
FIXED={
 "BTCUSDT":("BTCUSDT_funding_oi.csv",33958,"ec58d9bea4ee055ebc9b3ebeb504b7f74837aa00800166a23f317f6d1ce95184"),
 "ETHUSDT":("ETHUSDT_funding_oi.csv",34555,"41f4437b15859b9c1d0c6fc587d8061140f1bb42eb77eb50128597b75c5d461c")}
COLUMNS=("symbol","datetime_utc","funding_rate","mark_price","open_interest","open_interest_value")
UTC=dt.timezone.utc
def parse_timestamp(text):
    x=dt.datetime.fromisoformat(text.replace("Z","+00:00"))
    # Only this pinned publisher's explicitly UTC field permits naive decoding.
    if x.tzinfo is None:x=x.replace(tzinfo=UTC)
    if x.utcoffset()!=dt.timedelta(0) or x.microsecond or x.second:raise ValueError("BAD_UTC")
    return x
def query_time(x):
    if not isinstance(x,dt.datetime) or x.tzinfo is None or x.utcoffset()!=dt.timedelta(0):raise ValueError("UTC_REQUIRED")
    return x
def decimal_value(v,allow_missing=False,positive=False):
    if v=="" and allow_missing:return None
    d=Decimal(v)
    if not d.is_finite() or positive and d<=0:raise ValueError("BAD_DECIMAL")
    return d
class PublishedAppliedCandidate:
    def __init__(self,root:pathlib.Path,symbol:str):
        if symbol not in FIXED:raise ValueError("UNBOUND_SYMBOL")
        n,size,sha=FIXED[symbol];p=root/n
        if not p.is_file() or p.is_symlink() or p.stat().st_size!=size:raise ValueError("SOURCE_SIZE_OR_MISSING")
        with p.open("rb") as f:
            b=f.read()
        if hashlib.sha256(b).hexdigest()!=sha:raise ValueError("SOURCE_HASH")
        import io
        reader=csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline=""))
        if tuple(reader.fieldnames or ())!=COLUMNS:raise ValueError("SCHEMA")
        self.symbol=symbol;self._lookup={};prev=None
        for row in reader:
            if row["symbol"]!=symbol or None in row or any(v is None for v in row.values()):raise ValueError("ROW_OR_SYMBOL")
            t=parse_timestamp(row["datetime_utc"])
            if prev is not None and t<=prev:raise ValueError("DUPLICATE_OR_ORDER")
            rate=decimal_value(row["funding_rate"])
            mark=decimal_value(row["mark_price"],allow_missing=True,positive=True)
            self._lookup[t]=(rate,mark);prev=t
    def exact_status(self,t):
        t=query_time(t)
        if t not in self._lookup:return "MISSING_EXACT_EVENT"
        if self._lookup[t][1] is None:return "CANDIDATE_MISSING_SETTLEMENT_MARK"
        # source role lacks upstream rights/authentication and published availability.
        return "COMPLETE_CANDIDATE_NOT_AUTHORIZED"
    def times(self):return tuple(self._lookup)
    def settlement_input(self,t,*args,**kwargs):
        # Candidate lookups cannot enable business-ledger inputs; do not forward-fill.
        raise ValueError(self.exact_status(t))
