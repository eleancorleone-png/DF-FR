# Stage C offline/mock prepared but unsent recovery — R2r1

Independent scoped offline/mock GO. Existing durable pause/revoke after local prepare but strictly before send or cancel attempt can release only the never-sent local reservation, preserving prepared/preflight source facts and stop state. No ledger economic post. Unknown attempted send/cancel or contradictory custody stays HOLD; no resend or inferred funds.

R1 cold discovered late orphan provider artifact after valid abandonment silently reconciled. R2r1 checks provider/cancel artifact existence for never-attempted LOCAL_ABANDONED entries before recover/inspect/idempotent/next related mock action; persists explicit contradictory HOLD, no original action proceeds, no orphan read/delete or unproved reserve restoration, no ledger posting. Precommit/postcommit crash and recovery semantics retained.

47 authored synthetic controls independently reproduced and three targeted late SEND/CANCEL and clean read-only recovery controls passed. Normal clean inspect/recover preserves database bytes. Fixed lifecycle 8d94ffbfc303de9d4daa65da589a773c32cb74c295ebfc9b352a7aeddf6349a5, controls 5a196965b52e1befbfecc7bf589699eb6688f488a03613e9ce43f023f9a39513. Existing source and prior evidence unchanged. No authenticated/live provider, production deployment, credentials, account, real orders or permission changes.
