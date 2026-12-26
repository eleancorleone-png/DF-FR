"""Local static DF-FR research console; fixed aggregates only; no runtime control or deployment."""
import json,hashlib,html,copy,pathlib,math
P=pathlib.Path(__file__).resolve().parent
def read(name,sha):
 b=(P/name).read_bytes();assert hashlib.sha256(b).hexdigest()==sha
 return b
parent=json.loads(read('overlay.json','117ed29c6a87d1c6c383f38aa7a6ca74c784ad843e320e12ddd26900ebf42245'))
c=[json.loads(x) for x in read('c-overview.jsonl','74e591d88ed601bf6ff3a5f287a974c3441668eeb3fcac187a917e3b2450db1a').splitlines()]
rka=json.loads(read('rka-v2.json','9ec21d67aff8499d9988b2dbaecd29630136ebffbb9d4db8598fb15285346f78'))
assert parent['formal_M11']=='HOLD' and rka['execution_qualification']=='NOT_ELIGIBLE' and not rka['active_esa']
old=parent['projection']
new=copy.deepcopy(old)
findings=new['research']['daily_reference_research']['findings']
assert [x['study'] for x in findings]==['MRL-01A','MRL-01B']
for row in c:
    r=row['result']; asset=row['asset']; ref=rka['new_evidence'][asset.lower()]
    assert row['result_sha256']==ref['result_sha256'] and r['holdout_targets']==120 and r['status']=='UNRESOLVED_SCOPED'
    assert r['mean_paired_loss_advantage']==ref['delta'] and r['bootstrap_95_percentile_ci']==ref['ci']
    assert r['bootstrap_95_percentile_ci'][0]<0<r['bootstrap_95_percentile_ci'][1]
    findings.append(dict(asset=asset,study='MRL-01C',date_range='2026-01–04',oos_targets=r['holdout_targets'],
            baseline_mae=r['baseline_mae'],rolling20_mae=r['candidate_mae'],paired_advantage=r['mean_paired_loss_advantage'],
            bootstrap95_ci=r['bootstrap_95_percentile_ci'],conclusion='UNRESOLVED_SCOPED',cold_review='PASS_SCOPED',
            execution_qualification='NOT_ELIGIBLE',formal_acceptance='HOLD',historical_availability='UNKNOWN',
            source_sha256=r['source_sha256'],result_sha256=row['result_sha256'],
            result_url='https://github.com/eleancorleone-png/DF-FR/blob/a149f84e650bc18ef5fa640d24f5120697b16bde/research/mrl-01c-20261226/overview.jsonl',research_only=True))
new['research']['daily_reference_research']['temporal_transfer_v2']={'rka_url':'https://github.com/eleancorleone-png/DF-FR/blob/617c4d378148026da00c25009a6830f28390b07f/research/mrl-01-research-asset-v2-20261226.json','status':'UNRESOLVED_SCOPED','low_power':True,'automatic_wake':'NOT_OBSERVED_BY_OWNER_CHECK_PAUSED'}
new['attention']['mrl01c']={'status':'UNRESOLVED_SCOPED','reason':'Later both point estimates worsen; small correlated sample and CIs include zero','action':'No strategy activation or tuning on exposed holdouts.'}
check=copy.deepcopy(new);del check['research']['daily_reference_research']['findings'][2:];del check['research']['daily_reference_research']['temporal_transfer_v2'];del check['attention']['mrl01c']
assert check==old
assert old['virtual_market']==new['virtual_market'] and new['global']['stage_A']=='HOLD'
(P/'projection.json').write_text(json.dumps(new,sort_keys=True,ensure_ascii=False,separators=(',',':')))
esc=lambda x:html.escape(str(x),quote=True)
cards=[]
for x in findings:
    d=x['paired_advantage'];lo,hi=x['bootstrap95_ci']
    fmt=lambda n:f'{n*100:.4f}%'
    pct=(x['rolling20_mae']/x['baseline_mae']-1)*100
    cards.append(f'''<article class="card" data-study="{esc(x['study'])}" data-asset="{esc(x['asset'])}"><div class="cardhead"><b>{esc(x['asset'])}</b><span class="pill">未确定</span></div><p class="sub">{esc(x['study'])} · {esc(x['date_range'])} · 样本外 {x['oos_targets']} 日</p><dl><dt>历史中位数基线 MAE</dt><dd>{fmt(x['baseline_mae'])}</dd><dt>滚动 20 日 MAE</dt><dd>{fmt(x['rolling20_mae'])}</dd><dt>误差相对变化</dt><dd>{pct:+.2f}%</dd><dt>配对误差优势</dt><dd>{fmt(d)}</dd><dt>95% 区块自助区间</dt><dd>{fmt(lo)} 至 {fmt(hi)}</dd></dl><p class="fine">独立复核通过 · 区间跨零 · 不具执行资格</p><a href="{esc(x['result_url'])}">固定实证回执 ↗</a></article>''')
vm=new['virtual_market']
details=[]
for key,title in [('global','正式验收'),('arena','合成竞技场'),('operations','本地合成任务'),('data_resources','数据与资源'),('attention','关注事项'),('sources','证据索引')]:
    details.append(f'<details data-domain="{key}"><summary>{title}</summary><pre>{esc(json.dumps(new[key],ensure_ascii=False,indent=2))}</pre></details>')
doc='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DF-FR 研究控制台 · 固定证据预览</title><style>
*{box-sizing:border-box}body{margin:0;background:#edf1f5;color:#172333;font:15px/1.5 system-ui,sans-serif}main{max-width:1100px;margin:auto;padding:20px}header{margin:10px 0 20px}h1{font-size:29px;line-height:1.2;margin:.3em 0}h2{font-size:20px;margin:0 0 8px}p{margin:.4em 0}.sub,.fine{color:#526273;font-size:13px}.banner{background:#fff8e6;border:1px solid #e1c47e;padding:14px;border-radius:12px;margin-bottom:18px}.cards{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.card{background:white;border:1px solid #d1dce2;border-radius:12px;padding:16px;min-width:0}.cardhead{display:flex;align-items:center;justify-content:space-between;gap:8px}.cardhead b{font-size:25px}.pill{border-radius:99px;background:#f6e9bf;color:#6b4a07;padding:3px 9px;font-size:12px}dl{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,auto);gap:6px;margin:14px 0}dd{margin:0;font-variant-numeric:tabular-nums;text-align:right;overflow-wrap:anywhere}dt{color:#43546b}.fine{overflow-wrap:anywhere}a{color:#065a98;overflow-wrap:anywhere}section{margin:24px 0}.virtual{background:#e5eaf0;padding:14px;border:1px solid #c4d0db;border-radius:12px}details{background:white;border:1px solid #d1dce2;border-radius:8px;margin:8px 0;padding:12px}summary{cursor:pointer;font-weight:650}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}footer{color:#536275;font-size:12px}@media(max-width:620px){main{padding:12px}h1{font-size:24px}.cards{grid-template-columns:1fr}dl{font-size:14px}.card{padding:14px}}
</style></head><body><main><header><p class="sub">DF-FR · MRL-01 · 离线固定证据</p><h1>金融科研实验室</h1><p>真实科研成果与合成仿真分区。非实时服务，正式验收 HOLD。</p></header><div class="banner" id="attention"><b>Owner 关注：暂不晋级</b><p>2022–2025 两组误差点估计略降；2026 年初两组反向。四个区间均跨零，不得宣称预测优势或亏损优势。</p><p>日度参考价格，不是 Binance 实际成交价；历史可得时刻未知。</p></div><section id="research"><h2>真实市场参考价格 · 科研结果</h2><p class="sub">误差为绝对对数收益率预测误差，非交易收益率。负的配对优势代表滚动方案误差较大。</p><div class="cards">'''+''.join(cards)+'''</div></section><section id="virtual-market" class="virtual"><h2>合成虚拟执行（独立统计）</h2><p>模拟提交 <b id="virtual-orders">'''+esc(vm['virtual_submissions'])+'''</b> · 模拟成交 <b id="virtual-fills">'''+esc(vm['positive_fills'])+'''</b> · 零成交撤单 '''+esc(vm['zero_fill_cancels'])+''' · 真实订单 <b id="real-orders">'''+esc(vm['real_orders'])+'''</b></p><p class="fine">这些是固定合成回执，不与真实行情研究合计。</p></section><section id="details"><h2>证据与状态下钻</h2>'''+''.join(details)+'''</section><footer>Coin Metrics, Inc. · <a href="https://github.com/coinmetrics/data/tree/f1a36afb962731c387bb03982758ab0103063da5">官方固定数据源</a> · <a href="https://creativecommons.org/licenses/by-nc/4.0/">CC BY-NC 4.0</a> · 已转换为研究统计；不提供原始行情。无担保、非投资建议。</footer></main></body></html>'''
(P/'index.html').write_text(doc)
assert len(findings)==4 and 'real-orders' in doc and '真实订单' in doc
print(json.dumps({'status':'PASS_SCOPED_STATIC_RENDER_DATA','parent_preserved':check==old,'research_cards':len(findings),'synthetic_virtual_counts_unchanged':vm==old['virtual_market'],'html_sha256':hashlib.sha256(doc.encode()).hexdigest(),'projection_sha256':hashlib.sha256((P/'projection.json').read_bytes()).hexdigest()}))
