# BSR09 自主金融科研闭环与科学发现效率
实际读取默认分支 BSR01–08 六份完整归档。FSR10 搜索无匹配，R/FSR/ER 原文去重未完成。未读取冻结样本，未运行程序实验。
## 外部证据
King et al 2004 https://www.nature.com/articles/nature02236 机器人科学家实现假设与实验循环；综述 https://pmc.ncbi.nlm.nih.gov/articles/PMC5453429/ 讨论主动选择实验降低识别成本。非金融实证。
Successive Halving/Hyperband 通过 https://automl.github.io/neps/master/reference/search_algorithms/multifidelity/ 与 https://optuna.readthedocs.io/en/v3.6.2/reference/generated/optuna.pruners.HyperbandPruner.html 核查；依赖低高保真关联，不能默认早期金融表现代表长期表现。
Balandat et al 2020 https://proceedings.neurips.cc/paper/2020/hash/f5b1b89d98b7286673128a5fb112cb9a-Abstract.html 贝叶斯优化与知识梯度；https://botorch.readthedocs.io/en/stable/acquisition.html 成本感知多保真知识梯度；https://botorch.readthedocs.io/en/stable/models.html 多保真GP。贝叶斯实验设计与VOI原始文献未独立核查，以下为自行推导。
## 理论
T01 给定假设H、现有证据D、实验结果Y，期望信息增益 I(H;Y|D)=H(H|D)-E_Y H(H|D,Y)。公平二元假设，准确率q的对称观测信息量1-h2(q) bits。q=.9为.531，q=.6为.029。若成本分别10与1，单位成本.0531与.029；信息量不等于经济决策价值。决策价值 EVSI=E_Y max_a E[U(a,H)|D,Y]-max_a E[U(a,H)|D]，固定动作集下非负（可忽略信息）。若所有结果均不改变最优动作，EVSI=0，即使信息增益正。成本须同效用单位，不能直接减比特。
T02 重复证据：I(H;Y1,Y2|D)=I(H;Y1|D)+I(H;Y2|D,Y1)。若Y2为Y1确定性复制，第二项0；独立复现可有正值。负面结果可减少不确定性，但不显著不等于证伪，需区分低功效、反例、工程失败、未完成。
T03 多保真筛选：低保真L_i与目标F_i若满足统一误差界 |L_i-F_i|<=epsilon，则L_j-L_i>2epsilon推出F_j>F_i。无此界不能保证。反例A早期+5最终-5，B早期-1最终+10，减半淘汰B。若每轮保留真正优质候选的条件概率r_j，则最终保留概率为prod r_j（链式法则，无需独立），五轮各.9得.59049。保留随机完整评价对照，估计误淘汰，非新增验收。
T04 单位成本贪心不保证全局最优：预算4，实验A成本3价值5，B/C各成本2价值3，A比率最高却总价值5<6。互补性反例：独立公平位H,Z，Y1=Z,Y2=H xor Z，单项信息均0，联合1 bit。故保留成组实验和随机探索候选；不假设信息增益普遍次模。
## 技术选型
复用现有RunSpec/SQLite任务与事件、DEAP、统计组件；零LLM闭环仅在预定义假设语言、生成算子、评价函数、资源约束内自动提出可检验候选，不能宣称开放式理论创造。Optuna 3.6.2 文档 https://optuna.readthedocs.io/en/v3.6.2/reference/generated/optuna.pruners.SuccessiveHalvingPruner.html 支持ASHA；仅独立候选，不新增任务权威。BoTorch为复杂成本感知实验设计储备，不默认引入。固定版本许可证兼容性未核查。
## 候选实验（未运行）
E01 等预算随机/信息增益/决策价值选择；E02 重复证据与独立复现；E03 低高保真排名反转及误淘汰率；E04 固定预算与多保真墙钟/有效发现对照；E05 互补实验与贪心失败；E06 负面结果复用与重复率；E07 零LLM有限假设空间的覆盖、否证及独立前瞻验证。开发筛选与前瞻证据分离，继承BSR06多重比较、BSR07行为去重、BSR08域边界。候选指标：单位CPU小时独立支持/否证数、重复率、误淘汰率、证据成熟延迟；不得把未完成算负结果或把实验数算发现数。Dot自主吸收，不修改PRD、不新增治理、不阻塞Stage B。下一轮BSR10综合研究与工程映射。
