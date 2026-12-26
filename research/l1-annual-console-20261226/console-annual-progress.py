"""Actual annual research, execution-proxy evidence and pending forecast status read model.
No external publication, real-market control, or private values in public projection.
"""
import json,sqlite3,hashlib,html
from pathlib import Path
from html.parser import HTMLParser
P=Path(__file__).resolve().parent;Y=P.parent.parent/"df-fr-year-um-private";K=P.parent.parent/"df-fr-kraken-hourly-private"
def ro(p):return sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True)
db=ro(Y/"year-private.sqlite");prices=dict(db.execute("select symbol,count(*) from bar group by symbol"));db.close();assert sum(prices.values())==17520
db=ro(Y/"btc-year-mark-private.sqlite");marks=dict(db.execute("select source_kind,count(*) from mark group by source_kind"));db.close();assert marks=={"MONTHLY":8736,"DAILY":24}
db=ro(Y/"btc-year-funding-private.sqlite");fund=db.execute("select count(distinct ts_ms),count(*) from settlement").fetchone();db.close();assert fund==(1095,8760)
db=ro(Y/"btc-year-virtual-account.sqlite");annual=db.execute("select count(distinct scenario),count(*) from event").fetchone();db.close();assert annual==(32,315360)
hundred=json.loads((Y/"precise-hundred-queue-summary.json").read_bytes());rp=Y/"precise-hundred-private/receipts.jsonl";rb=rp.read_bytes();assert hashlib.sha256(rb).hexdigest()==hundred["private_receipts_sha256"]
receipts=[json.loads(x) for x in rb.splitlines()];assert len(receipts)==hundred["planned"]==100
good=[x for x in receipts if x["status"]=="COMPLETE"];assert len(good)==100 and len({r["ledger_sha256"] for r in good})==100
assert sum(r["events"] for r in good)==hundred["total_completed_events"]==12987000
assert all((Y/"precise-hundred-private"/(r["task_id"]+".ndjson.gz")).stat().st_size==r["compressed_bytes"] for r in good)
fast=json.loads((Y/"minute-fast-load-comparison.json").read_bytes());assert fast["effective_candidates"]==1000 and fast["exact_result_match"] is True
live=ro(Y/"current-btc-research-events-private.sqlite");le=[json.loads(x[0]) for x in live.execute("select payload from event order by seq")];live.close();assert le[-1]["decision"]=="REJECT_NO_QUALIFIED_ESA" and le[-1]["real_orders"]==0
pr=[json.loads((K/"prospective-variance-20261227-receipt.json").read_bytes()),json.loads((Y/"funding-20261226-1600-receipt.json").read_bytes())]
assert all(x["status"]=="FROZEN_BEFORE_TARGET" for x in pr)
values=dict(annual_price_hours=sum(prices.values()),annual_mark_hours=sum(marks.values()),annual_mark_daily_repair=marks["DAILY"],funding_events=fund[0],annual_virtual_scenarios=annual[0],annual_virtual_events=annual[1],fast_paths=fast["effective_candidates"],fast_events=fast["candidate_event_evaluations"],fast_median_s=round(fast["arrow_median_seconds"],2),exact_virtual_tasks=len(good),exact_virtual_events=hundred["total_completed_events"],exact_virtual_seconds=round(hundred["end_to_end_seconds"],2),current_real_snapshot_count=1,current_no_candidate=True,prospective_pending=2,real_orders=0)
labels={"annual_price_hours":"两市场标的小时价格","annual_mark_hours":"BTC标记小时","annual_mark_daily_repair":"独立日档补齐小时","funding_events":"官方关联资金事件","annual_virtual_scenarios":"年度虚拟情景","annual_virtual_events":"年度虚拟事件","fast_paths":"不同快筛路径","fast_events":"快筛候选事件","fast_median_s":"快筛三次中位秒","exact_virtual_tasks":"完整代理账本任务","exact_virtual_events":"精验代理事件","exact_virtual_seconds":"百任务端到端秒","current_real_snapshot_count":"同市场当前观察","prospective_pending":"待核验前瞻观察","real_orders":"真实订单"}
def rows(keys):
    return "".join('<dt>'+html.escape(labels[k])+'</dt><dd>'+format(values[k],",")+'</dd>' for k in keys)
public='<section id="annual-research-progress"><h2>年度真实参考 · 实际研究工作负载</h2><p>全部来源于实际本地持久化表与任务终态回执，非正式验收。</p><div class="cards"><article class="card"><b>年度来源与虚拟账本</b><dl>'+rows(list(labels)[:6])+'</dl></article><article class="card"><b>程序化快筛及精验代理</b><dl>'+rows(list(labels)[6:12])+'</dl></article><article class="card"><b>实际反馈及前瞻观察</b><dl>'+rows(list(labels)[12:])+'</dl><p>当前无合格候选；两个事前冻结目标待真实结果。</p></article></div><p class="fine">快筛与精验仍是价格/费用代理，非实际成交。M7/M8 限定证据，不是全部验收。</p></section>'
details=json.loads((Y/"annual-account-analysis-private.json").read_bytes());assert len(details)==32
private='<section id="annual-private-virtual-values"><h2>私有年度虚拟研究明细</h2><p>下列数值为假设执行及费用压力，不是投资建议、实际收益或合格策略。</p>'
from fractions import Fraction as F
for x in details:
    private+='<details><summary>'+html.escape(f'{x["cap"]} | {x["policy"]} | {x["fee"]}')+'</summary><dl>'
    for k,l in (("return_ratio","虚拟期末收益率"),("drawdown","采样回撤"),("fee_ratio","假设费用比率"),("funding_ratio","资金流比率")):
        private+='<dt>'+l+'</dt><dd>'+format(float(F(x[k]))*100,".5f")+'%</dd>'
    private+='</dl></details>'
private+='</section>'
class Check(HTMLParser):
    def __init__(self):super().__init__();self.ids=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
for mode in ("public","private"):
    base=(P/f"console-{mode}-observations.html").read_text()
    add=public+(private if mode=="private" else "")
    htmlout=base.replace("</main>",add+"</main>")
    assert htmlout.replace(add,"")==base
    c=Check();c.feed(htmlout);assert len(c.ids)==len(set(c.ids))
    assert ("annual-private-virtual-values" in c.ids)==(mode=="private")
    (P/f"console-{mode}-annual.html").write_text(htmlout)
(P/"console-annual-public-summary.json").write_text(json.dumps(values,sort_keys=True,indent=2))
print(json.dumps(dict(status="L1_ACTUAL_ANNUAL_CONSOLE_PROJECTION",**values,private_scenario_details=len(details),public_private_scenario_values=0,browser_render="NOT_RUN",remote_control="NOT_DEPLOYED",scope="Read-only HTML view bound to local data/receipts, not seven-domain formal M11 acceptance."),sort_keys=True,indent=2))
