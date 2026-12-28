# URA167 scoped source-only research topic compatibility candidate

## Actual results and scope

The prior real 0.5.14.post3 CLI rejected the fixed 167-asset reference at DELTA_BINDING. The original read-only failure and structural receipt remain fixed in https://github.com/eleancorleone-png/DF-FR/tree/e3916b30d46d94e64bda996277237fb580046e78/research/parallel-20261227/ura167-reference-compatibility (not overwritten).

One actual isolated candidate source-clone test on ordinary CPython 3.12.3, using the installed original post3 entrypoint module and runtime dependencies, passed. The clone copied 58 existing source files unmodified except the candidate ura_reference.py. The original installed version remained 0.5.14.post3; this is NOT an installed replacement package or release. CLI calls used the original module entrypoint (python -m df_fr_runtime.cli ura-reference), not a fake wrapper or rewritten CLI.

- Old 153-asset reference: two actual original-vs-candidate lookups (URA-R02-1 and X06) returned byte-identical stdout. Count 118+35, original experiment_count = 10.
- New 167-asset reference: the same old selectors and all 12 new topic assets succeeded. All query loads rehash the original base and all referenced deltas. Count 118+49, experiment_count = 10; original X06 updates restricted to X06. New asset lookup explicitly exposes research_topic_reference with reference-only scope, parent asset IDs and fixed result pins. Its additive_parent_experiments is empty; topic ID is not an experiment selector.
- Ten actual CLI rejection controls: new topic as pool selector, wrong manifest pin, forward-order parent, wrong result hash and result commit, fake ESA, reviewed topic pretending to be original X06, original X unknown parent, >64 deltas, unreviewed new topic. Each real exit 2 and zero real orders. Mutations were in separate independent copies of the already public reference material only. No data acquisition, no current markets or frozen data, no TaskStore/worker actions or registry admission.
- All original installed source and original reference-directory file hashes before/after matched. The old reference directory physically contained 151 files (includes non-manifest material; this is not the count of referenced files or assets); the fixed old manifest still referenced the original immutable five base files and 35 deltas. New reference had 104 physical files. Candidate clone was unchanged on readback. No real accounts, orders, credentials, money, fees, production updates, old databases, or live runtime replacement.

## Minimal implementation

- Keep the old X01-X10 pool and primary-group intersection/base-only parent rules unchanged. Existing public output shape is unmodified for original base/X/delta queries.
- New explicit finite catalog consists of 12 known reviewed topic entries from the pinned 167 manifest, keyed by exact asset path. Each entry binds exact manifest asset/evidence file hashes, reviewed asset identity and content hash, experiment label, parent identities in declared order, result commit, raw result ref/hash and source path. All 12 public result blobs were independently read and matched SHA-256, and each actual result commit tree contained the reference at the recorded path (source-result-verification.json). The manifest is the same verified blob 03cc689918d988e79bccd63975e327b039257138 at the captured research refs; runtime lookup is offline and compares the fixed catalog pins, not a fresh fetch or independent scientific replication of those results.
- Non-X topic entries must pass all original scope and asset-integrity checks plus exact catalog binding, a matching asset evidence source ref/hash, research-only conditions, and unique earlier available parent IDs (base or prior manifest delta; no forward/self dependency). Reviewed topic path cannot be reclassified as old X; known topic asset must retain its exact catalog path. Only original X increments enter updates; new topic references never alter the experiment pool or add task/registry execution rights.
- MAX_DELTAS and all original file-size/base pins stay unchanged. Unknown topic requires explicit newly reviewed catalog update, not a namespace wildcard. Hashes and fixed catalog are reproducibility/integrity evidence, not authority. This candidate proves 167 only, not automatic future topic admission or financial research quality.

## Artifact hashes

- ura_reference.py: 22677 bytes (ASCII); SHA-256 c52462225efb74de4d6d6bc01424757e671deceabdd992ef4d3040c5bb787366
- topic-catalog.json: 11326 bytes (ASCII); SHA-256 381d8760d23a56ba22bb14febeeebb0d34878cbf0ac824f1355f3fc3a29417b9
- protocol.json: 1758 bytes (ASCII); SHA-256 2a5007beb27325678c6965f4c485a09df8510732c1db6db890d7ce71fc63b520
- test_topic_compat.py: 8844 bytes (ASCII); SHA-256 0fa295dc7e07b22b0d150c2912bebcabe04044200ff7ee539bbedfe327ddcd58
- source-result-verification.json: 5729 bytes (ASCII); SHA-256 aeceb02ae33ed0888acd9b58648f28b92ec4a7bc59161b596de34010cd03afa1
- old-to-candidate.diff: 19036 bytes (ASCII); SHA-256 0aa221bc3651d5c3d8d23f92696d86addc617483f1d3f4d40750fe906e54a431
- actual.json: 12656 bytes (ASCII); SHA-256 050cb2abe34e4342f40333231eaf9d108aa3e12fb31a04cfceb9e1c14875a742
- actual.stderr: 0 bytes (ASCII); SHA-256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855

old-to-candidate.diff is the actual read-only unified comparison of original installed resolver and fixed candidate. To inspect/reproduce separately, use the verified ordinary installed post3 runtime in a new directory with the source files, test script, protocol, catalog, and known fixed historical public reference copies. The test performs real CLI calls; the archive itself contains no databases or private paths and no test was rerun during archival.
