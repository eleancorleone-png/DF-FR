# Reproducibility manifest — current-state routing R1 and state-expression mutation R2
Scope: synthetic fixed daily SPOT base-quantity fixtures only, no forecasting, native Worker, actual market, financial qualification, or real orders. The host was ordinary read-only cloud CPython 3.12.16, NumPy 2.3.5, pandas 2.2.3; exact pinned UTF-8 source strings passed by stdin, no files written, external dependency installation or access to real/frozen data.

## Exact dependency pins
Repository **eleancorleone-png/DF-FR**, ref **ba4eebe151e9e0cd80ccada07270342d85e67e5e**:
- `research/knowledge-autotransfer-20261230/indicator-bank/r3/adapter.py`, git blob c0665e415b8e43e39256befc5a42021e200c9117, source SHA256 7062a4309f7d3982e1879659e08fc2bf684a579d5b312af1bf65b55727571e76. Supply module object `r3`.
- `research/knowledge-autotransfer-20261230/indicator-bank/source/ta-source-descriptors-provider.json`, git blob c860cc12c6fae799d59fb98c3ecbcf8417342dea, raw SHA256 01f9beb66b704df9dd11f27ba13581be4d85367d5111f41534a3c001d93cad81. Supply raw string `desc` (not reserialized).
Repository **eleancorleone-png/DF-FR**, ref **e4b2b5b3512ae13e6630db03db212f9abdb5c875**, exact source map key/path/git blob:
| key | path | git blob |
|---|---|---|
|ast|`research/df-fr-r31-e01-20261226/bounded_ast.py`|cf731a1518bec7b00236562b2bbc4bb14fb03f0e|
|daily|`research/stage-b-shadow-20261229/mature-daily-prototypes/daily_signal.py`|82d40d97aebe82604342f9c6fdc077ad24d80047|
|rsi|`research/fkd-20261229/practitioner-r2-reference/r2-r2.py`|602042962fc9745f3aa2606c70675baf51335856|
|economic|`research/ebr-r-20261228/faber-industry10-rotation/worker-transfer-2020-24/pre-score/src/df_fr_runtime/faber_kernel.py`|b814a8eb4b3d44dd3f12fc86e7d1fbf591141140|
Repository **bukosabino/ta**, ref **a890410710a6e483c9ba08da7f3dd5089e4b9dff** (0.11.0):
| key | path | git blob |
|---|---|---|
|ta_utils|ta/utils.py|9f93bab0c7a39abe12e7e3d2ea1d92de5d5849bf|
|ta_trend|ta/trend.py|553afad82eb2f3456d6601f29b7033a7cad53e89|
|ta_momentum|ta/momentum.py|69a4cda7b478459f0eda8370ba398e04d73e1110|
|ta_volatility|ta/volatility.py|3bbf57e1e6cfde105f2c159e29c0e1819c149d9c|
|ta_volume|ta/volume.py|eabf4d253ca49555fbeaa480fa9345474c9edb41|
|ta_license|LICENSE|96fbf93fe23a71129c9b78befb8364ce125b3093|
The source strings retain exact original content. R3.load extracts only pinned selected pure source functions/definitions and verifies git blobs on every invocation; it also validates descriptor raw bytes. TA package not installed. Source code identity for R1 and R2 must be externally pinned; these are internal prototype helpers, not trusted external inputs or permissions.

## Invocation
Use exact archived R1 and R2 Python source strings. Verify the raw SHA256 of each local read-only source against the table below before executing. Load modules with standard Python import or the exact in-memory harness below. Source map has precisely ten keys above (4 DF-FR + 5 ta modules + license), values original UTF-8 strings; descriptor is separate.
```python
import types, hashlib, json
r3 = types.ModuleType("r3")
exec(r3_source, r3.__dict__)
r1 = types.ModuleType("r1")
exec(r1_source, r1.__dict__)
delta = types.ModuleType("delta")
exec(r2_source, delta.__dict__)
receipt1 = r1.run(r3, sources, desc)
receipt2 = delta.run_delta(r1, r3, sources, desc)
for receipt in (receipt1, receipt2):
    raw = json.dumps(receipt, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    print(hashlib.sha256(raw).hexdigest(), len(raw))
```
These are independently reproducible full canonical receipts, not private source-data hashes. To reproduce the concise console summaries, inspect `controls`, `runs` (R1), `lineage`, `events`, candidate-feedback counts (R2).
| implementation | raw source SHA256 | canonical receipt SHA256 | canonical bytes |
|---|---|---|---:|
|R1 current-state selector|ca48988f4add76a0a6e5320b52a43edc21a7dc60ded52e4cd5d1ebfe6be1d369|bf3f9bf55efb28183656bb962557dc333d6ee757ec40d55d5db7e03a505f6942|272621|
|R2 one-expression mutation delta|08145c5fc36c0d175fd925e87382ba3ce7baae535b6e795f3e4f73ea411f921d|bb3769599d86aaaf7e48fdbf47a4a74a74fa0d34e6c3c45b1d3d76a89ab19233|41448|
R1 exact negative/inconclusive synthetic economic outcome retained. R2 is a one-period-sibling structural/lineage proof, not a new economics comparison or advanced prediction. R1 self-rehashed descriptors are not external authority; actual run receives only R3 pinned catalog and bank. R2's nested snapshot helper receives only the freshly computed same-source catalog and bank. R1 estimated selection penalty is a documented half-L1 heuristic, not the true two-sleeve execution cost; realized synthetic R1 route and R2 candidate reference accounting uses the exact original Faber step. R2 child route is selection-only (cold start), no economic outcome claimed.
