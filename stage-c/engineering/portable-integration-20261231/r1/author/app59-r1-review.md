# APP59 R1 离线复审交接

**作者验证通过，等待 Dot 独立复审。** R1 基于固定提交 `c6d8b7a8b9f9f08479ebf30f170d9be864eaab54`，复现并修复上一轮独立 HOLD 的四个反例。上一版交付物的摘要与独立复审回执一致。补丁从固定提交应用即可得到 R1。风险、精确账本、提供方语义及 SQLite 应用标识沿用 APP59。

| 原反例 | R1 实测 |
| --- | --- |
| 写完首个 ZIP 条目后硬退出，正式文件名下留下无效 ZIP，同名重试失败 | 暂存 ZIP 关闭、核对条目与 CRC、同步后才原子发布。进程中断后正式文件名未出现，同名重建成功。两个进程竞争时仅一个发布成功。已有文件字节保留。 |
| 建表后硬退出，留下无开户记录的正式数据库 | 持案例锁，在相邻暂存目录完成建表、开户事务与只读复验，再发布数据库。建表后或发布前硬退出均可同名重试，发布后丢失响应可用 `recover` 读回。旧版残缺库、损坏库、有旧 journal 的案例和已初始化案例均拒绝覆盖。 |
| 提交尝试已落账，正式回执名下留下空文件 | 模拟提交和模拟撤单回执先写入暂存，完整同步后才可见。中断、缺失、空回执、截断内容和不完整 JSON 均保留未决预留及禁止重发状态。接受旧 Windows 的完整 CRLF 回执。只有与命令绑定的确定性取消报告能释放剩余预留。 |
| 预检首次成功与重试返回不同 JSON 结构 | 首次和允许的同请求重试都返回状态及 `preflight_proof`。提交后丢失响应时可在原授权窗口内读回同一响应。重试未修改事实或账本。 |

原始反例用原版安装件重现。回归脚本用 R1 安装件，在进程内注入旧故障点并拦截网络与子进程调用。技术回执另附原安装自检结果、产物摘要和可复现构建结论。交付 ZIP、从源码包重建的两份 ZIP、应用补丁后重建的 ZIP 字节一致。分发 ZIP SHA-256 为 `0ae46b4deb949dfad7ce9a89e0951a2d9c6e7ff021dc1caf323e4a7e104a24bf`。

## 启动与复核

用已有 Python，在一个可信、可写的隔离目录内运行。解包目录和案例目录可以分开。

```powershell
Expand-Archive df-fr-app59-offline-r1.zip -DestinationPath app59-r1-installed
python -E -B app59-r1-installed selfcheck
```

从源码构建指定一个尚不存在的目标。累计补丁 `app59-r1-integration.patch` 可在固定仓库提交根目录检查并应用。

```powershell
Expand-Archive app59-r1-source.zip -DestinationPath review-source
python -E -B review-source/app59-r1-source/build_portable.py rebuilt-r1.zip
Get-FileHash rebuilt-r1.zip
```

在原交付 `outputs` 的父目录下，可用下式重现旧版反例并验证 R1。第三个参数应为已存在的隔离写入目录。

```powershell
python -I -B -S outputs/r1/app59-r1-fault-test.py outputs outputs/r1 work
```

## 操作边界

发布使用同文件系统的硬链接作为不覆盖提交，需要支持硬链接的可信本地文件系统。异常硬退出可能遗留隐藏暂存文件或仅带锁文件的案例目录。正式入口不会把暂存文件视为证据，也不会自动删除或修补旧案例。已有正式数据库无法复验时保留原文件和 HOLD。已确认发布但丢失初始化响应时使用 `recover`，已有完整案例的再次 `init` 仍拒绝。

实际验证限于 Windows CPython 3.14.11、SQLite 3.50.4 和进程硬退出。Windows 掉电、POSIX、外部场所或官方 Demo 的运行结论尚未验证。与先前交接一致，真实资格为 NOT_RUN，真实执行未获授权，外部业务请求与真实订单均为零。独立复审和正式归档待 Dot 完成。
