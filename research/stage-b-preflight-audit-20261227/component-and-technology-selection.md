# DF-FR Stage B 组件收敛及成熟技术选型矩阵

固定审查基线 49f3f65cf1e1db2882c3823dc9eae961f0e19acb；非安装或变更指令。等级：必须建设 / 高价值改进 / 可选优化 / 暂不建设 / 不应建设或建议删除。费用为工程人日和资源估算，尚未发生支出；同一工作包内共享成本不能逐行相加。实测来自既有归档，本轮未重跑；上游版本和许可证查官方文件/包元数据，跨平台集成未知必须验证；不以更新版本或上游支持冒充已通过DF-FR测试。

## A. 现有组件处置表

|能力/真实资产|处置与级别|理由与具体依赖|成本估算/预期收益|
|---|---|---|---|
|M0/M1–5 D2/D3/D4 来源规范化、Kraken L2/mark/funding、Binance archive|复用、必须建设适配层|UTC event/available/observed、venue/symbol/instrument/规则版本、缺口/许可；不再复制 BTC/ETH 读取脚本|2–4人日共享W0/W2；扩市场只新增适配配置，来源错误拒绝|
|Arrow/Parquet 快筛及固定开发路径|保留/必须集成|原快筛6次精确、单批1000路径约9–12s，155MiB，非真实撮合|1–2人日共W0；开发负例及vector筛选连续复用|
|NautilusTrader native 精验与风控代理|复用/必须集成|原 rc11 独立进程和 exact parity；一个引擎；保留原冻结配置|2–3人日共享W0；避免第二撮合；真实资金版本另验|
|Fraction/Decimal 独立账本复核|复用/必须|原精确oracle，区别展示float、代理订单/实测数据；高精度关键路径独立|1–2人日共W1；金额和异常可复算，不能只一份代码自证|
|P1-C SQLite task/账本、检查点|合并/必须|复用事务/中断测试，持久队列；统一任务准入、权威结果、错误和诊断日志，不能仅凭失联重跑|3–5人日W1；不依赖Dot/旧进程句柄|
|P0、P3A/B/C、RKA/ESA、真实C–F scope-match v1/v2/v3|合并/必须|保留旧schema ID和源冻结，统一正/负匹配、known/effective/available、资格撤销/失效；原来零资格合法|2–4人日W1；避免三种重复规则，未来正向策略须独立证据|
|M9 64 fixed、M10四资金档|复用；高价值参数化|固定研究入口不适合新假设；通用RunSpec而非复制旧哈希路径；冻结测试不改|3–5人日W0；支持合法新研发项目，回归原证据|
|v5七域/v6账本投影|合并/必须；下钻高价值|一个Owner UI，独立权威状态和分页，真实/虚拟/不明来源分列；现已验证v5手机、v6桌面|2–4人日W3；省重复Site/三套账本UI；补v6实体手机|
|native benchmark重复脚本、Linux基准探针|合并、生产排除/高价值|共享worker、基准与运行时解耦，不删除实验原件|1–2人日W0；跨平台可安装与清晰测量|
|DEAP typed DSL、FR015/016/P3|复用/高价值|保存去重/失败和机制族、先复用原引擎；禁止任意生成代码|1–3人日W5；每单位计算独立机制覆盖提高待验证|
|R21/MSC/R44/FSR/ER|保留、转换为实验假设/高价值|真实市场/合成/理论各分列；先简单状态匹配、已有精验，负例证伪|2–4人日W5；可证伪比较，不建理论专用服务|
|原定时提示/临时subprocess桥接|仅用于旧试点，不应成为产品必需|系统监督+持久任务，不要求Dot会话常驻，不丢弃记录|W1/W4；独立运行/恢复；原宿主实验保留|
|固定展示常量、全JSON重复sum、重复临时入口|建议从生产包删除/合并|同一投影和事务增量摘要；历史完整原件保留|1–2人日W3；降低重复解析内存和CPU|
|数据、账本、任务双节点共享WAL|不应建设|同机WAL与单写者，备份/独立权威域，不用文件同步代替恢复|0；避免双执行与破坏|
|额外常驻LLM、多智能体管理器、第二撮合引擎、全套微服务|不应建设|目前无必要性证据；常规金融计算数值化；模型按需|0；降低Token及维护、故障面|
|真实执行模块|未来C必须规划；目前暂不建设|B正式运行后独立PRD/Owner授权；仅mock/paper无资金工程，真实权限严格另行审批|5–10人日W6估；独立账本/拒绝/对账的隔离验证，非实盘|

## B. 上游技术选型（已实际联网检查官方文档/原论文）

|技术/固定版本及维护/许可|审查决定、DF-FR兼容验证|资源/迁移估计/收益与触发条件|
|---|---|---|
|Python 3.13.5、现有3.12研究臂；[3.13 concurrent.futures](https://docs.python.org/3.13/library/concurrent.futures.html)、[PSF](https://docs.python.org/3.13/license.html)|必须保留，跨平台分环境锁；3.13.15有任务子进程回收死锁修复，先小范围安装/兼容核验，不强升；原3.12工具非native同环境证明|W0 1–3d；现CPU/内存实测见总报告；单进程隔离native|
|NautilusTrader 2.0.0rc11，2026-12-14候选 [tag](https://github.com/nautechsystems/nautilus_trader/releases/tag/v2.0.0rc11) [LGPL-3](https://github.com/nautechsystems/nautilus_trader/blob/v2.0.0rc11/LICENSE) [安装](https://nautilustrader.io/docs/latest/getting_started/installation/) [架构](https://nautilustrader.io/docs/latest/concepts/architecture/)|必须复用既有精验；rc11 cp313 Linux glibc≥2.34/Win x64有wheel，Linux已测特定版本但全新部署和跨平台UNKNOWN。官方RC不推荐真实资本；C未来需重新审查稳定版及许可。多个节点不并发同进程|4worker峰3.59GiB已测；2–3d封装，保持回归；不引擎重写。wheel SHA 可按发布页核验（linux 2b41a192...，win d80f4e04...），本轮未下载|
|Apache Arrow 25.0.1 [release](https://arrow.apache.org/release/25.0.1.html) [Apache-2 license](https://github.com/apache/arrow/blob/apache-arrow-25.0.1/LICENSE.txt) Aug2026 patch|必须保留已有 Parquet/data catalog+vectorized，生产跨平台组合测试待做；无需新一套文件格式|快筛155MiB范围，1–2d包装，避免拷贝/解码|
|SQLite 3.55.0 Dec7候选 [changes](https://sqlite.org/changes.html) [public domain](https://sqlite.org/copyright.html) [WAL](https://sqlite.org/wal.html) [backup](https://sqlite.org/backup.html)|必须优先；现P0曾见3.55.0、实际部署版本未知，锁已用版本且不强升级。WAL同host不跨网络FS，独立权威状态|3–5d W1/W4；单机事务低内存；备份空间按数据，非分布式HA|
|PostgreSQL 17.12 Nov2026 [release](https://www.postgresql.org/docs/17/release-17-12.html) [PostgreSQL License](https://www.postgresql.org/about/licence/) [failover](https://www.postgresql.org/docs/17/warm-standby-failover.html)|可选优化；实际多写者/远程协调瓶颈测得才评估。独立数据库并不自动保证故障切换/唯一权威；驱动及Nautilus兼容UNKNOWN|2–5d迁移对照、至少额外RAM与存储/维护/服务费用，暂不购买|
|OS supervisor systemd 257 [service](https://www.freedesktop.org/software/systemd/man/257/systemd.service.html), [timer](https://www.freedesktop.org/software/systemd/man/257/systemd.timer.html), LGPL/GPL按组件|必须运行面能力，优先现宿主原生机制；具体OS/版本及常驻许可UNKNOWN；Windows/WSL停电不提供可靠运行。系统重启不等于任务业务成功|1–2d W2；无需新服务，应用持久状态仍必须|
|Prefect 3.9.9 Dec22 [release](https://github.com/PrefectHQ/prefect/releases/tag/3.9.9) [pyproject](https://github.com/PrefectHQ/prefect/blob/3.9.9/pyproject.toml) [worker](https://github.com/PrefectHQ/prefect/blob/main/docs/v3/concepts/workers.mdx), Apache-2|暂不建设；若长期调度/观测维护成本确实超过原轻量实现，单独比较；Python/Nautilus分进程和部署兼容UNKNOWN，实际仍需API/worker|1–3d小对照，常驻服务及数据库成本；非幂等替代|
|DuckDB [concurrency](https://duckdb.org/docs/stable/connect/concurrency), MIT [license](https://github.com/duckdb/duckdb/blob/main/LICENSE)|可选离线Parquet查询；版本未资格锁定；单写进程模型不用于分布式task账本，已有Arrow/SQLite先用|无基础新增；实测OLAP瓶颈才1–2d，避免第二存储|
|statsmodels 0.14.6 [package](https://pypi.org/project/statsmodels/0.14.6/) [MarkovRegression](https://www.statsmodels.org/stable/generated/statsmodels.tsa.regime_switching.markov_regression.MarkovRegression.html) BSD-3；R25曾候选0.14.5、MSC01实测0.14.6烟测|高价值：优先已测0.14.6、2–3隐状态，开发期拟合、后续只做过滤/预测，禁止平滑；烟测用全数组不证明OOS。安装兼容原3.13-native待核|1–2d/0.5–2GiB CPU估；O(K²)每步；概率状态只是预测特征|
|HMMlearn 0.3.3 [package](https://pypi.org/project/hmmlearn/0.3.3/) BSD，维护有限|可选多变量挑战；与statsmodels重复状态库，未经必要性和平台轮子验证不同时安装|1–2d，CPU 0.5–2GiB估；先比较简单模型|
|Statistical Jump Models [paper](https://arxiv.org/abs/2402.05272) [repo](https://github.com/Yizhan-Oliver-Shu/jump-models) Apache-2 [release页](https://github.com/Yizhan-Oliver-Shu/jump-models/releases) 未核正式固定release|可选；研究选型非生产，需固定commit及实际依赖核验；online接口与整段预测区别，整测试段平滑禁止|1–3d/1–2GiB CPU估；只有低切换/净成本边际有证据才引入|
|BOCPD [Adams/MacKay](https://arxiv.org/abs/0710.3742)|可选；未找到可靠固定上游包、版本许可兼容UNKNOWN，优先不新增依赖；有独立必要性才做有界run-length数值对照；固定hazard不自动等于市场变点事实|1–3d，O(L)截断状态空间；不建第二状态引擎|
|DEAP 1.4.3 [package](https://pypi.org/project/deap/1.4.3/) LGPL family，3.13轮子/原FR015确曾实测|高价值复用 typed DSL、随机/进化等预算、去重与谱系；发行/再分发确切许可证逐文件核验，兼容具体环境再测|1–3d W5；CPU评价预算有限，不扩大当前搜索|
|MAP-Elites [paper](https://arxiv.org/abs/1504.04909), pyribs/ribs 0.8.3 [PyPI](https://pypi.org/project/ribs/0.8.3/) MIT|可选；DEAP唯一生成器加2–3维简单行为网格优先，只有等预算边际机制覆盖显著才引入pyribs，版本和3.13/Numba组合UNKNOWN|2–3d；档案与CPU随网格增长；MSC05随机优于niche反例保留|
|Mixture of Experts / online expert learning，固定份额 [Herbster/Warmuth](https://jmlr.org/papers/v1/herbster01a.html) 与 [Uziel](https://proceedings.mlr.press/v108/uziel20a.html)|高价值以一个数值专家匹配器表达，不需神经MoE或训练服务；冻结更新规则、成熟反馈、共同流动性/现金拒绝；理论假设非收益保证|1–3d，O(K)每决策，CPU低；先6臂评估，0资格不能证明增益|
|River 0.23.0 [PyPI](https://pypi.org/project/river/0.23.0/) BSD-3 [ADWIN](https://riverml.xyz/0.23.0/api/drift/ADWIN/)|可选；先滚动监控数据/特征/条件净效用/成本，各自独立报警，不自动重新资格；序列相关下阈值需再校准、库兼容UNKNOWN|1–2d、轻量CPU，报警收益需精确独立观察|
|vectorbt（R25记录Commons Clause限制）、Qlib/PySR/Julia/RD-Agent/复杂RL、神经MoE、ABIDES、Optuna、Ray/Kafka/K8s等|暂不建设或不应建设；不重复现成快筛/撮合/进化/调度；当前无必要替换证据，未重新逐一固定版本/许可，不作为选型|0；需要独立证明现有组件不能覆盖后才重新调查，避免GPU常驻和许可风险|

维护状态以具体release和文档核验为准；没有核实的版本不得标稳定。没有下载或执行任何新包，所有新增依赖的实机兼容、性能、实际使用成本均待实施。原软件/数据许可应独立核对，公开归档只含脱敏材料，不公开私有行情、账户数据或凭据。 
