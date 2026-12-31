# DF-FR Stage C 单账户资金池归因候选

**本地验证通过，待 Dot 冷复审。** Windows 便携 CPython 3.14.11、SQLite 3.50.4。三组隔离合成实验共 90 个 CLI 子进程，覆盖 Alpha v1、Alpha v2、Beta v2。APP59 继承回归和解包入口自检也通过。

## 实现与决策

APP59 的单策略目标直接与全账户持仓比较。场所报告已经绑定订单，精确内核可以原子提交合成成交和分录，订单意图仍缺少策略版本级分配。此前的 C5-R1 资金池切片重放固定事实序列，研究目标表达使用月度权重，原生净额对照的部分归因脚本依赖私有研究输入。候选沿用组合目标等于各策略目标之和、经济责任守恒和旧版本责任连续的语义。运行时复用 APP59 的授予验证、预检、风险、ACK、取消、重放、对账及 C5 同系精确账本内核。归因从同一事实日志重建，使用原有账本事件链接，每笔场所成交在原事务中只产生一条经济事件。来源包括 [APP59 固定树](https://github.com/eleancorleone-png/DF-FR/tree/c6d8b7a8b9f9f08479ebf30f170d9be864eaab54/stage-c/engineering/instrument-preflight-20261231)、[C5-R1 固定源码](https://github.com/eleancorleone-png/DF-FR/tree/83896ba03a9a1fcbc34f1c07ace30e96af3d904b/stage-c/c5-r1-economic-feedback)、[研究目标表达](https://github.com/eleancorleone-png/DF-FR/blob/53e176a873ca98ecd64c7abeb411e4f62c2b9fb1/research/rca-final-20261228/portfolio-target-expression/portfolio_target.py) 和 [原生目标加总与归因证据索引](https://github.com/eleancorleone-png/DF-FR/commit/6dc313189f9076290aeb5e6cc3eb822bbd93dc0c)。

- **额度。** 既有模拟 Owner 激活之下记录带版本的资金池配置。三份预算合计最多等于开户的 1,000 个 PAPER tick。每份已占用额度等于历史净现金流出加有效买单预留。卖出回款释放占用，历史费用留在原版本。未分配预算加各版本剩余额度等于场所权威现金减去合计买单预留。买入仍受 APP59 的共同风险上限 150 约束。调整配置时仍需覆盖在途占用。
- **净意图。** 每个批次同时提交两份现行版本授权目标。退休版本默认保留当前持仓，可显式降低目标。所有虚拟目标之和减去账户已确认持仓产生一个有符号净意图。净额只分给同方向需求，顺序固定为 Alpha v1、Alpha v2、Beta v2。互相抵消的需求可能未达到各自虚拟目标。净额为零时只记录意图，持仓保留在原版本。
- **成交与切换。** 订单绑定版本份额，按场所累计已成交数量依次消耗。每个成交的 PAPER 手续费按本次份额比例分摊到整数 tick，按最大余数补齐，同余数按份额顺序。旧版本按原份额持有、收取迟到成交及费用，并可持有或退出。已尝试发送的订单可跨切换继续结算。尚未尝试发送的在途意图阻塞切换。切换后的新意图验证新版本 grant。
- **未知与诊断。** 未知版本和无订单绑定的输入被拒绝，未产生分录。账户快照诊断仍能运行。受影响的共同余额出现矛盾时，保留已知余额和矛盾事实，禁止新增组合意图。后续快照匹配时仍保留先前的 HOLD。

产品范围依据 [Owner 批准的 v0.3](https://github.com/eleancorleone-png/DF-FR/blob/58f8d14f51482d63ed1bf750b6e0af20713bf1f2/stage-c/DF-FR-STAGE-C-V0.3-OWNER-BASELINE-20261227.md)、[固定 v0.3 原文](https://github.com/eleancorleone-png/DF-FR/blob/1f5811b2b00e32203cc0f135c0a4220eb2809b45/stage-c/DF-FR-STAGE-C-PRD-REAL-EXECUTION-V0.3-DRAFT-20261227.md) 和 [Owner 批准的第 5 章解释](https://github.com/eleancorleone-png/DF-FR/blob/2b631fb872417da99c0273081e4f13b33344781d/research/prd-constraint-review-20261227/OWNER-APPROVAL-SECTION-5-20261227.md)。

## 实验对照

现金和费用以 PAPER tick 计，持仓以 COUPON tick 计。固定价格每单位 25 PAPER tick，买入上限预留每单位 26 PAPER tick。

| 合成实验 | CLI 进程 | 事实／经济事件／分录 | 期末现金／持仓／费用 |
|---|---:|---:|---:|
| 双策略同单、部分成交后切换、净额抵消、旧版本退出 | 67 | 45／7／31 | 919／3／6 |
| 不等比例费用、暂停及撤销后旧单结算 | 17 | 14／4／16 | 898／4／2 |
| 共同余额矛盾、组合准入停止、账户诊断继续 | 6 | 3／2／6 | 1,000／0／0 |

第一组的 5 单位买单一次预留 130。切换时 Alpha v1 已持有 2 单位，另有 1 单位旧版本预留。迟到成交跨 Alpha v1 和 Beta v2，各得 1 单位，唯一的手续费 tick 归 Alpha v1。取消只释放 Beta v2 的最后 1 单位预留。后续两版本的相反虚拟需求产生零净意图，旧持仓仍归 Alpha v1。期末 Alpha v1 持仓为 0，累计费用 4。Alpha v2 持仓 2，累计费用 2。Beta v2 持仓 1。同组实际拒绝了分策略都在预算内但合计敞口 175 的买入，也拒绝了全账户风险允许但超过单策略预算的买入。

JSON 回执包含逐笔经济分录、来源与经济事件标识、按版本分摊、检查点及进程退出码。只读复算脚本从原始报告小数字段用 Decimal 换算，依据实验预先写明的逐笔份额重建分录，对照落库分录、余额、关联和 CLI 投影。另实测故障退出 72 回滚、退出 71 恢复、同一报告重放与别名不重复记账。SQLite 结构检查确认只有现有事实和经济账本表。复算由本轮实现者运行，Dot 的独立环境复审仍待完成。

## 冷复审复现

将源 ZIP 解到可信、可写的隔离目录，从解包目录运行以下命令。测试在临时目录创建 SQLite 数据库和本地伪回执。

~~~powershell
python -E -B candidate/build_portable.py pool-install.zip
Expand-Archive pool-install.zip -DestinationPath pool-install
python -E -B pool-install selfcheck
python -E -B candidate/attribution_tests.py --entry pool-install --output reproduced-ledger.json
~~~

Windows 嵌入式 Python 的默认搜索路径不含脚本所在目录。对最后一条命令可使用以下等价入口。

~~~powershell
python -E -B -c "import sys, runpy; sys.path.insert(0, sys.argv.pop(1)); runpy.run_module('attribution_tests', run_name='__main__')" (Resolve-Path candidate) --entry pool-install --output reproduced-ledger.json
~~~

附带补丁可从固定 APP59 提交的隔离工作副本根目录应用，内含便携入口差异。用 `git -c core.autocrlf=false apply --check --whitespace=error <补丁>` 核对后，再以相同换行设置应用。已逐字节核对源 ZIP 清单内的 19 个 Python 文件和从补丁重建的对应文件。两次源码构建及补丁重建得到相同的运行 ZIP，SHA-256 为 `a73bf341bc6baa422a82f3e6a0f13364b189c3107f26de1c6caf5117557e09f4`。从补丁重建的源码复跑同一组 90 个 CLI 进程，账本回执与解包产物的回执逐字节一致，SHA-256 为 `e16e7c8235a71fca15ce42ebd4d62cb4b3689d4de50e4cf3f2cb80d55eb8ae41`。

## 适用范围与依赖

候选使用独立 SQLite 标识 `0x4446435A`，需新建合成用例。实测旧 APP59 格式会被拒绝，并核对旧合成数据库字节。沿用单写进程、单账户、单标的、现货多头、固定价格、PAPER 费用和单笔在途场所订单。配置能在模拟授权内调整，输入由调用者提交。产品级自主配置策略、独立账户模式、多标的、跨币种、已确认但来源无法归属的外部经济事件、手续费超限或负余额、C5-R1 闭库反馈绑定均待实证。

真实场所接入依赖完整可信的订单、成交、费用和余额报告，真实未知归属及更正语义，独立工程和安全验证，实际账户与 Owner 授权，以及适用的策略版本独立资格。本轮结论仅覆盖隔离合成工程，交付仅在本地，供 Dot 冷复审。
