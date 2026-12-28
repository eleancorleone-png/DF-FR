# HMA01–04/08 初始实际审查及 HMA06 分离算术
Owner 2026-12-28 10:08+08 正式授权。HMA为SD-RCA/EBR横向，不新PRD、不扩大真实权限、不阻断A/B、不重复主实验。继承 [SD-RCA综合](https://github.com/eleancorleone-png/DF-FR/blob/820f37bd8622180208a82ab50a075e1786a9a935/research/sd-rca-20261228/SD-RCA-COMPREHENSIVE-FINDINGS.md)、[EBR00冷核](https://github.com/eleancorleone-png/DF-FR/blob/27fc2add4e04f1173b0ab0b126882bf859fe87d3/research/ebr-20261228/EBR00-INDEPENDENT-COLD-REVIEW.md)、[EBR03真实历史联合基准](https://github.com/eleancorleone-png/DF-FR/blob/21ac24f483d8fec2f52ec8ff28f59a421cc40258/research/ebr-20261228/ebr03-fama-french-vintage/RESULT.md)与[独立3810项冷核](https://github.com/eleancorleone-png/DF-FR/blob/39e79e98f1423d332699a77d2fdbee8295b22eec/research/ebr-20261228/ebr03-fama-french-vintage/INDEPENDENT-COLD-REVIEW.md)。
## 1. 实际产品时间尺度与代码
现行 V0.9 blob3731d53c… L158偏好中低频、L331推荐中长期趋势，L209–211 M0最低1分钟允许分钟/小时/日及更长，禁止将缩短决策当优势，信号与细粒度执行/风险事件分离；V0.8 blob17204c98… M0 L81–83同口径。推荐研究尺度不是要求所有策略持仓数周；也不是1m即可代表中长线。
实际 [0.5.14固定源码](https://github.com/eleancorleone-png/DF-FR/tree/0750f7c824ca52db31472ef0c85a44385f726d96/research/parallel-20261227/ura35-reference-compatibility/recovered-0.5.14-source/src/df_fr_runtime)：
- typed_rank_contract.py blob8a69d9435b9cca313da8124d1bfcb6f7fc5001e8 L93–99、107–127：固定120bar、一bar 60,000ms人工标签、O=prevC、价900–1100、vol3125，5bar warmup；body=delta1，仅delta5另独立简单价差，AST/ID decision_ms=60000。
- typed_rank_generator blob6566da73b3bbc6767d3582031bdfad538faeac67：复杂度与true count；compute blobeb9e28947632ba9d84b31503c18db01a37286c65 L30–35当前bar signal/current mark；fast blob e46b46c4ceb2c8fe8533b8f1718dd86f25196ac4 L7,22–33,44–55固定人工1m、初始cash100000、深度2、价差±.05、.1%费、不刷新各边各价剩余深度；flat↔long，没有独立持仓期限、重评节奏、资金费率、实际会话/流动性恢复。native legacy/fr032_native.py blob6a86b2648ccb1b4ce0faba840a47bee39e1a8849 人工1m闭合+1ms quote及IOC，spot cash；精验一致仅证明相同经济内核。
- post3 e40f62703ad7a354598745af6107b5003e24897e 的实际9文件新增与post4读投影修订不改变以上策略核心。generic RunSpec timeframe 60..86400只是标签、strategy NOT_APPLICABLE、account zero，不是日/周生成实证。
- [E1](https://github.com/eleancorleone-png/DF-FR/tree/2ad40de3a90a6d532e1dad805edf23d28d629afd/research/parallel-20261227/sd-rca-e1-parent-objective)及[E2](https://github.com/eleancorleone-png/DF-FR/tree/418d03b80263b2f85fb54cd8a4b4b408f5f80ac5/research/parallel-20261227/sd-rca-e2-causal-mechanism-package) 120人工bar，E2 12bar-state块、5bar特征、1bar信号滞后。合成时钟虽然标60秒，**没有真实场所时间映射，不能接到真实市场持有期限或年化**，不能外推小时/周/月经济机制。
- 反例：旧实际 historical_fast_check.py blobf17dece9243ddf220683067f27723fbec54756df L66–79 有6小时趋势信号/按小时决策，分钟标价并独立270 funding；[matched fast receipt](https://github.com/eleancorleone-png/DF-FR/blob/e3f2f8a81adae4eb4a8749d716f9d26f72fa4651/research/stage-a-convergence-20261227/matched-fast-cold-warm-final-receipt.json) blob6998018… 129600分钟价格对+270 funding=129870事件，6次重复原面板1000工作负载，不是成交次数，更不是一般多周期生成器。说明分离时钟已有工程资产可以复用，不是所有DF-FR只研究1分钟。
结论：**生成与部分验证体系明显偏短人工时间尺度，与产品长期方向有落差，但非违反原PRD；不能据此证明所有中低频机制失效。** 还缺真实经济机制、持仓政策与数据观察时钟的共同契约。
## 2. 既有原始记录只读统计（未主实验重跑）
独立席实际读取 E1 固定2a28b84… 三个公开世界包22 parts共11,140,041B解压、E2固定93a37994… 3个世界69 parts公开包；当前独立读取长度与实际字段，原SD-RCA冷席已做全SHA，本轮不新增宣称全部byte hash。各条人工ledger每正fill=2000 lot，终仓{0,2000}；长现金逻辑闭合round trips=(fills−residual/2000)/2。每bar库存轨迹未保留，只可通过post-close exposure count扣期末右删失判断观察区间内暴露长度，不能重建逐笔分布。
|固定实验/同一臂人口|动作/正fill/零fill/部分|完整闭合/末仓路径|观测暴露人工bar间隔|费用/价差均bp每段|双边成交名义/初始现金累计|
|---|---|---|---|---|---|
|E1 trend 三臂同一32段|594/422/172/218|204/14|1723|2.63684/.131875|8.437894|
|E1 reversal ACTIVITY/ECONOMIC 同32段|967/96/871/48|48/0|222；闭合均4.625人工bar间隔|.6/.03|1.92|
|E1 reversal RANDOM 32段|1083/108/975/54|54/0|236；闭合均4.37037人工bar间隔|.675/.03375|2.16|
|E1 null|现金|0|0|0|0|
|E2 ALIGNED G1E0=G1E1 64段|217/125/92/64|61/3|316|.390672/.019531|2.500303|
|E2 ALIGNED visible oracle 64段|2949/1519/1430/773|746/27|3606|4.74754/.237344|30.384267|
|E2 ALIGNED latent oracle 64段|2403/1138/1265/586|552/34|3611|3.55754/.177813|22.768254|
|E2 WRONG G1同两排名|72/36/36/18|18/0|109；闭合均6.05556人工bar|.11247/.005625|非本表|
E1 static每世界32次单次入仓、32末仓、0闭合、3648观测间隔；E2 aligned static 64入、64终仓、0闭合、7232间隔、.200041bp费；现金/G0为0。E2 NULL四格现金，visible负控2646动作/1133正fill/1513零/573partial、560闭合13右删失，非真实市场。
费用与换手不能从动作数改造：固定F.step fee8=q×px, notional8=q×px×1000，双边成交名义/初始现金 = sum(fee8)×1000/10^13。partial表示请求未全填，非单位正fill小于2000lot。无真实成交时间、actual fill probability/逐交易持有分布、期末未平成本UNKNOWN。**人工不可补充深度会使反复访问相同价位产生零填充；既不等于真实中低频订单簿，也不能为得到正结果随意恢复流动性或减费。**
## 3. 真实历史开发与既有切换机制必须保留反例
- A 年度开发 [原fast failure](https://github.com/eleancorleone-png/DF-FR/blob/1b4f325027f42860216e52c81bb210ceac91bb21/research/l1-year-fast-screen-20261226/fast-screen-failure-summary.json)：1000点943路径，4914开发事件/候选，97低费正，903双费负，0高费正。既有[滞回](https://github.com/eleancorleone-png/DF-FR/blob/2c04d0a261201de7b90d0f817d2e7002a999662a/research/l1-year-fast-screen-20261226/hysteresis-development-summary.json) blob0e0aa633… 769/1000换手降低，23恶化，492高费收益改善，仍零双费过门；不能将0简单归机械频率或误淘汰；没有原实际成交/逐候选持仓分布。
- [X06g](https://github.com/eleancorleone-png/DF-FR/commit/5e592fee71f792f2adb129a1c173bb1e4c2a64f7) 2018–25已暴露2922参考日，双资产75/25或25/75。目标权重L1=261，扣每年边界入/出共16得245方向转换；253分段平均11.5494日标签（年界人为实施）。不是真实成交/闭合交易。25bp总假设费.6525 vs equal .04，八年均差有利但最终2023–25优势消失；不能说较长尺度一定正。
- [SR04 fixed](https://github.com/eleancorleone-png/DF-FR/commit/c7057eb111f65b75a5287db6e00d41c5256acd65) 原公开raw.csv blob79226d… 4928行、独立实际筛 test>=100 后3696行，gross−cost−net≤1e−7舍入。base hard净42.67/turn111.5/cost256.1/moves56.25，hyst净197.74/turn30.0333/cost61.6135/moves23.333；fast hard净−199.02，hyst−22.04，joint+17.09；高费hard−530.61、hyst+81.52、duration/joint现金0。192逻辑期，无真实时间映射；费用c v+impact v²，moves为目标变化日程不是真实交易；原逐期库存轨迹未保留。共享账户净调整的此前SR04→X06F目标G=N R=0反例不重做，保留机制和适用限定。
## 4. 成熟中低频外部机构证据（实际联网原研究调查；非机构私有数据）
- [AQR TSM 2012](https://www.aqr.com/Insights/Datasets/Time-Series-Momentum-Original-Paper-Data)作者1985–2009 58种期货/远期，12月信号、1月持有，作者报告正向及约一年后部分反转。不能与20日股票因子或120人工bar混同；不推断逐笔下单节奏。
- [Value and Momentum Everywhere 2013](https://doi.org/10.1111/jofi.12021)1972–2011八市场价值/动量、同风格跨市场相关，价值与动量负相关；多空指标非真实账户NAV。跨市场不是独立重复。
- [Man AHL Need for Speed](https://www.man.com/insights/need-for-speed-trend-following)1995–2022 50个传统流动市场，快慢相关.17，慢净Sharpe通常好、快危机响应较好但更高换手；作者成本模型假设5bn、事后风险缩放，不是实际成交流水。[Deep Dive](https://www.man.com/insights/deep-dive-trend-following) 2000–24快2–3月、中4月、慢6月持有示例，年成本快2%慢1%为作者假设，不能直接作为DF-FR手续费。
- [AQR Trading Costs](https://www.aqr.com/insights/research/working-paper/trading-costs)1998–2016机构1.7T美元、21股市、9543股票；公开作者表I母单预期执行跨度均2.7日、中位1.7，平均报价spread21.33bp。不把跨日执行等同由信号产生的持仓期限、报价等同actual execution；[旧研究](https://www.aqr.com/Insights/Research/Working-Paper/Trading-Costs-of-Asset-Pricing-Anomalies)报告价值/规模/动量可覆盖估计成本、短期反转不支持，[执行报告](https://www.aqr.com/Insights/Research/White-Papers/Transactions-Costs-Practical-Application)指出不能忽略未成交机会成本。机构真实私库不可访问，数字不能搬入币安/Hyperliquid。
- [WorldQuant 101 Alphas](https://arxiv.org/abs/1601.00991)2010–2013 1006日，多为日价量、平均0.6–6.4天是1/daily turnover近似，不是真实持仓或成交频率；作者原始数据私有。无机构私有策略推测。
- EBR03本团队实际一次许可学术统计、旧版Fama-French 1177月/固定733月，冷核3810零差。价值HML前段+42.69bp/月，后段2009–2024.07 −11.70bp，固定等权+35.15→−5.19bp，即使假设成本为0也可能缺少长期稳定优势，+25/50bp扣减仅敏感性，不是换手、真实成本。与人工记录相互限定，不单一归因。
## 5. HMA06 初步数学分离（不重复FSR04/AE既有生命周期实验）
继承 [FSR04 alpha lifetime](https://github.com/eleancorleone-png/DF-FR/blob/d74640da878ee8c5fbf5d32fa0f79d5703704450/research/df-fr-fsr04-alpha-lifetime-20261226.md) blob b61968… 的日历优势衰减/监测；本节不同：在单一头寸进入后，假设每个抽象周期新增毛alpha a*rho^t、0<rho≤1，固定完整进出总摩擦c≥0，h为持有长度，机会立即独立刷新且无其他风险/资本约束。G(h)=Σ(t=0..h−1)a*rho^t，单位时间净J(h)=(G(h)−c)/h。J(h+1)−J(h)=[h*a*rho^h−G(h)+c]/[h(h+1)]；分子T(h+1)−T(h)=(h+1)*a*rho^h*(rho−1)≤0。当rho<1且c<a/(1−rho)，由单调交叉确定最早最优h（可能h=1或相邻tie）；c≥该总优势则任何有限h均不正，现金占优。rho=1且c>0时无有限内部最优，额外风险约束/机会到达时间必须另行引入。这不是实际最优持有/参数推荐。信号日历半衰期不是进入后收益实现周期；理想机会独立刷新不成立时结论不可外推。
实际[可复核精确算术](./horizon-arithmetic.py) Fraction 5场景×199步×2同一恒等式=1990检查零差：a=8,c=10，rho=.5最优3个抽象时段净1.333，rho=.9最优6净4.581；c=16/rho=.5任何有限h亏或趋零；a=.5/rho=.9,c=10累计优势仅5，现金占优；rho=1到200上界仍递增，不冒充最优200。没有模拟市场或新预测。未来真实信号需基于可得时点、事先固定不同尺度与组内相同经济成本，未做真实持仓期实验。
## 6. 根因层次和最小下一步
HMA01/02源审查、03/04已有记录只读统计、08原文调查及06数学分离初步完成；05复用SR04并保留目标归因局限，07长期统计尚需真实可测窗口，09/10未完成。多个解释同时可成立：真实机制强度不足；短人工时钟表达不足；高换手/非补充深度与人工费用受限；可得状态/风险与样本功效；不能指认整个行业无策略优势。
无需新引擎：复用既有TaskStore、快筛、native账本和历史多时钟，候选身份研究profile绑定 观测可得时间、lookback时长、决策cadence、收益预测/实现跨度、持仓规则、标记/成本事件cadence，区分目标变化/成交/资金换手。通过一次同机制同预算、固定经济频率/持仓/执行分解的独立研究验证后才纳入正式运行；不能仅改时间标签或缩放人工价格费用。优先 EBR03/12真实长期机制或确证合法历史源，后续进行同机制日/周/月不同决策更新的比较；现无足够合法、具备原始时序/成本的真实开发完整数据，不构造虚假OHLC、日/月回报不能伪造分钟执行，EBR03即聚合研究不具备可得条件。EBR09 SEC旧入口及OSAP旧文件可达性局部HOLD，FF许可学术汇总，不把研究结论送真实执行。不修改正式标准或扩大搜寻范围，保留所有负结果。
