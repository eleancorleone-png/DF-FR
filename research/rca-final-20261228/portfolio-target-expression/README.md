# RCA-FINAL 交付接续：限定合成组合表达 → 实际科研经济核 

Owner 2026-12-28 20:50+08 明确支持优先解决组合表达和经济评价接口缺口。承接 [RCA-FINAL 固定审计](../README.md)，本批新工程不是重复 Faber 历史评分、不是运行策略搜索、没有真实市场数据或生产安装。

## 真实路径及范围
- 独立架构席核对成熟 Faber 三袖可复用漂移与成本内核 `step(w,prev,ret,c,first=False)`，原函数（SHA 8a08aee2f557e99db9123348bc79145bcfab5c2c6002e38c5757c64ebdab1697）精确不改，原 first=True 的入场代理口径不变。新源候选仅基于隔离 Faber 固定 source map 70 文件，实际复核原70及候选71；新增 bounded declarative PortfolioSpec，沿现有固定研究 dispatch、TaskStore、Worker、批执行、回执及七域只读投影；不新增DB schema、执行引擎、动态脚本加载或实际订单接口。
- 固定人工三月、两风险袖及零收益剩余现金，`DECLARED_RISK_WEIGHTS_RESIDUAL_CASH_V1`；权重为有限、规范有理数，固定前月已知标签、两风险权重维度、剩余现金；可解析有限范围的其他合法人工表达，但实际仅运行事前固定两条 mixed→cash→cash 与全现金，非自动搜索/选优。目标生产不读取返回值，固定fixture/source哈希、范围和源绑定拒任意panel或真实市场。
- 一个真实 bounded worker-batch，2 个任务 COMMITTED generation1，两个不同输出 digest，数据库 2 tasks / 2 receipts / 2 claims / 0 research_assets。初始100%合成现金，全部用 first=False；L1显式包括现金权重变动，.001×L1是人工经济费用代理，非实际交易成本或现金交易。mixed 首期毛1/40、L1 3/2、净1877/80000、权重漂移22/41,9/41,10/41；下一期回现金 L1 62/41、净−31/20500；末期0换手0净，期末40876593/40000000=1.021914825。全现金3期L1/净均零、财富1；人工输入无经济推断。
- 首次外层test实际 exit1，不掩盖：两个worker已经提交后，投影 envelope 漏计新家族导致 KeyError research_task_details。原始 stdout/实际worker及外层过程回执、stderr hash/长度保留（私有绝对路径原始stderr不归档）。R1仅修改既有projection.py只读计数与显示，新真实读回17/17、exit0、两真实验证详情/七域、DB hash原样 8ee1595f9f6c56206f0d7dab5c578658ca83817e43c535eb077519838a75032e，零第二次worker或lifecycle。原旧scope和其他家族不因此启用；旧家族全量回归/正式部署未跑。工程不是全量产品能力。
- 主控独立 read-only SQLite + Fraction 脚本 104项，最大绝对误差 2.220446049250313e-16，六路径步、逐目标/漂移/费/净/财富、实际任务/内外回执hash、数据/协议绑定及预先固定profile核验。主控初次审查BLOB编码误判 exit1，只修自身只读helper并重读；无worker rerun。操作者17控制与根席104控制分别计，不叠加成金融样本。原 `ExperimentSpec.plan.source_sha256` 继承字段表示协议哈希，独立的 `fixture_sha256` 与 PortfolioSpec.source_sha256、投影真实来源字段表示固定fixture；不篡改已提交spec或结果使其看起来相同。绑定真实资格/市场执行均false/NOT_EVALUATED。

## 可复用资产及下一步
该批**在限定人工环境打通了月度多袖连续目标含现金的表达→现有成熟经济内核→持久科研任务→只读回执**，此前普通单标的布尔入口拒绝这种语义。注意未改普通TypedRank/VirtualSpec（仍受原合同），不是扩大正式候选池，也不是给Faber全链资格。未解决成熟多资产生成、真实可得日期/经济成本、风险、机会识别、市场匹配和独立策略资格。下一步在现有合法新独立经济输入及真实时间可得信息下，检验规则/机制产生的目标与同域净组合评价；保留静态、现金及等有效预算对照，不从本人工正数选策略、不接真实交易。A/B/C既定独立任务和冻结不受影响。
