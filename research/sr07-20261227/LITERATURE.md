# 外部证据与实现｜2026-12-27

实际查阅公开论文摘要、可见段落、项目资料及许可声明。下列应用判断为 SR07 取舍，未逐篇重证或运行第三方软件。

- [Smith 与 Winkler，Optimizer’s Curse](https://gwern.net/doc/statistics/decision/2006-smith.pdf) 解释选择估计最大者后的系统性失望。[Russo 与 Zou](https://arxiv.org/abs/1511.05219) 按探索使用信息量研究适应性偏差。只记录最终赢家数会遗漏研究路径。
- [White，Reality Check](https://onlinelibrary.wiley.com/doi/full/10.1111/1468-0262.00152) 与 [Hansen SPA 文档](https://arch.readthedocs.io/en/latest/multiple-comparison/multiple-comparison-reference.html) 关注相对基准的一组预测损失。将来可按同一时间轴联合重抽；跨制度断裂的重抽不能自动代表下一制度。
- [Bailey、López de Prado，Deflated Sharpe Ratio](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2460551) 涉及选择和非正态下的绩效评估。本轮以已知均值的人工净值检验为主，未将尝试次数直接等同于独立 Sharpe 个数。
- [固定预算最佳臂识别](https://proceedings.mlr.press/v49/carpentier16.html) 研究有限样本分配；市场同步观察与可自由重复抽取的臂不同。本文不移植其分布假设或性能界。
- [Blum、Hardt，Ladder](https://proceedings.mlr.press/v37/blum15.html) 研究排行榜适应性反馈；[在线 e 值多重检验](https://arxiv.org/abs/2311.06412) 中 e-LOND 可在有效 e 值条件下处理任意依赖。不能把反复窥视得到的普通分数直接当有效 e 值。
- [arch](https://github.com/bashtage/arch/blob/main/LICENSE.md) NCSA/BSD-3，含 [SPA、StepM](https://arch.readthedocs.io/en/stable/multiple-comparison/multiple-comparison_examples.html)；[statsmodels](https://github.com/statsmodels/statsmodels) BSD-3-Clause，可用 [multipletests](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html) 作固定族参考；[Bioconductor onlineFDR](https://bioconductor.org/packages/release/bioc/html/onlineFDR.html) GPL-3，R 环境可离线对照。仅核接口层及公开许可，未核原机安装、依赖锁或发行兼容性。实际程序用 NumPy 与 SciPy。
