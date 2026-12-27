# BSR08 跨市场、资产与时间尺度迁移
实际回读 BSR01–07 五份固定归档，继承 BSR01条件效用、BSR03状态识别、BSR05成本、BSR06依赖证据、BSR07行为等价。历史R/FSR/ER全文去重未完成。未读取冻结样本。
## 联网证据
Pan & Yang 2010 https://www.cse.cuhk.edu.hk/~sinnopan/publications/TLsurvey_0822.pdf 迁移相关性与负迁移。
Sugiyama et al 2013 https://www.ms.k.u-tokyo.ac.jp/sugi/2013/NonstationarityReview.pdf 协变量漂移与重要性加权。
Zhao et al 2019 https://proceedings.mlr.press/v97/zhao19a.html 边际对齐不保证联合低误差；Ben-David界通过该文及 https://blog.ml.cmu.edu/2019/09/13/on-learning-invariant-representations-for-domain-adaptation/ 间接核查。
Arjovsky et al 2019 https://arxiv.org/abs/1907.02893 IRM 寻找跨训练环境共享最优预测器；Rosenfeld et al https://arxiv.org/abs/2010.05761 反例显示不保证域外泛化。
Negative Transfer survey https://www.ieee-jas.net/en/article/doi/10.1109/JAS.2022.106004 区分协变量、条件、标签漂移，讨论多任务负干扰。
WILDS https://cs.stanford.edu/~jure/pubs/wilds-icml21.pdf 域外评价基准，非金融实证。
## 开源
SKADA https://scikit-adaptation.github.io/ 提供重加权、CORAL、子空间及sklearn管道；ADAPT https://github.com/adapt-python/adapt 支持迁移但README列TensorFlow等较重依赖；WILDS https://wilds.stanford.edu 为评价设计参考。优先现有简单局部模型、共享模型及加权基线；不强制新增依赖。固定版本许可证兼容性未核查。
## 理论
T01 协变量漂移且目标边际绝对连续于源边际、条件标签分布相同，则目标风险 R_T=E_S[w(X) loss]，w=dP_T/dP_S。若条件漂移则不成立。反例 X公平二元，源Y=X，目标Y=1-X，边际完全相同，源分类器目标错误率100%。无目标标签时两机制不可区分。
T02 重要性权重集中诊断 ESS=(sum w)^2/sum w²，非负且非全零。1000个权重中一个100、其余1，ESS=1099²/10999≈109.81。此为权重集中指标，不是相关时间序列的独立样本量；裁剪改变目标风险，须记录偏差。支持集缺失不可由重加权解决。
T03 共享参数偏差方差权衡：源/目标独立无偏均值估计，方差v_s,v_t，真实均值差delta，混合估计 (1-a) target+a source 的目标MSE=(1-a)^2 v_t+a²(v_s+delta²)，最优a=v_t/(v_t+v_s+delta²)。a>0时优于目标单独估计 iff a<2v_t/(v_t+v_s+delta²)。未知delta不能以目标测试集调参。例v_t=1,v_s=.1,delta=3,a=.5，MSE=2.525>1。多任务共享并非必然有益。
T04 弱平稳可加收益的h期方差=h gamma0+2 sum_{k=1}^{h-1}(h-k)gamma_k。仅零自协方差等条件下方差线性缩放；两期rho=.8时方差3.6 gamma0而非2 gamma0。不同时间尺度的费用、持仓、标签成熟及重叠窗口须重新定义。预测迁移不等于净效用迁移：同毛增益3bp，源成本1bp、目标成本5bp，净增益+2/-2bp，纯解析反例。
## 候选实验 未执行
E01 边际相同条件反转；E02 支持集缺失及权重集中；E03 局部/完全共享/部分共享等预算对照；E04 资产/场所留一与独立未来时间块，目标开发与测试隔离；E05 时间聚合及重叠标签成熟；E06 相同预测不同费率深度的净效用反转；E07 跨域配对效用及最差域表现，相关市场不算独立证据。域定义含资产、场所、时间尺度、信息可得时间、费用、合约与执行模型。报告每域结果与负迁移差值，不能只报平均值。仅现有合法数据范围或新合成数据，Dot自主吸收，不新增验收、不修改PRD、不读取冻结样本、不阻塞建设。下一轮BSR09自主科研闭环。
