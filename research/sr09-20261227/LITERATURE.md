# 外部证据索引｜2026-12-27

依据实际检索的公开摘要、可见段落、文档和许可声明。下述迁移判断为本研究解释，未声称逐篇重证。

- [Selective Labels](https://www.kdd.org/kdd2017/papers/view/the-selective-labels-problem-evaluating-algorithmic-predictions-in-the-pres) 说明决策会决定谁的结果可见。[Doubly Robust Policy Evaluation](https://arxiv.org/abs/1103.4601) 结合结果模型和抽样机制；没有覆盖时不能指望通过加权恢复未知组。
- [Guo 等](https://proceedings.mlr.press/v70/guo17a) 研究预测置信度校准。[Multicalibration](https://arxiv.org/abs/1711.08513) 将问题扩至可识别子群。本轮只检验预定8类，不等同实现任意子群校准。
- [Ovadia 等](https://arxiv.org/abs/1906.02530) 检验分布变化下的不确定性。[Performative Prediction](https://arxiv.org/abs/2002.06673) 考虑决策反过来影响外部数据。本轮政策改变可见标签分布，未改变潜在市场结果，不能外推真实市场反馈。
- [Howard 等](https://arxiv.org/abs/1810.08240) 讨论时间一致推断。本轮只采用给定二元零假设下的有限混合似然比，证明见 THEORY。
- [Hui–Walter](https://pubmed.ncbi.nlm.nih.gov/7370371/) 与[诊断误差相关性研究](https://pubmed.ncbi.nlm.nih.gov/9330426/) 用于理解缺少可信真值时的统计识别条件。多来源识别依赖额外假设，不能默认多个评价器条件独立。
- [scikit-learn calibration_curve](https://scikit-learn.org/stable/modules/generated/sklearn.calibration.calibration_curve.html) 可离线绘制同分数层可靠性，[项目许可](https://github.com/scikit-learn/scikit-learn/blob/main/COPYING) BSD-3-Clause。[River](https://github.com/online-ml/river/blob/main/LICENSE) BSD-3-Clause，可作为在线漂移检测对照。未安装或验证具体版本兼容性，未声称运行 ADWIN。实验只依赖 NumPy 和标准库。
