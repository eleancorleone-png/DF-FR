# BSR06 长期前瞻实验的统计有效性
实际回读 BSR01–03 0e2ebd44b570e05890aec64ca94d8884717f63ab、BSR04 15f5c436e3f28a849ee6b402a7ba47f621384927、BSR05 2793ee290357f56f39b0bec08a1dfd4db26190ca 全文。历史 R/FSR/ER 全量去重未完成。外部理论研究，未运行程序实验。
## 实际联网文献
Howard et al. 2021 https://arxiv.org/abs/1810.08240 时间一致置信序列，非渐近覆盖依赖相应矩条件。
Wang & Ramdas 2022 https://doi.org/10.1111/rssb.12489 e-BH 对有效 e-values 任意横截面依赖控制 FDR。
Wang et al. 2025 https://arxiv.org/abs/2502.08539 局部 filtration 有效的 e-process 不一定在全局停止时有效；共享行情、多账户特别相关。
Xu & Ramdas https://arxiv.org/abs/2311.06412 e-LOND 在线多重检验，适用于连续产生假设，仍需有效输入。
Bailey & Lopez de Prado 2014 https://ssrn.com/abstract=2460551 DSR 选择偏差及非正态修正，不是任意依赖或持续监测的万能校正。
Bailey et al. https://ssrn.com/abstract=2326253 PBO/CSCV 策略选择过拟合诊断，非前瞻证明，时间结构需另处理。
Wang & Ramdas 2023 https://proceedings.mlr.press/v206/wang23p.html Huber 污染下稳健置信序列，有矩及污染假设。
## 开源实际核查
statsmodels https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html 支持 Holm/BH/BY 等；https://www.statsmodels.org/stable/generated/statsmodels.stats.sandwich_covariance.cov_hac.html HAC；优先复用现有依赖，当前文档0.15.0非PRD固定0.14.6。
arch https://bashtage.github.io/arch/bootstrap/timeseries-bootstraps.html stationary/circular/moving block bootstrap；当前9.0.0文档还含 local block bootstrap，常规方法要求平稳，局部方法假设缓慢变化，不能任意处理突变。候选独立研究依赖。
confseq https://github.com/gostevehoward/confseq MIT，README 明示早期开发不稳定，C++14/Boost 构建要求，参考实现而非生产依赖。未核验固定版本兼容性。
## 理论与反例
T01 M个独立真零假设检验，每项误报率alpha，P(V>=1)=1-(1-alpha)^M；E[V]=M alpha 不需独立。M=100,alpha=.05，至少一次99.408%，期望5。持续观察时检验相关，不能直接套用独立式；固定时点p值不保证任意停止有效。
T02 弱平稳序列均值方差 sigma²/n*[1+2 sum_{k=1}^{n-1}(1-k/n)rho_k]。平稳AR(1)大样本 n_eff≈n(1-rho)/(1+rho)。n=1000,rho=.8 得111.11；不是通用金融样本量。
T03 K个等方差等相关统计量均值方差 sigma²/K*[1+(K-1)rho]，K_eff=K/[1+(K-1)rho]，分母正。K=100,rho=.5 得1.98；rho=1得1。独立反事实可共用行情，但不可当作独立市场证据；与BSR05容量重复不同。
T04 序贯配对评分差 X_t∈[-1,1]，零假设 E[X_t|全局已知信息 F_{t-1}]<=0，lambda_t∈[0,1) 可预测，则 E_t=prod(1+lambda_s X_s) 为非负超鞅，条件期望逐步不增，Ville界 P(sup E_t>=1/alpha)<=alpha。不是任意收益序列均值检验；评分裁剪改变目标；延迟反馈须按实际成熟信息定义 filtration，不能假设条件均值成立。反例 X1=X2=公平±1，lambda=.5，各边际因子均值1但乘积期望1.25，证明边际有效不能任意连乘。
## 候选实验（未运行）
E01 固定时点与持续查看零假设误报；E02 候选数量及相关性与选择偏差；E03 AR1/厚尾/重叠窗口下 IID vs HAC/block bootstrap 覆盖；E04 同市场多账户伪重复与配对时间块；E05 DSR/PBO开发数据诊断与独立前瞻差异；E06 全局/局部 filtration 及延迟成熟反例；E07 动态假设流 e-LOND 与固定批次 Holm/BY/e-BH 对照。保留全部试验记录，区分预测评分与净收益、统计显著与经济价值。建议配对时间块评价六臂，不增正式实验臂。无新增治理或验收，不修改PRD，不读取冻结样本，不阻塞建设，Dot自主吸收。
下一轮 BSR07 策略生态位与多样性搜索。
