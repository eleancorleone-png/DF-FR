# DF-FR UM causal contract inputs R1 — synthetic reference only

No actual market API, network/account endpoint, source database, credential,
deployment, order, fee or leverage change. This is not a second market
pipeline or a finance engine. It is a pure decision/settlement input contract.
Current signed-linear native R2 is intentionally fixed artificial product
and cannot accept these normalized contracts as actual product facts.

## Existing reuse and exact source boundary

- UM/CM full-directory raw/role/epoch/uniqueness proof, existing R1b
  um-contract.py aa7ce1d8dd8d629f60acf2992b296734a9b6e0d97b547c0990158bc0b2197da5
  + scale.py 0c11a43b8b7ab80118bae052a3b12e3a2425eab88c6e4fb88039eadb4f0dba35
  are loaded and used unchanged (synthetic scope). Keep actual directory
  cold qualification and authorization separate. No assumption that CM or
  UM product is inferred by URL or symbol alone.
- Existing USDM source_config validates public catalog identity and PRICE/
  LOT filters, but retains reduced metadata. Read the exact full pinned
  directory row for listing, market-lot constraints and MIN_NOTIONAL.
  Do not substitute pricePrecision/quantityPrecision or ExchangeInfo's
  ignored maintenance/requiredMarginPercent. Keep contract source effective
  interval from receipt forward only; no current rules backfill.
- Existing readside.py 92bc6c196f6acd3560ca2d595944bcfce3637f21b3f186a19cf5a4147836f80a
  validates latest same-boot mark witness strictly before Kline receive,
  <=15s age, continuity and distinct invocations. It explicitly reports
  settled funding UNKNOWN (no final history), execution price UNKNOWN,
  absolute cross-clock HOLD. R1 reuses these causal semantics, accepts
  already witnessed in-memory normalized fixture records only. Source
  writer/arrival parser stays authoritative; no new collector, storage,
  requests or real-mark output.
- Existing field-binding.py 9e25bdd3e067ea489bc2343f470353d06c8ae4ec3efd5d238b3d811e7cfcfee8
  distinguishes pending schedule/indicative rate from final history rate and
  associated mark. Its same-clock and fixed synthetic product cannot be
  promoted to real eligibility. R1 preserves separate venue event labels
  and local monotonic availability domains; never convert one into the
  other. Existing mark service currently symbol-specific and type st=1
  strict; generalized actual product binding is future adapter work.
- PFR23 R2 7fb0408795786054ae81d5415b3ccbb4b6ef00107f7d7a08061a39eb2f630d9b
  already verifies common-source normalized labels and future witnessed
  outcomes, synthetic only; no claim of matched real market mechanism.
- Signed R2 leverage.py da466e7281e7e0484922b63f2403df24d5fb9018dfabfe7c9e2c7cca28e83824
  keeps signed base, multiplier 1 and separate fees/funding/margin. Its
  fixed PAPER quote, quantity cap, fee and maintenance are artificial. No
  second signed economics or ledger implemented here.

Primary-source findings independently audited by api_license_cold, local
REFERENCE.md SHA571650b9239f710fe2fb4af29c4e483bc9b09eb9ef4eff0973d343a0c08bc358,
including official:
- https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Exchange-Information
- https://developers.binance.com/docs/derivatives/usds-margined-futures/websocket-market-streams/Mark-Price-Stream
- https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Get-Funding-Rate-History
- https://www.binance.com/en/support/faq/detail/360033525031
- https://developers.binance.com/docs/derivatives/usds-margined-futures/account/rest-api/Notional-and-Leverage-Brackets
- https://developers.binance.com/docs/derivatives/usds-margined-futures/account/rest-api/User-Commission-Rate

Public fundingInfo describes adjusted rules only; no row is not proof of a
zero rate or fixed schedule. Account-specific commissionRate and
leverageBracket require authenticated USER_DATA endpoints, not granted or
called. notionalCoef and maintenance tier deductions cannot be presumed.

## Interface and scope

1. product_from_pair() reuses immutable full UM/CM proof, rejects ambiguous
   symbol, halted/dated/inverse/wrong settlement, missing/invalid listing
   or filters, stale directory, and captures quote/settle USDT, signed base,
   multiplier=1, exact price tick, regular and market qty min/max/step and
   minimum notional. It does not establish actual tradeability/permission.
2. decision_admission() composes an exact synthetic replayable decision
   snapshot: closed Kline, latest prior mark/index, indicative next boundary,
   as-of witness and explicitly hypothetical fee/initial margin / leverage
   / contiguous maintenance tier table with coverage bound. No final future
   funding outcome in decision output. Unknown mandatory input HOLD.
3. settle_regular() requires original decision semantic replay from trusted
   historical context. Exact pending schedule bound to decision; later
   witnessed final regular history with associated mark. Synthetic continuous
   position event labels must strictly span boundary ±15s; ambiguity HOLD.
   No actual funding eligibility or payment inferred from these labels.
   No final rate supplied => HOLD, not 0 or indicative-rate charge.
4. settle_no_boundary() requires continuous mark evidence through interval,
   unchanged next boundary beyond end+15s, exact endpoint coverage proof and
   original semantic replay. Empty history alone does not prove no boundary.
   This is synthetic modeled coverage, not a claimed actual fee event.
5. No real result or mark data is printed/exported. Private typed outputs
   only. Unknown actual fee/bracket/eligibility/liquidation remain explicitly
   unknown. No conversion to fixed artificial signed R2 frame.

## Blockers before actual reference admission

- Qualify lawful exact UM instrument and active source identity, fresh full
  metadata, immutable effective time and market lot/notional filters; prior
  directory and bounded Kline pilots do not establish simultaneous mark/
  final funding continuity for arbitrary symbols. Parameterize existing
  mark reader (not new market pipeline), use exact existing source receipts.
- Obtain permitted final history and associated mark, explicit boundary/
  schedule continuity, Regular vs Special semantics and model position
  eligibility; local time cannot prove venue assessment timing. Actual
  account payment not observable in public data. Cross-clock HOLD stays.
- Explicit fee, maintenance and initial-margin assumptions may be synthetic
  or separately authorized reference-only hypotheses, never actual fees/
  brackets. No authenticated endpoint access without separate authorization.
  Public tier schedule could be a model with dated authoritative provenance;
  account coefficient, margin/leverage and actual liquidation remain unknown.
- Realistic BBO/size/depth/impact, continuous mark risk and margin breach
  handling, close/reduce/expiry semantics where applicable, fee-asset and
  product-variable ledger adapter require independent proof. Current signed
  R2 model is fixed synthetic, not a production margin or execution engine.
- Future actual custody must supply verified source boot/invocation/segments,
  wire bytes and durable witness through existing writer, exact predecessor
  non-overlap, and atomic decision/settlement. Pure function only validates
  supplied synthetic descriptors; it does not attest their provenance.

CM inverse, delivery, multi/cross/hedge margin, leverage settings, margin
borrowing and options are out of this first pure route; keep separate
typed blockers, not generalize linear contracts.

## Validation

49 actual synthetic checks; exact old proof source pins, two-clock
separation, role/product/identity, no future mark payload access, mark
staleness/gaps, hypothesis status, contiguous tier math, funding history vs
pending, boundary/special/missing evidence, rehashed decision replay,
no-boundary continuity/schedule change and ±15s eligibility ambiguity.
0 real market requests/source or account reads/real orders/deployment.
Independent cold pending. No financial qualification claim.
