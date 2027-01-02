# Spot transport resident R1 — source-only

Actual evidence: prior three close EOF events near-synchronous across Spot and U-margined source; latest 26/26 observed source ended established receive timeout after verified HTTP101, not observed local write fault; exact deeper route/proxy/venue/heartbeat root cause UNKNOWN. Previously pinned transport hides controls from observability, library still handles ping. Official [Binance Spot WebSocket streams](https://github.com/binance/binance-spot-api-docs/blob/master/web-socket-streams.md) specifies 24h connection rotation, server ping every20s, matching pong within1min, outbound limits and control close notification. [websocket-client core](https://websocket-client.readthedocs.io/en/latest/_modules/websocket/_core.html) auto responds to ping in recv_data_frame; do not duplicate. R1 reused exact core, transport and durable journal, nine author mocked scenarios, real local socketpair and two-generation/three-segment synthetic journal; 32 independent checks, source-only GO. Backoff with bounded jitter, max24 per24h, six consecutive attempts, reset only after sixty contiguous witnessed closes over at least 300s. Established transport errors selectively recover; unknown preupgrade, TLS/auth/access/limit, integrity and durability HOLD. No actual network or deployment. Independent wrapper/census/lease/provenance still required; no claims of actual market stability.

Exact fixed source pins:
- resident.py: 0a68753dc4802a67cf0dee3a202c1962d066a945e1cc3f87bd30e297d447cad9
- stage_driver.py: 422390403627dc9c69d4d345eca82ffc5f3f4b8a4e1e2a826e2f59883292ff72
- controls.py: 2f09f1ac4171b9b90dd09ef32e0a3c5347c14cd9b205a7008b15297d7f2b8c4a
- independent-review.md: 19ad23cd742661f3f31fe726270ea1401cab540cfadd78674f85ac0fd2397a60
