# Generalized UM mark + bounded realized funding source R1

Source-only synthetic component. No actual market call, account endpoint,
credentials, API key, trade, order, actual source database read, service
deployment or real financial conclusion. Not actual source authorization.

## Minimal existing reuse

The shared receive bridge explicitly requires kline_1m and Kline writer rows.
Reusing them for mark ticks would falsify source/event identity. Existing
mark-field service R2 already provides strict parser, mark/index/indicative
rate, segments, SQLite FULL transactions, raw wire, duplicate/conflict
handling and post-commit witness. This candidate extracts its pinned
functions, changes only symbol/source/stream/lane binding, exact combined
envelope parsing retaining original outer wire, prelisting event guard and
prior missing-witness fail-closed. Original source/service untouched.

One multiplexed mark-only feed services bounded lanes; no per-strategy
connection or duplicate market data. Existing Kline and mark may eventually
share mixed stream dispatcher after actual load/fault-isolation review.
Candidate opens no socket or new service manager. Known local failures
isolate the lane; unbound frame, invalid clock, stale directory or unknown
commit/witness stops shard. No automatic retries/rebind. Future reuse existing
transport, source fences, pacing and supervisor.

Fixed sources all SHA-256 verified:
- mark-field service R2 service.py
  54ddd04675f5a583ec161684d0d30d1fbf0fd2abe0f2f7e9125cad8d29d3089c
- original USDM source sync helper
  e71aea697d4e575a37273b9abf8add0389e4c28e720659a56dbf0bb5efcd4f47
- original strict JSON parser
  ce9f99a320f3150971e130255c1d07679f32a492afdfb3a60c7be5b1876e73f1
- existing immutable raw/receipt save helper
  14f733f33f3ea3ad72ed3a31833bcc6388a351e7a6fa854a1b3332f712d84ed8
- existing UM/CM raw/role/clock directory proof
  aa7ce1d8dd8d629f60acf2992b296734a9b6e0d97b547c0990158bc0b2197da5
  and scale.py 0c11a43b8b7ab80118bae052a3b12e3a2425eab88c6e4fb88039eadb4f0dba35

## Official docs actually inspected

https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market
Mark stream supports default 3s or 1s updates, raw and combined market paths,
UM and CM after migration, product flag st. Select explicit individual
default mark streams in one bounded combined feed, not full unfiltered
all-market array. Strict st=1 is required in this limited candidate; absent
or wrong is HOLD even though field may be optional in schema. Unique UM
directory proof required; URL does not imply product.

https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data
GET /fapi/v1/fundingRate inclusive start/end, limit, returns symbol/fundingTime/
rate/associated mark and Regular or Special type. Small requests share
500/5min/IP with fundingInfo; larger limit has additional constraint.
Reserve one exact boundary request start=end with limit=2; reject two-row/
full/ambiguous/Special/empty rather than hiding possible additional row at
limit=1. No pagination or retries. fundingInfo describes adjusted caps/
floors/interval only; absent row does not imply zero or unchanged schedule.

https://www.binance.com/en/support/faq/detail/360033525031
Actual assessment timing ambiguity (also independent official contract audit).
Post-boundary mark is not proof of actual user's eligibility or payment.
USER_DATA commissionRate and leverageBracket are authenticated; never called,
not authorized. Fee/maintenance/leverage assumptions distinct hypothetical.

## Program-side history coverage

history_plan_from_journal reads exact local synthetic already-written
mark lane in SQLite read-only. Verifies scope/source/schema, one source
generation/segment, complete commits, original wire/canonical, next boundary,
consecutive ordered event labels <=3s, prior schedule unchanged until
boundary, witnessed mark 15-18s after boundary indicating next schedule,
exact endpoints. A 6s missing tick is enough to HOLD funding scope even if
legacy 9s mark segment still continuous. Never substitute local arrival age
for missing event-label coverage. Only synthetic descriptor helper, not
actual authorization.

capture_history uses injected synthetic fetch callback only; existing
immutable O_EXCL raw/receipt persistence. Reserve exactly one attempt
before invoking; exact GET URL, no redirect, bounded complete response,
same boot/clock, receive then durable witness; exact original raw readback.
Final Regular history associated mark and rate separate from indicative
rate/index. No actual economic event or account payment. Empty, malformed,
incomplete, special or ambiguous history HOLD; partial attempt cannot be
reused. No new economics calculator.

## Future actual gate remains HOLD

Need lawful product/data permission and fresh exact directory proof; root
approved source fences/transport, actual mark coverage and final public
history query authority, immutable attempt/terminal receipt and independent
cold. Existing directory lease 10min: do not silently extend or refresh.
Longer observation requires separately verified routine freshness with
budget. Select bounded observation around known funding boundary only if
actual source/time eligibility allows. Actual readside adapter must retain
exact source bytes, role, boot, witness, segment and fault isolation.
R2 typed admission remains synthetic and account fee, position eligibility,
maintenance brackets, mark risk and product-variable signed ledger remain
separate. Continuous mark isn't executable quote or account payment.
No actual trading.

## Evidence

86 synthetic checks: two multiplexed mark lanes, exact outer bytes, stored
witness/readback, duplicate/conflict, wrong UM product, prelisting, stale/
ambiguous directory, isolated lane failure, unknown whole shard frame/
durability, missing witness retained, actual synthetic mark journal plan,
hidden 6s gap and changed schedule, exact inclusive history query, final
Regular vs duplicate/special/empty/wrong symbol/missing mark/malformed JSON,
bad status/redirect/completeness, one-shot and forged endpoint. Zero actual
requests/account endpoints. Independent cold pending.
