# F05 长期反转：成熟rank机制与风险补偿分离（预分析冻结）

F04材料化失败停在源可用性HOLD。F05新机制强度来自长形成价格反转而非行业相对强弱/F02盈利先验/R FX阈值。同作者固定Dec2024 [FIZ档案](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/data_library_202412_archive.html)、[6 Size×Long-term Reversal原定义](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.French/Data_Library/det_6_port_form_sz_pr_60_13.html)、[许可仅学术汇总](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html)。官方表格明示每月末形成，t−60..t−13，跳过近一年；并非短频秒级，也不是36个月形成/持有的完整De Bondt–Thaler原策略。实际官方ZIP一次GET200 116,654B SHA2ff0d42…，完整1128日期标签1931-01–2024-12、真实六列value-weight header，未读经济结果，私有；旧同FIZ FF3 exact复用。

原文 [De Bondt–Thaler 1985](https://doi.org/10.1111/j.1540-6261.1985.tb05004.x)从行为过度反应解释长期反转；[Fama/French 1996](https://doi.org/10.1111/j.1540-6261.1996.tb05202.x)以共同市场/规模/价值风险模型解释长反转的重要部分，故本轮净经济与已实现risk factor诊断分开。开源 [statsmodels OLS](https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.OLS.html)及[skfolio持仓漂移](https://skfolio.org/user_guide/backtesting_and_evaluation.html)是成熟实现参考；固定三因子小线性系统无需新增依赖，使用中心化正规方程确定性求解及独立核验，沿用旧Faber step，训练期只估暴露不挑策略。实际评价不回头拟合beta、不把已实现因子当预测、不建立实际空头。主固定低rank vs 中性rank的净组合层价值，不以极端事后回报选择；反向高rank/全六/market/RF保留对照。实际风险补偿一致性仅描述，不对模型未解释部分作金融资格。

固定协议见protocol.json，完整经济评价仍待执行；未触动Stage A冻结或其他工作。
