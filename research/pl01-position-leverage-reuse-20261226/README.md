# PL01 — Position and leverage simulation reuse (2026-12-26)
Status: scoped source review + synthetic arithmetic executed; native runtime HOLD. Independent research, not PRD or acceptance gate. No live trading.
## Evidence
- Upstream immutable release v2.0.0rc11 (94490f6), https://github.com/nautechsystems/nautilus_trader/releases/tag/v2.0.0rc11
- Fixed tag crates/model/src/accounts/margin.rs blob 14d01c13e881872bfad25848adf3b7755cc6f277: try_set_leverage checks positive and inserts override only; does not itself recompute reserves. Default account leverage 1.
- Fixed tag crates/backtest/src/exchange.rs blob ae38046dd707c72c596bc3c4cc3b9074629ff623: omitted venue margin leverage defaults to 10, cash 1; initialization applies overrides and margin model; process_liquidations checks settlement-currency maintenance breach. Not exchange-specific liquidation equivalence.
- Fixed tag docs/concepts/accounting.md blob 5d6149d51b1dc6ed82638348570329064a85bbf8: standard vs leveraged margin model, Python setters documented; generic leveraged maintenance divides by leverage, not necessarily venue semantics.
- DF-FR https://github.com/eleancorleone-png/DF-FR/blob/11b821b2139d4804aa3c95783233a2a90b2f9d65/research/l1-crypto-hft-hl-open-sample-20261226/week-price-stress-native.py : existing native static book + independent cash/position ledger; target based on initial capital, long-only assertion, 90% equity cap, not full derivatives margin account. Preserve as scoped oracle.
## Executed synthetic test
Python 3.13.5; import unavailable; pip install --pre nautilus_trader==2.0.0rc11 --retries 0 --timeout 5 returned no matching distribution. No native runtime claims.
Executed 240 combinations using Python Fraction and Decimal:
```python
from fractions import Fraction as F
from decimal import Decimal as D
n=0
for q in [-4,-1,0,1,4]:
 for p in [80,100,120]:
  for l in [1,2,5,10]:
   for new in [1,2,5,10]:
    N=abs(q)*p; E=1000+q*(p-100); mm=F(N,100)
    assert F(N,new)==F(N,l)*F(l,new)
    assert E==1000+q*(p-100) and mm==F(N,100)
    assert (F(N,new)<=E)==(N<=E*new)
    assert D(N)/D(new)==D(str(float(F(N,new))))
    n+=1
print(n)
```
Actual output 240. Simplified single linear position, no fees/open orders/other collateral; some assertions are algebraic identities, not independent engine validation. At q=10,p=100,E=1000, leverage 5->1 changes IM 200->1000, MM=10 and exposure 1x unchanged. At N=2000,E=500, 5->2 changes IM 400->1000; reject under simplified collateral constraint. At N=2000, hypothetical 1% maintenance, generic leverage-divided MM at 5x =4 vs venue-style 20. These are synthetic assumptions, not historical venue tiers.
## Integration recommendation
Reuse native position, account, order/fill, fee and margin abstractions after fixed-version runtime verification. Explicit default leverage; distinguish configured leverage event from target quantity order; validate venue tiers and available collateral, recompute reservations atomically, preserve old state on rejection; record leverage event separately from fill, no invented PnL. Use venue-specific margin/mark/fee schedules with time provenance; unknown historical rules remain unknown. Existing ledger independent comparator, not duplicate main engine. Native liquidation needs venue-specific price source, tier and cross/isolated verification. Test actual open-position leverage change, insufficient collateral rejection, short/long, partial fills, funding, restart and native-vs-oracle parity on Dot's already installed environment. No new governance, no change PRD, no interruption or real orders.
