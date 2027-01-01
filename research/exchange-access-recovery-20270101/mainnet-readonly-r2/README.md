# Binance Mainnet rules read-only R2 — synthetic projection contract only

Additive R2 corrects the R1 independent review findings. R1 was preserved at its exact source/test pins. No live transport, signature or credential reader is implemented. No real requests, credentials, products or account data were accessed. The executable path is exclusively built-in mock fixture data.

Changes:
- Before route dictionary membership, the host/path/method must have exact string type. Only nine known routes with GET survive. Artificial symbols are restricted to exact host-bound entries of a fixed synthetic directory; no URL separators, cross-product names, alternate symbols, or caller-invented directory. This fixture-only ASCII subset is **not** a policy for real global product symbols.
- Both UM and CM v2 bracket projections retain optional raw positive notionalCoef, separate from returned tiers. Neither is re-applied. CM v2 documented symbol response includes this field; see the official account reference below.
- Bracket structural ordering and raw integer/decimal schema checks do not establish economic continuity. Raw cum values and optional notionalCoef are explicitly retained with semantics HOLD. The entire projected snapshot and technical receipt label economicsAdmission=HOLD_PROJECTION_ONLY_REQUIRE_INDEPENDENT_TYPED_RULE_CHECK. Downstream actual economics must independently verify units, cumulative deductions and margin continuity, using validated typed economic rules before consumption. A deliberately inconsistent fictional cum counterexample is retained as a projection, never an economic-ready result.
- Fixture mismatch credential test uses an artificial unrelated Demo alias, not an existing credential label.
- R1 permission gate unchanged: every known write flag explicitly false; unknown permission or missing field fails closed prior to rule query. Read-only product support unproven unless independently verified via an authorized actual key. No automatic broader permissions.

Official source:
https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-coin-m-futures/api/rest-api/account — CM v2 symbol bracket notionalCoef optional adjustment, qtyCap/qtylFloor in base-asset quantity, cum cumulative value.
https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/account — UM account bracket, commission and symbol/account configuration.
https://developers.binance.com/en/docs/catalog/core-trading-wallet/api/rest-api/account — API key permission attestation.
https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/account — spot commission projection.
https://www.binance.com/en/support/faq/detail/360002502072 — API credential creation.

Original Windows portable Python direct CLI and tests rerun: 9 mock requests and 1 mock vault read; 441 directed assertions total (72 added checks over R1). No actual network/account/credential/orders. Keep actual adapter and owner key creation HOLD; a future live candidate requires independent review and genuine legal/service authority, exact route/secure environment/clock proof, strictly read-only permission attestation, an owner-input distinct local OS vault item and private processing. Do not increase authorization on a read-only permission error. No market efficacy or economic execution claim.
