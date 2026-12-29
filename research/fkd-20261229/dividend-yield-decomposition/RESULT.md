# FKD D/P 股息率机制：分配相关成分与除息表现分解

实际完成新双源历史研究，不重复原KET D/P单变量总收益培养（URA220以后既有资产）。本轮实际使用 [French Dec2024 FIZ旧档](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/data_library_202412_archive.html) 的规模×股息率六VW月度组合含息/除息配对；[官方定义](https://mba.tuck.dartmouth.edu/pages/Faculty/ken.french/Data_Library/six_portfolios_me_dp.html)限定正股息公司，六月按规模与股息率独立分组。原件仅保存在个人研究环境，不分发；[作者条件](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/data_library.html)允许学术统计汇总。外部研究与本次结果分别处理；[Fama/French 1988](https://doi.org/10.1016/0304-405X(88)90002-7)和[Naranjo等1998](https://doi.org/10.1111/0022-1082.00082)不证明本次真实经济有效性。

## 原始运行及独立核验
- [事前锁](https://github.com/eleancorleone-png/DF-FR/tree/2a21cce0a37044bde893d64d3000ced697bcddbb/research/fkd-20261229/dividend-yield-decomposition)及独立科学预审；实取两次HTTP200，71797/71749B，原件哈希与固定ETag见[来源回执](https://github.com/eleancorleone-png/DF-FR/blob/5cb965060bb05e7f10734ba9cf2021e4eefc6f0b/research/fkd-20261229/dividend-yield-decomposition/source-receipt.json)。原VW标题匹配错误导致首次metadata exit1，未读经济数值或评分；仅修改为作者实际固定标题并锁定R1，无再GET或经济规则改变。
- 同202412版本、1170完整月(192707–202412)、6严格同序标签；当次双360月，196407–199406、199407–202406。单位未显式写百分比，保留来源原单位，不作百分点/基点、财富或收益率转换。历史版本重建、首次可得UNKNOWN，无独立OOS。
- [实际原机聚合回执](https://github.com/eleancorleone-png/DF-FR/blob/ae2faccfd45b119dddcc0a1c443b597bab144e91/research/fkd-20261229/dividend-yield-decomposition/aggregate-result.json)，一次真实计算，结果SHA 1defd61c7a03764d988690da3b8c097a01b21e6ecf8c4a077bca6f481bb90bc0。独立席已实际在原机用独立整数百分之一/Fraction算术读取私有原件复核，8640精确数值、36均值、24正负计数及24数学恒等式全部一致，最大舍入差4.444444e−51，零错误；主程序未重跑。独立源码SHA e394cbf1556eac0f4258a514aed5113cefbc899d8fdffd150a52d858bc69ccbe、回执SHA 3240aeb8568a2f9a79690da17f7e3c310814ab67b30b37e1f715dc58f3cca347。独立席未上传来源原始行。

## 核心结果：固定H−L算术月均价差（来源原单位）
|段/规模|含息(T)|除息(X)|分配相关残差(T−X)|
|---|---:|---:|---:|
|1964–1994 小|-0.020722|-0.376722|+0.356000|
|1964–1994 大|+0.109472|-0.271917|+0.381389|
|1994–2024 小|-0.086528|-0.349833|+0.263306|
|1994–2024 大|-0.066889|-0.319917|+0.253028|

四格高低含息差仅一格为正；全部十二个固定差（H−L、M−L、H−M ×两规模×两时窗）除息差均负、分配相关残差均正，但含息差九负三正。解释：在限定历史样本中，较高股息率相关的分配成分往往补偿了较低的除息表现，但未必使总收益更高。不能将高股息率单独认作净优势，不能仅以除息价格表现否定分配的潜在用途；亦不能由此永久淘汰任何局部股息机制。不是现金分红精确归因，可能包含构造/权重/再投资等差异；规模匹配不等风险/风格/行业匹配，未估计理论风险溢价、成本、税、实际执行或统计显著性。不能推到零分红/非分红股、其他国家或真实策略资格，且并未估计可交易闭环。

**使用方式**：研究生成器/因子评价需明确总收益与价格回报合同，避免只看现金分配率或除息价格一侧；新市场检验须加入实际现金流与适用成本、风险、条件匹配，并保持独立前瞻数据。保留正负结果；不将本次描述性分解宣称为工程接入、有效策略或经济优势。无Stage A冻结访问、无真实资金/订单、无PRD修改。另一并行新机制美国国债拍卖需求[来源限制](https://github.com/eleancorleone-png/DF-FR/blob/e584caee56b1605524136d6349d457c66161edc6/research/fkd-20261229/auction-demand-source-review.md)仅局部HOLD。
