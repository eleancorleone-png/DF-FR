"""Add D/E and direct official-data L1 status to fixed v1 static DF-FR console. No raw data or runtime."""
import json,hashlib,html,copy,math,sys
from pathlib import Path
PINS=json.loads("{\"projection.json\":{\"sha256\":\"e59e51addf4596b01083a7b587124f18f8ac088baa1fc12909c70802c78783c2\",\"commit\":\"66d2200ba6f974535b4de29e99104be378b3217a\",\"path\":\"research/mrl-01-console-view-v1-20261226/projection.json\"},\"index.html\":{\"sha256\":\"12a71b8ceb4554f98fa0e5a78764fff48fe87b6661abf0c84e5ae64f0edfec28\",\"commit\":\"66d2200ba6f974535b4de29e99104be378b3217a\",\"path\":\"research/mrl-01-console-view-v1-20261226/index.html\"},\"rka\":{\"sha256\":\"bd6c1ca87430dece761f02dca9a9545989179c47d1b154a957242d9dbf0f495d\",\"commit\":\"2a236aacb0cd985ce015eb5093e1193c6a6acea6\",\"path\":\"research/mrl-01-research-asset-v3-20261226.json\"},\"qual\":{\"sha256\":\"5de4134025622fc4d8cd70a69702a7b66c0d3e678cd52a290aadb749f89c2413\",\"commit\":\"296d053a3c69442f56c482bb4750b74957891180\",\"path\":\"research/binance-official-source-20261226/README.md\"},\"fund\":{\"sha256\":\"8ad356146be05840dd6e5f86b5c9b15e38d0b67d3a5785e73228ed850d94b242\",\"commit\":\"63fc419a7d08f0da573f8b007cd257d559552ea5\",\"path\":\"research/binance-funding-mark-l1-20261226/README.md\"},\"d\":{\"sha256\":\"bb3d066ac7f7cb7e070b62bcd77729140115fa7492683fad53a683cc4a3a3eb0\",\"commit\":\"45b0a0c9d8e5a67896d12917261347ee6c2a66c7\",\"path\":\"research/mrl-01d-kraken-hourly-20261226/result.json\"},\"e\":{\"sha256\":\"a6b2b325ff13d5ce44a9dbe89f1263dc231f8a1a6a19f3c5a4f99c26e5923b54\",\"commit\":\"d07f183acc48d3eb029f0f72b1119c059b384f5f\",\"path\":\"research/mrl-01e-binance-hourly-20261226/result.json\"}}")
def h(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def url(k):return 'https://github.com/eleancorleone-png/DF-FR/blob/'+PINS[k]['commit']+'/'+PINS[k]['path']
def ensure(x,reason):
    if not x:raise ValueError(reason)
def apply(src):
    ensure(set(src)==set(PINS),'SOURCE_SET')
    for k,p in PINS.items():ensure(h(src[k])==p['sha256'],'PIN_'+k)
    parent=json.loads(src['projection.json']);rka=json.loads(src['rka']);d=json.loads(src['d']);e=json.loads(src['e'])
    ensure(rka['classification']=='UNRESOLVED_SCOPED' and rka['execution_qualification']=='NOT_ELIGIBLE' and rka['active_esa'] is False and rka['formal_acceptance']=='HOLD','RKA_SCOPE')
    ensure(rka['new_evidence'][0]['result']==d and rka['new_evidence'][1]['result']==e,'RKA_RESULT_MISMATCH')
    ensure(len(parent['research']['daily_reference_research']['findings'])==4,'V1_SCOPE')
    ensure(parent['virtual_market']['real_orders']==0 and parent['global']['stage_A']=='HOLD','OLD_SCOPE')
    q=src['qual'].decode();f=src['fund'].decode()
    ensure(all(s in q for s in ('HTTP 200','4,320 rows','HTTP 403','All gaps zero')) and all(s in f for s in ('90 unique','720 contiguous','40 of 90','50 exactly matched','5 ms','-349.96760975')),'SOURCE_SUMMARY_MISMATCH')
    def item(study,asset,venue,base,roll,delta,ci,sha,n,k,cold):
        ensure(n==480 and ci[0]<0<ci[1] and all(math.isfinite(x) for x in (base,roll,delta,*ci)),'RESEARCH_SCOPE')
        return dict(study=study,asset=asset,venue=venue,interval='1h',oos_targets=n,baseline_mae=base,rolling20_mae=roll,paired_advantage=delta,bootstrap95_ci=ci,source_sha256=sha,result_url=url(k),cold_review=cold,conclusion='UNRESOLVED_SCOPED',historical_availability='UNKNOWN',execution_qualification='NOT_ELIGIBLE',formal_acceptance='HOLD')
    hourly=[item('MRL-01D','BTC','Kraken spot',d['baseline_mae'],d['candidate_mae'],d['improvement'],d['bootstrap_ci'],d['input_sha256'],d['observations'],'d',rka['new_evidence'][0]['cold_review'])]
    hourly.extend(item('MRL-01E',x['asset'],'Binance Vision spot',x['baseline_mae'],x['rolling_mae'],x['delta'],x['ci'],x['input_sha256'],x['n'],'e',rka['new_evidence'][1]['cold_review']) for x in e['series'])
    fund=next(x['result'] for x in rka['additional_research'] if x['id']=='FUNDING_MARK_L1')
    ensure(fund['not_exact_settlement'] is True and fund['raw_rows_public']==0 and fund['real_orders']==0,'FUNDING_SCOPE')
    ensure(fund['associated']==90 and fund['exact_timestamp']==50 and fund['positive_offset_count']==40 and fund['maximum_offset_ms']==5,'FUNDING_COUNTS')
    p=copy.deepcopy(parent)
    additions={
      'research':('hourly_venue_research_v2',{'findings':hourly,'rka_url':url('rka'),'scope':'L2_FROZEN_RETROSPECTIVE_RESEARCH_ONLY','conclusion':'UNRESOLVED_SCOPED','execution_qualification':'NOT_ELIGIBLE','no_independent_economic_replication':True}),
      'data_resources':('official_history_l1_v2',{'scope':'L1_DIRECT_HISTORICAL_QUALITY_NOT_L3','source_url':url('qual'),'binance_klines':{'status':'PASS_SCOPED','files':4,'rows':4320,'missing_intervals':0,'spot_time_unit':'microseconds','futures_time_unit':'milliseconds'},'funding_mark':{'status':'EXPLORATORY_PROXY_ONLY','source_url':url('fund'),'events':fund['total_events'],'mark_hour_rows':720,'exact_time_matches':fund['exact_timestamp'],'offset_matches':fund['positive_offset_count'],'offset_distribution_ms':fund['offset_ms_distribution'],'max_observed_offset_ms':fund['maximum_offset_ms'],'enclosing_hour_matches':fund['associated'],'not_exact_settlement':True,'one_base_unit_long_quote_proxy':fund['proxy_long_per_one_base_unit_quote'],'one_base_unit_short_quote_proxy':fund['proxy_short_per_one_base_unit_quote'],'formal_M4':'HOLD'},'kraken':'PASS_SCOPED_720_HOURLY','okx':'HOLD_403_NO_RAW','other':rka['source_data']['hydromancer'],'raw_data_public':False,'historical_availability':'UNKNOWN','attribution':'Binance Vision; aggregate derivatives CC BY-NC-SA 4.0; private raw data; https://creativecommons.org/licenses/by-nc-sa/4.0/','formal_acceptance':'HOLD'}),
      'attention':('mrl01_v2',{'status':'UNRESOLVED_SCOPED','reason':'D/E all three CIs cross zero; funding mark is proxy not exact; OKX sampled request 403','action':'L1 direct data and L2 frozen exploratory research allowed within existing authorization; no strategy activation; no L3 or M11 pass','unknown':'point-in-time availability and exact settlement price remain unestablished'})}
    for domain,(name,value) in additions.items():
        ensure(name not in p[domain],'OVERWRITE');p[domain][name]=value
    check=copy.deepcopy(p)
    for domain,(name,_) in additions.items():del check[domain][name]
    ensure(canonical(check)==canonical(parent),'PARENT_CHANGED')
    esc=lambda s:html.escape(str(s),quote=True)
    cards=[]
    for a in hourly:
        pct=lambda n:f'{n*100:.5f}%'
        lo,hi=a['bootstrap95_ci']
        cards.append(f'<article class="card" data-study="{esc(a["study"])}" data-asset="{esc(a["asset"])}"><div class="cardhead"><b>{esc(a["asset"])}</b><span class="pill">未确定</span></div><p class="sub">{esc(a["study"])} · {esc(a["venue"])} · 样本外 {a["oos_targets"]} 小时 · L2 冻结回顾性研究</p><dl><dt>基线 MAE</dt><dd>{pct(a["baseline_mae"])}</dd><dt>滚动20期 MAE</dt><dd>{pct(a["rolling20_mae"])}</dd><dt>配对优势</dt><dd>{pct(a["paired_advantage"])}</dd><dt>95%区间</dt><dd>{pct(lo)} 至 {pct(hi)}</dd></dl><p class="fine">区间跨零 · 无执行资格 · 历史可得时刻未知</p><a href="{esc(a["result_url"])}">固定研究回执 ↗</a></article>')
    section='<section id="hourly-research"><h2>真实交易所小时数据 · 冻结研究 L2</h2><p class="sub">另三项回顾性研究，不与日度或模拟成交合计，未确认预测增益。</p><div class="cards">'+''.join(cards)+'</div></section>'
    st=p['data_resources']['official_history_l1_v2'];fm=st['funding_mark']
    section+=f'<section id="official-data-l1"><h2>直接历史数据 · L1 质量及探索</h2><article class="card"><b>Binance Vision</b><p>官方4个K线文件，4,320条，时间缺口0；Spot μs / USD-M ms。Kraken 限定720根小时K线；OKX 本次403，无数据。L1 可开展独立研究，不等于 L3。</p><p><a href="{esc(st["source_url"])}">固定数据质量回执 ↗</a></p><dl><dt>资金费率记录</dt><dd>{fm["events"]}</dd><dt>小时mark K线</dt><dd>{fm["mark_hour_rows"]}</dd><dt>严格时间匹配</dt><dd>{fm["exact_time_matches"]}</dd><dt>发生偏移</dt><dd>{fm["offset_matches"]}（1–{fm["max_observed_offset_ms"]} ms）</dd><dt>明确小时代理匹配</dt><dd>{fm["enclosing_hour_matches"]}</dd><dt>每1基币虚拟多头代理现金流</dt><dd>{esc(fm["one_base_unit_long_quote_proxy"])}</dd><dt>每1基币虚拟空头代理现金流</dt><dd>{esc(fm["one_base_unit_short_quote_proxy"])}</dd></dl><p class="fine">非真实资金扣款。代理mark不等于实际结算mark；精确结算与正式M4 HOLD。历史可得时刻未知。<a href="{esc(fm["source_url"])}">固定资金代理研究 ↗</a></p></article><p class="fine">Binance Vision 来源；派生聚合统计 <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">CC BY-NC-SA 4.0</a>；原始行情不展示。<a href="{esc(url("rka"))}">RKA v3 ↗</a></p></section>'
    doc=src['index.html'].decode()
    key='<section id="virtual-market"'
    ensure(doc.count(key)==1,'HTML_PARENT')
    doc=doc.replace(key,section+key,1)
    ensure(doc.replace(section,'',1)==src['index.html'].decode(),'HTML_PARENT_CHANGED')
    return p,doc
if __name__=='__main__':
    ensure(len(sys.argv)==len(PINS)+1,'INPUTS')
    src={k:Path(v).read_bytes() for k,v in zip(PINS,sys.argv[1:])}
    result,doc=apply(src)
    Path('projection.json').write_text(canonical(result),encoding='utf8')
    Path('index.html').write_text(doc,encoding='utf8')
