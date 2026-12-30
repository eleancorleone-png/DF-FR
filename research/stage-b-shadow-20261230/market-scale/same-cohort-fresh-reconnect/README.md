# Fresh same-cohort reconnect, actual bounded terminal, 2026-12-30

Owner asked to try reconnect and investigate the cause at 20:04 Beijing. The one-shot same-endpoint diagnostic actually succeeded (HTTP 101, clean shutdown; [fixed record](https://github.com/eleancorleone-png/DF-FR/tree/9466248bf8f22d3b344ddce1f13b02256993fac7/research/stage-b-shadow-20261230/market-scale/same-endpoint-diagnostic)). Earlier pre-handshake failure in the prior successor still has UNKNOWN precise cause. No proxy change, redirect, certificate relaxation or alternate access route was used.

## Local adapter defect and correction

The first fresh recovery adapter (locally pinned SHA256 f14550b2030a8409fd73163514df8badf7daede0d39072d817e78824082ecf48) exited before any actual connection: outer reservation exists, R2 exit78, logical connection calls 0, directory GETs 0, no epoch attempt or lane DBs. Root and independent reviewer reproduced PREDECESSOR_AUTH without network or writes: overriding execution module R and auth before validating the predecessor also changed the old authority check. This is a local adapter defect, not a second network failure. The first attempt and receipt remain intact.

Corrected isolated adapter (locally pinned SHA256 72e90ce85f2f3753c11fe65ac85185e199a8334f17910d49718bb49788705680) preserves a pristine guard module and changes only the execution adapter. It verifies and binds the first zero-call failure. Independent and root actual no-network mock checks passed authorization/configuration and reached the new initialization sentinel, no data write or network. Root actual read-only preflight: 30 lanes, 33 prior fences, ten environment keys equal. The fixed original R2 writer is reused unchanged; no catalogue refresh, data splice, prior restart or mutation.

## Actual one-shot recovery

The corrected process was uniquely authorized and executed for one bounded epoch. Outer exit0, R2 exit75, no restart, one logical connection, HTTP101, directory GETs zero. Epoch001 NORMAL_ROTATION; 993 frames, 30 healthy lanes, zero blocked, 240 newly durable closures/witnesses; all 30 lanes contributed. Independent active check first verified 30 new closure witnesses and 30 active sessions.

Root and independent actual terminal cold checks: 30 distinct new databases all integrity pass, 240 closed=witness (8 each), one closed session each, zero active/HOLD/interrupted, 34 existing fences acquired noncreating and released. Exact source, authorization and one epoch/attempt markers verified, no catalogue/binding copy. Previous original 12 epochs/2,640 witnesses and renewed first epoch/240 witnesses preserved; first zero-call local failure left intact. No reviewer writes, extra market requests, economic output, source identity/hashes, or real orders.

This establishes current actual bounded same-endpoint recovery and correct durable processing, not uninterrupted or indefinite service. The corrected one-shot process naturally ended as designed; neither older systemd service is restarted. Other independently active sources and scheduled observation remain separate. No formal qualification, economic return, real execution, new fee or frozen sample change.
