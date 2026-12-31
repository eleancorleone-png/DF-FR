# DF-FR OKX 公共源适配准备

**结论**　合成行情入口可运行，实际 OKX 数据接入待单独授权和核验。Windows D 盘的 CPython 3.14.11、SQLite 3.50.4 上通过 16 项合成验证。测试入口拦截 Python 的 socket 操作，使用 `SYN` 工具 ID、合成价格和时钟样本。OKX 和 Binance 行情、账户及交易请求数均为零。

## 固定基线与复现

- 固定基线为 DF-FR `9efaab01830c2242e56cbcd609d7fe4c80020418`。`shared_bridge.py` 和 `scale.py` 保留原文件字节。`journal_candidate.py` 沿用 SQLite 表、事务、去重、分段、消费回执和提交后见证。随附差异只涉及合成范围、目录和平台文件锁。`okx_source.py` 接入现有 `BoundRoute`、`SharedReceiveBridge`、`scale.plan` 和 `Writer`，未建立第二套表或消费者账本。现有 PFR 技术消费者的逐段序号契约保留，回执标为 `PFR_OKX_SYNTHETIC_SOURCE_ONLY`。[固定提交](https://github.com/eleancorleone-png/DF-FR/commit/9efaab01830c2242e56cbcd609d7fe4c80020418) · [PFR combined 入口](https://github.com/eleancorleone-png/DF-FR/blob/9efaab01830c2242e56cbcd609d7fe4c80020418/research/pfr-20270101/spot-preheat-resident-r3/author/combined.py)
- 进入解压后的 `okx-adapter/`，用固定 CPython 运行下面的命令。把 `D:/existing-isolated-work` 换成 D 盘上已有的隔离工作目录。每次运行创建新的合成账本目录。`--receipt` 路径须是新文件，可以省略该参数。`dependencies.json` 固定运行版本、上游对象和本地源码摘要，第三方 Python 依赖为空。

```powershell
python -B verify.py --work-dir 'D:/existing-isolated-work' --receipt 'D:/existing-isolated-work/okx-receipt.json'
```

## OKX V5 文档核对

| 入口 | 文档语义 | 本次采用 |
| --- | --- | --- |
| REST `GET /api/v5/public/instruments` | `instType` 必填。`OPTION` 还要求 `instFamily`。批量返回工具元数据，限额每 `IP + instType` 2 秒 20 次。 | 每个预先声明的范围接受一份完整合成响应，Spot、Swap、Futures 各一份，Option 每个家族一份。拒绝缺页式输入、重复工具 ID 和产品归属冲突。 |
| WS `instruments`，`/ws/v5/public` | 工具上架、暂停、到期交割或行权、上市和到期时间及部分交易参数变化会触发增量。 | 回放从独立审定的完整目录批次检出变化，持久暂停受影响的 lane。实际增量订阅与 REST/WS 启动竞态留待后续验证。 |
| WS `candle1m`，`/ws/v5/business` | 普通成交蜡烛订阅使用 `channel + instId`，可在一条请求中带多个 `args`。有逐订阅 ACK，推送含 `arg` 与行数组。 | 一批共享订阅，逐 lane 核验请求 ID、工具 ID、频道及连接归属。先 ACK 后写入。最小实现每推送只接纳一行，多行推送会暂停该 lane。 |
| REST `GET /api/v5/market/candles`、`history-candles` | 近期和历史端点分别为每 IP 2 秒 40 和 20 次。近期覆盖最近 1,440 条。文档分页 `after` 取更早，`before` 取更新。 | 离线解析历史页、按标签排序、剔除未闭合行。REST 历史页没有共享流写入路径，缺口保留为分段边界。 |
| REST `GET /api/v5/public/time` | 返回毫秒级 API 服务时间，限额每 IP 2 秒 10 次。 | 用合成请求前后单调钟、墙钟与服务时间构造区间。用下界校验收盘，用上界约束工具生命周期。 |

来源为 OKX V5 文档的 Public Data、Order Book Trading / Market Data、WebSocket 与 Rate Limits 章节。[OKX V5 API 文档](https://www.okx.com/docs-v5/en/) · [OKX API FAQ](https://www.okx.com/help/api-faq)

- **产品与量纲。** Spot 使用 `baseCcy` 和 `quoteCcy`。Swap 使用 `ctType` 区分 linear 和 inverse，Futures 再用 `expTime` 表示交割期限。保留 `settleCcy`、`ctVal`、`ctValCcy`、`ctMult`、`instFamily` 和 `uly`。linear 的合约面值以基础资产计量，inverse 的面值以 USD 计量且以基础资产结算。Option 保留系列家族、到期、行权价和 C/P。Spot 的 `vol`、`volCcy`、`volCcyQuote` 分别记为基础币、报价币、报价币，衍生品分别记为张数、基础币、报价币。各列单独保留。测试涵盖 Spot、linear/inverse Swap、linear/inverse Futures、Option 六类。[OKX V5 API 文档](https://www.okx.com/docs-v5/en/)
- **生命周期。** `listTime` 与 Spot 的 `contTdSwTime` 限制首个可接纳标签，`expTime` 既可表示自然交割或行权，也可表示人工下架。当前仅接纳 `live`、`normal` 的合成工具。到期、计划变更生效或目录停用会持久暂停对应 lane，已见证前缀保留。仅在新合成运行中重新入选。`MARGIN`、`EVENTS`、X-Perp、pre-market、rebase 和其他周期在本次适配范围之外。[OKX V5 API 文档](https://www.okx.com/docs-v5/en/)
- **闭合与时钟。** `ts` 是起始毫秒，1m 收盘边界是 `ts + 60,000`。字符串 `confirm="0"` 不入账。`confirm="1"` 还须过标签对齐、OHLCV、生命周期、时钟下界及 10 分钟合成迟到上限检查。PFR 旧表的 `event_ms` 存显式标注的排他收盘边界，`exchange_event_ms` 保持 `null`。原始 OKX 帧、应用收帧单调时间、收帧墙钟和合成服务时钟区间随账本保存。收帧经既有 writer 原子提交并持久记录提交后见证，再返回可用回执。旧 Binance 观察器对 `event_ms` 有不同语义，本次入口仅接技术消费者。真实绝对时钟、跨服务漂移和精确市场可得时刻均待核验。[OKX V5 API 文档](https://www.okx.com/docs-v5/en/)
- **限流和恢复。** 文档给出 WS 每 IP 每秒 3 次建立连接、每连接每小时合计 480 次订阅、退订与登录消息，以及订阅参数的 64 KB 限制。空闲应在 30 秒前发文本 `ping` 并等 `pong`。限流错误 `50011` 需节流，升级通知 `64008` 需重建连接。合成实现选用 20 秒空闲、5 秒等待、最多 30 个订阅、512 帧、120 秒和 128 条/工具上限。仅对已归属的升级通知、合成传输结束或 pong 超时开放一次显式重连，需等 1 秒、重取时钟夹取、匹配同一目录身份并重新 ACK。限流、协议错、见证不明停止。缺口和重连重置各 lane 消费序号，同标签同内容幂等，同标签冲突暂停。生产侧状态查询、IP 共享预算、重连调度、`Retry-After`、TLS 与容量需在实际连接器获准后验证。[OKX V5 API 文档](https://www.okx.com/docs-v5/en/)

## 回执和证据边界

合成检查逐条回读了原始帧、路由身份、量纲、收帧时间、提交见证及技术消费者回执。另一进程尝试持有同一 lane 时收到 `WRITER_BUSY`。提交后见证前注入失败时，数据库留下 1 条已提交记录和 0 条见证，入口暂停。缺口和重连案例回读的 `(generation, segment, record_index)` 为 `(1,1,1)`、`(1,2,1)`、`(2,3,1)`，证明本次合成路径没有跨段续接。原始测试输出保存在 `synthetic-run.log`，结构化回执保存在 `synthetic-receipt.json`，完整合成 SQLite 账本位于回执的 D 盘工作目录。

Windows 合成锁采用原有写入器上的非阻塞字节锁，拒绝重解析路径并限制在指定 D 盘目录。验证使用受信隔离目录，未证明生产 ACL、对抗性并发改名、宿主断电、WSL/Linux 或现有常驻服务集成。原始 PFR 的 POSIX 权限与 `flock` 分支保留供后续复验。代码没有网络传输入口、自动回补、部署或交易功能。

## 实际授权与许可待核验

OKX API Agreement §9.4 把免鉴权公共行情也纳入市场数据限制。条款将一般使用限定在个人、非商业交易及账户管理范围，并限制转发、发布、竞品数据或分析平台、用于对外或商业化 AI 系统的数据使用等。商业或机构用途所需的高频或大规模访问涉及单独数据许可。DF-FR 的留存、研究用途、派生结果和共享范围均应按实际实体和用途核验，必要时须取得 OKX 的适用书面许可。[OKX API Agreement](https://www.okx.com/help/okx-api-agreement)

地域核验涉及实际运营实体、所在地和服务区域、各产品可用性，以及对应的 REST 和 WS 域名。全球文档对 US/AU 与 EEA 的注册站点分别指出不同的 REST API 域。地区和产品服务范围会变动，公开文档无法确认本项目的接入资格。当前合成结果不能用于签发数据资格或启动服务。后续实际请求须按本任务约定取得 Owner 的独立授权，并完成适用许可和地域核验。[OKX 服务条款 §2.2](https://www.okx.com/en-gb/help/terms-of-service) · [US/AU API 文档](https://app.okx.com/docs-v5/en/) · [EEA API 文档](https://my.okx.com/docs-v5/en/)
