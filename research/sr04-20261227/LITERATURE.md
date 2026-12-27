# 外部证据索引｜2026-12-27

检索层级为论文摘要、论文可见段落、项目文档和许可声明，未逐篇复核证明或进行第三方安装测试。右列为本轮判断，非论文对 DF-FR 的结论。

|外部材料及可核内容|适用界限|
|---|---|
|[Djehiche 等，多模式切换](https://arxiv.org/abs/0707.2663) 有限期、适应信息的过程与转换成本，Snell 包络和相互关联障碍问题|可比较立即干预与继续等待。不能忽略持仓、未知成交及可行动作。|
|[固定和比例费脉冲控制](https://epubs.siam.org/doi/10.1137/S0363012900376013)、[小固定费渐近](https://arxiv.org/abs/1306.2802) 后者采用恒定机会集、CRRA 和小固定费|干预时刻与幅度应联合选择。不能直接移植渐近边界。|
|[连续时间均方差](https://arxiv.org/abs/0906.0678)、[搜索摩擦与比例成本](https://arxiv.org/abs/2101.09936) 区分买、卖和不交易区域|具体边界依效用、成交机制及时域。band 仅为启发式。|
|[Li 等 TCO](https://ink.library.smu.edu.sg/sis_research/3759/)、[Uziel 等在线组合](https://proceedings.mlr.press/v108/uziel20a.html) 在线更新可显式纳入交易费和不同预测尺度|概率单纯形权重的距离未必等于实际成交。|
|[Boyd 等多期交易](https://web.stanford.edu/~boyd/papers/cvx_portfolio.html) 收益、风险、交易与持有成本一起优化，预测多步只执行首步|适合给凸模型做离线基线。固定启动费、离散手数破坏简单凸性。joint 为单段近似，未解完整 MPC。|
|[执行风险与冲击](https://business.columbia.edu/sites/default/files-efs/citation_file_upload/exec-cvar-2022.pdf)、[市场冲击讲义](https://www.imperial.ac.uk/media/imperial-college/research-centres-and-groups/cfm-imperial-institute-of-quantitative-finance/events/Lillo-Imperial-Lecture3.pdf) 快成交与价格风险权衡|合成二次项没有从真实订单簿标定，不含永久冲击或市场反馈。|
|[显式持续期模型](https://arxiv.org/abs/1909.05800)、[在线变化点剩余寿命](https://arxiv.org/abs/1902.04524) 扩展持续期状态和剩余时间预测|仅前向递推。信号游程受噪声切碎，不代表真实市场持续时间。|
|[Jacobs 等专家混合](https://www.cs.toronto.edu/~hinton/absps/jjnh91.pdf) 门控及局部任务分工|分类门控概率没有经济最优保证。soft 使用两权重 (1±s)/2，没有训练神经模型。|
|[有限切换专家选择](https://arxiv.org/abs/1803.01548)、[Smoothed Ader](https://arxiv.org/abs/2102.06933) 前者区分全信息和 bandit，后者对相应凸损失、移动成本和比较者路径长度 P 给出 O(√(T(1+P))) 动态遗憾阶|不能把按身份收费、按距离收费和实际成交混用。若 P 随 T 线性增长，该界不保证平均遗憾趋零。|

## 开源实现筛选

- [CVXPY](https://github.com/cvxpy/cvxpy) Apache-2.0，Python 离线凸优化首选。可固定小型线性加二次费用问题对照解析阈值。求解器许可、容差、编译依赖另核；浮点结果不作正式账本。
- [Cvxportfolio 包声明](https://github.com/cvxgrp/cvxportfolio/blob/master/pyproject.toml) GPLv3，[1.1.1 费用文档](https://www.cvxportfolio.com/en/1.1.1/costs.html) 有线性、每股与非线性冲击参数。适合独立对照，不默认引入发行包或套用股票参数。
- [hmmlearn](https://github.com/hmmlearn/hmmlearn) [BSD-3-Clause](https://github.com/hmmlearn/hmmlearn/blob/main/LICENSE.txt)，有限维护。可作几何寿命对照，不能以全序列解码代替在线过滤。[hsmmlearn](https://github.com/jvkersch/hsmmlearn) 显式持续期，GPLv3，仓库已归档，只作参考。
- [universal-portfolios](https://github.com/Marigold/universal-portfolios) 可比较在线基线，本轮检索未可靠确认目标发行物许可，未采纳。双专家软路由与离散 Bellman 小例用标准库即可。
- 上述为接口及模型层判断，未核定具体发行包组合、依赖树或与原机的二进制兼容性。SR04 实际脚本只使用 CPython 标准库。
