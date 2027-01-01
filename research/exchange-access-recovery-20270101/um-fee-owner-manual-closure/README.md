# USD-M fee read-only access closure and manual fee provenance

2027-01-01, UTC+08:00. Owner-declared evidence, not an independent exchange response or full support transcript.

The owner reports Binance support confirmed that the current HMAC Enable Futures permission combines private futures account reading and order placement, and is not independently divisible into read-only and trading permissions. IP restrictions limit access origin, not the permission scope. The project will not enable this permission for fee research or repeat private commission calls. Two independently cold-verified one-shot rejections are preserved at R2r1 and R3; HTTP 401 / -2015 is the documented combined authentication/permission rejection, not proof of a single cause independently of the owner report.

Owner manually verified Regular User fee schedule on https://www.binance.com/en/fee/trading :
- USDT and USDC/USD1 standard futures: Maker 0.0002, Taker 0.0005 (fraction of executed notional, per fill).
- Owner reports a currently displayed USDC/USD1 promotion: Maker 0, Taker 0.0004. Promotion validity, product eligibility and dates are independently unverified; exclude from standard fee defaults until verified.
- No BNB discount assumed. Do not infer actual execution maker/taker role, fees, account qualification or future availability from this declaration.

Treat standard values as Owner-attested reference inputs with provenance and observation time. Store actual rule and economics locally; preserve source identifiers, currentness/validity uncertainty. Separate actual traded notional, partial fills, leverage, bid/ask spread, slippage, funding, market impact; do not double-charge cash weight or treat a promotion as permanent. Prior experimental ledgers unchanged. Independent future shadow comparison required. No actual orders, API permissions changes, or real funds.

Existing fixed rejection archives: dce1649015ca06529c27f6ebe8a796a703320b67; aa8eaf3453d94162e653458679c9882616739f9a. Full support transcript not supplied in this conversation; do not represent this summary as verbatim support.
