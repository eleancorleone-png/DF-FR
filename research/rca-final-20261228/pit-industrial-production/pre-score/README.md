# RCA 接续：历史时点工业生产信号 → 组合目标（源资格及预分析冻结）

2026-12-28 21:19+08。在上轮隔离合成组合权重表达闭环后，现已取得一个真正不同的经济信息源：Philadelphia Fed RTDSM 的月度总工业生产 IPT vintage 工作簿。官方说明每一列是在该 vintage 日期公开可得的历史快照；基年可跨列变动，所以只能计算同列增长率。发布通常为月中；研究使用上一个日历月的 vintage 决定下一月目标，且只使用该 vintage 前一月及其前12个月观察。资料：[数据页](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/ipt)、[定义和特殊情况](https://www.philadelphiafed.org/-/media/FRBP/Assets/Surveys-And-Data/real-time-data/data-files/documentation/doc_ip.pdf)、[研究使用条款](https://www.philadelphiafed.org/about-us/privacy-notice)（研究用途；不发布原文件或原值）。

原机普通UID独立目录实际只读一次HTTP200，2,875,448字节，SHA256 8bb59c9c1632fe78f2c6910abe38295adba288ae6f7e0f074189c3da8996eaa4；ZIP完整、单表770个表头(日期+769 vintage)，1919-01–2026-10日期标签，1962-11–2026-11 vintage。首次结构核验误遇空格式行，纠正读侧过滤，未重新获取或评价经济结果。原始数据留私有。数据可得性为来源历史重建说明，非当时签名的交易行情；实际时刻及历史修复可能不完整。

对照价值：原文 [Does history repeat itself?](https://www.sciencedirect.com/science/article/pii/S0304393219301886) 研究经济周期与行业条件收益；[The myth of business cycle sector rotation](https://onlinelibrary.wiley.com/doi/10.1002/ijfe.2882) 给出不同的实证结论。这里不冒称复现原论文，而是独立检验一条事前可解释、无调参的简单假设，重点是修订信息是否造成假优势及同一组合契约的净经济贡献。既有 Faber 10行业固定 Dec2024 FIZ ZIP SHA256 1eb28f260f86ea45f67271a1587e5dd2bf7739809992f34fa566683f953a028f 复用，原行情已暴露，收益端非PIT、非独立OOS、非交易可达。先锁定预分析方案，尚未读取新源数值或进行任何评分。
