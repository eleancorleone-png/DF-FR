"""Future-only paired Spot capacity plan; no network or file reads."""
from dataclasses import dataclass
import re
WS="wss://data-stream.binance.vision:443/stream?streams="
VALID=re.compile(r"[A-Z0-9]{1,30}USDT\Z")
WIDTH=30
DURATION=5400
AGE=7200
MARGIN=20
def need(cond, reason):
    if not cond: raise ValueError(reason)
def exact_int(n): return type(n) is int
@dataclass(frozen=True)
class Shard:
    lane_ids: tuple
    url: str

def make_plan(eligible, excluded, *, prior_closed, available_bytes, projected_bytes):
    """Input must be pinned R3-style catalog normalization and strict eligibility.
    No automatic truncation when two equal cohorts cannot fit."""
    need(prior_closed is True, "PREDECESSOR_INDEPENDENT_CLOSURE")
    need(exact_int(available_bytes) and exact_int(projected_bytes) and projected_bytes>=0 and available_bytes-projected_bytes>=10*1024**3,"D_PHYSICAL_CAPACITY")
    need(type(eligible) is tuple and type(excluded) is frozenset,"INPUT_TYPE")
    need(all(type(q) is str and VALID.fullmatch(q) for q in eligible),"IDENTITY")
    need(len(eligible)==len(set(eligible)),"DUPLICATE_IDENTITY")
    syms=tuple(sorted(q for q in eligible if q[:-4] not in excluded))
    need(len(syms)>=2*WIDTH,"NOT_TWO_FULL_SHARDS")
    out=[]
    # Two disjoint, deterministic cohorts. Preserve original ordering and
    # never skip a long identifier merely to make the result appear feasible.
    for start in (0, WIDTH):
        lanes=syms[start:start+WIDTH]
        url=WS+"/".join(q.lower()+"@kline_1m" for q in lanes)
        need(all(len(url+"#lane="+q)<=1024 for q in lanes),"SOURCE_BINDING_LENGTH")
        out.append(Shard(lanes,url))
    need(not set(out[0].lane_ids)&set(out[1].lane_ids),"SHARD_OVERLAP")
    return tuple(out)

def lease_seconds(boot, expected_boot, recv_mono_ns, recv_wall_ns, now_mono_ns, now_wall_ns):
    v=(recv_mono_ns,recv_wall_ns,now_mono_ns,now_wall_ns)
    need(boot==expected_boot and all(exact_int(n) and n>=0 for n in v),"CLOCK_DOMAIN")
    need(recv_mono_ns<=now_mono_ns and recv_wall_ns<=now_wall_ns,"CLOCK_BACKWARDS")
    return AGE-min(AGE+1,max(now_mono_ns-recv_mono_ns,now_wall_ns-recv_wall_ns)/1e9)

def can_start(lease_s):
    return lease_s>=DURATION+MARGIN

def can_observe(lease_s, source_remaining_s, warmup=50, fresh=191):
    """Sufficient time only, never substitute for witnessed causal continuity."""
    return min(lease_s,source_remaining_s)>=(warmup+fresh)*60+MARGIN

def outcome(expect, receipts):
    """No cross-shard failure inheritance: only explicitly proven terminal can PASS."""
    need(type(receipts) is tuple and len(receipts)==2,"RECEIPTS")
    results=[]
    for row in receipts:
        if row is None:
            results.append("UNKNOWN")
            continue
        need(type(row) is dict,"RECEIPT_TYPE")
        k=("attempts","handshake_101","selected","actual_lane_receipt_count","closed_unique","durable_witnesses","local_held_lanes","real_orders","economic_values_output","raw_market_values_output","data_hashes_output")
        if not all(exact_int(row.get(x)) and row[x]>=0 for x in k):
            results.append("UNKNOWN")
            continue
        good=row.get("status")=="PASS_PFR_FRESH_BOUNDED_SPOT_SOURCE_ONLY" and row["attempts"]==row["handshake_101"]==1 and row["selected"]==row["actual_lane_receipt_count"]==expect and row["closed_unique"]==row["durable_witnesses"] and row["closed_unique"]>=expect and not any(row[x] for x in k[6:])
        results.append("PASS_SOURCE_ONLY" if good else "HOLD")
    return tuple(results)
