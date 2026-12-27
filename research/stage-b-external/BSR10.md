# BSR10 统一科研理论与工程综合审查
2026-12-27。限定文档审查，非独立程序复验。实际全文读取BSR01–09七份文件，blob依次63e16a1bfb7d445732f138dac42bf188c1edefbc、7603958cf04a3c1531107541b8170f3b19d5cd3d、502cc278a97a9ab3d6a5e1be3f845444727c26dd、eea7c4e2b806f86ca479b2347a64a5d79fc21f67、812278089d5d872baf1240fe3e217d63497dcc17、7b76ba3a1f6f995833dea2c145e2ee34e9a05d86、bfad4ea006d75038cb15a765f3361e3b451bfa5a。PRD草案blob d02d9f47bb4fce4ec92b207a48867883408eadee 全文。最新工程观察固定35fa3354d9feb3a091dce919be2fb4b8a662c059，实际读W0/W1-1/W1-2 receipts与runtime/README.md，比较0275384至35fa335的文件清单。历史实际读P1C shared_recovery.py blob 0678819373ce3479a199acbeb04b368b6fa40b31，FSR综合审查完整创建diff 4a771d4a719dc23a7e3976b0198a61c1fff8ed4c，ER综合审查完整创建diff 1cd51c7d09f2539a33a746b81290869f673349bb，R25 P2I README及部分diff f566e1800f53f9727aeb47937caa8c629b5132da。历史各轮原文未全读，不将历史审查的读取冒充本轮读取；关键词搜索无匹配，改用commit搜索找到上述资产。
## 本轮联网复核
Gneiting/Raftery 2007 https://doi.org/10.1198/016214506000001437 proper scoring不等于经济收益；Joulani 2013 https://proceedings.mlr.press/v28/joulani13.html 延迟影响依学习设置而异；Howard https://arxiv.org/abs/1810.08240 时间一致覆盖有条件；Mouret/Clune https://arxiv.org/abs/1504.04909 QD非金融实证；Zhao https://proceedings.mlr.press/v97/zhao19a.html 域对齐不足。Nautilus nightly https://nautilustrader.io/docs/nightly/concepts/backtesting/fill-prices-and-matching/ 与 https://nautilustrader.io/docs/nightly/concepts/backtesting/fill-models/ 记录簿不可变、消耗追踪、合成簿例外见develop https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/backtesting/fill-models.md；不是rc11功能证明。其他原始书目沿用各轮，未逐篇重新核验。
## 数学审查与纠错
01 对称等先验线性效用公式正确，a+b>0，成本非负，静态等权不是任意最优静态；阈值>=1时严格增益不可达。
02 观测等价反例成立但非所有市场均不可识别；固定毛收益成本区间仅敏感性，不是置信区间；预测评分不推出净收益。
03 TV界成立于等先验二元状态，实际可用信息；延迟式仅单次实际切换，若阈值非正无正增益；独立误报式不能用于相关监控。状态标签不可观测时不能直接测真实识别率。
04 积压恒等式按决策后揭晓约定正确；Hedge界仅即时全信息有界损失；现金反例成立；延迟成本不能重复扣除。
05 共享流动性界、凸成本比值及模型集合稳健排序成立于原假设；N^beta是联合/独立成本比，不能估真实冲击；模型集合不保证包含真实机制。
06 多重检验概率、均值方差、等相关ESS及超鞅反例正确；等相关需合法协方差 rho>=-1/(K-1)，零方差时ESS退化；e-process条件零假设强于无条件均值零，不能随意累乘。固定样本p值不保证任意停止。
07 行为等价、覆盖期望、正态最大值及QD offset反例正确；oracle上界只针对固定状态效用表、非空库、无路径依赖额外成本；不能推出真实动态策略上界。近似聚类非严格等价。
08 权重ESS算术修正1099²/10999=109.8100736（约109.81，原值正确）；共享MSE例2.525正确，独立性必要，相关时加2a(1-a)cov；方差聚合适用可加收益而非直接复利；目标条件反转成立。
09 信息增益与EVSI、链式法则、误淘汰乘积、互补实验及贪心反例成立。EVSI需固定动作集、同一概率模型及可积效用；q=.9为.5310 bit，q=.6为.02905；随机搜索不是无偏统计推断，只是无定向搜索基线。零LLM仅有限形式语言，不证明开放科学发现。
## 统一理论（分析框架非新门槛）
给定可用信息F、候选集合A、固定单期效用U，最优信息价值 V(F,A)=E[max_a E(U(a)|F)]-max_a E U(a)>=0；由条件期望与max凸性得证。若F包含于G，则V(G,A)>=V(F,A)（同一动作集且可忽略额外信息）。净增益需扣除信息、选择及执行增量成本；实际有限学习器可低于基线。例两状态对称收益±1，信息完全准确但增量成本1.1，最优信息选择毛增益1，净-0.1；若可拒绝获取信息则选择不获取。不是动态路径依赖金融系统普遍定理。统一链：可识别信息→因果时间→候选多样性与选择→执行/成本→统计证据→域迁移→科研预算反馈。预测、虚拟经济效用、真实成交证据分别报告。禁止把理论上界或合成精度当真实资格。
## 工程映射与去重
W0 25/25 scoped synthetic CLI；W1-1 R1 14/14 single-host exact replay；W1-2 17/17 synthetic RKA logical known/effective/revoke, ESA always refused; runtime0.1.2 Python3.12.16 SQLite3.55.0, zero new deps. 仅回执阅读非重跑。真实时间、长worker、实际金融账本、native/fast接入、真实行情、HA、控制台未在新runtime证明。旧资产据FSR/ER审查：946860 tape callbacks、23040静态book查询不同场所不可拼接；90 funding rate/time匹配、720 funding-only posts；R25 P2I 64新+32旧合成单订单96配置，3k/30k机械边界非真实容量；ER04/R32已有暴露/谱系/配对/多重比较；ER07 RNG混杂须修正；FSR09/10已有闭环方案。不得重跑已验证机械测试或再建权威调度器。
合并候选实验族（非强制数量）：
A 时间/证据/恢复：BSR02 E01/E06/E07、03 E04、04 E02/E03、06 E06、08 E05；复用W0/W1及P1C，真实可得时间仍未证实。
B 六臂前瞻：BSR01、02 E04、03 E01/02/03/05/06/07、04 E01/04/05/06/07、07 E06；保留原六臂，现金及零合格仅拒绝证据；依赖合法新数据与真实资格。
C 执行不确定性：BSR02 E02/03/05、05 E01–07、08 E06；复用P2I及同场所数据，不重跑机械容量；共享容量与互斥反事实分开。
D 统计：BSR06 E01–07、07 E05、08 E07；复用R32/ER04，配对块、有效序贯证据、选择历史；不读取冻结样本。
E 搜索与预算：BSR07 E01–04、09 E01–07；复用DEAP及任务系统，保留原2x2与随机基线；W5冻结结束及新范围批准后才做新搜索。
F 迁移：BSR07 E07、08 E01–04/E07；先合成或已许可开发范围，目标域独立前瞻后才支持迁移。
优先级：立即吸收A的契约语义、C的证据边界、D的统计设计及负面记录，不新增schema或门槛；随W2合法数据/集成进度开展B/C/D；W3展示真实状态、W4复用P1C长任务恢复；E/F按批准范围及边际价值，不挡W0–4。无新增费用。保留statsmodels/DEAP/Nautilus既有选型，River/pyribs/arch/Optuna/BoTorch仅参考，不默认安装；固定版本许可证兼容性未复核。
未来C仅复用数据类型、时间语义、独立复核、虚拟与mock证据区分，另行批准，不启动。经济学实验室可复用异质主体、共享稀缺资源、凸成本、相关冲击、信息不对称、内生反馈与科研方法；真实经济需生产消费劳动信用制度和存量流量一致模型，金融虚拟账本不等于宏观经济。
## 状态
BSR10文档审查限定完成；历史R/FSR/ER原始全量去重、最新未提交工程、独立代码全审、固定依赖核验及程序实验未完成。Stage A HOLD/B NOT_RUN/C NOT_AUTHORIZED按固定回执；不改PRD、不新增治理、不读冻结样本、不阻塞建设。Dot自主吸收。
