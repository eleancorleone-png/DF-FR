# Public unsigned time diagnostic — bounded actual observation

The new public-only diagnostic is independent of both preserved account-scope HOLD terminals. Its single request contains no account parameters or credentials, uses the ordinary validated HTTPS path, and does not modify host settings, permissions or routing. It tests the same three conjuncts as the prior time qualification: monotonic RTT ≤1,000 ms; nonnegative wall elapsed ≤1,500 ms; exchange timestamp within the inclusive wall bracket. No thresholds or signing behavior were changed.

## Fixed source and cold review

The source and test pins were verified against the approved R1 candidate; 38 authored and 768 independent synthetic checks passed, including nanosecond boundary/rounding cases, incorrect authorization budgets, expiry, path rejection and duplicate reservation. The 38 runtime files and 744 package files matched their pinned closure. The protected runtime/candidate tree had no unexpected allow ACEs or reparse points before admission.

## Actual observation and independent cold review

- Exactly one public unsigned time attempt, no credential/vault access path, no signed request, no account/product query or order.
- RTT and wall duration passed. The inclusive timestamp-bracket test failed: the exchange timestamp was ahead of the receive-wall bracket in this observation. Both signed offset-bound buckets were +100 to less than +500 ms; wall-minus-monotonic elapsed difference was positive and less than 1 ms.
- Terminal `HOLD / TIME_QUALIFICATION`, `clock_qualified=false`. The authorization fields, exact declared budget and freshness, reservation and terminal schemas and order were independently verified. All six protected post-run objects retained the expected ACL without extra allow ACEs.
- No raw timestamps, network bodies, account or private identifiers, credential material, or economic data are included. The reviewer made no further endpoint request or setting changes.

This sample localizes the failed conjunct for this new observation only. It does not establish the failed clause of either earlier attempt, exact end-to-end time accuracy or persistent clock error. Do not rearm old authorizations or widen their time gates. Prefer identifying and correcting the actual clock source/offset with trusted host-side evidence and a fresh independent admission review before any future authorized signed operation; no blind repetition.
