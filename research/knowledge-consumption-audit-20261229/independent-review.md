# 北辰独立复核｜PASS_SCOPED_INDEPENDENT_INVENTORY_REVIEW

复审席以固定初稿 80808e138c4f2f664e5597a3622ccc0d4e2cf054（不重新运行历史实验）实际读取11个交付文件，并独立回读固定URA219全部207个档案。答复是针对本次盘点与证据口径限定通过，不是Stage A/B/C验收或金融策略资格。

|复核项目|结果|
|---|---|
|219行身份、序号、ID/hash、原创声明canonical content hash|219/219一致，唯一|
|完整五基础+202增量文件|207/207独立重读SHA与源receipt blob匹配|
|101个delta配对|101/101 asset/evidence ID/hash绑定及无ESA/实际资金权限|
|H7历史153行与RCA历史209行|153/153旧分类，209/209 prior class/hash逐项一致|
|后10条资产直接来源|10/10固定ID/hash/path/commit相符|
|11互斥分桶、17主系列及9主模块、asset type、epistemic status|全部与stats重算一致；219行组件/依赖/成本/预期收益/模块字段匹配组定义|
|作者SR07–10及SR04–06已合并局部ID|21+16局部ID在7个原assets.jsonl JSON结构/原blob匹配；17不同result_ref blob核对一致；初稿46次checks为43唯一文件，不拼成全历史新独立资产总数|
|H7实际配方4源|两motif参与固定5/20日ROC公式，另两支持约束仅锁candidate identity。SR02固定人工反馈参与提案；非通用自动知识编译|
|F01/组合表达及F03/05/06/07/F04|F01与两人工组合为真实隔离Worker提交，不能证明生产或金融效果；F03/05/06/07科研aggregate/independent SHA 4/4匹配；F04 HOLD无评分；F07正外部作者基准单位未知、非资金NAV/ESA|
|版本实际源码|main0.5.1、MAX_DELTAS=32与L61拒绝、engine/CLI固定源码blob回读一致；未核新的正式安装，当前实际生产常驻未知|

独立初始核查脚本曾把101增量的矩阵source字段误要求冗余blob（实际为result_commit+path，blob由readback receipt提供）；正确解释后101 source commit相符，不假称第一次检查无误。最终没有实质统计或经济结论需要勘误。仅对PL04、X06d、X06g三行observed_path改明“原普通入口未定位；后续限定复用见later_reuse”，不改历史compute/evidence class、实际消费类别或统计，避免把历史可查路径误作后续完全无路径。47项不同力度证据（包含检索/入场/合成/固定研究/后续复用）+172项其余证据=219；不能成为资产利用率或成功率。219正式生产自动消费当前未证/部署UNKNOWN，不等证实不存在。无新增真实策略资格，不修改PRD或权限，不触冻结样本，不执行新金融或旧历史实验。

初稿11/11固定回读（主控）：
- README.md: blob 1eb3b280870fe1ad2c247dbf99fae723394560ec; SHA256 50189028706266e8813349fee0885235984d5c3874217e9025670fb1b452a77e; exact=true
- queue.md: blob 9bbfbfc6e2f709c7846f8766bc2f771213570f5c; SHA256 4c22239d7010ebe2c8cb8ddd7083da10ee9f52418b2d3b1219a036143f3688ea; exact=true
- stats.json: blob 6b8a25155f8a95271e4be4e4b8484e92b4162f27; SHA256 79707a6b426fc8b0856a75f563d1f057e0b7cdcc51a4eaedd89feedd4e6a9fd8; exact=true
- group-definitions.json: blob 516b836614f330973f3260cf51ae118261582241; SHA256 5b3f4d628df8ca1985cb25cc9ddf946edb49c0edf57c87e1a5e4140eaf1c491f; exact=true
- supplemental-sr07-10.jsonl: blob 6a4ec94745b7a6131e9f2f71043fbac0379d2bbd; SHA256 c75100637a19d87c23f177bbbbd9bd830593a80ce4e61b37284931f886c6dc35; exact=true
- merged-sr04-06-author-ids.jsonl: blob c97999504c1f747d5bbd342bb48d58764ee5d4be; SHA256 be68fedec72d6cfd6671c8e879a23898a15fa181bd906c2bae94dbfb09838e96; exact=true
- source-readback-receipt.json: blob 3a680bc8fbcdf668262ad1975c0dcc728bb54777; SHA256 16386128f15090bef5342df46c4b90fd7f686e6da84e6eb244279aa16dcf61b3; exact=true
- matrix-001-055.jsonl: blob 146edee13793a891cde4ef91dbb9f80c88dbb9ab; SHA256 5e94ba074981238406ba125e8a4bcd7a97c01b1e5ea84e0ab59bc93b6d1bbf2d; exact=true
- matrix-056-110.jsonl: blob 3cd9bb0042d80cbf317b7c791cbd631f0a1410ef; SHA256 d1f92d8396397f49dc14df99e64cdbdb270e4df21087fdfcb486b9e0b24e4e5f; exact=true
- matrix-111-165.jsonl: blob 82442a786984772d01a8ae9ce82bd86d44c3b87e; SHA256 e6ccdec3b8e5f34f1441810bd48a30728f37f703d200098e636e256ccdc53008; exact=true
- matrix-166-219.jsonl: blob c36ddb57a66b16d362dab2ea8bb104a2a4345214; SHA256 af3b1d67ffcfe537172e826806dd6e7dca50371577a6c26bc79e9280be2b0b09; exact=true

独立验证覆盖已列文件与原档身份/分类，不以独立算术或档案身份证据冒充独立样本外实验。后续工程行动以新实际科研需要及授权为准。
