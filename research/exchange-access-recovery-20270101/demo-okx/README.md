# Exchange access recovery: Demo and OKX evidence (2027-01-01)

## Fixed historical baseline

- [Demo Spot read and synthetic reconciliation contract](https://github.com/eleancorleone-png/DF-FR/commit/1a2fda1717456374920016d34f99fcb9a004abdd), [isolated native preflight and SDK limitations](https://github.com/eleancorleone-png/DF-FR/commit/095191c127f08dcdc337abdae261398c4ab967f0), and [actual negative preflight receipt](https://github.com/eleancorleone-png/DF-FR/blob/c70287e674534627666a3394aae338dd1f1b21c2/research/stage-b-shadow-20261229/binance-demo-native-read-attempt/README.md).
- [OKX original bounded access result](https://github.com/eleancorleone-png/DF-FR/blob/d44015097b98b1064605467a0dde8383c242822d/research/pfr-c02-terminal-and-okx-access-20270101/README.md).

The historical Demo entry stopped at NETWORK_PROXY_PRESENT before reserving a request, accessing a credential, signing, or contacting the exchange. This does not establish an invalid API key, service denial, or unavailable Demo product.

## Demo: source-only R1 and R2

An isolated fixture gate separated proxy-presence metadata from mock eligibility, scope and route-trust evidence. The approved fixture accepts either proxy-presence state; unknown or ineligible route, untrusted certificate/hostname/interception, unapproved environment/product, unexpected destinations, redirects, retry and any operation outside the fixed read-only scope are rejected. The gate has no actual credential provider or live transport. An in-memory AST projection reused the fixed native read-path logic with fabricated inputs and mock transport, not the native entry point, reservation, session creation or credential accessor.

R1 independent execution verified four pinned sources, reran 203 author checks and 90 projected-read checks, and completed 119 independent assertions. Two malformed call-field types produced an uncaught TypeError rather than a classified HOLD. Both stopped before any mock credential lookup or send. This negative result is retained.

R2 adds a single strict string-type guard before operation matching; the projected-read test and receipt module remain byte-identical to R1. Independent verification confirmed the exact delta, the unchanged historical native entry, and all four pinned R2 sources. Actual execution completed 257 author checks, 90 projected-read mock checks, and 125 independent assertions, including 36 malformed-field controls with no uncaught exception or mock side effects on rejection. The audit guard disallowed network, subprocess and write effects; no audit denial occurred. Actual exchange requests, credential reads and account operations during these tests: zero.

This is GO_ENGINEERING_ONLY. The actual route trust, service eligibility and integrated actual transport remain HOLD_NOT_IMPLEMENTED; this candidate is not permission to access any account. The historical actual entry was not changed, restarted or retried, and no actual credentials or authorization markers were loaded. Mock acceptance establishes neither physical TLS/route trust nor account/key validity. The observed Spot scopes do not prove USD-M or COIN-M access or simulated economic performance.

Official documentation reviewed:
- [Binance Spot Demo mode](https://github.com/binance/binance-spot-api-docs/blob/master/demo-mode/general-info.md) distinguishes Demo from live and Spot Testnet, with dedicated Demo API access.
- [Binance Demo Trading FAQ and eligibility](https://www.binance.com/en/support/faq/detail/9be58f73e5e14338809e3b705b9687dd): simulated tokens have no monetary value; service is geographically conditional and order execution can differ from live.

Any future bounded actual read needs lawful product-specific eligibility, the official fixed Demo destination, independent authenticated TLS/hostname/route trust, dedicated Demo-only credential custody, an explicit read-only operation boundary and a new actual receipt. No alternate routes, redirects or bypass. Simulation and real accounts, products, financial evidence and credential contexts must remain separate; account capability flags do not establish API-key permissions.

## OKX: historical denial and evidence limits

The original one-shot unauthenticated official public time request returned HTTP 403; no market request or order followed. The original local historical diagnostic directory contained three ordinary private JSON records; all parsed. Two independently retained the status, with one record confirming one request and zero market requests/orders. The preserved schema did not contain a response body, HTTP headers, provider error code/message, certificate or proxy/egress evidence. Therefore the deeper cause is UNKNOWN_NOT_RECORDED. Neither a CDN/WAF classification, a service or regional restriction, nor local network interception is established by this record. No repeat request was made to fill missing evidence.

Official sources:
- [OKX API guide](https://www.okx.com/docs-v5/en/) and [official API changelog](https://www.okx.com/docs-v5/log_en/) distinguish global and registered regional destinations. The original global destination was documented, but this does not establish the user's eligible entity.
- [OKX API FAQ](https://www.okx.com/help/api-faq) recommends interpreting the actual response code and relevant redacted diagnostics. Documented account-specific error codes are not evidence that an unsigned public request had the same cause.
- [OKX API Agreement](https://www.okx.com/help/okx-api-agreement) and [Terms of Service](https://www.okx.com/help/terms-of-service) apply eligibility and other limits to public access as well; use the applicable entity's current terms. Unauthenticated data is not automatically licensed for external publication, indiscriminate extraction or circumvention.

The appropriate next evidence is an official support clarification of the applicable entity, intended personal local research scope and cause of the blocked public request. A support draft was prepared but no communication sent. Any genuine new evidence of eligibility or legitimate recovery conditions may then inform a separately bounded, authorized verification; no endpoint or route switching to evade the observed denial.

## Scope and custody

Only safe engineering findings and synthetic test counts are archived. No private source or digest, credential, signature, raw response, network identity, account value, market data, or economic result is published. No actual account access, live order, simulation order, fee, market-data access, frozen-sample access or financial qualification is established by this archive. Existing research and formal qualification boundaries are unchanged.
