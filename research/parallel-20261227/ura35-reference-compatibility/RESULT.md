# URA35：现有研究只读入口容量与交叉组引用兼容，限定实际通过

固定公开 reference d4e8689f313d37184c8072520a3bb8e4d43f1789，manifest SHA256 4f61a4a151603e185777da1d8e6fa6c23e2e60a528304df278734ae9b163cf0e；76文件（5 base、35×2 delta、manifest）原字节由 GitHub connector 获取与逐文件验SHA。初次超长 Windows 参数传输失败206，未创建该文件或运行测试；仅改为有界分块传输，未变输入和科研。

冻结修复源码/测试/协议 588816be6bfe40d4b87d68dac827cb054b06f4c0，原机普通 WSL CPython3.12.3，原 isolated unified 0.5.11.post1 来源47 Python/JSON文件复制到三个新独立源码副本。原 resolver SHA7291770174bcc28b8ee64fed325773fb05738d9475d237eb8fe158ce46cc010b 与固定0.5.1/0.5.6一致；新 SHA57a94a3d591f1211a4fa29344bcc2257735adc7213bf10e206cf923aeae38be4。原源码所有47固定哈希不变，修复副本其余46不变。未安装新wheel或替换运行版本。

唯一实际 test_actual_reference.py exit0，0 stderr，stdout7989B SHA f5228abb78f8729dedc9eff2e5343db8e63678e8c2843cbedac65b14f2880541。原 resolver 对真实35增量拒 DELTA_LIMIT；单独32→64副本仍拒 DELTA_MISSING_PARENT。新 resolver 的有限64上界配合不可变base唯一非空、primary组至少一项、交叉引用仅原118合法资产，完整读回153资产content hash、10组、76文件前后哈希一致。实际6跨组资产CLI按ID成功；最新X06/X01按组及ID真实读取两个含负证据结果的原摘要、角色、局限及对应固定来源。无候选或资格自动派发。

现有命令 `python3 -B -m df_fr_runtime.cli ura-reference ...` / `runtime-status ...` 真正入口测试。现有七域 read model 显示 URA118+35、10实验组、qualified0、real0；原无URA选项shape一致，独立空任务DB读前后字节没改，原前2真实delta的兼容subset旧新输出一致（非重建历史manifest）。错误pin、未知选择器、>64、无组内、未知/重复/空base、改造ESA、改变base pin、重复delta及路径越界11项反控全拒。真实运行约3.12秒，peak child RSS29120KiB。未打开原任务DB、私有原始历史、Stage A 冻结或真实账户数据；科研计算0。固定公共证据只读可发现，不声称正式筛选/交易资格、生产持续连接、hosted Owner UI 或新安装包验收。
