# Mainnet scope-only admission — first actual attempt

## Result

HOLD_TIME_QUALIFICATION. This is an actual bounded connectivity/time admission result, not account verification, execution, or financial evidence. The scope-only entry was independently prepared and reviewed in the preceding archive. Ordinary configured routing was retained; no custom TLS, access-control change, or alternate route was selected.

- An initial invocation lacking the explicit actual argument performed no admission action and produced no reservation. The correctly invoked first actual attempt reserved the scope once.
- Exactly one unsigned time request was attempted and the response passed the preceding HTTP/route/JSON and server-time schema checks. The combined clock qualification predicate failed.
- Signed request attempts: 0. Credential read attempted: false. Product-rule requests: 0. Orders: 0.
- Read-only permission attestation was not reached; account eligibility and economic parameters remain unverified. No inference of invalid key or missing permissions.
- No retry, replay, tolerance relaxation, settings modification, or new external request was performed by the independent reviewer.

## Independent cold review

The pre-run pinned source/test and full runtime/dependency closure were verified (38 runtime files, 744 package files; zero mismatches). Normal Requests preflight selected no explicit proxy and had no custom TLS override. Private ACL and reparse checks passed. That does not independently establish the underlying network topology or exchange eligibility.

The existing authorization exactly matched the entry and evidence digests, field set, paths and fixed budgets. Its declared duration was within the ten-minute limit, and the reservation file creation metadata was within its declared window. The reservation contents matched the one-attempt record. The terminal matched all 17 expected coarse fields, including zero credential/signature/account/error-body outputs and unexamined financial qualification. The terminal timestamp metadata was no earlier than reservation. Actual source identity remained fixed. Post-run scope ACL inspection found nine objects, zero extra allowed ACEs, and zero reparse points.

## Clock evidence and next step

The immutable admission predicate requires monotonic round-trip duration at most one second, nonnegative wall elapsed at most 1.5 seconds, and the returned venue timestamp inside the request/response local wall bracket. The terminal does not identify which conjunct failed. That exact cause cannot be reconstructed from the receipt.

Windows reported a successful recent synchronization and a running time service, but the reported root dispersion was approximately 7.9 seconds. This does not prove the original request's offset, latency, or cause. The most useful next step is a bounded local review of recent Windows Time-Service status and event records, configured source, clock adjustments and monotonic-versus-wall stability. Preserve the actual terminal; any future separately qualified attempt needs fresh evidence, independent review and explicit scope, not a wider tolerance or automatic retry.

The private source evidence and receipts remain on the original machine. No account details, key material, timestamps of venue responses, private artifact digests, or economic outcomes are published here.
