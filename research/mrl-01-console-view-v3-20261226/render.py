"""Static aggregate-only additive v3 view. Fixed real-history L1 evidence, no deployment."""
import json,hashlib,html,copy,sys
from decimal import Decimal as D
from pathlib import Path
PINS=json.loads("{\"pr\":{\"sha256\":\"c52662905c47ad2be1ce3c327fac1022284a3678ae9785d5876f8917d5da3db2\",\"commit\":\"f21144c3a83999ed28ebdef47dad54b447a060b6\",\"path\":\"research/mrl-01-console-view-v2-20261226/projection.json\"},\"ht\":{\"sha256\":\"a3a2e1a9641741439f4f95652198a03a90b44e338de82df6b98445ada2d67a8d\",\"commit\":\"f73024a9373a233d9e53ba3d38e2dc81cb5b4d8c\",\"path\":\"research/mrl-01-console-view-v2-20261226/index.html\"},\"ledger\":{\"sha256\":\"7c5adc150b075ba7486b196d4b642b221f42993d9d0cd6f603b29d17b3cdf521\",\"commit\":\"808078900677118d668100003fd95a427fa42279\",\"path\":\"research/binance-associated-mark-virtual-ledger-20261226/README.md\"},\"spot\":{\"sha256\":\"d80fc66c79e4f50a694f550312f63ea9a067f063626fba051186fe25b68824ac\",\"commit\":\"acbdd12e1da6e2b752dd17e426c641b707079ce7\",\"path\":\"research/l1-binance-spot-virtual-20261226/README.md\"},\"mark\":{\"sha256\":\"8c190ed433e382e9b8566e17cdf7ed15765b7820c4ea04b6e54cb0db18f3c9a5\",\"commit\":\"6ffb22f14e24b0d059ce652024d769583866ab25\",\"path\":\"research/binance-associated-mark-virtual-ledger-20261226/associated-mark-result.json\"},\"posts\":{\"sha256\":\"b87de8c0df10c720e2767470829082cfcfa47747766d21c3672d2af329cf94a5\",\"commit\":\"88e28d7ce0f937e34f3ee607615f1f0a4cd9cdfc\",\"path\":\"research/binance-associated-mark-virtual-ledger-20261226/virtual-ledger-result.json\"},\"sr\":{\"sha256\":\"e7313fe63071c01951de457f063150a7654f038f77827957812bb5bc185ad61f\",\"commit\":\"acbdd12e1da6e2b752dd17e426c641b707079ce7\",\"path\":\"research/l1-binance-spot-virtual-20261226/result.json\"}}")
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def need(v,why):
    if not v:raise ValueError(why)
def digest(x):return hashlib.sha256(x).hexdigest()
def link(k):return 'https://github.com/eleancorleone-png/DF-FR/blob/'+PINS[k]['commit']+'/'+PINS[k]['path']
def apply(src):
    need(set(src)==set(PINS),'INPUT_SET')
    for k in PINS:need(digest(src[k])==PINS[k]['sha256'],'PIN_'+k)
    parent=json.loads(src['pr']);p=copy.deepcopy(parent)
    m=json.loads(src['mark']);g=json.loads(src['posts']);s=json.loads(src['sr'])
    first=g['first'];reopen=g['reopen']
    need(m['all_match'] and m['api_rows']==m['archive_rows']==m['exact_rate_matches']==m['exact_timestamp_matches']==90 and m['rate_types']=={'Regular':90},'MATCH')
    need(first['source_sha256']==m['input_pins']['api'] and first['durable_posts']==720 and first['new_posts']==720 and first['reconciliation']=='PASS','POSTS')
    need(reopen['durable_posts']==720 and reopen['new_posts']==0 and reopen['duplicate_requests_no_new_effect']==720 and reopen['scenario_results_exact'],'REOPEN')
    by={}
    for z in first['scenarios']:
        need(z['events']==90 and z['not_full_account_nav'],'SCOPE')
        by.setdefault(z['virtual_initial_nominal_scale'],{})[z['sign']]=D(z['hypothetical_funding_cashflow_quote'])
    need(sorted(by)==[1000,10000,100000,1000000] and all(set(x)=={-1,1} and x[-1]==-x[1] for x in by.values()),'SYMMETRY')
    need(m['raw_rows_public']==first['raw_rows_public']==s['raw_rows_public']==0 and m['real_orders']==first['real_orders']==s['real_orders']==0,'RAW_OR_ORDERS')
    scenarios=[(x['asset'],r) for x in s['series'] for r in x['scenarios']]
    cash=[r for _,r in scenarios if r['rule']=='cash'];noncash=[r for _,r in scenarios if r['rule']!='cash']
    need(len(scenarios)==24 and len(cash)==6 and len(noncash)==18 and all(D(r['valuation_return'])==0 for r in cash) and all(D(r['valuation_return'])<0 for r in noncash),'SPOT_OUTCOME')
    need(all(x['evaluated_bars']==672 for x in s['series']) and s['status']=='L1_EXPLORATORY','SPOT_SCOPE')
    latest={'status':'PASS_SCOPED_ASSOCIATED_MARK_AND_VIRTUAL_FUNDING_ONLY','source_url':link('ledger'),'mark_result_url':link('mark'),'ledger_result_url':link('posts'),'official_exact_time_rate_records':90,'official_associated_mark_available':True,'actual_account_posting':'NOT_ESTABLISHED','historical_availability':'UNKNOWN','formal_M4':'HOLD','marks_differ_from_hour_open':m['marks_differ_count'],'max_mark_difference_quote':m['max_abs_mark_proxy_difference_quote_units'],'one_base_unit_long_quote_rounded':m['api_associated_mark_accounting_long_one_base_unit_quote'],'one_base_unit_short_quote_rounded':m['short_one_base_unit_quote'],'hour_open_long_proxy':m['enclosing_hour_open_proxy_long'],'proxy_minus_associated_flow_rounded':m['proxy_minus_associated_mark_cashflow'],'virtual_funding_posts':first['durable_posts'],'duplicate_replays_no_new_effect':reopen['duplicate_requests_no_new_effect'],'new_posts_after_reopen':reopen['new_posts'],'not_full_account_nav':True,'scenarios':first['scenarios'],'raw_data_public':False,'real_orders':0,'license':'Binance Vision / Binance public API; aggregate derivative CC BY-NC-SA 4.0 https://creativecommons.org/licenses/by-nc-sa/4.0/'}
    exploration={'status':'L1_EXPLORATORY_NOT_OOS','source_url':link('spot'),'result_url':link('sr'),'scenarios':len(scenarios),'noncash_negative':len(noncash),'cash_zero':len(cash),'evaluated_bars_per_asset':672,'cost_assumptions_bps_per_side':[5,10,25],'cost_assumptions_not_measured':True,'at_10bps':[{'asset':a,'rule':r['rule'],'valuation_return':r['valuation_return'],'max_marked_drawdown':r['max_marked_drawdown']} for a,r in scenarios if r['cost_bps_per_side_combined_hypothetical']==10],'no_strategy_activation':True,'formal_acceptance':'HOLD','license':'Binance Vision; aggregate derivative CC BY-NC-SA 4.0'}
    adds={'data_resources':('associated_funding_v3',latest),'research':('spot_virtual_exploration_v3',exploration),'attention':('l1_real_history_v3',{'status':'ASSOCIATED_MARK_NOW_AVAILABLE_L1','reason':'90/90 official history rate/time match; 720 hypothetical funding posts; all 18 noncash virtual scenarios negative on exposed month','supersedes':'earlier associated mark unavailable/proxy-only as current state; proxy study retained historically','action':'Continue scoped research, no champion, not full account NAV or real execution; formal M4/M10/M11/A/G2 HOLD.'})}
    for k,(n,v) in adds.items():need(n not in p[k],'OVERWRITE');p[k][n]=v
    check=copy.deepcopy(p)
    for k,(n,_) in adds.items():del check[k][n]
    need(canonical(check)==canonical(parent),'PARENT_CHANGED')
    esc=lambda x:html.escape(str(x),quote=True)
    rows=''.join(f'<tr><td>{esc(z["virtual_initial_nominal_scale"])}</td><td>{esc(z["sign"])}</td><td>{esc(z["hypothetical_funding_cashflow_quote"])}</td></tr>' for z in first['scenarios'])
    sp=''.join(f'<tr><td>{esc(z["asset"])}</td><td>{esc(z["rule"])}</td><td>{D(z["valuation_return"])*100:.4f}%</td></tr>' for z in exploration['at_10bps'])
    new=f'<section id="official-funding-v3"><h2>最新 L1：官方关联标记价与虚拟资金费账本</h2><div class="card"><b>90/90 时间及费率匹配，官方关联标记价已获得</b><p>早期小时开盘代理研究仍保留；39个关联标记价与小时开盘不同，最大差 {esc(m["max_abs_mark_proxy_difference_quote_units"])} 报价币。固定每1基币多头关联标记价计算 {esc(m["api_associated_mark_accounting_long_one_base_unit_quote"])}；空头 {esc(m["short_one_base_unit_quote"])}。此为假设持仓现金流，不是账户真实扣款。</p><p>虚拟资金费专用账本：720笔，私有本地重开，720次重复请求零新增效果；不是成交或全账户净值。</p><details><summary>4种名义资金规模 × 两方向（报价币）</summary><table><thead><tr><th>虚拟名义规模</th><th>方向</th><th>假设资金费现金流</th></tr></thead><tbody>{rows}</tbody></table></details><p>正式M4/M10/M11/Stage A/G2仍HOLD；历史发布时刻与账户实际入账未证明。</p><a href="{esc(link("ledger"))}">固定账本回执 ↗</a></div></section><section id="spot-explore-v3"><h2>真实历史数据 L1：现货虚拟探索</h2><div class="card"><b>24场景，18个非现金均负，6个现金不变</b><p>已使用过的2026年11月数据，每资产672小时；下一开盘价代理，假设每侧5/10/25bps综合成本，不是实测费率或成交。非独立样本外；没有冠军。</p><details><summary>10bps假设成本下的示例估值回报</summary><table><thead><tr><th>资产</th><th>规则</th><th>估值回报</th></tr></thead><tbody>{sp}</tbody></table></details><p>不代表策略有效性或未来收益。<a href="{esc(link("spot"))}">固定探索回执 ↗</a></p></div><p class="fine">Binance Vision / Binance 公开API市场数据；派生聚合统计 <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">CC BY-NC-SA 4.0</a>；不显示原始行情或逐笔资金费账本。</p></section>'
    doc=src['ht'].decode()
    anchor='<section id="official-data-l1">'
    need(doc.count(anchor)==1,'ANCHOR')
    # New information displayed first; label older proxy-only panel as historical.
    replacement=new+'<section id="official-data-l1">'
    doc=doc.replace(anchor,replacement,1)
    old_title='直接历史数据 · L1 质量及探索'
    new_title='直接历史数据 · L1 质量及早期小时代理研究（保留证据）'
    need(doc.count(old_title)==1,'TITLE')
    doc=doc.replace(old_title,new_title,1)
    need(doc.replace(new,'',1).replace(new_title,old_title,1)==src['ht'].decode(),'OLD_HTML_CHANGED')
    return p,doc
if __name__=='__main__':
    need(len(sys.argv)==len(PINS)+1,'INPUT_PATHS')
    p,h=apply({k:Path(v).read_bytes() for k,v in zip(PINS,sys.argv[1:])})
    Path('projection.json').write_text(canonical(p),encoding='utf8')
    Path('index.html').write_text(h,encoding='utf8')
