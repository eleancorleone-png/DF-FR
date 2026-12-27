# BSR01–BSR03 外部科研补录
状态：理论成果归档；程序实验未执行；历史 R/FSR/ER 去重未完成。依据对话中已形成的研究，非新增实证。PRD 基线 027538412b76330fb19f76606f45f55a43b39f24，vision/prd/DF-FR-PRD-STAGE-B-PRELAUNCH-DRAFT-20261227.md。以下书目与项目为可追溯参考，补录时未重新联网核验版本及许可证。
## BSR01 动态匹配
对称双状态、等先验、线性效用：正确效用 a、错误损失 b、识别率 q、额外成本 c。动态效用 qa-(1-q)b-c，静态等权 (a-b)/2，增量 (q-0.5)(a+b)-c。正增益 iff q>0.5+c/(a+b)。a=b=10 时，q=.9,c=1 增益7；q=.7,c=3 增益1；q=.7,c=5 增益-1；q=.95,c=10 增益-1；q=.5,c=0 增益0。均为解析反例，非回测。
参考：Giacomini & White (2006), Tests of Conditional Predictive Ability, Econometrica；Joulani et al. (2013), Online Learning under Delayed Feedback, https://proceedings.mlr.press/v28/joulani13.html 。
项目：https://github.com/statsmodels/statsmodels （优先复用）；https://github.com/VowpalWabbit/vowpal_wabbit （部分反馈候选）；https://github.com/online-ml/river 、https://github.com/hmmlearn/hmmlearn 、https://github.com/scikit-learn/scikit-learn （候选）。
全信息虚拟反馈优先简单专家基线，部分反馈才考虑 bandit；虚拟反事实并非真实成交。保留 PRD 六臂：固定策略+现金、静态组合、因果规则、冻结概率匹配、自适应专家、随机负控。建议同路径同风险同信息同成本，多种子比较状态误差、反馈成熟延迟、切换成本、拒绝率、条件效用和静态基准差值。预测与净效用分别评价。
## BSR02 前瞻影子验证
参考：Gneiting, Balabdaoui & Raftery (2007), Probabilistic forecasts, calibration and sharpness；Gneiting & Raftery (2007), Strictly Proper Scoring Rules, Prediction, and Estimation。先固定预测及版本，再观察目标，最后评价；Brier、log loss、CRPS、pinball、覆盖率及区间评分按目标选用，PIT 用于分布校准。
项目：https://github.com/nautechsystems/nautilus_trader （保留）；https://github.com/nkaz001/hftbacktest （回放局限参考）；scikit-learn、River、https://github.com/scikit-learn-contrib/MAPIE 、https://github.com/properscoring/properscoring （候选）。
T01 观测等价性：模拟收益 f(X,A,theta)，真实反事实收益 g(X,A,Q,I,L)，排队、冲击、延迟可能不可观测。相同公开成交量100，排队靠前与靠后可能导致不同成交。被动观察一般不能唯一识别真实执行误差。
T02 固定毛收益 G、可加成本 C∈[Cmin,Cmax] 时，净收益∈[G-Cmax,G-Cmin]。仅为假设敏感性范围，非置信区间。成交数量变化时不能直接套用固定毛收益假设。
沿用 OBSERVED/INFERRED/SIMULATED/MOCK/FUTURE_ACTUAL(禁用)。真实行情不等于真实成交；核查固定版本撮合配置、共同流动性、时间可得性。候选实验 E01 前瞻/事后对照；E02 成交模型敏感性；E03 观测等价排队反例；E04 校准与虚拟收益分离；E05 共享流动性；E06 缺口延迟恢复；E07 冻结预测渐进评价。
## BSR03 状态识别与非平稳
参考：Hamilton (1989), A New Approach to the Economic Analysis of Nonstationary Time Series and the Business Cycle；Adams & MacKay (2007), Bayesian Online Changepoint Detection, https://arxiv.org/abs/0710.3742 ；Bifet & Gavaldà (2007), Learning from Time-Changing Data with Adaptive Windowing。BOCPD 的分段模型假设与 ADWIN 的统计保证不能直接外推至相关厚尾市场。
T01 等先验二元状态的 Bayes 最优准确率 q*=(1+TV(P0,P1))/2。结合 BSR01，最大增量=(a+b)TV/2-c；正增益要求 TV>2c/(a+b)。P0=P1 时无法优于随机识别。P 应代表实际可用信息的联合分布。
T02 固定状态寿命 L、检测延迟 d∈[0,L]、每周期增益 g、延迟损失 h、切换成本 C，V=gL-(g+h)d-C。g+h>0 时正增益要求 d<(gL-C)/(g+h)。未切换时不应扣除未发生的切换成本；该公式针对实际发生单次切换的情景。
T03 独立且同误报率 alpha 的 N 次检测，至少一次误报概率 1-(1-alpha)^N。alpha=.01,N=100 为63.40%，N=1000 为99.9957%；相关检测不能直接套用。关注平均误报间隔及适应成本。
项目：statsmodels 优先；River ADWIN 候选；https://github.com/deepcharles/ruptures 离线对照；hmmlearn 候选。核查固定版本 predict 的 probabilities 默认值；smoothed 不可用于前瞻，filtered 也须保证参数拟合无未来信息。
候选实验 E01 分布重叠；E02 状态寿命×延迟；E03 无变点误报；E04 filtered/smoothed 与拟合时间；E05 固定/频繁适应；E06 突变渐变周期伪漂移；E07 数据漂移与条件效用漂移分离。
## 综合与协作
信息可识别性、时间有效性、经济净增益、独立前瞻证据构成理论分析链，不是新增验收规则。Dot 自主按工程进度吸收成果及决定实验；不等待实验，不修改 PRD、冻结样本、策略或代码，不授权真实交易。所有实验尚未运行，历史资产去重及固定版本兼容性仍待核查。下一轮 BSR04 在线专家学习与延迟反馈。
