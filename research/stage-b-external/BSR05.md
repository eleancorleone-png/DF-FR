# BSR05 流动性、滑点、容量与虚拟执行误差
状态：外部理论研究，未运行程序实验。实际回读 BSR01–03 (0e2ebd44b570e05890aec64ca94d8884717f63ab) 与 BSR04 (15f5c436e3f28a849ee6b402a7ba47f621384927) 全文。仓库 liquidity 搜索无结果，不证明无历史研究；R/FSR/ER 全量去重未完成。
## 实际联网文献
- Almgren & Chriss, Optimal Execution of Portfolio Transactions, https://doi.org/10.21314/JOR.2001.041 ：执行成本与价格风险权衡；实际检索到1999稿第10页，期望及方差分离。
- Kyle 1985, https://doi.org/10.2307/1913210 ：订单流价格响应及深度，特定均衡假设。
- Perold 1988, https://doi.org/10.3905/jpm.1988.409150 ：implementation shortfall，执行及未执行机会成本；本轮核查书目与重印简介。
- Zarinelli et al. 2015, https://arxiv.org/abs/1412.2152 ：美国股票样本对数冲击覆盖范围较平方根广。
- Bucci et al. 2018, https://arxiv.org/abs/1811.05230 ：约800万笔美国机构交易数据中线性至平方根过渡。
- Byrd et al. 2019, https://arxiv.org/abs/1904.12066 ：ABIDES 多主体交互式离散事件仿真。
不得把股票样本参数外推为 BTC/ETH 已验证规律；线性、平方根、对数作为候选假设。
## 开源文档实际调查
NautilusTrader https://nautilustrader.io/docs/latest/concepts/backtesting/fill-prices-and-matching/ ：记录订单簿不可变，liquidity_consumption 跟踪记录深度消耗。https://nautilustrader.io/docs/latest/concepts/backtesting/fill-models/ 与 https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/backtesting/fill-models.md ：内置合成订单簿不享有相同消耗跟踪；固定版本及独立账户作用域待核查。https://nautechsystems.github.io/nautilus_docs/latest/concepts/backtesting/data-and-venues/ ：L1/L2/L3 与 bar 的信息边界；L3 也不能识别未提交订单的市场反应。保留现有引擎。
HftBacktest https://hft.readthedocs.io/en/latest/order_fill.html ：回放不改变市场，部分成交及排队模型仍有假设；https://hftbacktest.readthedocs.io/en/latest/ ：L2/L3、延迟及队列。仅独立对照候选。
ABIDES https://github.com/abides-sim/abides ：内生交互仿真，非真实成交证据；https://github.com/jpmorganchase/abides-jpmc-public/blob/main/README.md 显示该分支仓库2025-06-02归档。研究储备，不引入生产依赖。固定版本、许可证、兼容性未核验。
## 独立理论与解析反例
T01 同场所、同方向、同窗口、无补充流动性或内部抵消，L为共享可用量，q_i>=0。独立成交 F_i=min(q_i,L)，联合 F_joint<=min(sum q_i,L)。L=100，三账户各80，独立合计240，联合最多100，差至少140，相对容量上限高估140%。互斥反事实可复用同路径；仅联合容量声明需要共享约束，不破坏六臂独立性。
T02 假设总成本 C(Q)=k Q^(1+beta), k,beta>0，同向共享环境，凸性及 C(0)=0 得 C(sum q_i)>=sum C(q_i)。等量 N 账户比值 N^beta。beta=.5 时 N=4,9,16,100 分别2,3,4,10倍。平均冲击假设不是峰值冲击等同总成本；无实际参数估计，不适用于相反方向、补充流动性或任意动态冲击。
T03 对模型集合 Theta，D_min=inf_theta[U_A(theta)-U_B(theta)]，若>0则给定集合内稳健排序；若差值有正有负则排名依赖模型。合成情景 A/B=12/8,6/5,-3/2，差4,1,-5。非统计置信区间；模型集合覆盖真实机制未知。
## 候选实验（未运行）
E01 独立反事实与联合容量分离，同向共享深度反例；E02 固定版本记录簿与合成簿消耗跟踪作用域；E03 线性/平方根/对数成本假设敏感性，不拟合冻结样本；E04 排队及部分成交不确定性；E05 未成交机会成本与费用、滑点、冲击重复计费检查；E06 L1/L2/L3 信息降级及缺口；E07 不同模型下六臂相对排名稳定性。均为候选，Dot 自主决定，不新增验收，不修改PRD，不触碰冻结资产，不授权真实交易。
下一轮 BSR06 长期前瞻实验的统计有效性。
