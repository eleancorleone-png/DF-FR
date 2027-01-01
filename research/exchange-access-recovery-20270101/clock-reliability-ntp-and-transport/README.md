# Clock reliability and shared transport incident — bounded evidence

## Actual read-only diagnostics, 2027-01-01

The Owner enabled Windows Time automatic startup and requested the supported resynchronization. Independent local review verified the service running automatically and a successful sync at 19:10 (local time). Subsequent status still showed that last successful sync, stale time data, a high root dispersion of about eight seconds, and a special poll interval of 32768 seconds. This is not a continuously verified accurate UTC clock.

Bounded, ordinary public NTP stripchart observations: the configured Windows peer responded 3/3, with apparent offset about +214–270 ms; Cloudflare responded 3/3, about +265–282 ms; NIST responded 1/3, about +367 ms, two timeouts. No retry. All three names resolved into a benchmark-range address category; the OS effective route for the observed configured peer and previously sampled public alternative was via the local virtual tunnel, not the physical adapter. These measurements characterize the current routed path; independent provider/absolute UTC provenance is not established. No network or clock settings changed by the diagnostic. This does not prove a unique TUN, NTP-server, or local oscillator cause.

A bounded local event audit found recurring once-per-minute network-configuration notifications and host-name-change-only profile events, with no matching connection-state transition established. Two near-synchronous Spot/UM transport interruptions (monotonic separation 1.933 and 1.097 seconds) triggered the existing exit-75 recovery and restarted after approximately 60 seconds. Both subsequently ran. Typed logs recorded transport timeout/connection close classes, not the upstream cause. No evidence supports changing timeout, retry, access, or TLS rules. Independent host/event review found no decisive link transition; unavailable log classes are not negative evidence.

## Source-only transport observability

A new isolated candidate retains the pinned original R2 receive classifications, v1 failure log, TLS checks, socket timeout argument, and recovery policy. A best-effort sidecar records coarse monotonic incident/read-start/last valid text, timeout bucket, phase and observed close status. Ping/pong visibility and absolute receive deadline remain UNKNOWN because existing library behavior hides control frames and socket timeout is not an absolute deadline. Sidecar failure cannot replace authoritative prior classifications. Missing sidecar is not proof that an incident did not happen. There is no new connection or request. The existing live adapter and services are unchanged.

Author controls: 29 prior socket-pair and 20 focused timing checks passed. Independent root reviewed the diff, verified fixed input and candidate hashes locally, and ran 13 focused checks including authoritative-log failure, sidecar failure, observation failure, no-log behavior, precheck closure and 10 paired synthetic typed records; passed. This is source-only engineering GO, not live timing evidence. Any future service-pin retarget requires its own verified maintenance boundary; do not interrupt the current prospective experiment.

## Research boundary

The old actual unsigned time diagnostic confirmed only one exchange-relative bracket failure. The earlier two historical signed-scope prerequisites remain HOLD with their individual failing clause unknown. No credential was read, no signed request or order was made. Absolute UTC qualification and exchange-relative time estimation are distinct; separate future bounded health-only interval diagnostic is under independent review. No threshold relaxation, manual timestamp shift, route bypass, or live trading authority.

References:
- [Microsoft time service tools and configuration](https://learn.microsoft.com/windows-server/networking/windows-time-service/Windows-Time-Service-Tools-and-Settings)
- [Microsoft high-accuracy support boundary](https://learn.microsoft.com/en-gb/troubleshoot/windows-server/active-directory/support-boundary-high-accuracy-time)
- [Cloudflare public NTP](https://developers.cloudflare.com/time-services/ntp/usage/)
- [NIST public time servers](https://tf.nist.gov/tf-cgi/servers.cgi)
- [Binance Spot timing security](https://developers.binance.com/en/docs/products/spot/rest-api)

Only technical findings, control counts and coarse time measurements are included. Exact host addresses, private paths, credentials, raw market data, and financial/account results remain outside this archive.
