# URA167 reference structural integrity and installed resolver compatibility

**STRUCTURAL_PASS / EXISTING_RUNTIME_HOLD.** This archive records an actual bounded read/copy on the existing ordinary research host. We used the previously validated installed 0.5.14.post3 resolver, not a reinstalled or modified runtime. The previous 153-asset reference remains intact. The latest exact 118+49 manifest is [d237a5dc…](https://github.com/eleancorleone-png/DF-FR/blob/d237a5dc8a918fa055b21c63b8f70dfa0df4e2cf/research/ura-20261227/URA-LIVE-REFERENCE.json). All five base hashes and all prior 35 manifest entries match exactly. See `source-pins.json` for 28 newly materialized Git blobs and pins, actual installed source identity and inspected compatibility condition.

## Actual structural result

A new private directory (0700) contains only a copied reference: 75 pre-existing referenced files (822,309 bytes) verified and copied, 28 new public referenced files verified against the fixed Git manifest, and the new exact manifest. Total 104 files, 926,043 bytes. The independent structure reader checked all 103 referenced file hashes, 167 canonical content hashes, unique IDs (118 base +49 incremental), the original 10 experiment groups X01–X10, all 14 new IDs and parent binding to a previously present asset. No executable strategy, permissions, or admission were created. This confirms reference integrity, **not consumption by the installed CLI**. `structural-receipt.json` records pre-CLI status NOT_RUN. No private host path or original data is archived.

## Actual compatibility result

One actual invocation on the new reference, with the old installed program (explicit manifest hash), was:

`df-fr ura-reference <isolated-reference> URA-R02-1 --manifest-sha256 b4e9dc87a2788ef003a315baaf06b222c2875b983d7d641be8869da07d27db30`

Exit 2, elapsed 0.1274 seconds, stdout empty. The exact path-free stderr is preserved as `cli.stderr`; its SHA and the actual execution receipt are byte-exact. Both the old manifest+75 references and new manifest+103 references were checked before and after this sole invocation; all unchanged. No repeated lookups of the 14 assets were performed after first rejection. No registry, worker/task, market data, orders, accounts, funds, new fees or formal qualification were touched.

Inspection of the existing installed source found that its 64-delta maximum accommodates 49, but its legacy binding guard requires each incremental `experiment_id` to be present in the original X01–X10 pool. The first incompatible delta is position 38 (EBR00); positions 38–49 contain 12 new EBR/HMA bindings absent from that old pool. The program correctly refused without returning a partial result. The new directory remains private and the original installed 153 reference/runtime are unchanged.

## Next dependency (not implemented here)

A narrow separately versioned read-only consumer needs an explicitly pinned research-only catalog for the new experiment identities and topologically validated parent-asset lineage, preserving the original 10 groups and old semantics. A matching hash is integrity, not authorization. Do not weaken the guard to accept arbitrary new labels or infer strategy qualification. Any new candidate must prove read access to old and newly bound assets with the old source unchanged. This archive contains no such compatibility implementation; existing runtime consumption is HOLD.

The two JSON execution receipts and stderr are original byte-exact path-free files re-read after the fact. The archival read script had one local syntax error before its corrected read-only extraction; it did not start or repeat the CLI experiment.
