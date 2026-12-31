# R1 independent cold review: scoped HOLD
Exact source and original controls SHA pinned. Original 86 controls replayed.
Synthetic mark JSON and combined stream/inner-symbol binding, per-lane isolation,
journal witness custody, raw/canonical agreement and 3-second schedule coverage
are supported by the replay and directed checks. The inherited 9-second gap is
not sufficient for history; source requires stricter 3-second event labels.
History receipt requires fixed GET, complete status 200, no redirect, exact
singleton Regular, correct event and same monotonic boot/clock order; actual
payment remains UNKNOWN.

Two independently observed custody counterexamples require correction before
source adapter admission: same witnessed lane and window can mint plan IDs for
arbitrary caller contract IDs C and WRONG; same exact history plan runs the
callback twice if caller supplies two separate fresh synthetic roots. One-shot
is currently only per root, not per source/product/boundary. Bind product ID to
the immutable directory and reserve one attempt in the pinned lane namespace
before callback, regardless of alternate history window or plan identity.
Retain original plan, raw and terminal evidence; no retries. Existing actual
source gate remains HOLD; no actual socket, API, source or account was touched.
