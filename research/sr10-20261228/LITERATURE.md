# 外部证据｜2026-12-28

实际联网读取摘要、论文可见段落和项目声明。以下为方法依据和本轮应用判断，未逐项重证外部论文。

- [Hutter、Hoos、Leyton-Brown 2014](https://proceedings.mlr.press/v32/hutter14.html) 用函数方差分析研究超参数和交互重要性。这里直接覆盖所有二元组合，报告有符号对比而非方差比例。
- [Cawley 与 Talbot 2010](https://jmlr.org/papers/volume11/cawley10a/cawley10a.pdf) 指出模型选择准则本身也可过拟合。扫描512格后发现的删减版使用新种子复核，仍受生成模型选择限制。
- [持续机器学习的隐性反馈环](https://arxiv.org/abs/2101.05673) 用于区分模块的直接作用与反馈路径。本实验让抽查结果改变后续生成和评分，不模拟交易影响价格。
- [自主实验的证据评估](https://arxiv.org/abs/2612.35038) 区分执行实验和产生足以回答问题的证据。此处把采纳数与总体真值分开，不把计算量当作科研发现。
- [SALib](https://github.com/SALib/SALib) 项目页标示 MIT，支持 Sobol 等敏感性方法。当前维度可直接列举，未采用或测试第三方软件。运行只用 NumPy 和标准库。
