# Stage C stranded local artifact namespace — isolated mock correction

Independent synthetic CLI reproduction found that startup recovery ignored unknown/stranded provider artifact identities and incorrectly allowed reconciled/activation, no ledger effect or live dispatch. Corrected source identifies unknown, malformed, dangling/special/directory artifacts by namespace/name without reading or following their content; persistently quarantines, even removal does not clear hold; no dispatch/cancel/economic posting or account effects. Prior baseline lifecycle source pin 4a3f6bb8cb8741842b3524a3942408bfb9c43823964dbba46b5e621302dbf536, unchanged other nine Python sources from previous mock candidate; diffs lifecycle and controls only. Author25 previous +38 new=63, independent rerun63 and 36 independent focused synthetic checks. GO_SOURCE_ONLY_SYNTHETIC, not real execution or formal qualification; no service changes, actual credentials, account, data/network/order. Known already-sent artifact content contamination separate, no broader claims. Funding/actual venue and risk authority still UNKNOWN.

Exact fixed source pins:
- lifecycle.py: b7f98ae37ab253d1a9a6e7d427cc0b8f7424a0b8f80b396f708bf9d4f1b8c9c9
- controls.py: 7d115ebf292574c2f8336a743341388b846b983f6dafb9100dbda167da348de0
- independent_controls.py: 93cead295884da46d3b5a973ba572029d66609319aec259cf7e8f2b47b339787
