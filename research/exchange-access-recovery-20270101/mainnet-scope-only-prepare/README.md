# Mainnet read-only permission attestation preparation (2027-01-01)

**Status: conditional engineering precondition only; no live permission attestation or account-rule synchronization.**

## Evidence

- The earlier narrow mainnet R2 route/admission candidate remains unarmed. Its 895 authored fixture checks (860 native, 20 route, 15 admission) and 120 independent checks passed. Both unarmed entry points rejected actual activation, and the independent audit observed no network, vault, account or order effects.
- The new isolated scope-only preparation passed 249 authored fixture checks and 120 independent checks. Independent local review verified 38 fixed runtime-file pins and the exact 744-file dependency closure, with no unexpected importable runtime files. The private execution directories and their parent were protected; checked descendants showed no unexpected allow rules, owners or reparse points, and the parent replacement-right check found no unauthorized delete-child or ACL-takeover rights. This establishes the bounded engineering preconditions only.
- No live authorization, credential read, actual request, permission change, product-rule query or order was performed. The owner enters any dedicated credential locally; this report does not contain any key, account information, private path, private identifier or evidence digest.

## Exact intended read-only scope

One fresh independently reviewed authorization and one exclusive attempt, after local owner-provided dedicated reading-only permission evidence, trusted source/runtime/ACL verification and fresh manifest binding:

1. At most one official unsigned Spot server-time GET for clock qualification.
2. Only after success, at most one signed GET to the official API-permission attestation endpoint, `/sapi/v1/account/apiRestrictions`. Reading must be explicitly true; every known write-permission flag must be explicitly false. Missing, unexpected, malformed or enabled write permissions fail closed.

Normal configured routing, exact official HTTPS host, TLS verification, no implicit netrc authentication, no redirects, no retries and no active/unknown proxy or custom TLS override remain mandatory. Refusal or failure stops this attempt; no route switching or permission escalation. The receipt exposes only coarse scope status, attempt counts and safe technical flags.

Product-specific fee, leverage, margin or contract-rule queries are separate future admissions and remain HOLD. No order, balance/position query, transfer, borrowing, withdrawal or real-funds operation is included. Neither the fixture checks nor the precondition review imply live product eligibility, economic qualification or successful account read.
