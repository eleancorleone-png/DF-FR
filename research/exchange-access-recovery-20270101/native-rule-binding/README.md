# Native rule binding to signed mock execution — 2027-01-01

**Independent disposition:** limited synthetic engineering PASS for R2. All actual-source authority and economic execution remain HOLD.

## Scope

Reuse of typed point-in-time instrument rules and the existing signed linear reference model for a synthetic UM-perpetual fixture, including rule identity/version and causal availability, quantity and risk gates, cumulative maintenance-tier deduction and tier boundaries. The model supports only its predeclared synthetic assumptions; incompatible or unavailable rules remain HOLD rather than being inferred or replaced by fabricated authority.

## Evidence and correction

- R1 author validation: 338 checks across six synthetic intervals and 50 route/candidate plans per interval.
- Independent R1 review withheld GO after three concrete false accepts: a settlement mark already available before the decision; reuse of the decision mark's venue-event label despite a later settlement event; and a self-consistent rehash of an altered initial-cash decision mark.
- R2 requires a separately retained original mock decision receipt, binding lock identity, sequence, decision cut, event label and mark digest. A rehashed altered decision fails against that receipt.
- The settlement receipt must occur strictly after the decision cut, with receive before witness and witness before settlement cut. A later mark event must be distinct from the original and no later than settlement event.
- R2 author rerun: 345 checks passed (the original 338 plus seven focused checks), same six intervals and 50 route/candidate plans per interval.
- Independent R2 review: 12 additional checks passed, covering the three prior false accepts, boundary rejection, missing or incorrectly typed receipt, minimum strictly later mark acceptance and unchanged signed native advancement.

## Evidence limits

The retained mock receipt is not independently authenticated or durable custody. A synthetic driver must preserve the original receipt separately; this does not authenticate a caller who replaces both the presented receipt and lock. Actual public rule custody, authenticated account-specific rule authority, actual funding boundaries, dynamic real-market economics, production Worker/TaskStore integration, liquidation, cross/multi/inverse semantics and formal qualification remain HOLD or unevaluated. No claim of real economic improvement, actual fee eligibility, actual fills, or trade readiness follows.

No actual market-data reads, exchange calls, account calls, secrets, real orders, funds, service changes or deployment were involved in this evidence. This public summary contains only synthetic engineering counts and evidence boundaries; it excludes private implementation location, dependency pins and private outputs.
