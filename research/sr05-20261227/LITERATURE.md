# 外部依据与实现｜2026-12-27

按公开摘要、可见论文段落、文档及仓库声明检索。下列映射是本轮判断，并非原作者对 DF-FR 的结论。

- [Shapley 讲义](https://www.lamsade.dauphine.fr/~airiau/Teaching/CoopGames/2011/coopgames-7%5B8up%5D.pdf) 与 [Owen 联盟结构](https://ris.utwente.nl/ws/files/287936169/s00291_022_00694_9.pdf) 支持排列与分组排列两种合作假设。效率是对指定价值函数的分配性质，不能据此推断未来选组质量。
- [Han 等复制稳健性](https://arxiv.org/abs/2006.14583) 分析冗余复制及次模条件。本轮等权重配可能产生互补性且复制会稀释资本，不能套用普遍稳健结论。
- [COMA](https://www.cs.ox.ac.uk/people/shimon.whiteson/pubs/foersteraaai18.pdf) 在其他动作固定时边缘化个体动作；[协同进化适应度塑形](https://www.ifaamas.org/Proceedings/aamas2012/papers/2C_2.pdf) 讨论团队评价与个体学习。这里的删除会重分资金，不等于固定其他动作的政策梯度基线。
- [Data Shapley](https://proceedings.mlr.press/v97/ghorbani19c.html) 将贡献定义在数据子集诱导的模型表现上。对应本题应区分冻结候选回放与移除后重训。本轮只在繁衍路径更新候选。
- [CFA Institute 收益归因指南](https://rpc.cfainstitute.org/sites/default/files/docs/research-reports/guide-for-return-attribution-reporting_online_0.pdf) 作为报告归因和交易成本口径参考，不提供策略因果识别。
- [Captum](https://github.com/meta-pytorch/captum) BSD-3-Clause，[采样实现](https://github.com/meta-pytorch/captum/blob/master/captum/attr/_core/shapley_value.py) 可对接张量掩码，但需 PyTorch 和正确空联盟。[shapiq](https://github.com/mmschlk/shapiq/blob/main/README.md) 支持高阶交互及估计，检索到默认 AGPL-3.0-only 声明，采用前按目标发行版复核。[pyDVL](https://github.com/aai-institute/pyDVL) 有数据估值算法，仓库显示 LGPL/GPL 多许可，不能默认同一许可覆盖全部组件。未安装三者或核对原机兼容性。六人精确枚举只采用 NumPy，避免引入外部运行时。
