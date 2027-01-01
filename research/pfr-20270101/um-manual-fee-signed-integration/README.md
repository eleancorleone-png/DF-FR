# Owner-attested USD-M fee reference and signed virtual integration

Independent engineering scopes: manual fee GO_SYNTHETIC_MODEL_ONLY (50 controls independently rerun); joint signed integration GO_SYNTHETIC_ONLY (283 author checks; 13 independent delta checks).

Owner-attested regular fee reference (fixed declaration bb18690d18c6d4248dc8548d982f04e366f5fe23): USD-M USDT/USDC/USD1 standard maker .0002 and taker .0005 per executed notional. Account fee/currentness not API-confirmed. No BNB discount assumed. Official public announcements support conditional USDC and USD1 perpetual promotions, regular maker 0 and taker .0004 until further notice; not automatically applied and actual account/product qualification remains unknown:
- https://www.binance.com/en-NG/support/announcement/detail/03180947641b414ebcb9a6c407fe80e2
- https://www.binance.com/en-IN/support/announcement/detail/623b1a7037a0471c9be319738d479a6b

Bridge uses exact role and signed linear executed notional, per fill; opposite directions/reversals not netted, partial fills and confirmations do not double charge, no cash leg charge; no fee on no fill. Separate spread/slippage/impact/funding. No promotion outside explicit conditional scenario, no inferred currentness from self-hash or local model budget.

Integrated MARKET reference uses standard taker only, native R4r1 checkpoint unchanged. Eight synthetic intervals, 16 durable lock/settle rows; 125 synthetic charged steps checked exactly at abs(delta qty)*reference / 2000. Independently verified long/short/reversal/close, fee policy mismatch, expiry and promotion rejection, canonical fresh SQLite lock/settle, known risk isolation and unknown error propagation. Original source and experiments unchanged.

Actual product/fee/rule authority, tier/cum/IM/MM, funding assessment, fills, Worker deployment and finance evidence remain HOLD. No live account, orders, new market requests or actual economic values.

Fixed manual module d382d5a8daa7fa1eec737046af9b97ef29367cd19ea078f8cc694080c4a00093, controls 85c2b4fb5ee29648fb5f397b42482cd9c6a56c3639f203f36decef5f62e3e408. Joint engine e08b4ddb80e62dcd0637826f5f7f2465ac67611e1db86456010ee8067258e8d6, checkpoint 1a8a584333f3a9fae867ced4b3e243fe2af68d90f89d18a74757fe23f4df35b1, fixtures e1d4b99d72b7610e309c76408731292db9f45a1ba4aebe168626ab1ebb47d1f1, controls b11872bd5a1da864e004f9556242e653b825a44d5efd4c7f9178f81af77fad1a.
