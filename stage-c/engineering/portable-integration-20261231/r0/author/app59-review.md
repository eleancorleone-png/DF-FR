# DF-FR Stage C APP59 离线集成复审说明

**复审状态：PASS_INSTALLED_APP59_OFFLINE_ONLY。** 基于固定提交 `c6d8b7a8b9f9f08479ebf30f170d9be864eaab54` 的 APP59 候选目录。此次改动提供可独立解包运行的分发包，以及针对安装产物的进程级自检。保留既有生命周期、单一 SQLite 经济权威、精确账本和本地伪提供方。以 APP59 继承 APP56–58 的控制、回执及恢复路径。现行产品边界依 Owner 已批准的 v0.3 和第 5 章正式解释。

- [固定 APP59 源码与继承范围](https://github.com/eleancorleone-png/DF-FR/tree/c6d8b7a8b9f9f08479ebf30f170d9be864eaab54/stage-c/engineering/instrument-preflight-20261231)
- [v0.3 产品基线批准](https://github.com/eleancorleone-png/DF-FR/commit/58f8d14f51482d63ed1bf750b6e0af20713bf1f2) · [Owner 批准的约束解释](https://github.com/eleancorleone-png/DF-FR/commit/2b631fb872417da99c0273081e4f13b33344781d)

## 安装与复现

在可信本地目录解压 `df-fr-app59-offline.zip`。将下例中的 `python` 替换为已有 Python 可执行文件，且从一个可写的隔离目录运行。实际验证使用现有 Windows 便携 CPython 3.14.11 和 SQLite 3.50.4。运行从解包目录加载模块，可执行文件与数据目录可独立移动。

```powershell
Expand-Archive df-fr-app59-offline.zip -DestinationPath app59-installed
python -E -B app59-installed selfcheck
python -E -B app59-installed --help
```

复审源码包可直接构建。补丁也可从固定仓库 checkout 根目录应用。构建器以其自身所在目录为源码入口，读取明确的模块清单，按 LF 输出稳定的 ZIP。每次构建指定一个尚不存在的输出文件。

```powershell
Expand-Archive app59-integration-source.zip -DestinationPath review-source
python review-source/app59-source/build_portable.py rebuilt-a.zip
python review-source/app59-source/build_portable.py rebuilt-b.zip
Get-FileHash rebuilt-a.zip,rebuilt-b.zip
```

两次构建及应用补丁后重建的 SHA-256 一致，均为 `733f5d1667cdef3b35638d9bd72b07c6e6177aab0ab499f3822b5a499bbc32e2`。已在从固定内容单独重建的目录中执行 `git apply --check`、应用补丁并构建。ZIP 为便携分发格式，构建及运行仅使用标准库，沿用 C0 的零运行依赖目标。C0 的早期 wheel 对应不同生命周期及 Python 范围，保留作历史证据。

## 安装后实际观察

安装入口实际启动独立进程，按顺序执行合成激活、策略目标与风险、预检前拒绝、精确标的/账户/费率预检、惰性准备、伪提交、回执恢复、部分成交、重放和账户对账。伪提交在本地回执落地后硬退出 73。重开保留未决风险，再次提交被拒且只存在一次已记录尝试。最终合成 tick 为现金 974、持仓 1、费用 1、余量 3、现金预留 78，三条经济账本事件。独立给出的账户快照对账匹配，SQLite 完整性与 APP59 标识通过。并发持锁负控拒绝了第二个进程。这次只执行安装与恢复相关的纵切，APP59 及其前序取消、成交和负控证据按固定回执继承。

- [APP59 作者回执](https://github.com/eleancorleone-png/DF-FR/blob/c6d8b7a8b9f9f08479ebf30f170d9be864eaab54/stage-c/engineering/instrument-preflight-20261231/candidate/technical.json) · [APP59 独立冷核](https://github.com/eleancorleone-png/DF-FR/blob/c6d8b7a8b9f9f08479ebf30f170d9be864eaab54/stage-c/engineering/instrument-preflight-20261231/independent/actual-cold-technical.json)

## 集成边界与后续前提

- 运行包直接消费固定 APP59 的风险、账本、标的目录、Demo 纯解析器和本地提供方。目录和 Demo 解析器保留既有字节摘要校验。构建清单只引用候选目录中的一份运行模块，控制脚本与自检使用同一组合成输入。历史研究快照仍有自己的证据版本。当前源码仍位于固定候选目录，正式产品包及长驻服务未验收。
- 运行数据由调用方指向可信本地目录内的 `case-*` 路径，承接原有 APP59 数据库标识和恢复语义。Windows 采用字节锁及文件同步，实测为进程退出后恢复。Windows 目录项掉电持久性、POSIX 安装运行、旧库升级、长驻服务和跨主机唯一写权未验证。
- C5-R1 保留历史原始闭库丢失的 HOLD 和新合成通过回执。它的发布对象为审核后闭库与受控只读研究回执。APP59 当前事实与账本接口可作为后续映射的来源。C5-R1 的源库身份、闭库摘要、来源绑定和 A/B 只读投影合同需要对 APP59 单独验证，本包未生成该类回执或触发研究消费。真实经济反馈仍为 NOT_RUN。[C5-R1 固定源码](https://github.com/eleancorleone-png/DF-FR/tree/83896ba03a9a1fcbc34f1c07ace30e96af3d904b/stage-c/c5-r1-economic-feedback) · [验收与历史 HOLD](https://github.com/eleancorleone-png/DF-FR/commit/7446e260c9c7a8f346ebc5bed1b888ce408b9553)
- 既有 Windows Demo 路线固定了 Requests 依赖，SDK 15.1.0 的默认跳转和敏感报错在当时审查中未满足约束。在此基础上，Demo 只读尝试仍在本机代理检测处退出，停在凭据访问及请求之前。进入官方 Demo 的前提是同一已批准范围内确认账户、产品、地区及适用条款，并确认既有受控路由及确切官方 Demo Spot 源可用。沿用已评审的只读入口，先取得独立可核的环境、产品、账户和权限绑定回执。现有代理阻断仍有效。[SDK 与原生预检](https://github.com/eleancorleone-png/DF-FR/commit/095191c127f08dcdc337abdae261398c4ab967f0) · [代理阻断回执](https://github.com/eleancorleone-png/DF-FR/commit/c70287e674534627666a3394aae338dd1f1b21c2)
- 在任何经批准的有状态 Demo 测试之前，须实证支持的元数据规则、身份与时间可信度、手续费及计价资产、订单/成交覆盖与分页完整性，以及未知响应后权威查询和恢复。必须明确批准该范围内的模拟写入及风险边界。当前合成标的、预检窗口和账户形状均无法代替这些证据。真实场所、独立策略资格、实际账户和真实资金运行分别保持未验证或未授权。[Demo 既有接口合同与失败修复](https://github.com/eleancorleone-png/DF-FR/commit/1a2fda1717456374920016d34f99fcb9a004abdd)
