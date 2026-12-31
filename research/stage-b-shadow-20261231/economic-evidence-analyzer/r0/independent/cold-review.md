# DF-FR 影子净经济分析器独立冷复审

| 范围 | 裁定 |
|---|---|
| 合成五臂经济、时序与共同成熟前缀 | **GO**。单位为同一窗口内同一成熟区间。 |
| 上下文诊断完整性 | **HOLD**。回执与状态快照冲突时，分析器仍会更新诊断计数。 |
| 独立前瞻推断与真实经济 | **HOLD**。正常终端与预注册需要外部凭证。现有公开回执只证明中断前缀的技术完整性。 |

## 实际跑过的调用链

用 Python 3.12.16 和 SQLite 3.55.0，独立创建合成源行、前 49 行预热、持久 arm、锁定回执和临时 SQLite。执行固定公开源码中的预热、消费者 `advance`、两阶段见证及读回函数，应用公开观察器的候选缺失截断改动。分析器以 `mode=ro`、`query_only=ON` 和显式事务只读打开，运行前后数据库字节一致。合成替身提供候选生成、特征、距离、排名、源校验入口和时钟。Windows 接线保留 SQLite 事务和见证顺序，通过合成时钟验证顺序，Linux 文件权限和物理掉电行为未演练。

归档中的 `_paired.py` 与固定 main 逐字节相同，两个 Faber 纯函数和八个原生提取函数的 AST 与公开源码一致。五臂数值使用另写的 `Fraction` 账本核对，统计区间使用逐个重采样索引的独立实现核对。独立套件 15 项通过，其中三项确认限制或反例。另行运行作者套件 16 项通过。

## 合成验证结果

| 检查 | 观测 |
|---|---|
| 五臂含义 | 动态臂使用见证前锁定的路由。固定臂只在首锁选身份排序后的首个已知候选。静态臂全风险，随机臂按固定种子从事前已知候选与独立现金选项中抽取，现金臂风险暴露恒为零。候选的已知现金信号可以被固定臂或随机臂采用。 |
| 锁定与成熟 | 决策 `i` 的完成见证早于 `i+1` 源接收。计价使用 `i+1` 到 `i+2` 的收盘变化，且 `i+2` 的结算提交须完成见证。独立重构的 47 笔见证决策产生 45 笔五臂配对，末两笔待成熟。缺任一尾部见证阶段时省去该尾笔，内部未见证和迟于或等于下一接收的见证进入 HOLD。 |
| 共同前缀和缺失值 | 固定臂中途缺失后，五臂共同前缀立即停止，信号恢复时也不续接。前缀之后的成熟记录仍做一致性验证。空库、无成熟记录、首锁无已知候选、来源快照落后均保持未知或空值。合成现金臂在完整前缀上的计价零值保留为零。 |
| 来源与窗口 | 异源、异会话、异调用期、同会话不同绝对位置的窗口替换、位置断裂、arm 绑定不符、费用冲突、提前或缺失的成熟证据、伪造随机锁和反馈冲突均在独立用例中被拒绝。复审只接入合成的已核验源行形状，原始源真伪和场所授权依赖调用方原有验证器。 |
| 费用与基准 | 风险腿及现金腿一同计 L1 换手。二元持仓下，`T = 2 × abs(w − w_prev)`，净增长因子为 `(1 − cT)(1 + wr)`。五臂从现金起步，逐期复利。独立账本核对了净复利、期末最大回撤、总换手、平均风险暴露和四个对照。相对净对数差等于相对毛对数差加相对费用对数差。合成例复现了毛优势被模型费用吞没。 |
| 诊断与事后最优 | 供给计数区分已知现金、未知风险信号和截断后仍出现的风险信号。未观察候选全集保持 `UNKNOWN`。事后比较固定在每期决策前的动态持仓，使用同一费用，只比较同一期风险和现金。事后差没有回填五臂收益。正排名风险被跳过也可能是现金候选排名更高，合成例复现了这一情形。正式根因、选择因果与市场匹配因果字段均保持 `UNKNOWN`。 |

## 两个影响裁定的结果

**匹配计数可被相互冲突的记录改变。** 固定决策 50 的状态快照仍为 `VALID`，只改其回执 `decision.state_status` 为合成冲突值。分析器依然返回有效共同前缀，四个经济比较完全相同，`context_not_valid` 增加 1。归档 `analysis.py` 第 273–276 行直接把回执字段纳入诊断，未与该提交 `state.snapshots[str(i)].status` 核对。正式根因为 `UNKNOWN`，但这项描述性计数可以误报。修复点是校验生产者承诺的双份状态一致性，缺失或冲突返回独立的固定原因。

**计划与终端是外部见证。** 先查看两段相反的合成窗口，再把同一个回填时间戳的 `Plan` 和 `NORMAL_VERIFIED` 送入两次调用。两次都生成区间，其中一段给出相对所有对照的局部正向标签。固定公开观察器的正常路径为 191 笔决策，而这两段只有 42 笔。这个用例故意违反调用方契约，说明从检查时间戳、长度和字符串本身无法识别事后选择、跨窗口复用、重复查看或假正常终端。正式接线需要由同一窗口的外部可验证预注册与终端回执提供凭证。另一个接线边界是 `query_only`：只读打开和以可写模式打开后设置 `query_only` 均通过本地检查，实际只读打开由调用方确保。

## 不确定性与独立性

每个对照每个成熟区间只有一个配对净对数差，与候选反馈条数无关。合成测试中，同一期存在多个候选反馈时，统计仍使用 31 个区间，且复用同一块起点跨四个对照抽样。源码从不把同窗口候选或四个对照作为独立样本，也不跨窗口汇总。相邻区间共享收盘边界，持仓与策略有路径依赖，循环时间块只是局部近似。预设块长不足十块、同值、无计划、迟锁、长度不符、中断或共同前缀不完整均无法形成对应推断。材料线要求全部预设块长同向越过门槛。4000 次重采样和四个对照及块长的 Bonferroni 校正仅覆盖当次预设分析，实际覆盖率、跨窗口筛选和反复查看仍未知。

## 公开回执与证据限度

- 两路公开技术回执各记录 49 行预热、96 行源匹配、47 笔见证锁、45 笔五臂成熟区间和 2 笔未计价。两路均有 TERM 且无子进程正常终端凭证，TERM 发送者未知。经理成功状态不足以证明子进程正常结束。固定回执提交是指定 main 的祖先，相距两个提交。[Lane 02 技术回执](https://github.com/eleancorleone-png/DF-FR/blob/9a9424b44f0a6df24c30371a5980b2e0aed5babb/research/stage-b-shadow-20261231/natural-host-recovery/lane02/technical.json) · [Lane 03 技术回执](https://github.com/eleancorleone-png/DF-FR/blob/9a9424b44f0a6df24c30371a5980b2e0aed5babb/research/stage-b-shadow-20261231/natural-host-recovery/lane03/technical.json) · [固定 main](https://github.com/eleancorleone-png/DF-FR/tree/eb20e1768d4fc89057ac4e92e3a01450a0e0833b)
- 真实机会供给、样本外经济优势、真实费用与滑点、可成交性、正式资格及中断根因仍未证。复审读取指定作者 ZIP、README 与公开源码和技术回执，执行内容限于合成夹具。真实受限数据库、冻结样本、账户、凭据、交易、行情、真实经济值及其派生身份未接触。原作者文件全程只读。

## 复跑

将固定公开源码按下列名称存入本任务的 `work/`。仅提取所列函数，脚本会校验受审 ZIP 的源代码归档校验和。本次也比对了作者 README 引用的 Faber 上游版本，其公开源码与固定 main 字节一致。

- `observer.py`。[公开观察器](https://github.com/eleancorleone-png/DF-FR/blob/eb20e1768d4fc89057ac4e92e3a01450a0e0833b/research/stage-b-shadow-20261231/base-spot-fresh-cohort-retarget/candidate/observer.py)
- `pinned_consumer.py`。[公开分钟消费者](https://github.com/eleancorleone-png/DF-FR/blob/eb20e1768d4fc89057ac4e92e3a01450a0e0833b/research/stage-b-shadow-20261230/four-track-convergence/minute-paired-native-synthetic/loop/consumer.py)
- `pinned_paired.py`。[公开配对模块](https://github.com/eleancorleone-png/DF-FR/blob/eb20e1768d4fc89057ac4e92e3a01450a0e0833b/research/stage-b-shadow-20261230/four-track-convergence/minute-paired-native-synthetic/controls/paired.py)
- `pinned_faber.py`。[公开 Faber 核](https://github.com/eleancorleone-png/DF-FR/blob/eb20e1768d4fc89057ac4e92e3a01450a0e0833b/research/ebr-r-20261228/faber-industry10-rotation/worker-transfer-2020-24/pre-score/src/df_fr_runtime/faber_kernel.py)

在隔离工作区根目录运行。

```powershell
python -B .\outputs\synthetic_checks.py --archive '..\df-fr-shadow-economic-evidence\outputs\df-fr-shadow-economic-evidence.zip' --public-source-dir .\work --work .\work
```

测试脚本不联网，临时 SQLite 在测试退出时清理。归档含复审报告、独立合成测试源码与技术回执。
