"""Reuse existing frozen research engine/independent stats/controller/local HTTP.
Private loopback integration only; no trade or remote owner auth."""
import hashlib,importlib.util,json,sqlite3,math,sys,subprocess,threading,secrets,time,html
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent
BASE=P.parent/'stage-a-convergence-20261226'
PINS={'kraken-cost-funded-integration.py':'f0b4e43a5ba23db658308cb85c573decb990864a7017ca4c4374fae83bc13f7f','funding-timestamp-statistics-export.py':'8603d6e9e6736539c127f0d1749d004f8bc9e33a2146e8d951a365b1a0cf6b6e','checkpoint-audit-controller-v2.py':'de0629c961ac5dbbe0eab8cd6085a8f5ccd76a1e582aa6635aa2e2d3fdafd9f8','local-owner-console.py':'a93ba38acc055c5acf9804690f486533c03fe7a0b0c581248ee9f8b371926fd9','analytics-calibration-fixed.json':'9e1cab3b2a128573f9cfcf40e6888cbf148051b24e8e7681d44a3d72a84c33f2','kraken-annual-private/manifest.json':'4e411e05fda05dc846789034e0b29fa492484d3dae1c81893b0d36818afa4e65','integrated-cost-ledger-private.sqlite':'5a335a2dfa117b5f8ff04b0099d99ebfeb0c7219506bc8f0f903d16c06cb0065','integrated-cost-funding-summary.json':'7fd6e81cd89db9fe87e4158b4370908766851341f7bb82c981268af29d40de74'}
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(name):
    b=(BASE/name).read_bytes();assert sha(b)==PINS[name],name;return b
def load_mod(name,file):
    pinned(file)
    spec=importlib.util.spec_from_file_location(name,BASE/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
E=load_mod('engine','kraken-cost-funded-integration.py')
S=load_mod('stats_independent','funding-timestamp-statistics-export.py')
M=load_mod('controller','checkpoint-audit-controller-v2.py')
HTTP=load_mod('http_console','local-owner-console.py')
JOBS={'research-btc':'PF_XBTUSD','research-eth':'PF_ETHUSD'}
CASES=[(cap,mode,pol) for cap in E.CAPS for mode in ('relative','absolute') for pol in E.POLICIES]
M.JOBS=JOBS;M.TEMPLATES={s:len(CASES) for s in JOBS.values()}
def encode_metric(k,v):
    return {'status':'NOT_APPLICABLE','value':None} if v is None else {'status':'OBSERVED_SCOPED','value':str(v) if isinstance(v,F) else v}
class ResearchInput:
    def __init__(self,template):
        self.a=template
        self.source=E.load(template)
        self.mark,self.rates=S.read_sources()[template]
        raw=pinned('analytics-calibration-fixed.json')
        self.cost={(x['asset'],x['side'],x['usd_size']):D(x['p95_cost_envelope_bps']) for x in json.loads(raw)['calibration_arms']}
        self.prior={f"{x['asset']}-{x['capital']}-{x['mode']}-{x['policy']}":x for x in json.loads(pinned('integrated-cost-funding-summary.json'))['results']}
        pinned('integrated-cost-ledger-private.sqlite')
        self.orig=sqlite3.connect(f"file:{BASE/'integrated-cost-ledger-private.sqlite'}?mode=ro",uri=True)
    def close(self):self.orig.close()
    def chunk(self,i):
        cap,mode,pol=CASES[i];case=f'{self.a}-{cap}-{mode}-{pol}'
        db=sqlite3.connect(':memory:');db.execute('create table e(c text,t integer,k text,body text,primary key(c,t,k))')
        try:
            row,new,dup,checks=E.run(db,self.a,self.source,self.cost,cap,mode,pol)
            assert row['status']=='L1_PRICE_PROXY_COMPLETE' and dup==0
            records=db.execute('select t,k,body from e where c=? order by t,k',(case,)).fetchall()
        finally:db.close()
        prev=self.orig.execute('select t,k,body from e where c=? order by t,k',(case,)).fetchall()
        assert records==prev and row==self.prior[case] and len(records)==new
        # Independent accounting and statistics from newly committed records.
        rows=S.prepare(records,S.TIMES,self.mark,self.rates)
        met,fund,oracle=S.run(F(cap),rows,'row_t')
        for key,orig in [('return','net_return_proxy'),('drawdown','sampled_mark_drawdown')]:
            assert math.isclose(float(met[key]),row[orig],rel_tol=1e-12,abs_tol=1e-12)
        assert math.isclose(float(fund/F(cap)),row['funding_over_cap'],rel_tol=1e-12,abs_tol=1e-12)
        return {'case_id':case,'summary':row,'events':records,'event_count':new,'engine_checks':checks,'independent_checks':oracle+3,'metrics':{k:encode_metric(k,v) for k,v in met.items()},'qualification':'HOLD','fill_truth':'UNKNOWN','historical_rule_truth':'UNKNOWN','source_scope':'PREVIOUSLY_OBSERVED_SEPT_2026_PROXY'}
M.Input=ResearchInput
def read_outputs(db,j):
    return [json.loads(b) for (b,) in db.execute('select payload from outputs where job=? order by idx',(j,))]
def public_job(db,j):
    t=M.status(db,j,'synthetic-owner','DF-FR');outputs=read_outputs(db,j)
    assert len(outputs)==t['committed']
    t.update(case_ids=[x['case_id'] for x in outputs],events=sum(x['event_count'] for x in outputs),independent_checks=sum(x['independent_checks'] for x in outputs),proxy_order_count=sum(x['summary']['proxy_order_count'] for x in outputs),unknown_fill_cases=len(outputs),zero_champion=True)
    return t
class App:
    def __init__(self,dbpath):
        self.dbpath=Path(dbpath);self.session=secrets.token_urlsafe(24);self.csrf=secrets.token_urlsafe(24);self.lock=threading.Lock();self.procs={}
        d=M.connect(self.dbpath)
        try:
            for j,t in JOBS.items():M.initialize(d,j,t)
        finally:d.close()
    def launch(self,j):
        assert j in JOBS
        if j in self.procs and self.procs[j].poll() is None:return False
        self.procs[j]=subprocess.Popen([sys.executable,str(P/'backend.py'),'worker',str(self.dbpath),j],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return True
    def reconcile(self,db):
        for j,p in self.procs.items():
            # Only our own child process handle. Lost acknowledgement is UNKNOWN.
            if p.poll() is not None:
                db.execute('begin immediate')
                r=M.row(db,j)
                if r[2] in {'RUNNING','PAUSE_REQUESTED','TERMINATE_REQUESTED'}:
                    db.execute("update jobs set state='UNKNOWN',version=version+1 where id=?",(j,))
                    M.event(db,j,'OWN_WORKER_EXIT_NO_ACK','UNKNOWN',r[4])
                db.execute('commit')
    def snapshot(self):
        with self.lock:
            d=M.connect(self.dbpath)
            try:
                self.reconcile(d)
                d.execute('begin')  # consistent read snapshot across status and output rows
                t={j:public_job(d,j) for j in JOBS}
                for j,v in t.items():
                    if v['status'] in {'RUNNING','PAUSE_REQUESTED','TERMINATE_REQUESTED'} and j not in self.procs:
                        v['last_recorded_status']=v['status'];v['status']='UNKNOWN'
                outputs=[x for j in JOBS for x in read_outputs(d,j)]
                d.execute('commit')
                return t,outputs
            finally:d.close()
    def statuses(self):return self.snapshot()[0]
    def cmd(self,f):
        j=f['job'];a=f['action']
        with self.lock:
            if j not in JOBS:return {'status':'DENIED_NO_CHANGE'}
            if a=='RESUME' and j in self.procs and self.procs[j].poll() is None:return {'status':'STATE_NO_CHANGE'}
            d=M.connect(self.dbpath)
            try:
                self.reconcile(d)
                r=M.row(d,j)
                if r[2] in {'RUNNING','PAUSE_REQUESTED','TERMINATE_REQUESTED'} and j not in self.procs:return {'status':'UNKNOWN_NO_CHANGE'}
                out=M.command(d,j,a,f['key'],int(f['version']))
                st=M.status(d,j,'synthetic-owner','DF-FR')
                if out['status']=='REQUEST_ACCEPTED' and a=='RESUME' and st['status']=='PENDING':self.launch(j)
                return out
            finally:d.close()
    def close(self):
        for p in self.procs.values():
            if p.poll() is None:p.terminate()
            p.wait(timeout=5)
    def render(self):
        t,outputs=self.snapshot()
        H=lambda x:html.escape(str(x),quote=True)
        def sec(title,body):return '<section><h2>'+H(title)+'</h2>'+body+'</section>'
        cases=len(outputs);events=sum(x['event_count'] for x in outputs)
        rows=[]
        for x in outputs:
            r=x['summary'];rows.append('<li>'+H(x['case_id'])+' · return proxy '+H(f"{100*r['net_return_proxy']:.4f}%")+' · drawdown '+H(f"{100*r['sampled_mark_drawdown']:.4f}%")+' · qualification HOLD</li>')
        ops=[]
        for j,v in t.items():
            forms=[]
            for a in {'RUNNING':['PAUSE','TERMINATE'],'PAUSED':['RESUME','TERMINATE'],'PENDING':['TERMINATE']}.get(v['status'],[]):
                fields={'job':j,'action':a,'version':v['version'],'key':j+'-'+a+'-'+str(v['version']),'csrf':self.csrf}
                forms.append('<form method="post" action="/control">'+''.join('<input type="hidden" name="'+H(k)+'" value="'+H(z)+'">' for k,z in fields.items())+'<button>'+H(a)+'</button></form>')
            ops.append('<article><b>'+H(j)+'</b> '+H(v['status'])+' '+H(v['committed'])+'/32'+''.join(forms)+'</article>')
        sections=[
         sec('总览',f'<p>Stage A HOLD · 已提交 {cases}/64 · 资格 0 · 真实订单 0</p>'),
         sec('策略竞技场','<p>固定历史代理复现；同组比较，不升级资格。</p><ul>'+''.join(rows)+'</ul>'),
         sec('虚拟市场',f'<p>实际程序账本事件 {events}；价格代理订单 {sum(v["proxy_order_count"] for v in t.values())}；真实成交 UNKNOWN</p>'),
         sec('科研与实验',f'<p>两独立资产固定程序任务；独立复算 {sum(v["independent_checks"] for v in t.values())}；不构成新样本外验证。</p>'),
         sec('数据与资源','<p>固定研究期 2026-09-10 至 09-24 UTC。来源摘要经过核验；当前行情与费用账单 UNKNOWN。</p>'),
         sec('Owner 关注','<p>当前是实际收敛后台；本地测试身份，不是正式 Owner 认证。历史规则/真实成交不可证明。零冠军。</p>'),
         sec('任务实控',''.join(ops))]
        return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DF-FR</title><style>body{font:16px system-ui;margin:12px;background:#0c1322;color:#e5edf7}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px}section{border:1px solid #334155;padding:12px;overflow-wrap:anywhere;min-width:0}button{min-height:44px}ul{padding-left:20px}</style><h1>DF-FR 实际科研后台</h1><main>'+''.join(sections)+'</main></html>'
if __name__=='__main__':
    assert len(sys.argv)==4 and sys.argv[1]=='worker' and sys.argv[3] in JOBS
    d=M.connect(Path(sys.argv[2]))
    try:M.worker(d,sys.argv[3],delay=0.025)
    finally:d.close()
