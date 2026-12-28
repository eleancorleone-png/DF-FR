# KET01｜一致、可复现的隔离科研运行入口与知识消费（限定工程验证）

实际于北京时间2026-12-29 00:23–00:40推进。基线为全量盘点 5117014f773ba8f212c037bebf72a30bffe2a17a 与 KET02 1b0db5f3603b0a03164669a6fbc62e152a28929b；不碰主分支旧runtime、正式部署与冻结数据。实际原机普通用户WSL专用隔离源复制F01候选73/73、旧URA184参考137/137，源与原冻结业态隔离；新70/70 asset/evidence字节读取，最新参考207/207 SHA复核；没有历史评分重跑。新版本 0.5.14.post3+ura170.1.ebr05.faber1.ket01 是**可复现的研究候选源快照**；未pip安装、未改正式常驻Worker。

## 真正发现并修复的两个兼容缺口
1. 初次实际219读取 fail-closed DELTA_MISSING_PARENT。四个固定已审非pool独立主题（R16、Faber rotation、两个逆向继承）原evidence明确base_assets=[]，原证/外部source仍完整。仅在包内已审catalog pin+完整manifest entry+已审空parent分支允许；旧primary及未知主题仍拒，不造父项。
2. 第二次实际读取 fail-closed DELTA_BINDING。两个RCA实际原证parent_ura_commit是历史即时提交而非首版e9d8e498 delivery。原manifest a6aeb86642a583f3c73adacb9058c30fc33dddce（91 prior additions，blob a326d5de98a159f8fe20f3feccf935e732732c5d，SHA7dbf3bc360f90c43dd169118be5e0ed84007fedd82f673cd399b644dca902f66）与057863fb279596e2125d59719503c5d2b06e4f01（92，blob8ff05edaad9700c077a24713f3715bfc379dac4e，SHAdf50cc7ffce2cf6231b104432196234b0453477600f56ddb115838aba39c8100）独立实读均是当前manifest同base和同序的精确前缀。仅在精确已审包内topic entry可选reviewed_parent（commit/current index/prefix hash/base hash及历史manifest hash），运行时实际较早前缀必须匹配，旧delivery路径不改；历史manifest hash是独立审阅来源元数据，不在runtime任意外部Git读取。两历史原证不改。第三次修复后实读118+101=219、原10组、64 reviewed topics（29原值+35新），ID/hash map与固定审计一致。旧64 legacy、128 reviewed additions及64 topic、其他大小限制一律未增加。
- 原两失败阶段快照/哈希、证据manifest及12/12实际解析控制（3历史兼容/9拒绝测试）保留；控制launcher一次ModuleNotFoundError发生在控制前，不冒称当次完成。
- 相对F01实际73源仅4个文件变化（版本标记pyproject与__init__、resolver、package-local catalog）；原Worker、TaskStore、经济核、registry与所有69未改文件一致。主控现实际读取完整73文件逐一SHA匹配且归档可重现候选，原F01/旧184源原样。没有引入新数据库、调度器、永久治理、可任意路径解析的插件或新Worker family。

## 真正发生的工程决策（不是金融发现）
通过实际reviewed resolver读取全部219并验证资产canonical identity map；实际查三条SR02/F02/F03固定ID+hash+role。SR02仅为匹配/成熟原则的人工动机，权重[1,2,4,8]是人为固定测试权重、非估计真实先验；F02/F03仅为历史无稳健增量的限制证据、不赋正向权重、不反向下注。
同固定人工三月两风险袖fixture、同4候选、同2次无放回offer及固定draw/rank/budget。实际中性offers[0,2]选择2（前两月风险权重1/4,1/4），匹配人工prior offers[2,3]选择3（1/8,3/8），错域/UNKNOWN/未成熟真实代码回退中性；四候选均保留。选择在事前表达及decision digest锁定后才提交配方，两不可变PortfolioSpec/run_id、原TaskStore真实两任务一次批Worker COMMITTED gen1；回放不触主计算且空drain，库2任务/2receipt/2claim/0 registry、7域2研究detail无ESA/decision/真实权。实际Worker接收已锁目标表达，它**不自己解析URA或重新验外部锁**，所以这是限定连接，而非全219原生自动编译/通用正式生成器。

特别保留负结果：匹配人工权重终值 0.9778549417869375，中性终值 0.9929663392005001，差 -0.0151113974135626（始值1，固定三期人工路径，非真实货币收益或统计增益）。先验证了知识接口确实改变候选与经济计算，并没有证明改进收益；不能据此作方向选择。独立真实只读核162检查0差、经济Fraction最大2.22e-16，候选与版本锁、DB原hash不变；独立静态复审核两个父修复、旧29主题、3旧manifest、20候选ID及两decision digest一致。完整作者32/32工程控制仅属实际回执，独立席没有重跑。真实市场、投资机制完整度、净经济科学增量、独立OOS与正式资格仍未建立。

## 源快照和复现范围
- 同一目录candidate/含实际73源全快照，evidence-manifest.json给出每个SHA、旧源身份、前两实际失败。实际后续所有源码、decision-lock/spec/aggregate/日志公开安全字节（含空日志）保持SHA；私有合成SQLite只保留hash不上传。原解析控制脚本含主机私有路径，原SHA保存在manifest、实际receipt留存，另附只移除路径硬编码的resolver_controls_public.py（compile检查、未重新运行，不冒称字节相同）。不上传私有路径原件。
- reference严格采用固定研究分支bf3ac357ee3ecdd3e61b97039b59874b7ac229af下 research/ura-20261227/ manifest及其明列文件；现成219 raw/原档不重复复制。使用普通Python 3.12，按candidate/pyproject.toml约束与实际候选源码; 入口 PYTHONPATH=candidate/src + python -B -m df_fr_runtime.cli，查目录需同时给固定manifest及catalog SHA，试验可选脚本ket01_consumer.py使用用户指定合法参考树与新的空隔离目录，仅限人工fixture。部署/正式安装与外部数据接入是独立事项。不得使用正式数据或原冻结路径，也不把历史人工结果重复打成新科学实验。
- KET03完整新经济机制仍受合法逐资产数据/融资/成本合同HOLD；KET04-09优先下一真实新任务进行真正供给/排序/市场匹配/组合评价/反馈验证，保留这次人工结果的负证据，未证真实prior不能自动赋方向。KET02 12知识簇为数据索引不建12模块。没有新真实源、费用或正式权限；A/B/C既定任务、PRD、冻结、独立验收保持。
