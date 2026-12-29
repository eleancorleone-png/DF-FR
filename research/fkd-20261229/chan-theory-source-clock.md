# FKD 缠论：原始规则、成熟实现与确认时钟
2026-12-29 16:10+08；现有FKD新增研究对象，非新增研究系列。默认分支关键词缠论搜索未发现直接既有实现，但不等于全历史排除重复。继承 [支撑/压力位历史研究](https://github.com/eleancorleone-png/DF-FR/blob/66c876fd1babe82ba40fde448633a4fe22f83611/research/fkd-20261229/price-action-support-resistance/RESULT.md)、[ECB跨市场反例](https://github.com/eleancorleone-png/DF-FR/blob/a5630d99bd0c0a23d7765aaa425382322b2efb69/research/fkd-20261229/ecb-price-action-transfer/RESULT.md)、[Supertrend公式及OHLC反例](https://github.com/eleancorleone-png/DF-FR/blob/e1ea6972de84fb1a439b9595bdc109094c2ff1f3/research/fkd-20261229/supertrend-source-semantics.md)。

## 原始资料实际读取（阶段性）
定位到《教你炒股票》[108课原文链接目录](https://blog.sina.com.cn/s/blog_aaa6b9f60102xbqn.html)（第三方整理，只作索引，未全文复刻）。实际打开原作者关键10篇：[17](https://blog.sina.com.cn/s/blog_486e105c010007p1.html)、[20](https://blog.sina.com.cn/s/blog_486e105c010007zw.html)、[24](https://blog.sina.com.cn/s/blog_486e105c0100087y.html)、[53](https://blog.sina.com.cn/s/blog_486e105c01000aqw.html)、[61](https://blog.sina.com.cn/s/blog_486e105c01000b9n.html)、[62](https://blog.sina.com.cn/s/blog_486e105c01000bf2.html)、[65](https://blog.sina.com.cn/s/blog_486e105c01000bpo.html)、[67](https://blog.sina.com.cn/s/blog_486e105c01000c16.html)、[101](https://blog.sina.com.cn/s/blog_486e105c01008l97.html)、[102](https://blog.sina.com.cn/s/blog_486e105c01008lt8.html)。未声称全部108课逐篇阅读、全部图例或完整理论复现；不复制讲义，只保留独立技术归纳：
- 62/65：方向化的相邻区间包含合并是有顺序的操作；上向两个高值取大、两个低值取大，下向两者分别取小。剔除包含后，三棒中间一棒的高低两端均局部偏高或偏低才是对应分型。至少等到右侧有效棒出现；笔另有异类分型邻接、分型构成棒的间隔与后续端点问题，不能直接令任意两个极值构成笔。
- 67：线段终结含反向笔构成的特征序列与缺口分情况，部分终点需后续反向特征分型才能确认；把每三笔机械作为完成线段只是简化。
- 17/20：中枢核心区间取连续三个下一级有效走势的交集。延续、扩张和趋势是不同递归语义；趋势涉及连续中枢的关系而非孤立突破。第三类点要求首次离开后完成次级别回试未重归核心范围；不能先把回试结束位置作为已知，也不等于未来回报必为正。
- 24/53：MACD力度比较是一项辅助方法，需要特定走势层级及可比区间；趋势背驰与盘整背驰需拆开，不能等同任意MACD背离。面积估计与完整段后算是两个不同信息合同。
- 101：一类点对应背驰、三类对应中枢脱离，二类依赖一类后的次级回试结束；原文允许二类买点低于一类，不应机械规定必为更高低点。
- 53/61/102：级别是结构递归的尺度，周期图可作为观察近似，不保证固定时间倍数等于真实结构级别。区间套从高层条件向较细层寻找结束位置，所有层都须按真实结束和确认时钟。17强调走势终将完成，101/102强调唯一分解的主张，几何定义是否可复现、端点何时可知与经济上是否有可操作净优势是三件不同的事。原文的必然性主张是待检验对象，不能以几何分类或后验存在极值推得可实现收益。
- 外部独立文献 [Lo、Mamaysky、Wang 2000](https://www.nber.org/papers/w7613)提出可程序化图形识别及历史统计检验，在部分美国股票历史图形发现条件信息；并非缠论直接证据，不证明该方法净经济优势。当前未取得缠论全套规则的高质量独立经济实证。

## 现成实现实际源码核查
- [Vespa314/chan.py](https://github.com/Vespa314/chan.py) MIT，实际许可证blob 325b9224b5a8b6b91e4f059120d006476c1f834d。实际读取[Bi/BiList.py](https://github.com/Vespa314/chan.py/blob/main/Bi/BiList.py) blob 008fdf12ba3731987bfc3bf18451b0aa9d2fc80a、[KLine/KLine_List.py](https://github.com/Vespa314/chan.py/blob/main/KLine/KLine_List.py) blob f62b125397ab49e18eb7585981aa23a41702c7f1、[BuySellPoint/BSPointList.py](https://github.com/Vespa314/chan.py/blob/main/BuySellPoint/BSPointList.py) blob c5da98ac75665d55b0fcf89cb8355c5be49b6804。源码明确存在虚拟笔与端点动态更新/撤销或恢复、逐步重算线段及中枢、买卖点尾部清理及重新计算。这是正常发展中结构的表示，不是算法一定使用未来函数的证明；但把整段结束后输出的结构点索引当实时信号会污染经济验证。待实际逐前缀核对同一固定版本的事件流：首次可见时间、确认状态、更新/撤销时间、不可回写真实决策。只选核心分析，不安装交易接口或整套框架。
- [CZSC公开API](https://github.com/waditu/czsc/blob/master/docs/public_api.md)列出Rust/PyO3核心分型、笔、包含及多周期信号；实际许可证 blob 496650f7c80b2a8156a97616da5bec5fadf0de56（Apache-2.0）。文档引用的两个Rust源码路径本次连接器未返回文件，具体实际版本兼容与增量语义未核；保持源码/版本HOLD，不声称完全验证，不重复安装。
- 不将多个工程简化参数、段内/跨段中枢、虚拟笔当原理论的唯一实现；优先以维护成熟且真正实测可用的最小只读分析模块复用，版本锁定后再实现对照。

## 实际合成反例：信号端点不是可用时刻
无真实金融数据。等概率穷举8步独立±1价格点变化（256条），初值100，构造每个K线区间 close±0.25。相邻棒无包含，严格按原课62的局部高低定义检测。只在有完整右侧棒且另有下一棒时计分。比较非法事后按中间极值收盘入场、以及示意确认后以收盘价到下一棒的同方向变化；不涉及真实成交或组合。
实际执行：
```json
{
  "top": {
    "events": 384,
    "retrospective_sum": 384,
    "confirmed_sum": 0,
    "confirmed_positive": 192,
    "confirmed_negative": 192,
    "retrospective_mean": 1,
    "confirmed_mean": 0,
    "confirmed_net_at_hypothetical_roundtrip_point_cost_0_1": -0.1
  },
  "bottom": {
    "events": 384,
    "retrospective_sum": 384,
    "confirmed_sum": 0,
    "confirmed_positive": 192,
    "confirmed_negative": 192,
    "retrospective_mean": 1,
    "confirmed_mean": 0,
    "confirmed_net_at_hypothetical_roundtrip_point_cost_0_1": -0.1
  }
}
```
事后组每类384事件，向预先指定反转方向均+1点，这是定义机械造成的；确认后每类192正/192负均值0，假设每次往返成本0.1点净均值−0.1。重叠事件并非独立样本，程序穷举而非估计显著性。这个反例否定“定位过去极值本身就推出未来无条件利润”的推论，不否定完整缠论、非随机真实市场或其他决策规则。没有实际经济回测/正式准入。
```js
const out={top:{events:0,retrospective_sum:0,confirmed_sum:0,confirmed_positive:0,confirmed_negative:0},bottom:{events:0,retrospective_sum:0,confirmed_sum:0,confirmed_positive:0,confirmed_negative:0}};
for(let path=0;path<256;path++){
 let c=[100];
 for(let k=0;k<8;k++)c.push(c.at(-1)+((path>>k)&1?1:-1));
 let bars=c.map(x=>({low:x-.25,high:x+.25}));
 for(let t=2;t<=7;t++){
  let [a,b,d]=[bars[t-2],bars[t-1],bars[t]];
  let top=b.high>a.high&&b.high>d.high&&b.low>a.low&&b.low>d.low;
  let bottom=b.high<a.high&&b.high<d.high&&b.low<a.low&&b.low<d.low;
  if(!top&&!bottom)continue;
  let side=top?-1:1, row=out[top?"top":"bottom"];
  let retrospective=side*(c[t]-c[t-1]), confirmed=side*(c[t+1]-c[t]);
  row.events++;row.retrospective_sum+=retrospective;row.confirmed_sum+=confirmed;
  row.confirmed_positive+=confirmed>0;row.confirmed_negative+=confirmed<0;
 }
}
for(let v of Object.values(out)){v.retrospective_mean=v.retrospective_sum/v.events;v.confirmed_mean=v.confirmed_sum/v.events;v.confirmed_net_at_hypothetical_roundtrip_point_cost_0_1=v.confirmed_mean-.1}
if(Object.values(out).some(x=>x.events!==384||x.confirmed_sum!==0||x.retrospective_sum!==384))throw new Error("mismatch");
return out;
```

## 后续边界和最小经济对照
此前合法可复用 BTC/ETH PriceUSD、ECB参考汇率是close/reference不是OHLC，不可代替高低点与包含。既有[Heracles数据核查](https://github.com/eleancorleone-png/DF-FR/blob/e2263c1bae784f0925dfce63bc8ee98223852704/research/fkd-20261229/practitioner-heracles-source-review.md)的OHLC访问和外传边界继续保留；不重复被拒源，不伪造高低点。待有合法真实OHLC时，先用固定成熟程序对每一已完成棒增量输出与全量回放的历史决策一致性作对照，记录端点、首次发现、确认/修订、执行时点。预先锁定最低级别、结构参数、信息时钟、成本、进出、风险与简单基线；先隔离三棒分型、中心区间与突破/回踩的边际增量，再考虑多级别、背驰和完整三类买卖点。同数据钟、等预算，和简单局部高低、固定压力/支撑、均线、MACD、Supertrend对照；没有未来信息、日内先后不可猜。任何原理若没有明确操作定义和可证伪条件，保留UNKNOWN而非强行给结论。现阶段仅静态语义与合成反例，不增工程架构、不改PRD、不涉冻结样本、不降低资格或真实交易、不增加费用。
