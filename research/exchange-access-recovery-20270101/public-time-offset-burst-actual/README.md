# Public exchange-relative time health burst R4 — actual bounded diagnostic

## Scope and prior evidence
Owner authorized a limited time-reliability investigation and finite public-time sampling; no key, authenticated endpoint, order, account, settings, or network-route change. The previous Demo, mainnet scope-only, and one-sample diagnostic terminal records remain unchanged. Earlier exact failed subpredicates are unknown except the separate one-sample bracket failure.

Primary references:
- [Binance Spot REST timing security](https://developers.binance.com/en/docs/products/spot/rest-api)
- [Binance USD-M general information](https://developers.binance.com/en/docs/products/derivatives-trading-usds-futures/general-info)
- [Binance COIN-M general information](https://developers.binance.com/en/docs/products/derivatives-trading-coin-futures/general-info)
- [CCXT v4.5.28 Binance implementation](https://raw.githubusercontent.com/ccxt/ccxt/v4.5.28/python/ccxt/binance.py)
- [RFC 5905](https://www.rfc-editor.org/rfc/rfc5905.html)

The conditional exchange-minus-local interval is [server_time - receive_wall - epsilon, server_time - send_wall + epsilon], assuming the observed timestamp was generated during the request bracket under stable clocks, with justified capture/rounding uncertainty. No symmetric delay assumption. Zero-containing old bracket is not proof of accurate absolute UTC. No signing TTL is inferred from measured samples without independently justified drift, capture, freshness and latency evidence.

## Preserved engineering counterexamples
- R1 HOLD: explicit stale/cache evidence and repeated/regressing timestamp accepted.
- R2 HOLD: preparatory persistence was inside the request timing interval; late zero exit could be reported as in-budget.
- R3 HOLD: abnormal timing/wait paths could leave an acquired running child without confirmed cleanup.
- R4 fixes those scoped defects; author 70 focused delta assertions, independent eight targeted ownership controls; no broader claimed financial effect. One pinned child, budget at most three public unsigned time reads, no retries or redirects; explicit stale/cache flags rejected, timestamp increasing, missing freshness evidence remains FRESHNESS_UNVERIFIED. Durable pre-attempt marker does not imply successful request. External supervisor elapsed check and targeted cleanup conditional on OS returning control; no unconditional hard execution guarantee.

## Actual independent terminal review
PASS, health-only: one supervisor child exited zero, separate child terminal present; exactly three durable attempt-started markers, three completed samples, immutable intermediate prefixes, final complete; both authorization schemas, digest binding, private permissions and exact runtime/source closure independently checked. No retry, authenticated request, credential read or order.

| Technical condition | Actual bounded result |
|---|---|
| RTT and local wall elapsed checks | 3/3 passed |
| Observed within-sample wall-minus-monotonic | magnitude below 1 ms, all three |
| Prior zero-offset bracket/clock qualification | 0/3 |
| Venue timestamp direction | AFTER local receive, all three |
| Conditional lower offset bucket | +100 to <500 ms, all three |
| Conditional upper offset buckets | +100 to <500 ms one, +500 to <1000 ms two |
| Conditional offset interval relation | overlap; min width bucket 100 to <500 ms |
| Actual freshness, local capture precision, drift | unverified / unknown / unknown |
| Absolute UTC accuracy | NOT_ESTABLISHED |
| Signing TTL / authority | NO_SIGNING_VALIDITY / false |

This new finite diagnostic supports reproducibility of an exchange-relative timestamp discrepancy on the observed route, conditional on response timestamp semantics. It does not identify the unique underlying NTP/network/venue cause, prove precise UTC, guarantee future latency, or create a trusted corrective timestamp. No account or trading authority unlock. Compare with the independently documented Windows NTP routed-path and stale-data evidence; repair a legitimate trustworthy time source before a separately reviewed bounded qualification.

Raw timestamps, raw responses, credentials, private paths, account data and financial results are not exported.
