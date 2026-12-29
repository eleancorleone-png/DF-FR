# FKD NI：融资稀释高尾部固定组合排除，双历史段正向限定证据
新经济机制基准，非策略生成/排名搜索。NI 作者定义：[French NI](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/Data_Library/det_port_form_NI.html) 年末六月按前年至去年末拆股调整流通股数 log 变化；[Fama–French 2016](https://doi.org/10.1093/rfs/hhv043) 七组负、零、五正发行分位，较早论著分组可能不同，[Pontiff–Woodgate 2008](https://doi.org/10.1111/j.1540-6261.2008.01335.x) 历史关联边界。实际 FIZ Dec2024 作者数据一次 GET200 124064B，SHA2135f3fb57323054d7c84fe9096ae01406123f9233074c611712104d886b50ae，源preflight元数据固定 dd89dddf673170b875858b8e18f430c2b60f3091，VW Monthly 七组精确列1–7（负、零、P1–P5 正组；后10十分位重叠排除），实际连续738月，两个预固定180月窗，coverage SHA11d408b7b543c092b3229e13c5481d55491cc79539d4b8e47e98defb0130b2d9，无值转换。来源同 FIZ CMPT_EP_CFP_OP_INV_NI_AC_RETS 生产格式的百分比月总收益合同继承性解释明确，NI preamble未直接写百分比，不据数值大小猜单位；结论以该格式假设为条件。作者[使用条件](https://mba.tuck.dartmouth.edu/pages/faculty/Ken.French/data_library.html)仅学术汇总，完整原始保留本机，禁再分发。

预登记固定源捕获/标签协议，DEV 199307–200806，OBS 200907–202406，12月空窗，历史同一重构版。七固定策略 EW7、EW6_EX_P5、P1_4、P5_ONLY、NEG_ONLY、ZERO_ONLY、人工零现金；0/25bp假设外层目标L1含现金，月度等权再平衡与作者年六月形成分开。相同现金重置，七条全部观察，无排名/选择、不靠增加候选通过率。真实 R5 原安装包/source map/离线依赖复用，metadata-only wheel，私有任务与数据不上传。实际 DEV gen1七条14评估2520月步，DB1/1/1/0，[实际固定证据](https://github.com/eleancorleone-png/DF-FR/blob/797a9e5326fec131dab6476b19778f73fa658db0/research/fkd-20261229/net-issuance-tail/r2/development-safe-receipt.json)；独立核实际同库 claim、spec、receipt、锁及尚未观察，外部锁 ed89d190aa9b851d6633b2b5dccc9addf19223e1eaf118a7f75135e97417c8c2。唯一实际 OBS独立任务同锁，7/7完整标签，14评估2520月步，DB2/2/2/0，重复drain0、注册拒绝，七域实际查询；[安全回执](https://github.com/eleancorleone-png/DF-FR/blob/54eacceadc41d0873de636dacdc5f429b5077d9b/research/fkd-20261229/net-issuance-tail/r2/observation-safe-receipt.json)。无新GET/真实执行/正式部署或资格改变，first availability UNKNOWN，正式资格 NOT_EVALUATED，独立金融 NOT_ESTABLISHED。

## 实际聚合经济结果（年化净 log %/月末最大回撤，假设25bp）
|策略|DEV净log|DEV DD|OBS净log|OBS DD|
|---|---:|---:|---:|---:|
|EW7|9.596317%|−40.8792%|13.775398%|−24.1595%|
|EW6_EX_P5|10.652572%|−35.4566%|14.459279%|−23.7705%|
|P1_4|10.430883%|−41.6245%|14.064389%|−24.6039%|
|P5_ONLY|2.986418%|−67.3821%|9.283979%|−43.8510%|
|NEG_ONLY|11.520062%|−22.4778%|14.191872%|−23.0691%|
|ZERO_ONLY|10.036107%|−27.0349%|15.881405%|−22.5797%|
|CASH_ONLY|0%|0%|0%|0%|

主预定 EW6−EW7 0/25bp 年净log：DEV +105.54/+105.63bp，OBS +68.07/+68.39bp；两段均正。次对照 P1–4−P5 DEV +748.11/+744.45bp，OBS +481.94/+478.04bp。主外层L1/年 DEV .3013 vs .3047、OBS .2955 vs .3084，费前已正，外层费用非主要来源。负/零发行组排序在两段不同，不能推断整个发行量单调的价值规律。主比较已固定，风险暴露未匹配；组合DD较低不等独立风险调整alpha。
独立实际源核用独立 Decimal64 漂移、成本乘法、NAV/DD算法，不调用主R5；原ZIP/preamble/CRC，360月×7×2=5040期步，232个汇总字段/主次差全部一致，最大差 DEV7.99e−15、OBS1.42e−14。实际DB两 task completed / 两 receipt / 两 gen1 committed / 0正式资产、前后哈希不变，seal吻合。0额外GET或Worker、0原始数据披露。探索性后验描述区块区间（非预登记检验、未作多重校正）：2000次配对12月circular block，25bp年净log主差 DEV[35.94,192.59]bp，OBS[2.52,133.32]bp；次DEV[281.05,1262.98]bp，OBS[−1.30,946.36]bp。仅为已暴露双历史段的范围证据，不能作为独立未来显著性或事前策略资格。

## 科研解释与边界
- 该固定经济机制在两段的历史组合层对照提供了正向增量（不是自主搜索冠军），说明「所有历史候选空间均无经济机会」不是正确的全局结论。高发行尾组在这两个固定域的历史表现弱；条件性负尾部知识可进入生成/组合研究，而非永久排除所有高发行个股或反向交易。
- 附加外层假设成本并未创造主差；底层作者股票组合的成交、真实费用、税、融资、短仓、风险暴露、公司行为及可交易的独立分位篮子未知，不能称实际可交易收益或发行因果。EW7不是广泛市场基准。
- 观察是作者同一重构历史版，未确认点时首次可得、风险独立或未来持续性，不能混入正式资格。当前所有标签齐全，不涉及评价器误淘汰、生成器培养或动态匹配有效性证明。
- 下步高价值方向：若有合法 CIZ 前瞻来源及独立事前合约，实际在未来新月份比较同样的固定机制；CIZ改版、共同美国市场与既有试验共享风险须注明，非新独立市场。不根据此结果修改原资格、冻结、或扩大风险预算。所有历史路径不重跑、不调历史参数制造优势。
