"""Local-only product prototype: actual evidence and actual bounded synthetic task controls.
No remote deployment, no real owner auth, no trade endpoints. Synthetic session for local tests only."""
import hashlib,html,json,importlib.util,secrets,subprocess,sys,threading,urllib.parse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("controller",P/"checkpoint-audit-controller-v2.py");M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
FIXED_SHA="25406c1c5e4ae1a8e1670c56f0edb1cb22bc42dc170b534c47d3256653910ec6"
def h(x):return html.escape(str(x),quote=True)
def pct(x):return f"{100*x:.3f}%" if isinstance(x,(int,float)) else "UNKNOWN"
class App:
    def __init__(self,dbpath):
        self.dbpath=dbpath;raw=(P/"m11-fixed-status.json").read_bytes();assert hashlib.sha256(raw).hexdigest()==FIXED_SHA
        self.fixed=json.loads(raw);self.session=secrets.token_urlsafe(24);self.csrf=secrets.token_urlsafe(24);self.lock=threading.Lock();self.procs={}
        d=M.connect(dbpath)
        for j in ("synthetic-pause","synthetic-stop"):M.initialize(d,j,M.JOBS[j])
        d.close()
    def launch(self,j):
        assert j in ("synthetic-pause","synthetic-stop")
        if j in self.procs and self.procs[j].poll() is None:return False
        self.procs[j]=subprocess.Popen([sys.executable,str(P/"checkpoint-audit-controller-v2.py"),str(self.dbpath),j],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return True
    def statuses(self):
        with self.lock:
            db=M.connect(self.dbpath)
            try:
                for j,p in self.procs.items():
                    if p.poll() is not None:M.reconcile_owned_exit(db,j,p)
                return {j:M.status(db,j,"synthetic-owner","DF-FR") for j in ("synthetic-pause","synthetic-stop")}
            finally:db.close()
    def cmd(self,form):
        with self.lock:
            j=form.get("job")
            if j not in ("synthetic-pause","synthetic-stop"):return {"status":"DENIED_NO_CHANGE"}
            db=M.connect(self.dbpath)
            try:
                # A resume request must not be sent before the prior owned worker has exited.
                if form["action"]=="RESUME" and j in self.procs and self.procs[j].poll() is None:return {"status":"STATE_NO_CHANGE"}
                out=M.command(db,j,form["action"],form["key"],int(form["version"]))
                st=M.status(db,j,"synthetic-owner","DF-FR")
                if out["status"]=="REQUEST_ACCEPTED" and form["action"]=="RESUME" and st["status"]=="PENDING":self.launch(j)
                return out
            finally:db.close()
    def stop_for_test(self):
        # Cleanup only processes started by this local isolated prototype.
        for p in self.procs.values():
            if p.poll() is None:p.terminate()
            p.wait(timeout=5)
    def render(self):
        x=self.fixed;s=x["stage"];m=x["latest_joint_market"];r=x["runtime"];rs=x["research"];new=x["new_research"];tasks=self.statuses()
        cards=[]
        def sec(title,body):cards.append(f'<section><h2>{h(title)}</h2>{body}</section>')
        sec("总览",f'<div class="big">{h(s["A"])}</div><p>Stage B: {h(s["B"])}；Stage C: {h(s["C"])}</p><p>合格策略 <strong>{h(s["qualified_strategies"])}</strong> | 真实订单 <strong>{h(s["real_orders"])}</strong></p><p>固定证据更新时间：{h(x["evidence_index_utc"])}；非实时总览</p>')
        arr=[]
        for z in rs["weekly_policy_risk"]:
            arr.append(f'<li><strong>{h(z["policy"])}</strong> 净收益代理 {pct(z["mean_net_return_proxy"])} · 样本回撤 {pct(z["mean_observed_sample_drawdown"])} · 成交 {h(z["fills"])}</li>')
        sec("策略竞技场",'<p>相同历史周和四档虚拟资本，探索样本，不排名资格。</p><ul>'+''.join(arr)+'</ul><p>样本外、夏普、胜率及连续回撤：未建立或 UNKNOWN。</p>')
        sec("虚拟市场",f'<p>固定原生面板每轮：{h(r["distinct_original_paths"])}路径，{h(r["virtual_orders_per_run"])}虚拟订单、{h(r["virtual_fills_per_run"])}虚拟成交。</p><p>最近双资产观察拒绝：{h(m["decision"])}，该次虚拟订单 {h(m["virtual_orders"])}。当前账户净值、仓位、订单：UNKNOWN（非实时服务）。</p>')
        sec("科研与实验",f'<p>配对 {h(new["pair_cases"])}、跨时间 {h(new["transfer_cases"])}、Carry {h(new["carry_cases"])} 代理情景；不构成策略资格。</p><ul>'+''.join(f'<li>{h(a["name"])} · {h(a["status"])}</li>' for a in x["prospective"]["pending"])+'</ul>')
        sec("数据与资源",f'<p>最后记录双盘口：{h(m["book_received_utc"])}；已是固定快照，不证明现时新鲜。</p><p>历史精验单进程 {h(r["baseline_wall_seconds"])} 秒；目录四进程 {h(r["catalog_wall_seconds"])} 秒（不同加载路径）。真实资源账单 UNKNOWN。</p>')
        sec("Owner 关注",'<p>完整市场规则、历史可得性、正式样本外判定仍 HOLD。真实交易禁止。</p><p>新的事实与假设分开；零冠军不强制补齐。三项前瞻目标待完成。</p>')
        ops=[]
        for j,t in tasks.items():
            allowed={"RUNNING":["PAUSE","TERMINATE"],"PAUSED":["RESUME","TERMINATE"],"PENDING":["TERMINATE"]}.get(t["status"],[])
            forms=[]
            for a in allowed:
                forms.append(f'<form method="post" action="/control"><input type="hidden" name="job" value="{h(j)}"><input type="hidden" name="action" value="{h(a)}"><input type="hidden" name="version" value="{h(t["version"])}"><input type="hidden" name="key" value="{h(j+"-"+a+"-"+str(t["version"]))}"><input type="hidden" name="csrf" value="{h(self.csrf)}"><button>{h(a)}</button></form>')
            ops.append(f'<article><strong>{h(j)}</strong><p>{h(t["status"])} · {h(t["committed"])}/{h(t["total"])} committed</p><div class="actions">{"".join(forms)}</div></article>')
        sec("本地任务实控",'<p>真实本地后台状态；合成任务限定。命令受理和确认状态分开。</p>'+''.join(ops))
        css='''*{box-sizing:border-box}body{font-family:system-ui,sans-serif;background:#0c1322;color:#e5edf7;margin:0;padding:18px}header{max-width:1100px;margin:auto}h1{font-size:clamp(22px,4vw,34px);margin:0 0 6px}header p{color:#a9bad4}main{display:grid;gap:14px;grid-template-columns:repeat(2,minmax(0,1fr));max-width:1100px;margin:18px auto}section{overflow-wrap:anywhere;border:1px solid #29384c;background:#142036;border-radius:12px;padding:18px}h2{font-size:19px;margin:0 0 10px;color:#8bdaf1}.big{font-size:32px;color:#f2c46d;font-weight:800}p,li{line-height:1.55}ul{padding-left:20px}.actions{display:flex;flex-wrap:wrap;gap:8px}button{padding:12px 16px;border:0;border-radius:8px;background:#69d2d8;color:#0c1322;font-weight:700;min-height:44px;cursor:pointer}article{border-top:1px solid #334155;padding:10px 0}footer{max-width:1100px;margin:auto;color:#a9bad4}@media(max-width:720px){body{padding:12px}main{grid-template-columns:1fr}section{padding:14px}}'''
        return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DF-FR 本地控制台</title><style>'+css+'</style><header><h1>DF-FR 研究实验室</h1><p>Stage A 收敛 · 本地合成身份试用 · 非实际Owner认证</p></header><main>'+''.join(cards)+'</main><footer>固定证据和真实本地任务分开。没有账户或交易端点。</footer></html>'
def server(app):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def authorized(self):
            # Synthetic test session. Production owner identity not established.
            cookie=self.headers.get("Cookie","")
            return secrets.compare_digest(cookie,"df_fr_test_session="+app.session)
        def emit(self,code,body,typ="application/json; charset=utf-8"):
            if isinstance(body,str):body=body.encode()
            self.send_response(code);self.send_header("Content-Type",typ);self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
        def do_GET(self):
            if not self.authorized():self.emit(403,'{"status":"DENIED_NO_DATA"}');return
            if self.path=="/":self.emit(200,app.render(),"text/html; charset=utf-8")
            elif self.path=="/api/status":self.emit(200,json.dumps(app.statuses()))
            else:self.emit(404,'{"status":"UNKNOWN"}')
        def do_POST(self):
            if not self.authorized():self.emit(403,'{"status":"DENIED_NO_CHANGE"}');return
            if self.path!="/control":self.emit(404,'{"status":"UNKNOWN"}');return
            try:
                n=int(self.headers.get("Content-Length","0"));assert 0<n<=4096
                q=urllib.parse.parse_qs(self.rfile.read(n).decode(),strict_parsing=True);assert set(q)=={"job","action","key","version","csrf"} and all(len(v)==1 for v in q.values())
                f={k:v[0] for k,v in q.items()}
                if not secrets.compare_digest(f["csrf"],app.csrf):self.emit(403,'{"status":"DENIED_NO_CHANGE"}');return
                res=app.cmd(f)
            except (ValueError,AssertionError,KeyError,UnicodeError):self.emit(400,'{"status":"INVALID_NO_CHANGE"}');return
            if res["status"]=="REQUEST_ACCEPTED" and "application/json" not in self.headers.get("Accept",""):
                self.send_response(303);self.send_header("Location","/");self.send_header("Cache-Control","no-store");self.send_header("Content-Length","0");self.end_headers();return
            self.emit(200 if res["status"]=="REQUEST_ACCEPTED" else 409,json.dumps(res))
    return ThreadingHTTPServer(("127.0.0.1",0),Handler)
