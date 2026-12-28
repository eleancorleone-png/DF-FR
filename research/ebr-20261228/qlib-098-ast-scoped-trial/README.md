# Qlib v0.9.8 preliminary AST scope trial (research only)

- Fixed upstream: https://github.com/microsoft/qlib/tree/54355232463878d2eebb91fe0ee5fa7fa1f5976c (v0.9.8). MIT license and seven original source files are included unmodified under upstream/. Source Git blob SHA-1 and actual bytes/SHA-256 are in protocol.json and actual.json. These are source inspection materials; not an installed package.
- Original expression_parser.py is imported as an in-memory module from its exact bytes. The original normalizer depends on broader qlib.utils, so only the exact original source segments _field_tokens and parse_field (utils/__init__.py lines 280–332) and CONFIG_MIGRATION_GUIDE assignment (utils/mod.py lines 25–29) are compiled in isolated in-memory namespaces. All original files and MIT copyright/permission notice are preserved.
- Explicit dependency doubles provide a placeholder Expression and registry name lookup for only Feature, Ref, Mean, Std, Rank. No registered operator is evaluated; an unexpected invocation raises. Only the original parser's _validate (AST) and exact original normalization functions are exercised, not its full parse_expression evaluation path. This is NOT a full Qlib import, package/install validation, original operator/function computation, or security proof.
- Separate DF-FR experimental adapter propagates conservative min/max relative support over these limited forms, validates one synthetic availability point, and refuses future support in a feature. Future training labels are isolated; no use as a signal. A lower support bound of 0 in the label example includes the constant contribution conservatively. This is not a general causal resolver: no per-row historical availability, no data-provider, no real features, no IC, no returns. Unknown, late and inconsistent availability are rejected; unreviewed operators/periods/fields are rejected. Typed DF-FR production grammar and qualification are untouched.
- In the actual cloud host Qlib, redis, ruamel and setuptools_scm were absent; Python 3.12.16, NumPy and pandas available. No installs, no dataset, no market observations, no real or simulated order, no LLM calls. A pre-execution shell here-document launcher failed because temporary-file creation was denied by read-only filesystem (launcher_failure.json; Python main executions zero); the identical frozen script and protocol bytes ran once using python3 -B -c with in-memory input. 17/17 fixed checks passed. Exact actual stdout is actual.json. No repeat.
- Frozen trial.py SHA256 13e5c0199be13153cdad455ee639a9e19c1d74838d560070d75c56b504bc04ba, canonical compact sorted protocol.json SHA256 311b47b86244ecf66ae84eff325bad993aaab129c1b3633a65cec692ba7ba0cb, actual.json SHA256 1a6759cea78f864269ab67c67ab7161b04ea7e05ab0be9f9f66b410609c5929c. Main ran once; preserve both launcher and actual separately.
- To independently inspect/reproduce (not run during archival), load trial.py and protocol.json as UTF-8, read upstream files into a dict using the alias map below, verify frozen script/protocol hashes and all upstream Git blob SHA-1 values, then call trial.main(bundle, protocol). The trial expects a fresh process without installed Qlib; no data or package import is necessary. No source modification.

## Alias map

- expression_parser.py → upstream/qlib/data/expression_parser.py
- utils_init.py → upstream/qlib/utils/__init__.py
- mod.py → upstream/qlib/utils/mod.py
- LICENSE → upstream/LICENSE
- qlib_init.py → upstream/qlib/__init__.py
- base.py → upstream/qlib/data/base.py
- data_init.py → upstream/qlib/data/__init__.py

## Next decision

A full original Qlib numerical reproduction requires separately qualified v0.9.8 build/dependency environment and explicit lawful data or synthetic panel; do not treat registry doubles as a production substitute. The minimal evidence here motivates keeping a separate point-in-time feature/label guard if evaluating mature factor expressions in DF-FR. It does not show alpha, external profitability, formal qualification, or benefit from a broader grammar.
