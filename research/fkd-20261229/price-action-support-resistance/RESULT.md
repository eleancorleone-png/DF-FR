# FKD｜支撑位、压力位与真假突破：真实历史事件检验

Owner 14:58 扩展范围，继承 [Carol Osler 的外汇日内支撑阻力实证](https://www.newyorkfed.org/research/epr/00v06n2/0007osle.html) 和 [订单聚集机制研究](https://www.newyorkfed.org/research/staff_reports/sr125)。这里不是原论文复现：只有收盘参考序列，不观察真实委托、成交、主观心理、日内触碰或回踩。

## 固定规则与原始回执

[事前锁定](https://github.com/eleancorleone-png/DF-FR/blob/24af1069558a8b74c59a31b53e38fb4c3f0c5044/research/fkd-20261229/price-action-support-resistance/prelock.json)：既有合法 Coin Metrics Inc. CC BY-NC4.0 BTC/ETH [固定历史参考价](https://github.com/coinmetrics/data/tree/f1a36afb962731c387bb03982758ab0103063da5)，2017暖机，2018–22 DEV及2023–25 OBS。前20个完整收盘点的最高/最低为固定压力/支撑（确认日 t 前 t−21…t−2），t−1 严格越过原界，t 确认仍在界外或回到界内。五日结果为 log(P[t+6]/P[t+1])，延迟参考时钟；每资产每区段跨四组统一最早事件锁，间隔至少5日、收益区间不重叠。0/25bp 每一方向假设风险权重变动，事件长方向两次费用扣减。不是实际可成交价格、资金净值或短头寸利润。

实际一次 DEV，封存并回读 [795b9270](https://github.com/eleancorleone-png/DF-FR/blob/795b9270e369971c47f726355d2c46ac40aecbc7/research/fkd-20261229/price-action-support-resistance/dev-aggregate.json)，然后实际一次 OBS [c837c566](https://github.com/eleancorleone-png/DF-FR/blob/c837c5669af3f8463adb35f59c68ba6c21af3689/research/fkd-20261229/price-action-support-resistance/obs-aggregate.json)，不选择赢家、不延长窗口和调参。549个不重叠事件（2745资产×日参考收益区间；不同资产间可重叠，非549独立市场样本）。[独立Decimal60复算](https://github.com/eleancorleone-png/DF-FR/blob/27076c8f09e1e3dc6f266e3712da954905a4e106/research/fkd-20261229/price-action-support-resistance/independent-review.json) 96计数+112数学指标通过，最大误差1.11111e−15，源身份、区间及不重叠均核验。无新下载、不外传原始价格或事件日期，不读冻结样本。

## 实际五日参考事件均值（net log %, 两边各25bp；括号为事件数）

|资产/时期|压力假突破|压力突破延续|支撑假跌破|支撑跌破延续|
|---|---:|---:|---:|---:|
|BTC 2018–22|-1.366 (18)|+0.032 (71)|+2.144 (27)|-2.728 (52)|
|ETH 2018–22|+1.345 (22)|+2.190 (69)|+3.384 (22)|-5.532 (51)|
|BTC 2023–25|-1.384 (20)|+1.297 (45)|+0.129 (14)|+2.845 (33)|
|ETH 2023–25|-0.760 (14)|+0.762 (46)|+0.148 (17)|+0.804 (28)|

- 压力位：确认日在界外，两资产两时期条件均值均高于回到界内；后段 BTC 和 ETH 分别高 2.682 与 1.521 个 log 百分点。0bp与25bp差值相同，非费用人为造成排序。后段假突破组均值为负，延续组均正。BTC延续组后段42.2%为净亏损事件、ETH47.8%，不是必赢。
- 支撑位：DEV 回归界内均值优势 +4.873/+8.915 个 log 百分点，OBS 却变为 -2.716/-0.655。后段两组均值为正；不可将支撑与压力视为同一稳定镜像机制。不能按已知后段最优反向择臂。
- 这是同一固定先前越界事件定义下，不同确认类别的后续收益关联。没有对未突破日期做风险/市场条件匹配，事件组非随机，样本偏少且BTC/ETH相关，未给出验证期统计显著性或风险调整优势。历史区段已暴露、历史首次可得性不确定。没有证明精确阻力位置、市场情绪或订单聚集因果机制，没有实际交易/独立OOS、未进行正式策略资格判定。

## 知识转化和失败归因

保留“先前固定价格水平越界后，确认信息可能具有条件经济含义”作为可计算研究种子。这里压力延续的相对排序具有两段一致的历史描述性证据，支撑方向稳定性假设在样本内反例成立。按固定分面保留正负证据，下一步优先真正不同市场的固定定义迁移或新前瞻数据，不在旧窗口调参，不将条件均值当可执行策略/概率保证。数据和计算路径成立，尚欠风险匹配、独立金融验证、真实经济执行等证据。正式资格 NOT_EVALUATED，独立金融证据 NOT_ESTABLISHED，PRD与A/B/C边界不变。
