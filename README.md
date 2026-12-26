# DF-FR · DistillFlow Financial Research Laboratory
独立金融科研实验室。以真实科研需求、可复现证据、成熟开源组件与高速虚拟市场为基础，研究策略、市场状态、风险及模拟执行。

**2026-12-26 起，DF-FR 是本项目后续研发和证据归档的统一仓库。** 历史 DistillFlow 与 North Star 原件不删除，保持历史证据链。

- [当前 V0.9 PRD](vision/prd/DF-FR-PRD-V0.9-BINANCE-FIRST-DYNAMIC-BASELINE.md)
- [历史 PRD 和项目定义](vision/prd/)
- [原有 FR001–FR051 工程证据](research/financial-lab/)
- [R01–R26 战略研究索引](research/df-fr-v09-strategic-research-index-20261225.md) · [R25 集成路线](research/df-fr-r25-global-component-selection-20261226.md)
- [P0 资格验证](research/df-fr-r25-p0-20261226/README.md) · [P1 恢复验证](research/df-fr-r25-p1-20261226/README.md) · [U1 控制台](research/df-fr-r25-u1-20261226/receipt.json)
- [迁移原件目录与 SHA-256](MIGRATION-MANIFEST.json)

**当前治理（2026-12-26）**：项目以真实金融科研为主，优先官方公开数据，Binance、OKX、Kraken 等按实际研究价值、许可及可获取性自主选择，不设排他市场。L1 日常探索（公开只读行情、清洗、私有留存、描述统计、初步回测）在既有权限与适用条款内直接进行，无需逐源额外书面授权或逐操作独立复审；具体实质限制仅影响有关操作。L2 正式科学验证须预注册/冻结、独立复现、样本外与适用统计控制；L3 正式产品验收仍遵守 PRD 原门槛，不逆向阻塞 L1/L2。详见当前 PRD 首部治理纠偏条款。

阶段 A 完整 HOLD；阶段 B NOT_RUN；阶段 C 未来目标，未授权；G2 HOLD。当前只读公开行情、私人非商业研究及虚拟执行，不是实盘交易软件或投资建议；无真实订单、账户/资金操作、额外费用或绕过限制。按实际回执已有 [Binance 官方行情限定核验](research/binance-official-source-20261226/README.md)、[Kraken 真实小时研究](research/mrl-01d-kraken-hourly-20261226/README.md)及[补充永续分钟数据](research/hydromancer-minute-source-20261226/README.md)，不可将真实数据到手、探索或虚拟结果误认作策略收益或正式验收。模型负责研究与分析，程序负责确定性获取、处理、统计、仿真与归档。

## 来源及许可
迁移清单固定两个原公开仓库的提交及每件原始文件摘要，文件内容原样保存，历史绝对链接和旧验收结论保持不变。North Star 来源适用其原 [Apache-2.0 许可证](licenses/North-Star-Apache-2.0.txt)；既有 DistillFlow 归档并未在源分支发现统一许可证，保留原有权利与原件，不能仅凭此迁移推断授权许可或将第三方资产重新许可。依赖及数据许可按各自来源，发布制品和真实市场数据不自动授权。GitHub Actions 不随迁移自动运行。
