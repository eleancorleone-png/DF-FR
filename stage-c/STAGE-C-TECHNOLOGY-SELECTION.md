# DF-FR Stage C｜成熟组件选型及复用、隔离证据

2026-12-27；固定工程基线 e3e6189cb576e7911f56f1284d20f56cdc0faa82；Owner仅无资金mock工程授权记录 fde84f841724dda1df973b4c07a96a634a02323e。技术调查为实际读取上游官方资料，但本轮没有安装、回归或真实连接。所有解释是设计推论，不能以官方支持、上市时间、版本或文档冒充本项目已有能力。

## A. 成熟技术决策

|项目|决定与版本/许可|理由、依赖、成本与不确定性|
|---|---|---|
|NautilusTrader|**复用，必须保留既有原生验证**。2.0.0rc11，固定上游签名tag commit 94490f6，2026-12-14预发布，[rc11 release](https://github.com/nautechsystems/nautilus_trader/releases/tag/v2.0.0rc11)、[固定 LGPL-3.0 LICENSE](https://github.com/nautechsystems/nautilus_trader/blob/v2.0.0rc11/LICENSE)。现有rc11 Linux/Python3.13.5实际native实验有效；不能复制到真实资金生产。|同一native基础的事件、账户、风险、订单和回放概念；现有合成FR032资产直接保留，不新增另一撮合。官方最新[安装文档](https://nautilustrader.io/docs/latest/getting_started/installation/)明确预发布不适合真实资金，rc11 Linux wheel manylinux_2_34，当前2.x官方支持Python3.13–3.15；当前项目核心Python3.12/3.13而非每平台均验证。未来生产稳定版本及不可变锁、环境及实际venue支持另验。上游v1.231.0为1.x最终版本候选，release页标题仍为Beta且被标识Latest，[v1.231.0](https://github.com/nautechsystems/nautilus_trader/releases/tag/v1.231.0)；官方称stable 1.x支持Python3.12–3.14，API与2.x不同。不能仅为stable标签而倒退、更换引擎或并造两个运行时。预计现有概念/受限adapter复用1–3工程日，具体stable未来迁移成本UNKNOWN。|
|Native 风控、执行、事件、对账|**必须做接口兼容验证，保留DF-FR独立业务边界**。官方[architecture](https://nautilustrader.io/docs/latest/concepts/architecture/)、[execution](https://nautilustrader.io/docs/latest/concepts/execution/)、[orders](https://nautilustrader.io/docs/latest/concepts/orders/)、[events](https://nautilustrader.io/docs/latest/concepts/events/)、[reconciliation](https://nautilustrader.io/docs/latest/concepts/execution/reconciliation/)。|上游具有订单状态、风险和账户/持仓、确定拒绝/未知结果、启动及运行对账等能力，订单类型和语义取决于venue/adapter。生产级DF-FR仍需明确账户边界、资格、保守风险停止、独立对账。文档当前latest而非rc11固定API验证；不要把未证实的未来接口在rc11中设为必需。只做无资金纯事件mock及拒绝，不启用真实客户端。|
|事件持久化与一致性|**必须建设最小持久化和恢复边界**；复用现有SQLite事务与摘要思想，不共用A/B store。[Live trading](https://nautilustrader.io/docs/latest/concepts/live/) 与 [event sourcing](https://nautilustrader.io/docs/latest/concepts/event_sourcing/) 公开说明：内置cache写入与venue传输独立处理，event记录不以durable commit作为dispatch门槛；event store针对单实例/运行，并非多个实例共识机制。|因此不能仅凭框架支持事件溯源宣称真实外部动作恰好一次或双节点安全。DF-FR C mock独立事件、命令证据、可恢复账户变化和拒绝状态，先按已有交易审计需求做一个本地writer，保留独立oracle。真实交易以后必须独立证明安全边界且由Owner批准。|
|Python Decimal/Fraction及量纲|**必须复用**。Python3.12.16 与3.13.5为已测研究基线，[PSF License v2](https://docs.python.org/3.13/license.html)，[Decimal](https://docs.python.org/3.13/library/decimal.html)，当前文档3.13.18；补丁版本按兼容核验更新，不强制新增依赖。|用按市场规则的整数量纲/Decimal有限精度，保证正确舍入，明确币种与资产；Fraction独立oracle不代替交易场所真实结算。二进制float及整型固定比例必须拒绝误差/越界。较小mock负载可用标准库，预计1–2工程日共享C1/C2；不得把代理公式当实际规则。Nautilus官方[accounting](https://nautilustrader.io/docs/latest/concepts/accounting/)表明现金/保证金类型和精度结算有独立规则，native Money及venue报告的含义不能混同显示格式。|
|SQLite|**必须保留单机简单路径**。现有R25 P0环境记录 SQLite3.55.0（check实际新C解释器连接版本，不是自动锁），官方[release history](https://sqlite.org/chronology.html)证实2026-12-07发行，[public domain](https://sqlite.org/copyright.html)，[WAL](https://sqlite.org/wal.html)。|复用SQLite事务、唯一约束、独立收据/检查点和原有备份恢复理念；独立C数据库，不整段复制实验脚本。WAL有同机约束、一时一writer，不支持网络共享文件双节点；官方还披露WAL-reset缺陷与修复版，部署必须核当前patch版本。优先复用已用本地journal方式，不为追求性能默认启用WAL。当前C没有跨节点真实一致资格。预计2–4工程日共享C2/C4。|
|PostgreSQL 17.12|**可选优化、当前暂不建设**。[17.12 release](https://www.postgresql.org/docs/17/release-17-12.html)，[PostgreSQL License](https://www.postgresql.org/about/licence/)，[numeric](https://www.postgresql.org/docs/17/datatype-numeric.html)，[HA/failover](https://www.postgresql.org/docs/17/warm-standby-failover.html)。|如未来独立生产节点实测多写者/远程协调需求使单机SQLite不合格，比较后才迁。NUMERIC精确而舍入规则可能与Decimal不同，必须固定量纲；17.12发布注明增量备份缺陷应建立新完整备份，不能泛化数据库复制天然安全。官方说明故障识别与防双主需外部机制，不能说加Postgres就有唯一执行权。迁移/HA资源3–6人日初估，实际费用、驱动、与native兼容HOLD，无本轮购买。|
|FIX Order State Changes / ExecType|**参考，不新增SDK**。官方[FIX Order State Changes, EP284](https://www.fixtrading.org/wp-content/uploads/download-manager-files/FIX-Latest-as-of-EP284-Order-State-Changes.pdf)、[business area trade](https://archive.fixtrading.org/online-specification/business-area-trade/)。|成熟行业规范支持将当前状态、报告目的和部分交易/取消交叉区别；用于合成反例和统一概念，不假定所选未来场所有FIX、其语义相同或授权接入。不实施FIX/真实连接或QuickFIX额外栈。|
|任务编排/LLM/多节点栈|**暂不建设或建议删除重复系统**。|R22及现有W1 worker证据已经支持有限纯计算状态，C常规运行只需确定性进程和既有观测边界。无新的Kafka、Temporal、Prefect、Ray、Redis集群、K8s或第二数据库，模型仅按需参与研究/复盘。实际需要再立对照，避免研究功能膨胀。|
|Owner七域与证据反馈|**必须复用；C独立数据源**。|已有正式Owner科研UI/真实回执、七域及明细必须保持；C mock暴露来源/模式/当前状态而非交易控制授权。后续在合法和权限范围内研究反馈；不把模拟订单、撮合假设、真实账户历史、样本外结果或UI聚合相混。|

## B. 核心边界反例及风险排序

- **P0严重**：双主、真实账户或凭据导入mock、错策略/撤销资产、真实/合成账户混用、错误币种/单位、未知结果以失败自动重试、丢未决风控或删除更正事件。当前隔离合成必须明确阻断；未来实盘独立验收缺任何关键条件即HOLD。
- **P1高**：rc11向稳定版本迁移及adapter能力偏差、场所报告历史缺口/规则变更、费用/资金费/持仓语义差、缺少已知可用/时钟证据、持久化与外部副作用边界。当前通过mock只能证明预设语义，不能证明真实场所。
- **P2持续改进**：资源计量、控制台视觉和可观察性、备份校验及本机安全生命周期。优先测需要，不用指标堆叠或引入新服务。
- **客观不可推导**：未发送订单的真实反事实成交、精确历史私有费率和撮合排队位置；不能将它们作为虚构证据，现有Stage A标准不增减。
- 未来经济性：实际成本、风险、回撤及部署资源需独立测量；没有真实资金授权，当前实盘收入/费用、法域和市场适用性一律UNKNOWN。不购买任何云/交易数据/API订阅；实际长期预算Owner决策。
