# BSR07 策略生态位与多样性搜索
实际回读 BSR01–06 四份固定归档（0e2ebd44b570e05890aec64ca94d8884717f63ab、15f5c436e3f28a849ee6b402a7ba47f621384927、2793ee290357f56f39b0bec08a1dfd4db26190ca、4b58a24986efdd8217e53e09f012a4d7b23f8cab）。DEAP 历史搜索无结果；R/FSR/ER 全量去重未完成。W5 依据此前读取的 PRD 基线，不解除冻结。
## 实际联网调查
Mouret & Clune 2015 https://arxiv.org/abs/1504.04909 MAP-Elites 按行为描述符分格保存精英；并非金融实证。
Lehman & Stanley 2011 https://pubmed.ncbi.nlm.nih.gov/20868264/ novelty search 以行为新颖性缓解欺骗性目标；纯新颖性不保证质量。原文 https://gwern.net/doc/reinforcement-learning/exploration/2011-lehman.pdf 讨论 k近邻距离及 Goldberg & Richardson 1987 fitness sharing，后者仅间接核查。
Pugh et al. 2016 https://www.frontiersin.org/journals/robotics-and-ai/articles/10.3389/frobt.2016.00040/full QD 与局部竞争、结构化生态位。
Deb et al. 2002 NSGA-II 经 DEAP 官方文档 https://deap.readthedocs.io/en/stable/api/tools.html 核查，非支配排序与拥挤距离；目标空间多样性不等于行为多样性。
Mouret & Maguire 2020 https://arxiv.org/abs/2003.04407 多任务 MAP-Elites；跨市场迁移仍需独立验证。
DEAP https://github.com/DEAP/deap 支持强类型 GP、谱系、并行评价、NSGA-II；保留现有组件。pyribs https://docs.pyribs.org/en/stable/api/ribs.archives.html 及 https://docs.pyribs.org/en/latest/api/ribs.archives.CVTArchive.html 提供网格、分类、CVT档案；候选参考，不默认引入。固定版本许可证兼容性未核查。
## 独立推导
T01 给定开发情景集合 S、确定性执行环境和相同初始状态，定义行为向量 b(pi) 为各情景的完整动作/持仓/成交/成本轨迹。b相等构成相对于S的等价关系；N个基因型仅K个不同轨迹，重复比例1-K/N。100个语法变体同轨迹则99%重复。有限S等价不推出未来等价；近似距离阈值不具传递性（0,.09,.18，阈值.1）。应区分语法规范化、精确轨迹指纹、近似聚类，保留谱系与全部试验记录。相同收益不代表相同风险轨迹。
T02 固定网格M个生态位，独立均匀采样n次，期望覆盖率1-(1-1/M)^n，M=100,n=100约63.4%；非均匀概率p_j则期望占据数=sum_j[1-(1-p_j)^n]。均匀分布最大化该期望（凹性）。每维10格，2维100格，6维100万格；1000次评价最多覆盖0.1%六维格。覆盖率取决于描述符、分辨率及可达区域，不是经济有效性。
T03 固定候选库中每个生态位选最高开发评分，若m个独立真零候选评分噪声为标准正态，P(max Z>z)=1-Phi(z)^m。m=100,z=1.645约99.4%；与BSR06相连。QD增加精英数量不自动增加证据，去重不能抹去已发生的筛选。QD score=sum occupied(q_i-offset)，改变offset会按占据数改变排名；例A两格各3、B一格7，offset=0时B胜，offset=-2时A胜(10 vs9)。固定offset与网格，另报覆盖和质量。
T04 有限状态、每状态效用u(pi,s)，库扩展的事后oracle V(A)=sum_s p_s max_{pi∈A}u(pi,s) 单调不减且边际收益递减（max 的增量为正部，较大库基线更高）。但真实因果选择有误识别、反馈延迟及成本，oracle只是上界（相同效用定义且忽略额外选择成本）。反例两等概率状态，专家收益(1,-1),(-1,1)，oracle=1，随机选择=0，额外成本.1后=-.1。连接BSR01/03/04。多样性只有在可识别且可利用时才有价值。
## 候选实验（未运行）
E01 语法变体、相同收益不同轨迹、开发等价未来分叉；E02 固定描述符及分辨率敏感性；E03 保留W5普通/生态位×固定/动态2×2及随机基线，等评价预算、种子、时间块、记录墙钟；E04 每千次评价新增行为类与合格类、覆盖、质量、重复率；E05 多重筛选偏差与独立前瞻；E06 oracle上界与因果匹配差距、成本；E07 跨状态/市场行为指纹稳定性。候选描述符：换手、持仓暴露、持仓时长、条件响应；仅开发数据确定，避免把收益本身当唯一行为描述符。动态网格变更需记录版本，不直接比较不同网格覆盖率。无新增验收、无PRD修改、不读冻结样本、不授权真实交易；Dot自主吸收。下一轮BSR08跨市场资产时间尺度迁移。
