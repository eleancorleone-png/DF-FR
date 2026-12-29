# FKD｜支撑位、压力位事件的 ECB 外汇跨市场迁移

继承[BTC/ETH固定事件研究](https://github.com/eleancorleone-png/DF-FR/blob/66c876fd1babe82ba40fde448633a4fe22f83611/research/fkd-20261229/price-action-support-resistance/RESULT.md)，仅变更投资域和观察日历，不改变价格结构、五观察区间、延迟规则、成本、分类/筛选或事后调参。

## 来源、规则与实际证据
[ECB来源使用条件](https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html)允许注明出处使用统计信息及说明计算变换；[ECB参考汇率](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html)供信息参考，通常工作日约16:00 CET更新，不建议用于交易。来源是欧元对 GBP、JPY、USD 的外币单位/EUR，非现货成交、收益账本或利息差。ECB 原私有档在原机精确路径未找到，原HOLD保留；为不同资产类别新科研，合法只读一次同官方2017–22请求，非绕过既有拒绝，实际HTTP200，984088B SHA6ebf37467dd7c62846c361f7efbac7e0ca3d0b6afdf96fb42d59f1b47a0d801c 与历史固定原件逐字一致（新快照独立留证）。三币共1537实际观察日，4611行，币种单位及倍率0经独立核验，原始数据私有，不读取2026或以后冻样。 
[固定协议、代码和独立预审](https://github.com/eleancorleone-png/DF-FR/blob/16ce5c3257128b3664a890bb945df4e882c1540d/research/fkd-20261229/ecb-price-action-transfer/prelock.json)；[实际源回执](https://github.com/eleancorleone-png/DF-FR/blob/f9c37dff0f67558fde7a1acec2623ca3cb33c0ee/research/fkd-20261229/ecb-price-action-transfer/source-receipt.json)。固定过去20观察点高低，t−1严格越界、t确认STAY/FAIL，t+1→t+6五个参考收益区间，跨四组最早事件锁不重叠，2017暖机，2018–19 DEV，[一次DEV锁定](https://github.com/eleancorleone-png/DF-FR/blob/7167dbc332f37b10260a426ce78ae6204c58ad41/research/fkd-20261229/ecb-price-action-transfer/dev-aggregate.json)后2020–22 [一次OBS](https://github.com/eleancorleone-png/DF-FR/blob/37139f4c63dff473f59b5745461b83f7ffac98d5/research/fkd-20261229/ecb-price-action-transfer/obs-aggregate.json)。观察区间为7–12实际日，不把非工作日补价。356事件/1780资产×观察区间；[独立实际Decimal60](https://github.com/eleancorleone-png/DF-FR/blob/f4ab6e7485d15e10af3aece1be9901abea2fd509/research/fkd-20261229/ecb-price-action-transfer/independent-review.json) 182精确计数（其中38历日直方图计数）+168指标无超差，最大4.66548e−16。两阶段固定语义、无主程序重复、无新增原数据请求。

## 五观察期的条件均值（25bp每侧假设净log %，括号事件数）

|币种/EUR与时期|压力假突破|压力延续|支撑假跌破|支撑跌破延续|
|---|---:|---:|---:|---:|
|GBP DEV|-0.564 (8)|-0.815 (18)|-0.571 (4)|-0.513 (22)|
|JPY DEV|-1.233 (3)|-1.063 (13)|-0.688 (5)|-0.472 (22)|
|USD DEV|-1.128 (2)|-1.161 (10)|-0.787 (7)|-0.223 (19)|
|GBP OBS|-0.750 (11)|-0.309 (21)|-0.445 (16)|-0.418 (31)|
|JPY OBS|-0.719 (15)|-0.207 (28)|-0.678 (7)|-0.069 (20)|
|USD OBS|-0.445 (12)|-0.699 (25)|-1.097 (9)|-0.171 (28)|

- 压力位STAY优于FAIL在BTC/ETH历史4/4，而ECB只有3/6（JPY两期、GBP OBS）；GBP DEV与USD两期方向相反。ECB FAIL−STAY在0/25bp差值相同，不是费用造成排序反转。支撑FAIL−STAY在ECB六格均负，BTC/ETH早段为正而后段反转；不存在由这些样本支持的通用镜像规律。
- 0bp有9/24条件均值为正，25bp每侧（总0.5% log代理）时24/24为负，最大毛条件均值+0.4311%仍低于假设成本。实际FX成本可能明显不同，未匹配真实执行，不据此认定外汇方法全部无效。费用前部分方向差异已经存在。
- 各组小样本（最小2个事件），共EUR基准、波动和条件混杂，不是六个独立金融样本；未进行事前可得性复原、风险/市场条件匹配、统计显著性、真实执行、未暴露历史或前瞻。没有证明因果市场心理或订单聚集。

结论：条件价格结构可作为研究种子，但原BTC/ETH压力位相对排序未普遍迁移；“同一简单技术规律跨市场稳定有效”在当前测试范围不获支持。保留正负历史反例、后续新独立证据及适用域，不强制规则或对旧样本调参。不将模拟/事件均值冒充策略、正式资格NOT_EVALUATED。原PRD、A/B/C及冻结安排不变。
