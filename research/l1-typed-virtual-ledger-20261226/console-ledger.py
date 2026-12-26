"""L1 read-only console projection from actual typed SQLite; private scenario details.
Public projection contains only engineering counts and reference labels.
"""
import sqlite3,json,hashlib,html,copy
from fractions import Fraction as F
from pathlib import Path
from html.parser import HTMLParser
P=Path(__file__).parent
parent=(P/'console-parent.html').read_bytes()
assert hashlib.sha256(parent).hexdigest()=='eacb9954b77520d6bd4ad418eefb4103dc33b7d786b9527830782ce1c5692432'
source=sqlite3.connect((P/'typed.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
assert source.execute('pragma integrity_check').fetchone()==('ok',)
out={}; private=[]
labels={'HL_BASE':'Hyperliquid · 无预算约束压力组','HL_BUDGET':'Hyperliquid · 90%新增仓位预算组','BN_HOURLY':'Binance USD-M · 小时价格代理'}
for scope,count,nsc in source.execute('select scope,count(*),count(distinct scenario) from event group by scope'):
 funds=source.execute("select count(*) from event where scope=? and event_kind='FUNDING'",(scope,)).fetchone()[0]
 refs=[r[0] for r in source.execute("select distinct funding_basis from event where scope=? and event_kind='FUNDING'",(scope,))]
 coverage=dict(source.execute('select coverage_reason,count(*) from event where scope=? group by coverage_reason',(scope,)))
 assert nsc==32 and count==sum(coverage.values()) and len(refs)==1
 out[scope]=dict(scenarios=nsc,events=count,funding_events=funds,funding_reference=refs[0],coverage_reasons=coverage)
 for (key,) in source.execute('select distinct scenario from event where scope=? order by scenario',(scope,)):
  r=source.execute('select equity,fee,fund,qty from event where scope=? and scenario=? order by seq',(scope,key)).fetchall();start=F(key.split(':')[1] if scope.startswith('HL') else key.split(':')[0]);peak=start;dd=F(0)
  for e,_,_,_ in r:
   e=F(e);peak=max(peak,e);dd=max(dd,(peak-e)/peak)
  private.append(dict(scope=scope,scenario=key,capital=str(start),ending_equity=float(F(r[-1][0])),event_drawdown_percent=float(dd*100),fees=float(sum(F(x[1]) for x in r)),funding_cashflow=float(sum(F(x[2]) for x in r)),nonzero_virtual_qty_events=sum(F(x[3])!=0 for x in r)))
source.close()
assert sum(x['events'] for x in out.values())==28864 and len(private)==96
assert out['HL_BUDGET']['coverage_reasons']['BUDGET']==200 and out['HL_BASE']['coverage_reasons']['FULL_PROXY']==520 and out['BN_HOURLY']['coverage_reasons']['NO_DEPTH_PRICE_PROXY']==2010
e=html.escape
cards=[]
for scope,x in out.items():
 ref='官方关联资金结算标记价（历史记录）' if x['funding_reference']=='OFFICIAL_ASSOCIATED_FUNDING_MARK' else '真实资金费率 × 先前盘口中价代理；非真实预言机价格'
 rows=''.join(f'<dt>{e(k)}</dt><dd>{v:,}</dd>' for k,v in x['coverage_reasons'].items())
 cards.append(f'<article class="card" data-ledger-scope="{scope}"><b>{labels[scope]}</b><p class="sub">{ref}</p><dl><dt>虚拟场景</dt><dd>{x["scenarios"]}</dd><dt>账本记录</dt><dd>{x["events"]:,}</dd><dt>资金事件记录</dt><dd>{x["funding_events"]:,}</dd>{rows}</dl></article>')
section='<section id="real-reference-ledger"><h2>真实行情参考 · 独立虚拟账本</h2><p>三组研究臂，96个情景，28,864条持久化记录。无真实订单。静态报价与小时价格代理均不是实际成交；不与合成竞技场合计。</p><div class="cards">'+''.join(cards)+'</div><p class="fine">正式验收保持 HOLD；非持续风险与清算保障。<a href="https://github.com/eleancorleone-png/DF-FR/blob/811cabd5376fd3983225bfe9fc9da732e5c7c639/research/l1-typed-virtual-ledger-20261226/reopen-summary.json">固定账本回执</a></p></section>'
doc=parent.decode();assert doc.count('</main>')==1
public=doc.replace('</main>',section+'</main>')
assert public.replace(section,'')==doc
private_section='<section id="private-virtual-account-detail"><h2>私有虚拟账户研究明细</h2><p>非真实成交、非策略评级。HL资金费现金流为代理，Binance使用实际历史关联价；费用均假设。回撤仅按事件估值。</p>'
for scope in labels:
 private_section+='<details><summary>'+labels[scope]+' · 32 个虚拟情景</summary>'
 for x in [z for z in private if z['scope']==scope]:
  private_section+='<article class="card"><b>'+e(x['scenario'])+'</b><dl>'
  for k,l in [('ending_equity','虚拟期末权益（报价币种）'),('event_drawdown_percent','事件抽样回撤 %'),('fees','假设费用'),('funding_cashflow','资金结算或代理'),('nonzero_virtual_qty_events','有数量变动的虚拟事件')]:
   private_section+=f'<dt>{l}</dt><dd>{x[k]:,.6g}</dd>'
  private_section+='</dl></article>'
 private_section+='</details>'
private_section+='</section>'
pdoc=public.replace('</main>',private_section+'</main>');assert pdoc.replace(private_section,'')==public
class Parser(HTMLParser):
 def __init__(self):super().__init__();self.scopes=[];self.ids=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'data-ledger-scope' in a:self.scopes.append(a['data-ledger-scope'])
  if 'id' in a:self.ids.append(a['id'])
for d,priv in ((public,False),(pdoc,True)):
 x=Parser();x.feed(d);assert set(x.scopes)==set(labels) and len(x.scopes)==3 and len(x.ids)==len(set(x.ids));assert ('private-virtual-account-detail' in x.ids)==priv
(P/'console-public.html').write_text(public);(P/'console-private.html').write_text(pdoc);(P/'console-private-projection.json').write_text(json.dumps(private,ensure_ascii=False));(P/'console-public-projection.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True))
print(json.dumps(dict(status='PASS_SCOPED_ACTUAL_SQL_PROJECTION',public_sha=hashlib.sha256(public.encode()).hexdigest(),private_sha=hashlib.sha256(pdoc.encode()).hexdigest(),scenarios=96,events=28864,parent_exact=True,private_details=96,public_private_details=0,browser_render='NOT_RUN',no_deployment=True)))
