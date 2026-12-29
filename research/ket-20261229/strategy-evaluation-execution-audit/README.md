# DF-FR KET04–06｜实际策略筛选、评价与资格判定核查
日期：2026-12-29。Owner 明确要求核查实际执行，不增新系列，不重复 RCA，不预设错误。本文件是**当前可核验执行清单及决策输入**，不构成现行 PRD/正式资格修改、不提供交易建议。不访问 A 冻结样本、不重跑市场实验或扩大费用/权限。本轮三席分别核真实源码、原机安装与已执行记录、独立复审；根席另核 PRD、正式状态与固定实际统计。

## 1. 直接回答
**没有一套已经完全运行、经真实金融证据支持的统一评价体系。** 现有代码存在数套不同作用域的评价：历史单市场固定规则筛选；短人工序列 typed GP 生成与开发/压力排名；成熟机制的封闭真实历史研究与独立前瞻；RKA/逻辑状态登记。它们不是一个统一生产资格链。
- 正式产品标准：风险、适用域和时点/数据/成本/容量资格优先；同源同风险预算与强基准比较；独立冻结验证、版本及有效期、撤销、证据审查；允许零冠军、多个互补策略和不交易。不存在所有市场/所有时段必须赚钱的统一数值要求。
- 实际普通 typed 生成器进化目标为**表达式节点数最小、True 信号数最大**（不是净收益，也不是实际交易笔数）；独立开发筛选才按净标记收益减最大回撤并要求两开发场景都正。这是限定诊断协议而非正式金融适用域资格。该设计确有目标与产品长期目标不一致的风险；尚无证据说明改变它一定创造改善。
- 真实旧历史固定快筛的零候选有直接经济原因：1000 点在较高假设费用下正收益为0，97点只有低费正、903双成本负。不是提名名额或回撤处罚造成0，也不是1000次独立样本外被证伪。
- 现行研究登记器明确不授予正向 ESA，隔离已验回执和版本不能拼接为完整在产生命周期。零正式资格除了未证真实经济优势，还包括**实际独立资格正向授予路径未建立/未验**，不应把工程或证据不足判为策略已失败。

## 2. 权威及真实运行边界
固定基线：main 2b5a359d7707a88000b7b6aad2b94549fc6d7a25；独立科研 bf3ac357ee3ecdd3e61b97039b59874b7ac229af；无资金C f4e1efaf27e4eb6a099b357bc56e8f19e52d2b27。以下源实际读取。
|层级|固定原件与结论|
|---|---|
|Stage A|[V0.9 PRD](https://github.com/eleancorleone-png/DF-FR/blob/2b5a359d7707a88000b7b6aad2b94549fc6d7a25/vision/prd/DF-FR-PRD-V0.9-BINANCE-FIRST-DYNAMIC-BASELINE.md) blob3731d53c93c252a5329caeb5957b39e2f02ccc20。L65–78 C资产证据/适用域；L113–117 E适用/风险/拒绝；L156、163、179–184、202、249、262、275、283、294–301；M0最短60s非活跃度下限；M12长期生成与进化；具体研究风险/费用阈值事前冻结，PRD不设通用盈利常数。|
|Stage B|[预备草案](https://github.com/eleancorleone-png/DF-FR/blob/2b5a359d7707a88000b7b6aad2b94549fc6d7a25/vision/prd/DF-FR-PRD-STAGE-B-PRELAUNCH-DRAFT-20261227.md) blobd02d9f47… L18–29 分离A快筛/精验、B真实行情虚拟匹配及固定/静态/动态/随机对比。旧W5/W6串行被[实际Owner独立启动解释](https://github.com/eleancorleone-png/DF-FR/blob/877d92709f58b265eb85b9eb032d3f0a163ee703/vision/side-tracks/DF-FR-STAGE-B-INDEPENDENT-CONVERGENCE-OWNER-20261228.md)纠正，不降低原门槛。B 正式NOT_RUN。|
|Stage C|[原 v0.3固定稿](https://github.com/eleancorleone-png/DF-FR/blob/1f5811b2b00e32203cc0f135c0a4220eb2809b45/stage-c/DF-FR-STAGE-C-PRD-REAL-EXECUTION-V0.3-DRAFT-20261227.md) blob30c42570… §2、§5、§6、§8，Owner后续正式确认产品基线：资格、工程、资金授权、实际经济证据分别；允许条件性及组合增量，不把固定全局收益、单一Sharpe或计数永久当目标。真实 C 未授权。|
|正式解释|[Owner批准全局审查第5章](https://github.com/eleancorleone-png/DF-FR/blob/2b5a359d7707a88000b7b6aad2b94549fc6d7a25/research/prd-constraint-review-20261227/OWNER-APPROVAL-SECTION-5-20261227.md) blob8b1cb3ca…；正式资格、冻结、真实权限及必要风险限制不变；局部HOLD不阻塞独立研发。|
|资格schema|[research-asset-contract-v0.1](https://github.com/eleancorleone-png/DF-FR/blob/2b5a359d7707a88000b7b6aad2b94549fc6d7a25/schemas/research-asset-contract-v0.1.json) blob012f1188… executable_strategy须validity_scope和strategy：interface/code/dependencies/params/frequency≥60s/market/regime/capacity/fees等执行模型/risk/validation/qualification scope，real_execution_authorized=false。它是字段契约，不是完整的科学审查或授权实现。|

**原机当前核查事实**：普通 WSL Python3.12.3 默认环境未安装df-fr-runtime；主分支源码pyproject版本0.5.1不等于实际安装。已确认三个专门隔离venv并存：0.5.14.post1 (117 dist files, RECORD56/56)、post2 (121,58/58)、post3 (121,58/58)；CLI help exit0，df-fr→df_fr_runtime.cli:main；三者缺当前所需的可选numpy、NautilusTrader、DEAP、pyribs、PyArrow（固定依赖pin numpy2.3.5, native2.0.0rc11）。不能把包可导入当新经济计算实际执行。先前固定0.5.12/0.5.13有真实合成执行记录；新版KET01及sourcebound2/pair1是隔离source-run而非正式部署。当前sourcebound2源map74/74，已知KET01/KET03/KET06/sourcebound2四库COMPLETED/receipts分别2/2,1/1,1/1,1/1，immutability/integrity正常，指定DB fuser均0；post3 controls库仍2 PENDING/0 receipt、无打开进程（既有准入演示），精确comm df-fr和df_fr_runtime计数0。仅这些明确范围未观察到当前运行，不能排除其他Python/宿主或定时前瞻，不宣称所有系统停止。当前唯一权威生产完整策略链 UNKNOWN/未证。见本次实际 receipt.json / post3-supplement.json（后者补充前者旧观察，不覆盖）。

## 3. 实际计算清单：不同研究协议不要混用
### 3.1 历史真实开发固定规则快筛（非正式资格）
[源码 aa5f7c](https://github.com/eleancorleone-png/DF-FR/blob/1b4f325027f42860216e52c81bb210ceac91bb21/research/l1-year-fast-screen-20261226/fast-screen-year.py) L8–84，冻结历史实际一次执行。BTCUSDT一小时交易价/标记价/资金费；全文件8760小时、1095资金事件；开发 2025-12-01至2026-06-01（4914事件/候选）；原预定验证6–9月、测试9–12月；两个后续阶段未执行。四规则 long/flat（不做空）：50个lookback 8–57小时×5阈值(0,.001,.002,.003,.004)×4=1000。决策i%8=1，已完成收盘e=i−2。信号以ret=C_e/C_{e-l}−1，反转−ret，均线偏离C_e/mean(C_{e-l:e})−1，波动缩放ret/(1+100×std(ΔlogC))，大于k才持仓。缺少预热则flat。初1000、目标名义额100、交易量向下到10^-6；交易费用率0.0005/0.0025，资金事件按signed position×mark×rate先扣，交易现金变动−q×open−|q×open|×fee，权益=现金+持仓×标记价，终点强制清仓。非真实盘口成交、有且仅有两费敏感性。收益R=末现金/初−1；DD=max((峰−权益)/峰)，不年化；行为去重用开发信号packbits第一出现。S=min(两个成本R)−max(两DD)，需minR>0且S>0，最高S仅一人（同分最早）；若有才验证且两费用收益均正才测试（无新资格授予）。
[实际摘要](https://github.com/eleancorleone-png/DF-FR/blob/1b4f325027f42860216e52c81bb210ceac91bb21/research/l1-year-fast-screen-20261226/fast-screen-year-summary.json) blob1443332a…，[失败原因](https://github.com/eleancorleone-png/DF-FR/blob/1b4f325027f42860216e52c81bb210ceac91bb21/research/l1-year-fast-screen-20261226/fast-screen-failure-summary.json) bloba52de973… ：943行为，四家族低费正3/39/6/49（反转/趋势/SMA/波动），高费各0，97低费正/903双费负，双费用及惩罚后合格0。独立原Decimal四固定开发点39312事件检查最大收益误差1.12303e−15，DD约9.56e−16（不是全1000点的独立经济验证）。验证/测试events=0、positive=null。旧加载整年文件，8项未来扰动prefix controls不证明独立保管；记录“未评分”与“未读取”有别。不要称严格样本外已失败或把未测填零。原[滞回对照](https://github.com/eleancorleone-png/DF-FR/blob/2c04d0a261201de7b90d0f817d2e7002a999662a/research/l1-year-fast-screen-20261226/hysteresis-development-summary.json) 1000配对，769减少换手（173+198+198+200），492提高高费收益（101+131+127+133），仍0双费通过；低换手有研究价值，不是必胜。

### 3.2 普通 typed GP 固定合成诊断（0.5.12/0.5.13实际，后续隔离源码保留）
本段为明确的研究协议，非永久经济目标。[KET01固定候选源码](https://github.com/eleancorleone-png/DF-FR/tree/1ffb31bbdbfe71d5a67489fac838ff15ba2455cf/research/ket-20261229/ket01-research-runtime/candidate/src/df_fr_runtime)。
- generator.py实际名称 typed_rank_generator.py blob6566da73b3bbc6767d3582031bdfad538faeac67 L14–25,66–126：布尔AST，body=C−O、delta1、delta5及0/±1，算子add/sub/abs、lt/gt、and/or/not；60秒决策，5bar预热；深度≤4/节点≤31。seed7331、初16+2代×16=48，交叉/变异各50%，结构SHA去重，拒绝不补样。DEAP NSGA-II weights=(-1,+1)目标为节点数/True计数，没有归一化金融收益、Sharpe/胜率/资金效率/实际成交次数作为进化fitness。True=信号正而并不必然下单，持仓True通常仅维持。若把其当真实金融适应度就是目标错配；原协议本身仅验证结构功能。
- typed_rank_compute.py blobeb9e28947632ba9d84b31503c18db01a37286c65 L6–19,59–106；六人工120bar场景：generation50203、dev reversal50201／offset5、dev alternating50202／offset−9、cal repeated jump50200／(24,52,80,−30,20,−10)、独立jump50300／(20,45,70,−45,10,−30)、独立PCG6450303；0.5.13重固定16组seed/四跳跃模板见下方批协议。不是实在市场时间，不能年化或实证不同市场。每个接受AST在两开发场景行为SHA确定代表第一；若两场景均没有场内同时True/False则NON_DYNAMIC（不要求每个场景都动态，但两场景分别全真/全假仍被拒）。低频未变化、跨域固定择时、静态混合不符此诊断，静态基准或现金另留。不是PRD正式禁止。
- typed_rank_fast_kernel.py blobe46b46c4ceb2c8fe8533b8f1718dd86f25196ac4 L7,51–55：初始100000 USDT，报价单位1e−8，lot=.001 BTC，人工整美元价900..1100，买卖±5c，fee=成交金额×.001=10bp（人工费率），每case/side/price固定深度2000 lot不补充（最多2 BTC库存）、min notional10 USDT。flat时目标10%可用现金，True持仓时不调，False全仓退出。资金/库存/最小名义/暖机/持仓/拒绝原因实际分列。无真实资金费/市场深度、无外部成本校准，终末可能含未平仓按mark估值，不当真实清仓收益。
- typed_rank_contract.py blob8a69d9435b9cca313da8124d1bfcb6f7fc5001e8 L133–146：R=(final marked equity−initial)/initial，DD=最大峰谷比例；D=min(dev1R,dev2R)−max(dev1DD,dev2DD)；P=min(dev1R,dev2R,calR)−max(dev1DD,dev2DD,calDD)。同单位分数，系数+1/−1；eligible=min(devR)>0 且 D>0；**P不是单独硬门，P为负可以提名**。D、P各1人，精确分数同分最早attempt；相同ID只1人，现金0基准，未提名不跑独立路径。先锁提名再计算两独立人工场景，cal+两独立共3 native cases/unique nominee，独立核验14个精确整数交易账本字段优先；不是“经济过关确认”。

实际0.5.12 public旧回执 commit c5d3856270af5e5c7a7d0256d708884fcc68ab40 ，prepare gzip blob86775d384b85dbcd2e458c48bdc2118f06a1e2d7（原始50377a4f…/规范receipt276b6693…），原[post4读侧/修复证据](https://github.com/eleancorleone-png/DF-FR/blob/6f747799f29e8098e54db928a88a7e001661ac1f/research/sd-rca-20261228/SD-RCA-H7-AND-FUNNEL-REPAIR-COLD.md)，KET05后续[执行回执](https://github.com/eleancorleone-png/DF-FR/blob/e77604553330d96ce6b2cd87b5f1e2a99eaa4cb0/research/ket-20261229/ket03-05-continuation/ket05-fast-label-coverage/execution-receipt.json)明确覆盖。48=20结构重复+21行为重复+2NON_DYNAMIC+5评分，28唯一结构，5评估，1研究eligible、D/P同一提名。
0.5.13 [固定协议](https://github.com/eleancorleone-png/DF-FR/blob/bf3ac357ee3ecdd3e61b97039b59874b7ac229af/research/parallel-20261227/synthetic-pressure-rank-batch/preregistered-protocol.json) blobc9781f1d…，实际[聚合](https://github.com/eleancorleone-png/DF-FR/blob/bf3ac357ee3ecdd3e61b97039b59874b7ac229af/research/parallel-20261227/synthetic-pressure-rank-batch/aggregate.json) blob97670476…：16×48=768，505接受/262结构重复/1拒；352行为重复/32非动态/121评分，19 eligible；12同提名、4cash、0不同提名、0HOLD；36native cases，4320bars×14=60480整数字段0差，独立jump12负0正、PCG64 7负5正，P−D均0仅同身份或共同cash，增量贡献未识别，不是等效或优越证明。**19个研究eligible中7个未入独立精验，121个评分中109个未获独立路径，约9.92%覆盖（12/121，4个多eligible槽）；既证名额/选择造成未测，未证这7个有真实经济优势。**

### 3.3 其他已实际存在、但不同作用域的评价（不是普通生成主链）
|路径|真实公式、合同、证据与边界|
|---|---|
|固定条件路由 EBR05|KET01 ebr05_compute.py blob10509e9e… L3–10/28–61/83–120，240旧月(2000–2019)，train94/eval120；t−3可见12月市场超额收益样本σ中位分低高，状态各≥20月否则HOLD；各状态BM/Mom/GP平均正选最高否则cash，两个相同状态候选HOLD。HARD、SOFT_RANK、STATIC_MIX、STATIC_BEST、等权、单固定、随机、现金对照；成本target L1×bp/100，0/10/25/50（百分点单位、非实际持仓漂移），共同12月循环块bootstrap2000；主25bp硬状态−静态mix平均≥.05百分单位且CI下界>0及零费差正才support。实际历史差−.0039141原单位/月、区间跨0，未证金融增益。存在条件研究入口但不是型GP条件快筛/正式市场动态匹配。|
|知识先验 / 反馈|knowledge_scale_prior.py blob7ae0f64d… L29–41 合成64取12，4:1及反向权、指数加权优先、最小分类错误及Brier<.25，7000e<2275×256，否则cash（非金融目标）。catalog_feedback_family.py blobd1d550e… L7–21/31–77，prior×错误似然归一化、.15 reset、proposal weight=.2+.8(3πfamily+πnull)、6/36；protocol d1d534ea… ETA.32、72rows/step、6逻辑步，DUE(2,None,5,4,6,7)。实际成熟人工反馈缺失/未成熟不更新，child只新origin；未接通普通GP经济父代。KET01匹配先验人工财富 .97785 < neutral .99297，不能假设知识必增益。|
|真实历史封闭成熟机制|Faber/F01旧历史隔离适配复用同经济核；Faber真实已暴露path跨版本strict、Hold5、EW三个声明（2候选1静态比较）3/3工程，pair1 2/3，两新增任务各八旧指标exact，旧strict不重跑。以持仓漂移、净收益、约定外层L1成本计算；保留Sharpe/回撤/收益报告不自动当成入选/正式资格。F01一冻结PIT25路径112季/336月，不是通用生成/搜索。F02两BM域的4候选+2基准、两offer六slate冻结训练winner vs RF，固定三先验概率与48旧路径；328读侧核验证明先验改变供给律但NOT_SUPPORTED经济增益，非实际仅花2计算或新金融结果。详见[上一KET实际归档](https://github.com/eleancorleone-png/DF-FR/tree/2e6e526f3c733a5408623dbda46be9b76677249d/research/ket-20261229/ket-real-candidate-continuation)。|
|组合目标及边际|portfolio_target.py blobd3c2e0ef… L16/76–107，固定人工3期2风险袖+现金，10bp cash-inclusive；KET06实际同目标抵消不等经济成本归零（第2期target净移动0但漂移L1=.1）。表达及核算通过，**没有普通候选逐条做加入组合前后边际价值筛选的调用证据**。独立SR研究为理论/合成或固定历史，不是组合资格器。|
|独立正式A样本|仅实际读冻结plan与source，不读取目标数据：[plan](https://github.com/eleancorleone-png/DF-FR/blob/e154cd3d86ff79d0166f7c0147ee256591e33322/research/stage-a-convergence-20261227/frozen-strategy-oos-20270103-plan.json) blobced55ca…，[source](https://github.com/eleancorleone-png/DF-FR/blob/55dd4448501967592cbb95ace7ce05607c381e67/research/stage-a-convergence-20261227/frozen_strategy_oos.py) blob757b0e7c…。2资产×4资本档×2模式×trend/reversion/static/cash=64 base +64 envelope 2× stress，4h决策、168小时、每资产42 checkpoint，统一declaredfee=.0005、绝对小时资金费、保守price envelope/tick/lot、风险proxy；只在2027-01-03 03Z后获取评分，程序实际记录eligibility=HOLD、qualified=0，即使科学结果正也不自动授予资格；短七天证据弱，不增加门槛。当前NOT_RUN，不能提前抽取落选策略。|

## 4. 候选生命周期现实
|步骤|实际情况/拒绝|
|---|---|
|产生与选父代|已固定研究族/历史网格与人工typed GP，实际结构fitness ≠ 经济评价；另有少数完整成熟机制独立固定入口。普通表达只有限单标的短窗布尔，跨资产月度连续权重曾在评分前被普通固定parser明确拒绝（工程合同不兼容，不是经济失败），KET后部分路径能进入专门Worker。|
|去重/筛选|固定结构SHA与开发行为SHA先代表；历史first packbits、typed双开发。历史同路径可能未来分歧，原E1解除双开发去重0/144改变赢家，不能宣称普遍安全或所有被错杀。严格区分结构/行为/不动态/不合格/未评分。|
|提名/精验|固定名额明确；标记收益/价格代理与native人工账本验证是不同事项。单槽5评仅1独立；16槽19 eligible仅12提名，7仍未测；因真实独立证据缺失不能把未获精验作经济拒绝。|
|保留/失败记录|TaskStore固定版本/branch/run/content、捕获契约及receipt、重复/冲突拒绝、可重开，研究归档保留失败。此为任务与知识证据持久化，非正式策略池。Registry实际仅RKA观察，主0.5.1 registry.py blob9171dd364965bfad51eaee8c4d1aaf7613f1b54b L48–56/79–96/124–140；KET01 registry.py blob8960008e… L48–60/128–143还拒ExperimentSpec/EvidenceSpec生成资产，只在限定已完成任务登记研究参考。|
|休眠/复苏|AE01独立人工研究 run.py bloba0c4a490…、extension.py blob033cb408…：4位人工pool、每epoch1proposal、recent EWMA .15/历史max/niche，6类/240epoch，slow .05/fast .30/adaptive24点阈差>1.5重置12、active>.15、切换.3；三臂delete_new/retain_reset/retain_prior、间隔40/5共同新验证/40决策、门.2及存储成本.05/.9、prior5伪观察等为合成合同。见原始证据非通用金融。KET07已验证同AST新场景不沿用旧分数，非自动休眠复苏。现有主/候选 CLI/contract/engine 无AE实际调用证据；普通候选长期主体保留、唤醒、新旧适用域、权限链式继承未证明。|
|RKA/正式资格|registry按synthetic known/effective/until/revocation逻辑epoch判断AVAILABLE_RESEARCH_ONLY/EXPIRED/REVOKED/NOT_AVAILABLE，任何esa requested_use返回REFUSED_NO_EXECUTABLE_ESA，eligible_strategy_count=0。不是完整正式权威或真实时钟，不应自报或绕过；PRD要求实际精确范围、版本、成本/风险/容量、有独立真实验证及合规。|
|市场匹配/组合|match_fixture固定人工context/epoch；真实历史状态/组合研究仅固定范围，未证普通生成者进入可独立资格的匹配/运行。无合格时现金拒绝合理。|
|实际部署|上文原机限定结果；无证据证明单一当前运行主链把以上生成、资格、匹配及休眠在真实连续工作中串通。需要实证，不能以安装/源码/定时存在补足。|

## 5. 实际代表候选逐项复算（公开合成，非市场数据）
两个独立算术席实际读固定旧公开receipt；运行席V8 Fraction 15/15、独立席从public gzip直接重新解码，原字节SHA50377a4f…与规范receipt276b6693…一致；独立Fraction 15/15，不重跑经济计算。完整 exact 分数、每个dev/cal回撤、ledger hash、candidate/representative id在receipt.json，保存Node复现版新增文件输入和blob pin，未重复执行。以下四舍五入百分比，仅便于阅读。
|attempt|dev reversal R|dev alternating R|cal压力R|D/P|结果|
|---:|---:|---:|---:|---|---|
|4|0|+0.380650%|−0.008144%|D−0.10154%，P亦负|开发有一场不正，拒；独立未测|
|5|+0.177774%|−0.591252%|−0.004232%|D=P−1.182504%|开发另一场负，拒；独立未测|
|8|+0.179772%|−0.591252%|−0.004232%|D=P−1.182504%|同上，独立未测|
|17|+0.177774%|+0.085834%|−0.004232%|D+0.059858%，P−0.030208%|唯一eligible且D/P同提名，压力不是否决|
|42|−0.040208%|+0.380650%|−0.026308%|D=P约−0.14175%|开发一场负，拒；独立未测|
实际候选17的三native合成返回是cal −529/12500000、独立jump −1037/25000000、独立PCG64 +122139/1e9（2000lot期末只标记未清仓）。三case×120bars×14=5040整数字段精确无差；经济层次不是三次真实成交或独立市场。四落选在某一开发场景正（或一场0），**没有例证证明双dev均正但单由风险惩罚错误淘汰**；其他四个独立评价UNKNOWN，不当0或已失败。详见固定独立说明及本次可复核回执。

## 6. Owner重点问题裁定与最小行动（不改正式门槛）
1. 全域盈利错误要求：正式PRD无此要求；特定研究筛门确实整体覆盖两dev正收益，无法直接识别仅适用一域的局部优势。安全矩阵中某域+2.5%另域−.5%、maxDD=.5%，D−1%被拒；预先锁定域且域外cash/风险不同的机制需另外评价，并非去掉亏损风险。实例为人工数学反例，不是实际市场误杀。
2. 活跃/复杂度：生成目标(-nodes,+True)属于特定合成结构探索；不衡量金融，True也非实际交易数。经济筛选没有按交易活跃或复杂度排名，但NON_DYNAMIC可排静态跨域和低频持有。不是通用金融评价器；不要直接把它替代为一个固定Sharpe或长期全局收益。E1旧独立更换经济父代48/48选择变、最终提名/现金路径不变，不能宣称只改fitness能赚钱。
3. 名额：实际7个eligible未精验，是真实覆盖缺口，非已发现误杀。KET05已明确5中1而非1中1的完整覆盖，后续Faber3/3仅同历史工程，不是普遍验证。现有预算限制合理，建议按同源/同成本/冻结预算预先保留少量非提名、非动态或条件候选作**研究审计样本**，而非强制全部精验或扩大资格；若实际新独立数据不足保持UNKNOWN。
4. 证据标签：生成拒绝/重复、结构不兼容、缺数据HOLD、经济开发失败、未提名/未独立、独立反证、资格未评与权限拒绝应分开。现KET05 scoped helper/post4读侧和census保留语义；未证整个实际产品统一投影，无必要重复建读侧系统。
5. 组合：实际已有组合目标和固定经济复算，尚没有普通候选的独立边际增量判定。数学反例（非真实金融）：两等概率状态X=+1.2%/−.8%，Y=−1.1%/+.9%，Y均值−.1%但等权X/Y在两状态均+.05%，降低风险；单独均值或最弱路径不体现互补价值。必须同时比较完整组合无该袖/有该袖的净路径、风险、增量成本、共暴露与估计误差、域外风险，不能凭反例晋升。
6. 时序/过拟合：PRD有全部尝试、隔离、purge/embargo、适用多重检验/FDR/DSR/PBO或block CI要求。旧历史i−2和prefix控制、typed先选再独立人工、F02事前选择锁已有有限证据。旧全文件读的custody不能证明，人工保留样本非真实金融独立，实际主快筛 min/DD 无p值/多重检验，不能将1000参数/768人造尝试作1000/768独立金融检验。EBR05的block interval等是特定研究，非通用资格。原A新独立窗尚未开。
7. 实际经济误淘汰：**UNKNOWN**。当前没有可合法且能严格独立、未冻结、与旧typed单标的分钟语义及成本/策略匹配的新增样本可供此审计立即抽取。现有公开旧历史已暴露，CIZ月度前瞻及A冻结政策分别不同，今日Xetra是有限来源/观察不是适合旧候选的独立回放。不得借此重跑旧池/向未开放样本看结果。先在新研究域固定比较预算、完整历史与合法未观察样本，保留新候选/所有拒因/机会界及抽样策略，再评价独立域内净效用和域外成本。
8. 实施建议：优先复用既有生成器、Faber经济核、TaskStore、EBR05条件路由及KET05观察。隔离下一实验中在同一预固定候选供给和真实可比预算下保留原D/P baseline，比较事前适用域、完整净路径/风险、期内与组合边际的条件评价排序，始终独立锁验证、保留拒绝/证据不足及未测。不得以提名通过率为成功。对正式生产适应度/资格的任何重大更改提交Owner审阅，当前没有证据支持删除必要风险门/降低正式标准。**截至第一批复核未确认新的算术或交易工程错误**（原读侧遗漏先前已修有 scoped 证据）；因此不直接改公式、阈值、名额或PRD，不重复建新的运行架构。11:49 Owner 明确指出这些是此前研究已知问题；本清单并非新科学发现。随即在同一KET范围进一步核查历史修正→版本→安装→实际调用，原机初步发现 post4 漏斗观测修复未被后续候选继承，具体穿透和工程连接修复另追加同目录，不覆盖本次初始证据。真正缺口是完整现实策略表达、实际条件评价与真实独立经济验证及正向资格权威。

本次所有工程结论须以固定范围证据为准。当前A HOLD，B独立正式NOT_RUN，C真实NOT_AUTHORIZED。已安排的 A/CIZ/CMT/Investment 等前瞻及今日Xetra不受影响；不宣称持续主进程已完全运行。全部原始市场文件留私有，未接账户/费用/订单。