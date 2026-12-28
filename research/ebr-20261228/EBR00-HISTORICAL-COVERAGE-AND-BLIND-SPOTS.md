# EBR00｜历史科研覆盖、外部方法与认知盲区独立审查
Owner 2026-12-28 09:59+08 正式授权；[固定研究包](https://github.com/eleancorleone-png/DF-FR/blob/d74640da878ee8c5fbf5d32fa0f79d5703704450/research/ebr-20261228/EBR00-15-RESEARCH-PACK.md)。本轮为历史证据审查与后续机制实验入口，不是新的盈利实验或验收。不改 PRD、A 冻结、B 独立验收、C 无资金边界。未读取封存市场样本、未下载新市场原始数据。
## 真实审查范围及结论
- 主控回读原固定 EBR 包、[SD-RCA 完整报告](https://github.com/eleancorleone-png/DF-FR/blob/820f37bd8622180208a82ab50a075e1786a9a935/research/sd-rca-20261228/SD-RCA-COMPREHENSIVE-FINDINGS.md)、[初审](https://github.com/eleancorleone-png/DF-FR/blob/f1a15f96d4400c21fb2c42865a045c650c48ea06/research/sd-rca-20261228/SD-RCA-EVIDENCE-BASELINE.md)、[URA155 固定manifest](https://github.com/eleancorleone-png/DF-FR/blob/25fa029a3b722b67e40af1418e133577f04bab28/research/ura-20261227/URA-LIVE-REFERENCE.json)（blob a05617b0797441de43f825c39a5bfd48c9b7a8b4）、R12、ER07、FSR03、R25及R01–46覆盖原文。继承 SD-RCA 两轮16,128提案、121,572独立精确核验、H7 153逐条映射、两个负结果增量；不重新计算。
- 两个相互独立的历史席分别实际读取固定128份历史研究正文及155资产（此前75个manifest/base/delta文件加本轮4增量文件）、69份R/PRD/选型/预审正文和20份FSR/ER正文（89份，0获取失败）；两集合重叠，**不能相加成217个独立文档**。原PRD v0.1–v0.9、R25、FR015/016/034冷核、S1/S2、Stage A/B审查与实际0.5.14/post3/4调用关系均有检索证据。不宣称所有历史原始二进制、所有外部论文逐篇全文、历史搜索日志或未归档会话已读；R36缺失、早期外部文献未逐篇复查限制继续保留。
- **最重要的共同发现：并非以前没有发现成熟金融科研，而是从已有外部发现、关键实验设计到实际复现、科研资产和运行能力之间出现断链。** 独立两席均定位 [R12 原文](https://github.com/eleancorleone-png/DF-FR/blob/e3f2f8a81adae4eb4a8749d716f9d26f72fa4651/research/df-fr-r12-symbolic-strategy-discovery-20261226.md) blob 7051d2ae2441c820aca1f555f7d50e431088772b，已经调查 AlphaGen、DEAP、gplearn、PySR、Operon、SRBench；明确FR015不是经济目标，已设计 E04同预算比较、E05 IC与净值、E06 AlphaGen-inspired边际贡献，原报告明示无安装、无全源码许可审计、无复现。URA基础索引保留原论文链接，但118源资产、证据矩阵及10实验组未出现 AlphaGen/gplearn/Qlib 具名对应，亦不能因此断言没有概念复用。SD-RCA E1/E2不是AlphaGen或公开金融因子复现。
- 既有独立审查正确发现过 FR015 的常真/常假与非利润目标（原FR015 blob 637dcb265aebef47f6544f32177e66dafd8eab90; FR016 eb7fa2cbb6d6bb3eaf4b6a98910de0bc90759475）；R25亦明确无金融收益和正式验收。旧[R01–46覆盖核](https://github.com/eleancorleone-png/DF-FR/blob/d74640da878ee8c5fbf5d32fa0f79d5703704450/research/df-fr-r01-r46-engineering-coverage-audit-20261226.md) blob 89bb293439929d8cea10ecfa3f023b29007aab84，22D/9I/15U，分母是方向不是产品能力或科学成功率。R12列D依FR015/016，仅证明限制性生成组件；R45/I4等同理。**共同覆盖范围缺口不是审查员未发现问题或故意确认偏差。** 无证据归责心理动机。
## 历史覆盖矩阵
分类：D已发现；S调查/理解；P明确计划未找到执行；E实际限定实验/工程；R有理由不作为生产依赖；U未定位或证据不足，不证明完全不存在。各列可同时成立。固定主线历史文件均以 d74640da878ee8c5fbf5d32fa0f79d5703704450 或此前明确固定提交读取；下表列关键blob/研究编号，非每篇历史全文重审。
|方向|已调查/已实现的反证|未闭合、取舍及下一步|
|---|---|---|
|01 Alpha discovery|R12 7051d2ae：AlphaGen、gplearn/PySR/Operon/DEAP；E04/E05/E06；FR015/016已实际限制GP，E1经济目标无增量。D/S/P/E|历史AlphaForge/HARLA原件精确词未定位于两席语料；SD-RCA实际调查AlphaForge。无原版池目标/股票数据复现，优先共同因子经济基准、边际贡献而非盲装RL。|
|02 全流程|R12 Qlib adapter；ER07 380d4a1bcf4bf8d500886442dd699683c565b3f4 官网及RD-Agent；R02 cf0bcb3f8744fc33b1af8f6f103d4d69395f9466 LEAN挑战者、永续默认资金费/全成交假设风险。D/S/P/R|Zipline在审查语料未定位，U。未找到Qlib/LEAN完整研究端到端比较。生产不替换理由合理，但不等于不需低成本科学对照。|
|03 公开经济机制|FSR03 7afb65a2e635ec36c52a91010fa61cea41d2fca0 引Fama-French 1993/Liu Tsyvinski Wu2022；E03未运行，已实测合成遗漏变量/选择偏差。ER02及FSR01原理。D/S/E/P|101 Formulaic Alphas、OSAP、Global Factor Data 在旧语料无精确命中；不能推断历史无人查过。未见固定公开因子可复制真实基准，首要解数据许可与交易口径。|
|04 知识驱动|ER07/RD-Agent，R31/FSR08/SR02、X06d及E2实测；H7原153 1/5/8/86/53。D/S/E/R|知识先验可能负迁移；未见通用机制生成桥，HARLA/AlphaGPT历史U；常驻LLM不采纳合理，隔离研究可另证。|
|05 市场状态|R08 95390f324622fa36d6fb934678eda9836b38c91f、FSR05、BSR01–03、R37 131650a9…、R41 23450fde… 调查HMM/BOCPD/ADWIN并人工误警/延迟反例。D/S/E|固定候选未证真实匹配净收益；研究事前状态延迟和经济贡献，不用事后平滑。|
|06 动态匹配/组合|R09 2c6b6f11…、R10全信息/partial feedback及切换成本，早期CORN；SR04–06、X06e/g真实暴露或人工限定对照。D/S/E|未见原AlphaForge/DMA完整真实比较，既有动态并非普胜；先锚定合法同经济机会，固定静态/动态现金与相同成本。|
|07 进化/QD|R13 473d7c10fcbd1cd52d1cdccd78ad468aa8e4d403、R40 442131a70bccd8c6447ccd5a09990fc171728cfd，90k玩具试验random也找到10/10 niche，保留容量confound；DEAP实际，pyribs延后。D/S/E/R|不把archive保留当机制发现，Nevergrad历史U；不重复X06/E1负结果，先用外部目标验证质量增量。|
|08 市场仿真|R05 c73b74457ddd3437c36d78bc7d516d8930a0c3ba ABIDES/DeepMarket/JAX-LOB；R28/35/36、ER08 Santa Fe；rc11真实源虚拟回放。D/S/E/R|未见native ABIDES/JAX-LOB校准运行，GPU/场所规则成本有合理限制；仅在内生冲击问题确有可校准事实时开展。|
|09 成本|R14 4448275b2ce2dba53747d53ee28b551aad8cf201 AQR实际费用文献；ER05 920763ee7f16ec59cd451963cb62ce917ac44c83 Almgren–Chriss；实际Nautilus虚拟成本、SD-RCA成本吞噬。D/S/E|真实成交与费用不可从代理重造；调查开放SEC汇总，不冒充策略实盘、AQR原私有数据。|
|10 RL|R12明确全RL仅在增量/许可成立后；ER07零LLM核心，FinRL/SB3历史精确词未定位。D/P/R/U|不等于否定RL；数据和复杂度理由 valid。待简单外部机制确立后同成本/训练预算比较，不优先。|
|11 统计功效|R19 b2bad113400bcf2d45f173a6efb780c380f48ea7 PBO/DSR/White RC/SPA，FSR03 t>3非普遍；S1 3ef324c…实际4000 toy families，S2 e40dc86…80尝试56唯一、financial p/N_eff UNKNOWN；SR01/SR07/X05有 power/选择反例。D/S/E|没有在合法真实外部机制完整基准测误淘汰和虚假发现；保留试验台账与依赖块，不用toy阈值替代资格。|
|12 跨市场|FSR08迁移2000 paired reps及错配；FSR01/03、X06g、X07a/b。D/S/E|Global Factor/TSM/VME原历史精确名未定位；不同资产样本高度相关，待可复现国际因子。|
|13 非平稳学习|R37/R41、BSR04 River ADWIN/PageHinkley调查；AE01适应性遗忘和永久漂移反例。D/S/E|无完整经济有效性/运行内集成，先重用负结果，不重复做相似IID漂移。|
|14 自主科研|R17 ff930866…、R33、R22 8b2318cd34d3211cc85ecbd6eae7dfa256779012；Optuna/ASHA/BoTorch、Temporal/Prefect/Dagster调查，SQLite TaskStore及SR07–10实测。D/S/E/R|任务状态机不等于自主科学发现；FunSearch/常驻模型体系U，避免为框架而框架。|
|15 收敛|R25 b240a6f1f7c11774993af4e758eff46c68e8177c、StageA/B审查/原有成熟引擎与受限实际0.5.14 post3。D/S/E|后续以真实外部同口径基准决定复用/替换，不把选型表或固定库依赖当金融科研完成。|
## 原因链与最小可复用改进
PRD v0.1–v0.9 的需求逐期增加了Owner arena、真实性、规模、尝试台账、资本容量、生成、时间边界、市场匹配及未来C。早期合成安全与账本工程优先是合理选择；v0.7已明确候选生成、机制验证、科研价值分别验收。R25以资格/绑定/模拟为优先并不错误。问题是延期的外部科研比较缺少主动回访；“原版框架不替换”被容易混同为“不需要对标”；归档索引不能保证实验计划变成计算。这是有文本和源证据的路径，但无法由归档因果识别需求驱动、确认偏差各自贡献，更不可推断人为动机。
不创建新治理系统。复用URA资产/证据增量、既有任务及实际运行日志：每个高价值外部候选的原始假设、原版数据/许可/版本/目标、已计划实验、实际消费版本、同口径结果及取舍理由可直接对应。保留已知负例与低成本独立挑战者；原版安装成功不是成果，原本不生产替换也允许隔离科学复现。**先寻找事前能观测、非冻结、合法且扣除成本可能存在的经济机制基准，再投入复杂搜索和排名。** 不以这个方法建议增加正式PRD门槛。
## 首要真实经济基准候选（官方元数据调查，不是数据下载或复现）
独立来源席实际调查：
- [OpenSourceAP 官方数据卡](https://huggingface.co/datasets/OpenSourceAP/CrossSection/blob/main/README.md) CC BY4.0，2021.03匹配发表205 predictor/114 placebo，2024.10修订AnnouncementReturn前视问题、此前2024.08数据到2023-12。月聚合收益是研究组合不是交易，原作者符号、权重、lag、观察数量及历史发布时间须区别；旧branch目录一次访问未能确认原文件，不绕过不重试该路由。仅可再独立核验其他官方明示历史发布候选；实际原文件hash、末期日期、可得时点待证。
- [Global Factor Data](https://jkpfactors.com/data) 作者数据CC BY-NC4.0，153特征/13主题/93国/4区域；[原论文复现仓库](https://github.com/bkelly-lab/ReplicationCrisis)，stock-level需WRDS订阅；旧版月聚合、USD与符号区分。非商业研究许可不是未来交易、再分发或第三方模型训练许可，保留研究隔离。具体旧文件metadata可得性待证。
- [Fama–French library](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/data_library.html) 学术式概要允许但数据再分发限制，2025 CIZ与FIZ复利差异；[AQR academic library](https://www.aqr.com/insights/datasets/an-academic-quality-data-library-for-practitioners) workbook内具体条款未验。二者不先取全部数据，不声称许可AI或未来执行；101 Alphas作者底层数据不是公开可用原交易证据。
- [SEC 2013 spreads/depth](https://www.sec.gov/data-research/sec-markets-data/spreads-depth-individual-security)，官方Spread ZIP元数据33.17MB每证券/交易日；[政府网站FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions) 官方内容复用说明，但MIDAS原交易所流专有；先查具体发布文件附带权利/字段/截止，限定私存聚合。报价/有效价差非自身可成交成本、不能与学术因子凭空匹配；[AQR实证](https://www.aqr.com/insights/research/working-paper/trading-costs) 原机构数据非开放。
- 最小数据契约：来源/许可/版本hash、包含日期与发布版本、可用时钟UNKNOWN不填、币种/百分比或小数、原组合方向/权重/成本、缺失、上下文数据访问范围。聚合因子只测评价/组合机制，不能复现逐股公式/真实成交；传统长短因子与当前长现金产品须区别，仅研究基准。共同日历、原符号和持有规则，禁止事后选赢家；统一假设成本仅敏感性及净值代理，现金/静态及对应原论文基线；块依赖及原安慰剂不是数学真null。旧已暴露数据非独立OOS。
## 后续路线
EBR00限定历史审查完成并等待独立固定回读；先做EBR03（合法显式旧快照，先固定可获得性和经济原理，再评分）与EBR01的原目标/当前引擎差别、EBR09政府聚合成本。基准可用时把EBR06/11并入同协议，不重复SD-RCA、AE/SR/X06已有近似人工试验。不能合法取得历史-仅源事实则标HOLD，不绕过。不强制安装每种候选。不修改PRD/正式资格/A独立冻结；独立定时预测继续。
