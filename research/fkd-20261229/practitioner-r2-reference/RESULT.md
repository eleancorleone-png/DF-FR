# FKD 实务种子 R2：固定历史跨域研究及失败归因
Owner 14:32 全球交易实践补充授权后，实际原作者 [Connors 2007](https://tradingmarkets.com/recent/the_improved_r2_strategy_84_correct_with_just_6_rules_-674361) R2 收盘均线域、三日 RSI2 连降、跌回阈值和退出阈值，非作者原资产、入场成交或成本原版复现。选择加密日参考价（非真实交易/点时成交），检验独立结构迁移。公开种子来源归档 [2b423449](https://github.com/eleancorleone-png/DF-FR/blob/2b423449310c80bebbba9544fc7c36052653c29c/research/fkd-20261229/practitioner-open-seeds.md)。原机旧 Coin Metrics 固定 [f1a36afb](https://github.com/coinmetrics/data/tree/f1a36afb962731c387bb03982758ab0103063da5) 历史 BTC/ETH 2017–2025 source exact，归属 Coin Metrics Inc. CC BY-NC4.0 私有非商科研、[PriceUSD 定义](https://coverage.coinmetrics.io/asset-metrics/PriceUSD)，历史首次可得性 UNKNOWN。未重新 GET、未读2026或冻结样本、无 raw 分发。2017指标暖机，固定DEV2018–22、OBS2023–25，均为已暴露历史，不是正式独立OOS。

固定原协议和独立控制 bacbca47297b09994729cd270b3f9fe9ad9fdb0b；Wilder RSI2、SMA200，参考价日期 t−2 决定 t 日前一参考点到本参考点的收益代理，禁止同已知收盘买入。独立冷核源身份/时钟/规则，初期合成已修整数零导致 type error。预首跑仅把旧reader异常映射安全 HOLD code，经济代码完全不变，新的错误控制1通过，固定 baf4a66c6e13780e6679ecbdde52517442f83338。每期现金起、期末清仓；0/25bp 按完整 L1 目标变动扣假设 log fee，5固定臂 R2, R2_NO_TREND, SMA200_GATE, HOLD, CASH；HMA 旧log参考代理复用，不是可成交资金净值。未选择赢家。实际 DEV 1826日，2×5×2，独立219项聚合身份/算术核验，原回执固定 [01563ad](https://github.com/eleancorleone-png/DF-FR/blob/01563ad763199e2ab47ead788bc812e27dc4a61c/research/fkd-20261229/practitioner-r2-reference/dev-aggregate.json) 与实际SHA8cb8cf1788425ff2262fca939ee40b855f2a437237dd19a15cd0c2ad9b2197d2锁定；另独立进程一次OBS 1096日，回执 SHA4b2c7634ef95bde135fd98a74c049f7198578f06c9b03ca63405ff14c5dd0820 固定 [d4aea4d](https://github.com/eleancorleone-png/DF-FR/blob/d4aea4ddc1456cb93957651d475e8a4914003d4d/research/fkd-20261229/practitioner-r2-reference/obs-aggregate.json)。全路径标签，未重跑主评分。独立实际 OBS 从原始私有源 Decimal80 重建 RSI/SMA/时钟/收益、用独立复利DD计算、交易/换手，228项核验，最大差1.24e−14，未调用原主程序。

## 经济结果（区间总参考 log 收益，非年化）
|资产/区段|R2毛→25bp净|无趋势R2毛→净|仅SMA门槛毛→净|HOLD毛→净|
|---|---:|---:|---:|---:|
|BTC DEV|−.384110→−.544110|−1.150073→−1.585073|.921090→.841090|.171394→.166394|
|ETH DEV|−.547023→−.742023|−1.993720→−2.433720|1.475810→1.400810|.476485→.471485|
|BTC OBS|.517615→.292615|.765913→.455913|.866938→.781938|1.667006→1.662006|
|ETH OBS|.488582→.313582|.525343→.235343|.698147→.643147|.909508→.904508|

人工现金所有均0。OBS R2 比单纯 SMA gate 净 log 低 .489323(BTC)/.329566(ETH)，0bp毛差仍为负 .349323/.209566；假设费用扩大差距但非唯一原因。比无趋势R2 BTC净−.163298、ETH净+.078239；ETH零费差−.036761，减少换手在该费用假设下抵消毛差，方向/阶段依赖。R2实际持仓日 BTC270/1096、ETH199/1096；OBS25bp DD约26%/20.5%，SMA gate36.6%/45.8%，HOLD32.1%/63.9%；低敞口与较低风险及绝对收益并存（未匹配风险，不称风险调整优越）。外层L1 R2 90/70、无趋势124/116、趋势34/22；平均持仓6/5.69日。DEV两资产R2毛净均负，OBS正但弱于简单趋势控制；变化是历史条件关联，不证明原市场失效或评价器错误。

## 失败归因与可复用知识
固定机制完整运行且所有比较臂有结果，能排除当前实验缺失标签导致的不可比较，但不证明动态生成器或实际评价器一般能力。原策略的额外短期回撤触发相较仅长期趋势，未改善该参考市场固定区间的绝对 log payoff，且差在费前已存在；外层交易成本是有证据的增量侵蚀，不能当唯一根因。风险降低与投资收益损失同时出现，尚缺匹配风险/时间暴露的独立比较，不能把绝对收益差作纯 alpha。BTC与ETH相关、同历史市场，非两个真正独立前瞻样本。原SPX市场、原收盘成交、日内报价、实际费用/滑点、真实资金均未验证。保留长期趋势域、短窗RSI反转及风险暴露差作为知识种子，不机械推广、反向选胜或永久排除。此研究是独立隔离路径（用旧经济代理，不宣称R5月Worker支持日频），后续如有真实边际价值再复用通用日信号入口。正式资格 NOT_EVALUATED；独立金融证据 NOT_ESTABLISHED；A/B/C冻结及运行安排不变。
