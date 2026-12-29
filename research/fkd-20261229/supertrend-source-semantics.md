# FKD Supertrend：计算语义、反例与待实证边界

2026-12-29 15:40+08，继承 FKD，不新增组件或研究系列。

## 实际来源核对
- [Binance 官方图表说明](https://www.binance.com/en/support/faq/detail/3929908c77d44df1b7542930db0efea3)明确 Original 与 TradingView 是两个图表模式。官方说明未给出 Original Supertrend 的逐值公式、参数及初值；未实际读取币安对应图表输出。故不能称为 Binance 原生指标的精确复现，原生默认参数/平滑/版本均 UNKNOWN。
- [TradingView 公式](https://www.tradingview.com/support/solutions/43000634738-supertrend/) 与 [Pine v6 参考](https://www.tradingview.com/pine-script-reference/v6/) 实际读取：标准参考式以完成棒的 (H+L)/2 和 ATR 为基础，上下边界递归保留，前一收盘越界可重置。方向按前一活动边界及当前收盘严格越界切换，等于边界不切换。Pine 示例 ATR 长度10、倍数3（示例，不是已验证 Binance 默认）；方向 -1=上升、+1=下降。初次 ATR 就绪按下降处理。 [ATR](https://www.tradingview.com/support/solutions/43000501823-average-true-range-atr/) 默认 RMA：TR=max(H−L,|H−Cprev|,|L−Cprev|)，n个有效TR算术初值，后续 A=(Aprev×(n−1)+TR)/n；缺失和初值需另核对。
- [LEAN SuperTrend](https://github.com/QuantConnect/Lean/blob/master/Indicators/SuperTrend.cs) 实际 GitHub 文件 blob 16b78daaa9e8e94b5711a2f23f503875d59d2021；[AverageTrueRange](https://github.com/QuantConnect/Lean/blob/master/Indicators/AverageTrueRange.cs) blob df3fe238d3b1a69f3ac8e28ec51100554f194bf0；[WilderMovingAverage](https://github.com/QuantConnect/Lean/blob/master/Indicators/WilderMovingAverage.cs) blob b6ac5260541304be268f9b64aa0ed3412b3ca7a1。Apache-2.0参考实现显式传入周期、倍数，默认 Wilder 平滑；边界递推/严格越界主体同类，但初始化、未就绪返回和相等边界处理须逐值对照，不能假设实现完全等价。未编译或运行 LEAN；不引入完整引擎依赖。
- 默认分组：ATR波动尺度、递归动态边界、方向状态、距离/ATR、状态持续时间、过去完成棒翻转率、退出贡献。方向是滞后状态，不是事前收益证据；边界不是实际成交价；止损盘中触及与收盘确认是不同经济机制。

## 实际合成反例（不是金融效果）
同样的收盘序列 100×10,105，分别设置对称高低范围±0.5或±4。固定10/3、Wilder初值、只处理合法完整棒，实际执行下列独立小型计算，得到：
```json
{
  "closes": [
    100,
    100,
    100,
    100,
    100,
    100,
    100,
    100,
    100,
    100,
    105
  ],
  "narrow": [
    {
      "bar": 10,
      "close": 100,
      "tr": 1,
      "atr": 1,
      "upper": 103,
      "lower": 97,
      "direction": 1,
      "line": 103
    },
    {
      "bar": 11,
      "close": 105,
      "tr": 5.5,
      "atr": 1.45,
      "upper": 103,
      "lower": 100.65,
      "direction": -1,
      "line": 100.65
    }
  ],
  "wide": [
    {
      "bar": 10,
      "close": 100,
      "tr": 8,
      "atr": 8,
      "upper": 124,
      "lower": 76,
      "direction": 1,
      "line": 124
    },
    {
      "bar": 11,
      "close": 105,
      "tr": 9,
      "atr": 8.1,
      "upper": 124,
      "lower": 80.7,
      "direction": 1,
      "line": 124
    }
  ]
}
```
窄范围第11棒上翻，宽范围不翻。手工复算：初始 ATR 1/8，TR 5.5/9，次期 ATR 1.45/8.1；旧上边界103/124分别保留，105仅穿过103。证明相同收盘不足以恢复方向；不是市场预测或 Binance 精确复现。
可复现的原始执行代码：
```js
function compute(closes, halfRange, n=10, m=3) {
  let a=null,u=null,l=null,dir=1,prev=null,tr=[];
  const records=[];
  for(const c of closes){
    const h=c+halfRange, low=c-halfRange;
    const t=prev===null?h-low:Math.max(h-low,Math.abs(h-prev),Math.abs(low-prev));
    tr.push(t);
    if(tr.length>=n){
      const first=a===null;
      a=first?tr.slice(-n).reduce((x,y)=>x+y,0)/n:(a*(n-1)+t)/n;
      const bu=(h+low)/2+m*a,bl=(h+low)/2-m*a;
      u=first||bu<u||prev>u?bu:u;
      l=first||bl>l||prev<l?bl:l;
      dir=first?1:dir===1?(c>u?-1:1):(c<l?1:-1);
      records.push({bar:tr.length,close:c,tr:t,atr:a,upper:u,lower:l,direction:dir,line:dir===1?u:l});
    }
    prev=c;
  }
  return records;
}
const closes=[...Array(10).fill(100),105];
const narrow=compute(closes,0.5),wide=compute(closes,4);
if(narrow[1].direction!==-1||wide[1].direction!==1)throw Error("counterexample invalid");
return {closes,narrow,wide};
```

## 数据与经济实证状态
既有 [FKD Heracles 数据核查](https://github.com/eleancorleone-png/DF-FR/blob/e2263c1bae784f0925dfce63bc8ee98223852704/research/fkd-20261229/practitioner-heracles-source-review.md) 已确认本机既有七现货1d原件存在，但仅限已授权个人研究及外传限制；不将其数值或派生数据转移或扩权。Kraken候选的授权/有界档期仍HOLD，不重复请求。既有BTC/ETH Coin Metrics PriceUSD及ECB参考汇率不是OHLC，以上反例证明不得拿收盘替代真实高低。当前无新增行情GET、无真实数据数值读取、无经济回测或独立资格结果。没有把数据HOLD解释为指标失效。
后续仅在合法且可使用的完整OHLC与时间合同具备时开始真实对照。先固定一个参考参数10/3与简单基线（现有均线、固定突破、现金/持有），统一市场、可用时钟、下期目标/真实可用执行价、风险预算及换手成本，避免同棒回填/高低触及顺序猜测。再分别隔离波动带宽、递归边界、方向、退出及持续/翻转特征，预先确定少量周期与参数，不调后段。比较净增量、风险、换手、条件效用与覆盖；独立验证前不作资格结论。若只有日线，不冒充4h；若只读到官方TradingView文档，不冒充币安Original。保持Stage A冻结、B/C原边界，待数据与公式有实际新证据再继续。此处仅归档静态源语义和合成反例，不计新增已验证经济知识或工程接入。
