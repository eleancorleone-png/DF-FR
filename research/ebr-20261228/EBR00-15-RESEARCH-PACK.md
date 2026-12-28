# DF-FR EBR00–EBR15 | 外部成熟金融科研体系对标与复现
日期：2026-12-28。状态：待 Owner 启动；本文件为研究任务包，不是实验成果。SD-RCA 完成后启动，不自动启动 Stage C。
## 目标
解释外部成熟研究为何成功，量化 DF-FR 实际能力差距，复现后吸收有增量价值的方法。区分预测、净经济收益、模拟真实性与工程效率；论文回测不等于实盘盈利。
## 研究目录
|编号|方向|候选对标|核心实验|
|---|---|---|---|
|EBR00|历史科研覆盖与认知盲区 RCA|早期 PRD、外部调查、选型、源码、URA、独立复审记录|逐项追溯未发现/未深入/未采用/未转化/合理排除；证据不足标未知；检验需求驱动搜索、确认偏差、路径依赖与复审共同盲区；提取 DistillFlow 可复用教训|
|EBR01|自动 Alpha 发现|AlphaGen、AlphaForge、gplearn、DSO|原版生成奖励与 DF-FR 旧适应度、经济适应度、组合反馈等预算对照|
|EBR02|量化科研全流程|Qlib、LEAN、Zipline|数据、因子、训练、组合、回测及实验管理端到端复现|
|EBR03|真实经济机制|101 Formulaic Alphas、Open Source Asset Pricing、Global Factor Data、Fama–French|复现公开因子，测已知、弱及失效优势发现能力|
|EBR04|知识驱动生成|HARLA、RD-Agent、AlphaGPT|知识初始化与持续反馈对照，量化 URA 实际增量|
|EBR05|市场状态识别|Hamilton、HMM、BOCPD、GARCH|事前状态识别、延迟、误判、经济贡献|
|EBR06|动态匹配与组合|AlphaForge、Dynamic Model Averaging、Contextual Bandits、Online Portfolio Selection|动态选择及连续权重与静态、单策略、简单规则比较，扣除切换成本|
|EBR07|种群进化|DEAP、PySR、MAP-Elites、pyribs、Nevergrad|结构多样性、生态位、搜索效率及简单搜索对照|
|EBR08|市场模拟真实性|ABIDES、JAX-LOB、Santa Fe Artificial Stock Market|订单流、流动性、冲击、内生机制及真实市场标定与迁移|
|EBR09|交易成本|Almgren–Chriss、AQR 成本实证、NautilusTrader|手续费、滑点、冲击、资金费率、换手、容量及优势生存边界|
|EBR10|强化学习|FinRL、FinRL-Meta、Stable-Baselines3|奖励、风险、泛化及样本效率，与规则及进化基线比较|
|EBR11|统计功效|PBO、Deflated Sharpe Ratio、White Reality Check、Hansen SPA、Harvey–Liu|已知优势注入、零优势负对照、盲测恢复、遗漏与虚假发现|
|EBR12|跨市场泛化|Global Factor Premiums、Time Series Momentum、Value and Momentum Everywhere、国际因子复现|跨资产、周期、频率、成本迁移及市场覆盖增量|
|EBR13|非平稳在线学习|River、ADWIN、Page-Hinkley、Concept Drift|自适应遗忘、休眠复苏、永久漂移及简单基线|
|EBR14|自主科研效率|RD-Agent、FunSearch、AutoML、Optuna|假设生成、实验选择、失败复用、单位算力时间成本产出；保持零 LLM 核心运行方向|
|EBR15|综合收敛|全部外部基线与实际 DF-FR|能力差距矩阵、复用/替换/保留决策、高价值工程集成、回归与独立复审|
## 入口参考（候选，启动后逐项核验版本、论文、许可证和数据）
- AlphaGen/HARLA: https://github.com/ICT-FinD-Lab/alphagen ; https://arxiv.org/abs/2306.12964
- AlphaForge: https://github.com/dulyhao/alphaforge
- Qlib: https://github.com/microsoft/qlib
- LEAN: https://github.com/QuantConnect/Lean
- 101 Alphas: https://arxiv.org/abs/1601.00991
- International factor replication: https://www.nber.org/papers/w28432
- ABIDES: https://arxiv.org/abs/1904.12066
- FinRL: https://arxiv.org/abs/2111.09395
## 执行方法
继承 URA 最新增量、R/FSR/ER/BSR/S2/SR/AE/X、SD-RCA 原始证据及最新 Stage A/B 实现和 PRD。先实际联网调查原始文献、数据、源码、实验协议，去重既有工作。优先运行固定版本原版；区分原版、部分、机制复现和独立重实现。统一数据切分、成本、搜索预算及种子，保留独立样本、负对照、失败记录、资源消耗和不确定性；不以报告能力替代运行能力。比较净经济价值、预测、发现率、遗漏/虚假发现、条件识别、泛化、结构多样性、互补性及恢复能力。无法取得数据或环境则明确阻塞，不虚报。
EBR00 优先；其后建议 01/03/06/09/11，04/05/07/08/12，02/10/13/14，最后15。顺序非强制，可按 SD-RCA 证据并行、合并、补充或缩减。对已证实且授权范围内的高价值方法实际集成与复测。
## 交付与边界
每轮归档固定源码/文献、原始实验及程序、失败记录、量化差距、工程转化与局限，GitHub 固定提交回读，URA 增量更新。EBR00 另交历史覆盖矩阵及可复用科研方法改进。不修改 PRD、不接触 Stage A 冻结样本、不降低正式资格、不真实交易、不阻塞 Stage B 或已授权研发；新增费用和越权操作请示 Owner。不增加无必要治理。此包仅为待启动研究计划，所有外部候选和差距均须实际核验。
