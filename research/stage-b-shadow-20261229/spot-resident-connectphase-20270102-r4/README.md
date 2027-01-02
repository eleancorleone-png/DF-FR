# Spot resident connection-phase R4 — source-only

This archive fixes a narrow transport classification gap. It contains only reviewed engineering source, synthetic controls and permitted technical counts. No credentials, payloads, symbol-specific data or economic results are included.

## Actual predecessor observation (R3)

The previous isolated resident run received and durably witnessed 2/2 observations; its one session and segment were interrupted and sealed. First attempt: established HTTP 101, receive timeout, 4 valid inbound pings, 0 inbound pongs. The pinned websocket-client implementation sends a matching pong before returning an inbound ping; zero inbound pongs is not evidence of failure to send pong. Second attempt: connection establishment TimeoutError without a phase witness, classified UNKNOWN_TRANSPORT and stopped. Deeper network cause is unknown; neither event proves exchange rejection. No retroactive TCP attribution.

R4 distinguishes TCP connection failures using the exact pinned websocket-client 1.9.2 _open_socket code-object traceback, its structured connection-error annotation, and allowed errno; no exception strings/IP values are read or emitted. Verified TCP timeout/refusal/unreachable/reset may enter the existing finite backoff budget even before HTTP 101. Unproved timeout, HTTP/access rejection, certificate/TLS/protocol, persistence integrity and unknown faults remain HOLD. The same endpoint, TLS hostname/verification and redirect policy are unchanged. It does not weaken financial qualification or enable account access.

## Independent checks

- Phase source-only: author 15 targeted and independent 15 alternate checks PASS, plus retained transport/socketpair/journal regressions. Exact matching automatic PONG verified; no duplicate send. No actual network requests or actual service startup in these controls.
- Corrected R4 source-only: focused successor controls PASS and independent exact pin rerun PASS. Independent limited metadata census validated the unchanged prior 1240/26/2 witness counts, nine cooperative locks, current known-writer census, native ext4 and capacity. This is scoped engineering evidence, not a general no-overlap guarantee or proof of economic validity.
- Candidate uses a distinct future R4 namespace, a finite 24-hour initial lease, 24 attempts total, six consecutive attempt cap and sustained 60-contiguous-witness reset. Existing permanent/consumed/interrupted predecessor evidence remains unchanged. No actual startup is represented by this source-only archive.

The archived source is intentionally bound to existing fixed reviewed local engineering components; it is not a portable standalone deployment or an activation authorization. Run successor_controls.py and phase_controls.py with the existing reviewed interpreter/dependencies.

## Fixed source SHA-256

- admission.py: 81d1f14d50de3b9b2c8688de7f230692b0775367911aff31ddb1d528302aabfe
- resident.py: 09e273deeacd659cf95b16cf9c060186c7f89d51b0eced9f9818b081859cb584
- stage_driver.py: 5a226b76cd5f834b0e68f3e092e71438484ad1f0ea6ac5bd0fb8c1cd22fe4059
- unit.service.candidate: 61e21e8ed7ed6c1923c5175ea491dc1db480f1f8580d65f66ba27f9ee8fbe94c
- successor_controls.py: b23486ca25f8276194623c41a066e0f903a59cffe40c843454fead0cec15d379
- phase_controls.py: 76443b8f7ae7c34c7854ae5d23eb5f6118bdf9f2c385d35cd05f8720142e09c3
- controls.py: 2f09f1ac4171b9b90dd09ef32e0a3c5347c14cd9b205a7008b15297d7f2b8c4a

Formal financial qualification: NOT EVALUATED. Real orders: none.
