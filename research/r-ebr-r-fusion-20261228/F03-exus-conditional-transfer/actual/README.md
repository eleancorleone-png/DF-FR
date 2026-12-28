# F03 新市场转移：Developed ex US（独立复核中）

真实官方后版32组合一次GET200，264月本地开发(1991-07..2013-06)、12月gap、120月同F02评价(2014-07..2024-06)。16 held cells完整；两BM域、10个上下文内候选/RF身份hash、2 distinct offer/6 slates，原F02锁定US rank和exUS本地训练锁先保存后读取exUS评价。复用固定F02程序及同旧USD RF，48实际经济路径缓存一次，两类selector使用相同路径与预算；不重跑原US或另评分多一遍48路径。唯一实际0.2620s exit0 stderr0。

25bp主本地knowledge−uniform两域等权期望年净log **+31.0714bp**，CI[−58.5231,+107.6603]bp跨0且低于50bp，NOT_SUPPORTED_SCOPED_DESCRIPTIVE。低BM+76.9823bp，高BM−14.8395bp（两个区间跨零），与US F02方向相反，不能将两域或原知识先验普遍化。固定US selector rank迁移与本地selector的knowledge同口径期望差 **−3.3984bp**，CI[−129.7367,+114.8738]bp；uniform +2.6480bp、reverse +11.6361bp均CI跨零，不能称本地或US选择器更好。后验静态机会低/高BM分别+254.22/+77.63bp/年（非可实现），knowledge供给+选择损耗低20.19+0.94bp、高73.56+48.27bp；与US固定历史供给/选择损失量级不同，不能单因果归地理或训练差异。明确此为不同空间相同研究规则的迁移，不是相同资产或真实时序OOS，期望log不是投资组合NAV或实际CPU省量。

源international big top90%/small10% cap、区域断点，不等US median；later international source，旧FIZ RF美元参考、具体版本不一致，持仓底层成本/真实成交/历史财报可得未知。新语义候选ID绑定市场源/域/OP/权重/节奏/风险与费用规则，原US rank映射不是全局AST相等；独立研究脚本执行，不冒称正式Worker/通用生产接线。原始文件、锁定细粒度及实际时序值留私有。
