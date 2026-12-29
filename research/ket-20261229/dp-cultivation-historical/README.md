# KET：真实历史 D/P 组合宽进、精养、严出（限定负面结果）
 
本轮承接Owner 2026-12-29 12:02 KET工程整合。它与实际培养R4持久链路结合，但D/P本次为独立真实历史研究脚本，**尚未**接入统一Worker数据型研究入口；不声称通用策略生成器已完成。
 
## 实际来源和预锁
作者公开 [Fama–French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/data_library.html)、[Dec2024 FIZ archive](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/data_library_202412_archive.html)、[Dividend Yield 构造](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_port_form_dp.html)。作者许可仅学术式汇总、图表；禁止再分发数据。使用官方作者组合月度VW total simple returns，非逐股可交易/实时PIT，前June以过去12月股息除以市值、NY控断点、每年末六月形成。六互斥组zero与正股息quintile。不得将年度重构的底层成本未知说成实际净可交易收益。文献机制参考 [Litzenberger/Ramaswamy 1979](https://doi.org/10.1016/0304-405X(79)90012-6) 与 [Boudoukh et al. 2007](https://doi.org/10.1111/j.1540-6261.2007.01226.x)，税收、风险和回购均限制对高股息组合的因果解释。
 
R2协议/源码/27人工控事前固定3e4c44e02bc69dcce17b73b25ba0f654eb7aa28c、7/7回读。原机唯一实际HTTPS GET200 198099B，原件SHA5aaaa49c29d5196672e6cac044b87d8116e00e6477e95d662bd157012a94068d，私有保留不进repo；R2初始实际title不匹配未解析任何收益即HOLD，固定36255b36362a0336864c2cee568fce9158825898。独立验证仅199行之外2处实际确定title/provenance映射修复，原计划/候选/预算/窗口/成本/门限完全不变且5个格式控制通过；R3事前固定130369d3b7a7e61ab383af15eda398aed8889613、4/4。期间0重复GET。
 
R3 dev1952–1974(276月)+1975–1994(240月)，本次固定开发锁308d76ee5faf1f6a4aadea4ab45f28170d7a363f、2/2回读，原始锁SHA023df452edea40016ce56c5a2c887c3f1ec8c7ce578969ed1d3c4be427eaa2ec；独立读回249/249。观察1995–2024(360月)，由新进程先核外部锁SHA再转换观察区间值，仅一次实际运行，未按结果调候选。历史同一已重构vintage，机械保留后段非真实前瞻/真实独立持有。
 
## 实际经济结果
四臂每4唯一候选、2段每候选、2064开发候选月步同预算。RNG是共同预固定随机样式供给的盲首候选、非随机搜优总体；ECON同4按净log选择，KNOW高分红结构先验，CULTIVATE开发前半比较两父候选并增加2未见结构邻居。全16候选槽、共7种独立身份、四提名仅1种独立身份。CULT由Q5、Q4出发，Q5前半略高，培养Q4+Q5和ZERO+Q5，最终仍选择父Q5；其余三臂也锁定Q5。未选12slots不具有本臂观察标签，保留UNKNOWN；不因全局开发不正永久剔除研究池。固定观察原结果 SHA2e72ec422e24a7d09d11d8203d951a20bfdba7797111d5d503ee4c7e77529a45。外层假设25bp：
 
|固定臂/对照|年化净log|年化波动（月样本）|月末最大回撤| 
|---|---:|---:|---:|
|四臂均Q5（同固定高D/P参考）|10.36667%|15.93966%|−62.85254%|
|EW6等权|10.92788%|14.98122%|−50.72594%|
|零收益现金参考|0|0|0|
 
主CULT−ECON=0、CI[0,0]，KNOW−ECON=0、ECON−RNG=0；不支持预先0.5%年净log增量。Q5−EW6 −56.1206bp/年，配对12月circular block CI[−456.9224,+329.0252]bp；点估计逊于等权且区间跨零。Q5外层L1较低(.0333/年 vs .2183)，但并不产生额外净收益。风险/税/因子暴露不等、底层组合成分换仓费用未知。本轮不是普遍零优势证明，也不是培养无效的普适结论；不将同一候选重复四次当四份独立证据，不为取得增益另选候选/区间。
 
实际独立有限Fraction复核两条25bp观察路径2959/2959，无差；不运行原主要科研/搜索、无新GET、无原数据公开。原始私有ZIP、文件SHA、锁及摘要留存。已产生实际真实历史研究候选供给、谱系、正负净经济档案、完整锁与观察摘要，但无额外经济优势，正式资格NOT_EVALUATED、独立真实前瞻仍未知。当作KET研究机制证据，不新增策略资格或改变PRD。下一步优先统一真实数据型接口，避免新增与本域近似的重复搜索。
 