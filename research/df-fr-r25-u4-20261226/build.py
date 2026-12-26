"""U4 offline static evidence extension. Reuse U3 package and fixed receipt pins."""
import json, pathlib, hashlib, gzip, base64, zipfile, subprocess, tempfile, sys, html
from collections import Counter
from decimal import Decimal
R="research/df-fr-r25-"
S={
 "P2-F":("p2f-20261226/receipt-p2f.json","9dfd1e51497ac2b251026715f9392a863302a6e645ecb861e5db8149190c0925","74fa9879bd9fefc4cb44ff7d0e143ceba7f25a79"),
 "P2-G":("p2g-20261226/receipt.json","28d962d2b5b009811cb9d63aff6006bf7a083f09641050792a5f700b6c6e7b8f","ce3808adb500d8c769a39fa562dc8303a7df7bba"),
 "P2-H":("p2h-20261226/receipt.json","0f0d45dd019d063da50a5fd6f5d125af8989df6f6742df6ec4b49fe6ad4bf7c4","87eed8b75b1136425485b55503a507521a35b475"),
 "P3-B":("p3b-20261226/result.json.gz.b64","86ffbabfa6630f08041035bb065b7eaca2e16c283b9099692997a97ad2380498","a8603af61e3d5a48d0c03a2b7ecfbecc881a23ed"),
 "D5":("d5-depth-source-20261226.md","43c1a61c64d270249079b17827b5615163e1dde3edf65de4befeb3adeb86607b","a40b1214e036e4e6d66db178d89b6a4c5e4d6f77"),
 "D6":("d6-20261226/result1.json","b796406d3d4f13dfd968ca941040c4f4785aaaeed205d136692d2189598b7cb8","2fc146ff7d57faf1c4fbd1756f856ce137a8d8d1"),
 "D7":("d7-20261226/result1.json","5f335e28563215f24bac670d2a63a2b1bae2ad5986c2c4a447ca77f4a2aa4b33","77606e7b218fc5b42f0a44337a94a1d6a8c82773")}
U3=R+"u3-20261226/build_static.py"
def sha(b): return hashlib.sha256(b).hexdigest()
def need(ok,msg):
    if not ok: raise ValueError(msg)
def pin(path,h):
    b=path.read_bytes();need(sha(b)==h,"PIN:"+path.name);return b
def project(repo):
    v={}
    for k,(p,h,c) in S.items():
        b=pin(repo/(R+p),h)
        if k=="D5":continue
        if k=="P3-B":b=gzip.decompress(base64.b64decode(b.strip(),validate=True))
        v[k]=json.loads(b)
    f=v["P2-F"];need(len(f)==2 and [x["n"] for x in f]==[120,100000] and all(x["status"]=="PASS_SCOPED" and x["market_requests"]==x["real_orders"]==0 and x["native_rows"]==x["oracle_rows"]==x["n"] for x in f),"P2F")
    big=f[1];m=big["metrics"];g=v["P2-G"];b=g["baseline"]
    need(g["actual_pin"]==big["result_sha256"] and b["orders"]==m["submitted_orders"] and b["positive"]==m["fill_count"] and b["zero"]==m["zero_fill_cancels"] and b["zero_with_exhausted_depth"]==b["zero"] and g["formal_acceptance"]=="HOLD" and g["realistic_refill"]=="NOT_ESTABLISHED" and g["counterfactual_native"]=="NOT_RUN","P2G")
    h=v["P2-H"];need([x["arm"] for x in h]==["constant","changed"] and all(x["native_rows"]==x["oracle_rows"]==120 and x["real_orders"]==0 and x["status"]=="PASS_SCOPED" for x in h) and h[0]["metrics"]["fill_count"]==f[0]["metrics"]["fill_count"],"P2H")
    p=v["P3-B"];counts=Counter(x["decision"]["action"] for x in p["baseline"]);need(sum(counts.values())==p["baseline_size"] and p["formal_P3"]=="HOLD" and p["real_execution_authorized"] is False and all(x["research_only"] is True for x in p["baseline"]),"P3B")
    d=v["D6"];e=v["D7"];need(d["qualification"]=="PARSE_ONLY" and d["historical_data"]=="HOLD" and d["real_requests"]==d["real_orders"]==e["real_requests"]==e["real_orders"]==0 and e["formal_acceptance"]=="HOLD" and all(x["strategy_eligible"] is False and x["historical_available"] is None for x in e["rows"]),"DATA")
    return {"scope":"FIXED_SYNTHETIC_RESEARCH_RECEIPTS_ONLY","stage_a":"HOLD","stage_b":"NOT_RUN","stage_c":"NOT_AUTHORIZED","g2":"HOLD","real_historical_l2":"HOLD","actual_phone":"NOT_RUN","live_dashboard":False,
        "sources":{k:{"path":R+p,"sha256":h,"commit":c} for k,(p,h,c) in S.items()},
        "precision_case":{"bars":big["n"],"native_rows":big["native_rows"],"oracle_rows":big["oracle_rows"],"native_seconds":str(Decimal(big["run_case_elapsed_ns"])/Decimal(10**9)),"total_seconds":str(Decimal(big["outer_wall_ns"])/Decimal(10**9)),"rss_kib":big["peak_rss_kib"],"submissions":m["submitted_orders"],"fills":m["fill_count"],"zero_fill":b["zero"],"exhausted":b["zero_with_exhausted_depth"],"last_fill_bar":b["last_fill_index"]+1},
        "depth_change":{"constant_fills":h[0]["metrics"]["fill_count"],"changed_fills":h[1]["metrics"]["fill_count"],"rows":sum(x["native_rows"] for x in h),"realistic_refill":g["realistic_refill"]},
        "research_queue":{"decisions":p["baseline_size"],"counts":dict(counts),"checks":len(p["checks"]),"scope":"RESEARCH_ONLY_NOT_STRATEGIES"},
        "data":{"d6_rows":len(d["rows"]),"d6_controls":len(d["checks"]),"d6_qualification":d["qualification"],"d7_events":len(e["rows"]),"d7_rejections":len(e["rejections"]),"eligible_events":sum(x["strategy_eligible"] for x in e["rows"])},
        "counts_policy":"not additive across repeated fixtures; no new account counts or market returns"}
MARK='<p><a href="#r25-attention">查看 R25 研发证据与关注中心</a></p>'
def section(p):
    f=p["precision_case"];h=p["depth_change"];q=p["research_queue"];d=p["data"]
    def link(k):
        s=p["sources"][k];return '<a href="https://github.com/eleancorleone-png/DF-FR/blob/'+s["commit"]+'/'+s["path"]+'">'+k+' 固定证据</a>'
    cards=[
      ("真正的高真实性阻塞","历史真实 L2 尚未确立（HOLD）。D6 仅解析；D7 保留精确合成原件与事件身份，不建立真实历史资格。", " · ".join(link(k) for k in ("D5","D6","D7"))),
      ("单案例精验（非整体性能验收）",f"合成 {f['bars']:,} 根；原生与独立账本 {f['native_rows']:,}/{f['oracle_rows']:,} 行；原生 {Decimal(f['native_seconds']):.2f} 秒、总计 {Decimal(f['total_seconds']):.2f} 秒；峰值 {Decimal(f['rss_kib'])/1048576:.2f} GiB。",link("P2-F")),
      ("模拟机制限制",f"{f['submissions']:,} 次合成提交，{f['fills']:,} 次成交，{f['zero_fill']:,} 次零成交均对应耗尽盘口；最后成交第 {f['last_fill_bar']:,} 根。明确改变合成显示深度时，成交 {h['constant_fills']}→{h['changed_fills']}（两臂共 {h['rows']} 行）；真实流动性恢复未知。",link("P2-G")+" · "+link("P2-H")),
      ("研究队列（不是合格策略）",f"{q['decisions']} 个固定研究决策：复用限定负证 {q['counts']['REUSE_SCOPED_NEGATIVE']}；继续研究 {q['counts']['CONTINUE_RESEARCH_ONLY']}；重新验证 {q['counts']['NEED_REVALIDATION']}。{q['checks']} 项控制；未批准执行。",link("P3-B")),
      ("数据边界实测",f"D6：{d['d6_rows']} 行，{d['d6_controls']} 项控制，仅解析。D7：{d['d7_events']} 组合成事件，{d['d7_rejections']} 项拒绝，历史资格事件 {d['eligible_events']}。",link("D6")+" · "+link("D7"))]
    cardstr="".join('<article class="card"><h3>'+html.escape(t)+'</h3><p>'+html.escape(s)+'</p><small>'+l+'</small></article>' for t,s,l in cards)
    return '<section class="card evidence fr037-break" id="r25-attention"><h2>近期研发与 Owner 关注中心</h2><p class="warning">固定合成回执投影，非实时。完整阶段 A HOLD；阶段 B NOT_RUN；阶段 C 未授权；G2 HOLD。下列不是新账户、真实市场交易或独立收益，不与历史竞技场累加。</p><div class="fr037-grid">'+cardstr+'</div></section>'
def build(repo,dest):
    need(not dest.exists(),"DEST_EXISTS")
    p=project(repo)
    pin(repo/U3,"690cb4821f37db07aa3326dd59d12e4e0f4eb6f87a1d6b5202a02947daa2a3aa")
    with tempfile.TemporaryDirectory() as t:
        zpath=pathlib.Path(t)/"u3.zip"
        subprocess.run([sys.executable,"-I","-B",str(repo/U3),str(repo),str(zpath)],check=True,capture_output=True,timeout=60)
        need(sha(zpath.read_bytes())=="abc83804a1effc3de99431e438d37246478d3ea250adc1efbd2903e98254815e","U3_ZIP")
        with zipfile.ZipFile(zpath) as z:m={n:z.read(n) for n in z.namelist()}
    base=m["index.html"].decode();need(base.count("</header>")==1 and "r25-attention" not in base,"INSERT_POINT")
    s=section(p);m["index.html"]=base.replace("</header>",MARK+"</header>"+s).encode()
    need(m["index.html"].decode().replace(MARK,"").replace(s,"")==base,"BASE_CHANGED")
    m["r25-projection.json"]=(json.dumps(p,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode()
    m["manifest.json"]=(json.dumps({"scope":"U4_SYNTHETIC_STATIC_NOT_DEPLOYED","assets":{n:{"sha256":sha(m[n]),"bytes":len(m[n])} for n in sorted(m) if n!="manifest.json"},"browser":"NOT_RUN_U4","source_u3":"abc83804a1effc3de99431e438d37246478d3ea250adc1efbd2903e98254815e"},sort_keys=True)+"\n").encode()
    with zipfile.ZipFile(dest,"x",compression=zipfile.ZIP_STORED) as z:
        for n,b in sorted(m.items()):
            i=zipfile.ZipInfo(n,date_time=(2026,12,26,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b)
    with zipfile.ZipFile(dest) as z:need(z.testzip() is None and all(z.read(n)==b for n,b in m.items()),"READBACK")
    return {"status":"PASS_SCOPED_STATIC_EVIDENCE","zip_sha256":sha(dest.read_bytes()),"projection_sha256":sha(m["r25-projection.json"]),"html_sha256":sha(m["index.html"]),"files":sorted(m),"browser":"NOT_RUN_U4","formal_M11":"HOLD"}
if __name__=="__main__":print(json.dumps(build(pathlib.Path(sys.argv[1]).resolve(),pathlib.Path(sys.argv[2])),sort_keys=True))
