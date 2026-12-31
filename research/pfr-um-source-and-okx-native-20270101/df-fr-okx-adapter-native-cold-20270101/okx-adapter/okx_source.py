"""OKX V5 fixture-only source adapter for the pinned PFR shared writer."""

from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import shutil
from threading import Lock
import time

import journal_candidate as journal
from scale import plan
from shared_bridge import BoundRoute, Lane, SharedReceiveBridge
from journal_platform import check_root

CHANNEL = "candle1m"
BAR_MS = 60_000
NS_PER_MS = 1_000_000
MAX_MS = 4_102_444_800_000
MAX_WALL_SKEW_MS = 2_000
MAX_BRACKET_RTT_MS = 250
MAX_BRACKET_AGE_MS = 120_000
MAX_DELAY_MS = 600_000
MAX_SESSION_NS = 120_000 * NS_PER_MS
ACK_DEADLINE_NS = 10_000 * NS_PER_MS
IDLE_NS = 20_000 * NS_PER_MS
PONG_DEADLINE_NS = 5_000 * NS_PER_MS
ID = re.compile(r"SYN[A-Z0-9]*(?:-[A-Z0-9]+){1,7}\Z", re.ASCII)
TOKEN = re.compile(r"[A-Za-z0-9_-]{1,64}\Z", re.ASCII)
NUMBER = re.compile(r"[0-9]{1,20}(?:\.[0-9]{1,20})?\Z", re.ASCII)
MILLIS = re.compile(r"[1-4][0-9]{12}\Z", re.ASCII)
TYPES = ("SPOT", "SWAP", "FUTURES", "OPTION")


class SourceError(ValueError):
    pass


def require(value, reason):
    if not value:
        raise SourceError(reason)


def _pairs(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "DUPLICATE_JSON_KEY")
    return result


def _nonfinite(_):
    raise SourceError("NONFINITE_JSON")


def parse(text, maximum=16_384):
    require(type(text) is str and 0 < len(text) <= maximum, "JSON_SIZE_OR_TYPE")
    try:
        require(len(text.encode("utf-8")) <= maximum, "JSON_SIZE_OR_TYPE")
        return json.loads(text, object_pairs_hook=_pairs, parse_constant=_nonfinite)
    except SourceError:
        raise
    except (UnicodeError, ValueError, RecursionError):
        raise SourceError("JSON_INVALID") from None


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def fingerprint(value):
    return hashlib.sha256(compact(value).encode()).hexdigest()


def matches(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def timestamp(value, *, optional=False):
    if optional and value == "":
        return None
    require(matches(MILLIS, value) and int(value) < MAX_MS, "INVALID_UNIX_MS")
    return int(value)


def number(value):
    require(matches(NUMBER, value), "INVALID_DECIMAL")
    return Decimal(value)


def decimal_string(value):
    require(number(value) > 0, "INVALID_POSITIVE_DECIMAL")
    whole, dot, digits = value.partition(".")
    tail = digits.rstrip("0")
    return str(int(whole)) + (dot + tail if tail else "")


def rest_data(text, maximum, *, rows=512):
    obj = parse(text, maximum)
    require(type(obj) is dict, "REST_ENVELOPE")
    require(obj.get("code") != "50011", "REST_RATE_LIMIT")
    require(obj.get("code") == "0" and obj.get("msg") == "", "REST_REJECTED")
    data = obj.get("data")
    require(type(data) is list and len(data) <= rows, "REST_DATA")
    return data


@dataclass(frozen=True)
class Product:
    inst_type: str
    symbol: str
    family: str
    underlying: str
    base: str
    quote: str
    settlement: str
    contract_type: str
    contract_value: str
    contract_value_ccy: str
    contract_multiplier: str
    strike: str
    option_side: str
    state: str
    rule_type: str
    start_ms: int
    expiry_ms: int | None
    changes: tuple
    tick: str
    lot: str
    minimum: str

    @property
    def product(self):
        if self.inst_type in ("SWAP", "FUTURES"):
            return f"{self.contract_type.upper()}_{self.inst_type}"
        return self.inst_type

    @property
    def key(self):
        return self.product, self.symbol

    @property
    def route(self):
        return "OKX", "business"

    @property
    def stream(self):
        # Internal PFR dispatch key. The exchange subscription uses self.symbol.
        return self.symbol.lower() + "@kline_1m"

    @property
    def eligible(self):
        return self.state == "live" and self.rule_type == "normal"

    @property
    def stop_ms(self):
        return min(self.expiry_ms or MAX_MS, self.changes[0][0] if self.changes else MAX_MS)

    @property
    def volume_units(self):
        if self.inst_type == "SPOT":
            return "BASE", "QUOTE", "QUOTE"
        return "CONTRACTS", "BASE", "QUOTE"

    @property
    def source(self):
        return f"fixture:okx:business:{CHANNEL}:{self.product}:{self.symbol}:{fingerprint(asdict(self))}"


def instrument(row, inst_type, family=""):
    require(type(row) is dict and row.get("instType") == inst_type, "CATALOG_TYPE")
    symbol = row.get("instId")
    require(matches(ID, symbol) and len(symbol) <= 96, "FIXTURE_INSTRUMENT_ID")
    inst_family, underlying = row.get("instFamily", ""), row.get("uly", "")
    base, quote = row.get("baseCcy", ""), row.get("quoteCcy", "")
    settle, ct_type = row.get("settleCcy", ""), row.get("ctType", "")
    ct_val, ct_ccy, ct_mult = (row.get(k, "") for k in ("ctVal", "ctValCcy", "ctMult"))
    strike, side = row.get("stk", ""), row.get("optType", "")
    expiry = timestamp(row.get("expTime", ""), optional=True)
    start = timestamp(row.get("listTime"))
    continuous = timestamp(row.get("contTdSwTime", ""), optional=True)
    require(continuous is None or (inst_type == "SPOT" and continuous >= start), "CONTINUOUS_TIME")
    start = continuous or start
    require(expiry is None or expiry > start, "LIFECYCLE_ORDER")
    if inst_type == "SPOT":
        require(matches(TOKEN, base) and matches(TOKEN, quote) and base != quote
                and inst_family == underlying == settle == ct_type == ct_val
                == ct_ccy == ct_mult == strike == side == "", "SPOT_METADATA")
    else:
        require(base == quote == "" and matches(TOKEN, inst_family)
                and matches(TOKEN, underlying) and matches(TOKEN, settle)
                and matches(TOKEN, ct_ccy) and (not family or family == inst_family),
                "CONTRACT_METADATA")
        ct_val = decimal_string(ct_val)
        ct_mult = decimal_string(ct_mult) if ct_mult != "" else ""
        if inst_type == "OPTION":
            require(expiry is not None and side in ("C", "P") and ct_type == "", "OPTION_METADATA")
            strike = decimal_string(strike)
        else:
            require(ct_type in ("linear", "inverse") and side == strike == ""
                    and (inst_type != "FUTURES" or expiry is not None), "FUTURES_METADATA")
            require((ct_type == "linear" and ct_ccy != settle)
                    or (ct_type == "inverse" and ct_ccy == "USD" and settle != "USD"),
                    "CONTRACT_CURRENCY")

    changes = row.get("upcChg", [])
    require(type(changes) is list and len(changes) <= 32, "CATALOG_CHANGE")
    scheduled = []
    for change in changes:
        require(type(change) is dict and matches(TOKEN, change.get("param"))
                and type(change.get("newValue")) is str, "CATALOG_CHANGE")
        scheduled.append((timestamp(change.get("effTime")), change["param"], change["newValue"]))
    state, rule = row.get("state"), row.get("ruleType", "")
    require(matches(TOKEN, state) and matches(TOKEN, rule), "CATALOG_STATE")
    tick, lot, minimum = (decimal_string(row.get(key)) for key in ("tickSz", "lotSz", "minSz"))
    return Product(inst_type, symbol, inst_family, underlying, base, quote, settle,
                   ct_type, ct_val, ct_ccy, ct_mult, strike, side, state, rule,
                   start, expiry, tuple(sorted(scheduled)), tick, lot, minimum)


def catalog_requests(option_families):
    require(type(option_families) is tuple and len(option_families) <= 8
            and all(matches(ID, family) for family in option_families)
            and len(set(option_families)) == len(option_families), "OPTION_FAMILY_SCOPE")
    return tuple((name, "") for name in TYPES[:-1]) + tuple(
        ("OPTION", family) for family in sorted(option_families))


def catalog(responses, option_families):
    """Consume one completed REST response for every explicitly requested scope."""
    scopes = catalog_requests(option_families)
    require(type(responses) is dict and set(responses) == set(scopes), "INCOMPLETE_CATALOG")
    products = {}
    for inst_type, family in scopes:
        rows = rest_data(responses[inst_type, family], 1_048_576)
        for row in rows:
            product = instrument(row, inst_type, family)
            # Candle arg has no instType, so even cross-product ID collisions fail.
            require(product.symbol not in products, "AMBIGUOUS_INSTRUMENT_ID")
            products[product.symbol] = product
    return products


def subscription(products, selected, clock_ms, request_id):
    require(type(selected) is tuple and 0 < len(selected) <= 30
            and all(matches(ID, symbol) for symbol in selected)
            and len(set(selected)) == len(selected), "SUBSCRIPTION_SCOPE")
    require(type(clock_ms) is int and 0 < clock_ms < MAX_MS, "PLAN_CLOCK")
    require(matches(re.compile(r"[A-Za-z0-9]{1,32}\Z"), request_id), "REQUEST_ID")
    require(all(symbol in products for symbol in selected), "UNKNOWN_INSTRUMENT")
    chosen = [products[symbol] for symbol in selected]
    require(all(p.start_ms <= clock_ms < p.stop_ms for p in chosen), "PLAN_LIFECYCLE")
    shards, deferred = plan(chosen, load_cap=30, stream_budget=30)
    require(len(shards) == 1 and not deferred and len(shards[0][1]) == len(chosen),
            "PLAN_INELIGIBLE_OR_OVER_BUDGET")
    cohort = shards[0][1]
    command = {"id": request_id, "op": "subscribe",
               "args": [{"channel": CHANNEL, "instId": product.symbol} for product in cohort]}
    require(len(compact(command).encode()) <= 64_000, "SUBSCRIPTION_BYTES")
    return cohort, command


@dataclass(frozen=True)
class ClockBracket:
    server_ns: int
    sent_mono: int
    received_mono: int
    received_wall: int

    @classmethod
    def from_rest(cls, text, sent_mono, sent_wall, received_mono, received_wall):
        require(all(type(x) is int and x > 0 for x in
                    (sent_mono, sent_wall, received_mono, received_wall)), "CLOCK_TYPE")
        rtt = received_mono - sent_mono
        require(0 < rtt <= MAX_BRACKET_RTT_MS * NS_PER_MS, "CLOCK_RTT")
        require(abs(received_wall - sent_wall - rtt) <= 2 * NS_PER_MS, "CLOCK_WALL_STEP")
        data = rest_data(text, 4096, rows=1)
        require(len(data) == 1 and type(data[0]) is dict, "CLOCK_RESPONSE")
        clock = timestamp(data[0].get("ts")) * NS_PER_MS
        require(sent_wall - MAX_WALL_SKEW_MS * NS_PER_MS <= clock
                <= received_wall + MAX_WALL_SKEW_MS * NS_PER_MS, "CLOCK_OFFSET")
        return cls(clock, sent_mono, received_mono, received_wall)

    def bounds_ms(self, mono, wall):
        age = mono - self.received_mono
        require(0 <= age <= MAX_BRACKET_AGE_MS * NS_PER_MS, "CLOCK_STALE_OR_FUTURE")
        require(abs(wall - self.received_wall - age) <= 2 * NS_PER_MS, "CLOCK_WALL_STEP")
        # Fixture time model: 1 ms timestamp resolution and 100 ppm drift budget.
        margin = NS_PER_MS + (mono - self.sent_mono + 9_999) // 10_000
        return ((self.server_ns + age - margin) // NS_PER_MS,
                (self.server_ns + mono - self.sent_mono + margin + NS_PER_MS - 1) // NS_PER_MS)


def candle(row):
    require(type(row) is list and len(row) == 9, "CANDLE_ROW_LENGTH")
    label = timestamp(row[0])
    require(label % BAR_MS == 0, "CANDLE_ALIGNMENT")
    require(type(row[8]) is str and row[8] in ("0", "1"), "CANDLE_CONFIRM")
    o, h, l, c, v, vc, vq = map(number, row[1:8])
    require(0 < l <= min(o, c) <= max(o, c) <= h and min(v, vc, vq) >= 0, "CANDLE_OHLCV")
    return label, row[8] == "1"


def history(text, product, observed_exchange_lower_ms):
    """Bounded REST parse for diagnostics. No path to any live lane writer."""
    require(type(observed_exchange_lower_ms) is int and 0 < observed_exchange_lower_ms < MAX_MS,
            "HISTORY_CLOCK")
    confirmed = {}
    seen = set()
    for row in rest_data(text, 196_608, rows=300):
        label, closed = candle(row)
        require(label not in seen, "HISTORY_DUPLICATE")
        seen.add(label)
        if closed:
            end = label + BAR_MS
            require(product.start_ms <= label and end <= product.stop_ms
                    and end <= observed_exchange_lower_ms, "HISTORY_CLOSED_TIME")
            confirmed[label] = tuple(row)
    return tuple(confirmed[label] for label in sorted(confirmed))


def technical_consumer(state, event):
    # PFR combined.technical_consumer sequence contract, with fixture receipt scope.
    index, session = event["record_index"], event["session_id"]
    require((state is None and index == 1) or state == {"index": index - 1, "session": session},
            "SOURCE_TECHNICAL_SEQUENCE")
    return {"state": {"index": index, "session": session},
            "receipt": {"record_index": index, "scope": "PFR_OKX_SYNTHETIC_SOURCE_ONLY"}}


def _candle_parser(product, bracket):
    def validate(symbol, inner, rx_wall, rx_mono, connected_wall,
                 connected_mono, index, lock_wall):
        require(connected_mono < rx_mono and lock_wall <= connected_wall, "RECEIVE_ORDER")
        raw = parse(inner, 65_536)
        original = parse(raw["okx_wire"])
        require(original["arg"] == {"channel": CHANNEL, "instId": symbol}, "CANDLE_BINDING")
        data = original.get("data")
        require(type(data) is list and len(data) == 1, "CANDLE_PUSH_ROW_COUNT")
        row = data[0]
        label, closed = candle(row)
        end = label + BAR_MS
        lower, upper = bracket.bounds_ms(rx_mono, rx_wall)
        require(product.start_ms <= label <= upper < product.stop_ms
                and end <= product.stop_ms, "CANDLE_LIFECYCLE")
        if not closed:
            return None, True
        require(end <= lower and upper - end <= MAX_DELAY_MS, "CANDLE_CLOSE_CLOCK")
        # The existing writer deduplicates payload.k and orders event_ms. Keep
        # all three volume fields in that comparison and identify the time proxy.
        require(raw["k"] == _internal_bar(row), "NORMALIZED_BAR_BINDING")
        return {"wire_text": inner, "payload": raw,
                "okx_wire_text": raw["okx_wire"], "source": product.source,
                "product": product.product, "volume_units": product.volume_units,
                "open_ms": label, "event_ms": end, "event_ms_kind": "BAR_END_EXCLUSIVE",
                "exchange_event_ms": None, "received_wall_ns": rx_wall,
                "received_mono_ns": rx_mono, "exchange_clock_bounds_ms": [lower, upper]}, True
    return validate


def _internal_bar(row):
    if type(row) is not list or len(row) != 9:
        return {}
    keys = ("ts", "o", "h", "l", "c", "vol", "volCcy", "volCcyQuote", "confirm")
    bar = dict(zip(keys, row))
    # Validation remains in the lane parser so malformed candle rows fence just
    # their instrument. Use an empty candidate for malformed numeric strings.
    for key in keys[1:8]:
        value = bar[key]
        if not matches(NUMBER, value):
            return {}
        bar[key] = decimal_string(value) if number(value) else "0"
    return bar


def _internal_json(text):
    return parse(text, 65_536)


class FixtureEpoch:
    """Serial frame intake for one acknowledged, immutable subscription."""

    RETRYABLE = frozenset({"NOTICE_RECONNECT_REQUIRED", "FIXTURE_TRANSPORT_ENDED", "PONG_TIMEOUT"})

    def __init__(self, cohort, command, writers, bracket, connected, wall, previous_connection):
        self.products = {p.symbol: p for p in cohort}
        self.command = command
        self.bracket = bracket
        self.connected = connected
        self.wall = wall
        self.acknowledged = set()
        self.invalidated = set()
        self.connection_id = None
        self.previous_connection = previous_connection
        self.terminal = None
        self.finished_mono = None
        self.frames = 0
        self.last_frame = connected
        self.ping_sent = None
        self._intake = Lock()
        self._arrival = None
        self._rx_wall = None
        self.bridge = SharedReceiveBridge(writers, _internal_json,
                                          mono=self._bridge_clock, wall=lambda: self._rx_wall)

    def _bridge_clock(self):
        if self._arrival is not None:
            arrival, self._arrival = self._arrival, None
            return arrival
        return time.monotonic_ns()

    def _stop(self, reason):
        self.terminal = reason
        self.finished_mono = time.monotonic_ns()
        self.bridge.stopped = True
        return {"status": reason, "writer_called": False}

    def _check(self, receive_mono):
        require(receive_mono >= self.last_frame, "RECEIVE_CLOCK_ORDER")
        require(receive_mono - self.connected <= MAX_SESSION_NS, "SESSION_DEADLINE")
        if len(self.acknowledged) < len(self.products):
            require(receive_mono - self.connected <= ACK_DEADLINE_NS, "ACK_DEADLINE")
        if self.ping_sent is not None:
            require(receive_mono - self.ping_sent < PONG_DEADLINE_NS, "PONG_TIMEOUT")

    def _symbol(self, arg):
        require(type(arg) is dict and set(arg) == {"channel", "instId"}
                and arg["channel"] == CHANNEL and type(arg["instId"]) is str
                and arg["instId"] in self.products, "UNBOUND_CHANNEL_OR_INSTRUMENT")
        return arg["instId"]

    def _control(self, message):
        event = message["event"]
        if event == "error" and message.get("code") == "50011":
            return self._stop("WS_RATE_LIMIT")
        conn = message.get("connId")
        require(matches(TOKEN, conn) and conn != self.previous_connection
                and self.connection_id in (None, conn), "CONNECTION_ID")
        if event == "notice" and message.get("code") == "64008":
            require(self.connection_id == conn, "UNBOUND_NOTICE")
            return self._stop("NOTICE_RECONNECT_REQUIRED")
        require(event == "subscribe" and message.get("id") == self.command["id"]
                and "data" not in message and message.get("code", "0") == "0", "SUBSCRIPTION_REJECTED")
        symbol = self._symbol(message.get("arg"))
        require(symbol not in self.acknowledged, "DUPLICATE_ACK")
        self.connection_id = conn
        self.acknowledged.add(symbol)
        return {"status": "SUBSCRIPTION_ACK", "writer_called": False}

    def receive(self, wire):
        if not self._intake.acquire(blocking=False):
            return {"status": "FIXTURE_RECEIVE_BUSY", "writer_called": False}
        try:
            return self._receive(wire)
        finally:
            self._intake.release()

    def _receive(self, wire):
        # Sample once at entry, before JSON decode or normalized dispatch.
        rx_mono, rx_wall = time.monotonic_ns(), self.wall()
        if self.terminal is not None:
            return {"status": "EPOCH_TERMINAL", "writer_called": False}
        try:
            self._check(rx_mono)
            self.bracket.bounds_ms(rx_mono, rx_wall)
            self.last_frame = rx_mono
            self.frames += 1
            require(self.frames <= 512, "FRAME_BUDGET")
            if wire == "pong":
                require(self.ping_sent is not None, "UNSOLICITED_PONG")
                self.ping_sent = None
                return {"status": "PONG_CONTROL_ONLY", "writer_called": False}
            message = parse(wire)
            require(type(message) is dict, "WS_ENVELOPE")
            if "event" in message:
                return self._control(message)
            require({"arg", "data"} <= set(message) <= {"arg", "data", "connId"}, "WS_PUSH_FIELDS")
            symbol = self._symbol(message.get("arg"))
            require(symbol in self.acknowledged and message.get("connId", self.connection_id)
                    == self.connection_id, "UNACKNOWLEDGED_OR_WRONG_EPOCH")
            if symbol in self.invalidated:
                return {"status": "SKIP_LIFECYCLE_FENCED", "writer_called": False}
            product = self.products[symbol]
            data = message.get("data")
            first = data[0] if type(data) is list and data else None
            wrapped = compact({"stream": product.stream,
                               "data": {"okx_wire": wire, "k": _internal_bar(first)}})
            self._arrival, self._rx_wall = rx_mono, rx_wall
            try:
                result = self.bridge.receive_once(lambda: wrapped)
            finally:
                self._arrival, self._rx_wall = None, None
            if self.bridge.stopped:
                self._stop(result["status"])
            return result
        except SourceError as error:
            return self._stop(str(error))

    def poll(self):
        """Advance fixture timers. A returned ping is an instruction, never sent here."""
        with self._intake:
            if self.terminal is not None:
                return {"status": "EPOCH_TERMINAL", "writer_called": False}
            now = time.monotonic_ns()
            try:
                self._check(now)
                _, upper = self.bracket.bounds_ms(now, self.wall())
                self._fence_lanes(p for p in self.products.values() if p.stop_ms <= upper)
            except SourceError as error:
                return self._stop(str(error))
            if self.ping_sent is None and now - self.last_frame >= IDLE_NS:
                self.ping_sent = now
                return {"status": "PING_DUE", "writer_called": False, "text": "ping"}
            return {"status": "WAIT", "writer_called": False}

    def _fence_lanes(self, products):
        for product in products:
            if product.symbol in self.invalidated:
                continue
            writer = self.bridge.lanes[product.stream].writer
            if product.stream not in self.bridge.blocked:
                try:
                    with journal.opened(writer.path, source=writer.source) as db:
                        db.execute("BEGIN IMMEDIATE")
                        writer._active(db)
                        journal.hold(db, writer.generation)
                except Exception:
                    raise SourceError("LIFECYCLE_JOURNAL_UNKNOWN") from None
            self.invalidated.add(product.symbol)

    def refresh_catalog(self, responses, option_families):
        """Fixture-only replacement from a complete, independently validated batch."""
        with self._intake:
            if self.terminal is not None:
                return {"status": "EPOCH_TERMINAL", "writer_called": False}
            try:
                self._check(time.monotonic_ns())
                products = catalog(responses, option_families)
                self._fence_lanes(p for p in self.products.values() if products.get(p.symbol) != p)
            except SourceError as error:
                return self._stop(str(error))
            return {"status": "LIFECYCLE_REVIEWED", "lanes_fenced": len(self.invalidated)}

    def transport_ended(self):
        with self._intake:
            if self.terminal is None:
                return self._stop("FIXTURE_TRANSPORT_ENDED")
            return {"status": "EPOCH_TERMINAL", "writer_called": False}


class FixtureRun:
    """One fresh run directory, one active epoch, at most one explicit retry."""

    def __init__(self, root, cohort):
        require(isinstance(journal.R, Path) and root.is_absolute()
                and root.parent.resolve().is_relative_to(journal.R.resolve()),
                "WORKSPACE_BOUNDARY")
        check_root(root, require)
        require(0 < len(cohort) <= 30 and len({p.symbol for p in cohort}) == len(cohort)
                and all(p.eligible and matches(ID, p.symbol) for p in cohort), "RUN_COHORT")
        require(shutil.disk_usage(root.parent).free >= 128 * 1024 * 1024, "SYNTHETIC_DISK_CAPACITY")
        root.mkdir(mode=0o700)
        self.cohort = cohort
        self.paths = {}
        self.previous = None
        self.attempts = 0
        self._epoch_lock = Lock()
        for slot, product in enumerate(cohort):
            lane = root / f"lane-{slot:02d}"
            lane.mkdir(mode=0o700)
            db = lane / "live.sqlite"
            journal.init(db, "SYNTHETIC_CONTROL", 128, source=product.source)
            self.paths[product.symbol] = db

    @contextmanager
    def epoch(self, products, bracket, request_id, wall=time.time_ns):
        with ExitStack() as run_owner:
            require(self._epoch_lock.acquire(blocking=False), "EPOCH_ALREADY_ACTIVE")
            run_owner.callback(self._epoch_lock.release)
            with self._open_epoch(products, bracket, request_id, wall) as session:
                yield session

    @contextmanager
    def _open_epoch(self, products, bracket, request_id, wall):
        require(self.attempts < 2, "EPOCH_ATTEMPT_BUDGET")
        connected = time.monotonic_ns()
        connected_wall = wall()
        lower, upper = bracket.bounds_ms(connected, connected_wall)
        cohort, command = subscription(products, tuple(p.symbol for p in self.cohort), lower, request_id)
        require(cohort == self.cohort and all(upper < p.stop_ms for p in cohort), "COHORT_CHANGED")
        if self.previous is not None:
            previous = self.previous
            require(previous.terminal in previous.RETRYABLE and not previous.invalidated
                    and not previous.bridge.blocked and request_id != previous.command["id"]
                    and bracket.sent_mono > previous.finished_mono,
                    "RECONNECT_NOT_ADMITTED")
            require(connected - previous.finished_mono >= 1_000_000_000, "RECONNECT_BACKOFF")

        require(self.attempts == 0 or self.previous is not None, "PREVIOUS_EPOCH_UNKNOWN")
        self.attempts += 1
        with ExitStack() as stack:
            lanes = []
            for product in cohort:
                parser = _candle_parser(product, bracket)
                route = BoundRoute("OKX_BUSINESS_FIXTURE", product.key, product.source,
                                   product.symbol, product.stream, parser, _internal_json,
                                   lambda raw: type(raw.get("okx_wire")) is str)
                db = self.paths[product.symbol]
                writer = stack.enter_context(route.writer(journal, db, connected,
                                                           connected_wall, connected_wall))
                status = journal.status(db, source=product.source)
                require(status["sqlite_integrity_pass"] and status["active_sessions"] == 1
                        and status["closed_unique_records"] == status["persisted_commit_witnesses"],
                        "JOURNAL_WITNESS_UNKNOWN")
                lanes.append(Lane(route, writer, technical_consumer))
            prior_connection = None if self.previous is None else self.previous.connection_id
            session = FixtureEpoch(cohort, command, lanes, bracket, connected, wall, prior_connection)
            try:
                yield session
            except BaseException:
                session._stop("FIXTURE_EPOCH_INTERRUPTED")
                raise
            if session.terminal is not None:
                stack.__exit__(SourceError, SourceError(session.terminal), None)
            else:
                session._stop("FIXTURE_EPOCH_CLOSED")
        self.previous = session
