# Independent source-only review R1

R1 source pins checked:
- resident.py: 0a68753dc4802a67cf0dee3a202c1962d066a945e1cc3f87bd30e297d447cad9
- stage_driver.py: 422390403627dc9c69d4d345eca82ffc5f3f4b8a4e1e2a826e2f59883292ff72
- controls.py: 2f09f1ac4171b9b90dd09ef32e0a3c5347c14cd9b205a7008b15297d7f2b8c4a
- inherited transport_r2.py: d345c7dab19f90685f274426e3f5be8264357b13c8cfd4e375854c43c2daedc3

Author controls independent rerun: exit 0, nine synthetic cases plus local socketpair and pinned synthetic journal test groups. No live connection.
Additional stdin-only independent test: exit 0, 32 assertions, see exact source review and synthetic result transcript delivered to main control. No saved standalone script from the executed stdin invocation. Tests not repeated:
- three local socketpairs, zero/embedded NUL/125-byte payload, exact identical masked PONG, no duplicate, and empty text is held.
- pre-upgrade bare timeout or connection refusal UNKNOWN_TRANSPORT; certificate error TLS_OR_PROTOCOL; HTTP 403/429 HTTP_REJECTED.
- six retryable verified-101 interruptions, all writers closed with InterruptedError; fixed RNG .5 gives delays 33,66,132,264,528 seconds; no seventh attempt; six durable attempt reservations; terminal receipt verified-101; rerun in same root fails FileExistsError; live scope raises ValueError.
- original controls: gap isolation and segment reset with two writer generations/three segments, missing synthetic witness rejects.

Verdict: SOURCE_ONLY_GO, ACTUAL_LAUNCH_HOLD. Heartbeat observation timestamps do not establish peer fault if local writer stalls; enforce local writer/open/observe elapsed attribution. Recheck monotonic lease after guard/pre_connect and bound handshake/writer phases before actual launch. Generic pre-upgrade errors cannot be assumed safe transport retries absent direct stage evidence. Separate live wrapper required.

No actual market payloads or production databases, credentials, network requests, service launches, or deployment performed by this review. The artifact is a summary, not a rerun.
