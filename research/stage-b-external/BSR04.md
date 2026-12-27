# BSR04 在线学习与延迟反馈下的专家选择
外部理论研究；未运行程序实验。基线：BSR01–03 固定提交 0e2ebd44b570e05890aec64ca94d8884717f63ab 已实际全文回读。历史资产搜索 delayed feedback 无结果，不等于不存在相关成果；R/FSR/ER 全量去重未完成。
## 实际联网文献
- Freund & Schapire 1997, Hedge, https://doi.org/10.1006/jcss.1997.1504 ：有界损失全信息专家比较。
- Herbster & Warmuth 1998, Tracking the Best Expert, https://mwarmuth.bitbucket.io/pubs/J39.pdf ：分段专家比较、Fixed Share。
- Joulani et al. 2013, https://proceedings.mlr.press/v28/joulani13.html ：延迟对随机与对抗学习遗憾影响不同，反馈可乱序。
- Herbster & Warmuth 2001, https://jmlr.org/papers/v1/herbster01a.html ：变化预测器比较。
- Adaptive hedging under delayed feedback, https://www.sciencedirect.com/science/article/abs/pii/S0925231219316133 ：延迟 Hedge/Fixed Share。
- Harvey et al. 2024, https://jmlr.org/papers/v25/22-0803.html ：无参数及分位数遗憾研究。
## 开源调查
River https://github.com/online-ml/river ，实际核查 https://github.com/online-ml/river/blob/main/river/evaluate/progressive_validation.py 的 moment/delay 接口；作为独立渐进评价参考，不强制引入。VW https://vowpalwabbit.org/tutorials/contextual_bandits.html 支持 context/action/probability/cost 与变化动作集合，部分反馈候选。固定版本、许可证及兼容性未完成核验。
## 理论
T01 反馈在 s+d_s 周期决策后揭晓，d_s 非负整数。决策 t 可用集合 M_t={s:s+d_s<t}。积压 B_t=sum_{s<t}1(s+d_s>=t)。交换求和得 sum_{t=1}^T B_t=sum_{s=1}^T min(d_s,T-s)。平均延迟不足以描述与状态变化相关的延迟；该恒等式不推出遗憾界。
T02 固定每周期相对增益 g>0、优势持续 H、可加切换成本 C 与延迟损失 D，V=Hg-C-D，正增益 iff H>(C+D)/g。若 H 已扣除延迟期，D 不得重复计入同一机会成本。仅简化情景。
T03 反例：专家净收益 -10,-20,-30，学习器 -11，相对最佳专家遗憾1但相对零收益现金差11。低遗憾不保证正收益。
文献基线：即时全信息、有界损失[0,1]、均匀初始权重的 Hedge 经典界 R_T<=ln(K)/eta+eta*T/8（Hoeffding 势函数）；不直接适用于延迟、路径依赖成交、厚尾无界损失或切换成本。Fixed Share 比较有限切换序列而非无限制事后最优。现金及拒绝遵守现有资格，不因权重更新而晋升。全信息模拟反馈不是实际成交。
## 候选实验（未执行）
E01 同合成路径比较静态、Hedge、Fixed Share，作为现有自适应臂内部研究而非新增正式实验臂。
E02 相同平均延迟、不同积压及状态相关延迟；E03 乱序、重复、缺失、未成熟反馈；E04 固定专家与有限切换比较，统一成本和信息；E05 全部专家负收益及零合格拒绝；E06 全信息与部分反馈，分别记录模拟证据及可观察性；E07 有界评分与原始净收益分开报告，检查厚尾敏感性。固定开发参数，不接触冻结样本。不得将未观测反馈填零。Dot 自主吸收，不新增治理或验收，不修改 PRD，不阻塞建设。
下一轮 BSR05 流动性、滑点、容量与虚拟执行误差。
