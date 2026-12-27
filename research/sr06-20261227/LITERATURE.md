# 外部研究与开源选型｜2026-12-27

范围为实际联网取得的摘要、可见段落、文档和许可证，未逐篇复核全部证明。以下适用性判断由本轮提出。

- [Nemhauser、Wolsey、Fisher](https://thibaut.horel.org/submodularity/papers/nemhauser1978.pdf) 及 [Lazier Than Lazy Greedy](https://arxiv.org/abs/1409.7938) 的经典基数约束结论有单调次模等前提。等权再分配、净额互补与现金选择不保证满足。本轮随机交换不继承其近似比。
- [Das 与 Kempe](https://arxiv.org/abs/1102.3975) 引入次模比研究子集选择，[弱次模与受限强凸](https://arxiv.org/abs/1612.00804) 连接连续条件与特定集合目标。这里没有证明相同条件。
- [Jaggi 2013](https://proceedings.mlr.press/v28/jaggi13.html) 讨论 Frank–Wolfe 的线性子问题与对偶间隙。借用线性方向与上界思想；整数最优来自额外分支核验。
- [A Scalable Algorithm For Sparse Portfolio Selection](https://arxiv.org/abs/1811.00138) 与 [基数约束分布鲁棒组合](https://arxiv.org/abs/2112.12454) 提供优化分解参照。其权重、风险与不确定性集合不同，不能照搬速度或最优结论。
- [BOCS](https://arxiv.org/abs/1806.08838) 以组合代理引导搜索，[交互层级假设](https://arxiv.org/abs/1410.3517) 说明为何要核查弱主效应与强交互。当前合成轨迹可直接计价，先用解析结构。
- [SCIP](https://github.com/scipopt/scip/blob/master/LICENSE) Apache-2.0（8.0.3 起切换），可作后续混合整数独立对照。[HiGHS](https://github.com/ERGO-Code/HiGHS/blob/master/LICENSE.txt) MIT，可用二元选取变量及离散成本分段线性上图构成 MILP，不假定原生混合整数二次接口。[OR-Tools](https://github.com/google/or-tools) Apache-2.0，CP-SAT 需核查整数缩放与溢出。本轮未安装上述求解器或验证原机兼容性。实际实验仅需 NumPy 及标准库。
