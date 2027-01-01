# USD-M commission read-only one-shot — R2r1

Independent actual verdict: PASS_LIMITED_ONE_SHOT_REJECTION. The owner explicitly authorized a single new attempt, which is now consumed. No further attempt is authorized.

The exact pinned source and protected runtime were reviewed; 375 synthetic tests and two independent redaction probes passed. Actual authorization, reservation and terminal chronology and typed evidence were independently reproduced, including the prior read-only scope and original rejected attempt.

- One unsigned time request; one signed commission request; one credential-read attempt.
- HTTP 401; documented business code -2015; bounded JSON diagnostic parsed; message not disclosed because it was outside the static safe allowlist.
- Both pre-dispatch relative-time guards passed. This is not proof of absolute UTC accuracy.
- No fee projection, other product query, order, credential/signature/account/commission value output. No permission change.
- Official error documentation: https://developers.binance.com/docs/derivatives/usds-margined-futures/error-code . The code groups key, IP and permission reasons; exact root cause remains UNKNOWN. No inference of product eligibility, identity continuity, or permission to change settings.

The old rejected attempt remains immutable. Stop this path absent genuinely new authorization and evidence; other independently authorized public market and virtual research remain unaffected.
