# 外部依据与实现筛选｜2026-12-27

实际联网核查论文摘要、公开可见段落、工具文档及许可证声明。以下仅将已查结论用于设计，未逐篇重证或安装求解器。

|来源|可借鉴内容与本轮边界|
|---|---|
|[OCBA 与数据驱动排序选择](https://arxiv.org/abs/2209.11809)、[多资源最佳臂识别](https://proceedings.mlr.press/v238/li24c/li24c.pdf)|有限资源分配可以正确选中为目标。本轮以终端损益扣实验费并允许拒绝，未将多个资源简单等同。|
|[变分贝叶斯实验设计](https://arxiv.org/abs/1903.05480)|信息增益适合减少参数不确定性。本题二元信号直接计算，不需要变分估计，也不保证信息最大就是决策最优。|
|[多保真优化](https://proceedings.mlr.press/v115/wu20a.html)、[BoTorch 多保真知识梯度教程](https://botorch.org/docs/next/tutorials/multi_fidelity_bo)|廉价代理与目标保真的关系及成本都影响采集策略。这里用有限枚举，不假定连续高斯过程适用。|
|[Hyperband](https://arxiv.org/abs/1603.06560)|多档预算分配提供早筛参照。本轮 fixed 是简单两段对照，未实现完整 Hyperband，不能宣称胜过它。|
|[相关 Pandora 搜索](https://arxiv.org/abs/2301.13534)、[贝叶斯序贯复合检验](https://arxiv.org/abs/2108.10866)|观察代价和停止共同决定收益。相关候选和不完全揭示使固定独立阈值的适用条件变化，未移植最优性结论。|

[BoTorch MIT](https://github.com/meta-pytorch/botorch/blob/main/LICENSE) 适合后续连续参数和显式保真度对照，需 PyTorch 生态。[Optuna MIT](https://github.com/optuna/optuna/blob/master/LICENSE) 可作独立固定参数试验对照，需先定义中间报告的同口径资源。[Ray Apache-2.0](https://github.com/ray-project/ray/blob/master/LICENSE) 可作为并发异步调度候选。未验证具体发行包、依赖或原机兼容性。现有 worker、研究目录和证据记录已承担任务职责，本轮不安装或引入第二套调度器。实际只用 Python 标准库与 NumPy。
