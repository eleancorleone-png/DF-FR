# UM transport terminal evidence review

Read-only review of the independent prior generic and registry-V3 local terminal evidence and pinned transport implementation. No live market or account request, no restart, no raw-frame or excluded-source database read.

- Both trials used the official routed MARKET combined-stream path, validated WebSocket upgrade, TLS validation, and no redirects. The official [WebSocket migration notice](https://developers.binance.com/en/docs/products/derivatives-trading-usds-margined-futures/websocket-market-streams/Important-WebSocket-Change-Notice) maps kline streams to MARKET and supports combined streams.
- V3: 3 unclosed frames, 0 closed records. Earlier generic: 5 unclosed frames, 0 closed records. Both terminal category TRANSPORT_TIMEOUT / WebSocketTimeoutException, no close frame recorded. An earlier signed-reference source did produce 12 closed records before a timeout.
- Current receiver uses a bounded receive timeout (minimum of 10 seconds and remaining absolute or directory lease). The first pre-deadline timeout deliberately terminates the whole trial. This establishes the local immediate stop mechanism, not why the peer/transport did not deliver a frame.
- The two actual trials do not demonstrate a TLS, routing, protocol, explicit close, or access-denial defect. Available file timestamps are wall metadata, not causally measured packet/receive timing. Deeper cause remains UNKNOWN.
- Current active UM service is a distinct excluded scope, not a replacement data source for this experiment. No eligible active nonfrozen shared UM source was identified.

Decision: preserve both HOLD terminals without replay or blind new requests. A later genuinely distinct lawful source scope may predeclare metadata-only monotonic connection/last-frame/timeout phase witnesses. Idle polling versus terminal source failures may be reconsidered only with documented semantics and independent controls, preserving absolute bounds. No real order or economic effectiveness claim.
