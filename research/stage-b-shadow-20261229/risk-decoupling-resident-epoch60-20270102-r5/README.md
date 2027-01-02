# Risk-decoupling resident epoch60 R5 — source-only

Status: **GO_SOURCE_ONLY_SYNTHETIC**, not market admission or financial qualification.

This revision adapts the reviewed distinct-epoch R4 observer to a separately authorized resident source. It preserves the four-arm treatment and the bounded 60-lock / 58-mature / 2-pending shape. The admission geometry requires an independent first 60 witnessed records in one active segment, followed by 50 distinct contiguous records strictly after the readiness cut; no cross-segment or predecessor economic splicing. Total remaining capacity must be at least 61 records and the configured lease ceiling at least 3,960 seconds. Local source observation is not a guarantee of continuous connectivity. The short read transaction closes before payload parsing.

Author controls: 16 synthetic checks passed in a separate source-only copy. Independent controls: 17 additional checks passed for exact lease/capacity edges, readiness identity and causal timing, source session changes and sequence discontinuities. The independent metadata reviewer is unarmed until separately authorized and emits only categorical/aggregate technical receipts. Neither this review nor the included controls accessed actual databases, live market data or private economic detail, started services, made market requests or executed orders. No real-world result is claimed.

Actual deployment and a true independent readiness/admission receipt remain prerequisites. No live trading, real account access, or qualification is authorized by this archive.

Fixed SHA-256 of reviewed source files:
- `binding.py`: `ddb5423ef5c1c70500326c18f907283b9cc3463e696a9033384dc4ad6e2d9565`
- `controls.py`: `3cc0c02a3581b5ca0033cf6fc269655eb73eacd1ef4792dc7c6bb4133906d05a`
- `independent_controls.py`: `a48fdb324312f80c06b6dc32740550c6a37c01c74eecf6afb277f159fc2979b8`
- `observer.py`: `0be37392d0c6a2da74d70767ca58cf42a88fd1766e3d88643745fabac0ac9d25`
- `resident-wrapper.py`: `cba0711424f235ba53dbe12eb10b799b1bd79d0cb413739efaae6551327da827`
- `review-safe.py`: `1210b5f2aa0e2f0c15c1543023dfd9c7d0d939ce3fc5ba8b1bebb8c74656e395`
