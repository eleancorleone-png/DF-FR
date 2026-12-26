"""Private/local read-only projection of actual research observation events.
Public view includes counts/status only, not prices, state ratios, or forecast values."""
import json,sqlite3,hashlib,html
from pathlib import Path
from html.parser import HTMLParser
P=Path(__file__).resolve().parent;S=P.parent.parent/"df-fr-kraken-hourly-private"
db=sqlite3.connect((S/"observed-state-private.sqlite").resolve().as_uri()+"?mode=ro",uri=True)
assert db.execute("pragma integrity_check").fetchone()==("ok",)
obs={}
for key,n,payload in db.execute("select observation,seq,payload from observation_event order by observation,seq"):
    event=json.loads(payload);assert event["key"]==key
    obs.setdefault(key,[]).append(event)
db.close()
assert len(obs)==2
for e in obs.values():
    assert [x["event_type"] for x in e]==["OBSERVED_MARKET_FACT","DESCRIPTIVE_INFERENCE","VIRTUAL_RESEARCH_DISPOSITION"]
    assert e[2]["decision"]=="REJECT_NO_QUALIFIED_ESA" and all(e[2][k]==0 for k in ("virtual_orders","virtual_fills","ledger_changes","real_orders"))
freeze=(S/"prospective-variance-20261227-private.json").read_bytes()
assert hashlib.sha256(freeze).hexdigest()=="60dff69b00d84fa540d774b89b9b5b69bbd8ce88f432904d77c6efe09a87b1fe"
target=json.loads(freeze)
summary=dict(observation_events=sum(len(e) for e in obs.values()),observations=len(obs),rejected_no_candidate=len(obs),virtual_orders=0,real_orders=0,prospective_status="FROZEN_AWAITING_TARGET",target_start_utc=target["target_start_utc"],target_end_utc=target["target_end_utc"])
public='<section id="observed-research-feed"><h2>真实只读市场观察 · L1</h2><p>当前为研究资产，未晋级交易策略。真实行情事实、描述性推断和虚拟决策分别记录。</p><div class="cards"><article class="card"><dl><dt>实际行情观察</dt><dd>'+str(summary["observations"])+'</dd><dt>持久化事件</dt><dd>'+str(summary["observation_events"])+'</dd><dt>无合格候选拒绝</dt><dd>'+str(summary["rejected_no_candidate"])+'</dd><dt>虚拟 / 真实订单</dt><dd>0 / 0</dd></dl></article><article class="card"><b>前瞻方差代理实验</b><p>目标日已预先冻结，尚未得出结果。</p><dl><dt>UTC 目标</dt><dd>'+html.escape(target["target_start_utc"][:10])+'</dd></dl></article></div><p class="fine">不是正式阶段A验收或长期影子运行。</p></section>'
private='<section id="private-observation-detail"><h2>私有市场研究明细</h2><p>仅描述历史实测波动代理；不推荐交易。</p>'
for e in sorted(obs.values(),key=lambda x:x[0]["received_utc"]):
    f,i,d=e
    private+='<article class="card"><dl><dt>接收时间 UTC</dt><dd>'+html.escape(f["received_utc"])+'</dd><dt>最近完成小时结束 UTC</dt><dd>'+html.escape(f["last_completed_end_utc"])+'</dd><dt>描述性状态</dt><dd>'+html.escape(i["state"])+'</dd><dt>方差代理比值</dt><dd>'+format(i["variance_ratio"],".6g")+'</dd><dt>决策结果</dt><dd>'+html.escape(d["decision"])+'</dd></dl></article>'
private+='</section>'
class IDs(HTMLParser):
    def __init__(self):super().__init__();self.ids=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:self.ids.append(a["id"])
for visibility in ("public","private"):
    source=(P/("console-"+visibility+".html")).read_text()
    assert source.count("</main>")==1
    section=public+(private if visibility=="private" else "")
    out=source.replace("</main>",section+"</main>")
    assert out.replace(section,"")==source
    p=IDs();p.feed(out);assert len(p.ids)==len(set(p.ids))
    assert "observed-research-feed" in p.ids and ("private-observation-detail" in p.ids)==(visibility=="private")
    if visibility=="public":assert "variance_ratio" not in public and all(x not in public for x in ("candidate_week_mean","baseline_available_mean","last_completed_end_utc","received_utc"))
    (P/f"console-{visibility}-observations.html").write_text(out)
print(json.dumps(dict(status="ACTUAL_SQL_OBSERVATION_PROJECTION",**summary,public_private_values=0,parent_preserved=True,browser_render="NOT_RUN",no_deployment=True),sort_keys=True,indent=2))
