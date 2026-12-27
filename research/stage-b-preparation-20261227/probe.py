"""New W0-W4 integrated synthetic engineering probe, no Stage A experiment replay.
Uses only installed user-runtime CLI and the actual three isolated worker envs.
No live data, forecasts, generated strategies, account or real orders.
"""
from pathlib import Path
import json,hashlib,subprocess,sys,tempfile,time,sqlite3

CORE,NATIVE,FAST,INTEGER_FIXTURE=sys.argv[1:]
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def dig(x):return hashlib.sha256(enc(x)).hexdigest()
def call(cli,*a):
    r=subprocess.run([cli,*map(str,a)],capture_output=True,timeout=30)
    if r.returncode:raise RuntimeError((list(a)[0],r.returncode,r.stderr.decode()[:1500]))
    return json.loads(r.stdout)
def refuse(cli,reason,*a):
    r=subprocess.run([cli,*map(str,a)],capture_output=True,timeout=10)
    assert r.returncode==2 and not r.stdout and json.loads(r.stderr)['reason']==reason

def src(id,mul):
    start=946684800000;rows=[]
    for i in range(2):
        a=(start+i*60000)*mul;b=a+60000*mul-1
        rows.append({'open':a,'close_inclusive':b,'available_at':b+1+2000*mul,'ohlcv':['20','23','19','21','3.125']})
    return {'schema':'df-fr/synthetic-bar-source/v0.1','classification':'SYNTHETIC_FIXTURE','source_id':id,'series':{'venue':'SYNTHETIC.INTEGRATION','instrument':'SYNTHETIC.Y','interval_seconds':60},'unit':'ms' if mul==1 else 'us','rows':rows,'rows_sha256':dig(rows)}

def main():
    start=time.perf_counter();checks=[]
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);db=p/'runtime.sqlite'
        for cmd in ['task-init','worker-init','catalog-init','registry-init']:call(CORE,cmd,db)
        for id,mul in [('integration-ms',1),('integration-us',1000)]:
            f=p/'synthetic.json';f.write_bytes(enc(src(id,mul)));r=call(CORE,'catalog-ingest',db,f)
            if mul==1:s=r['series'];assert r['new_canonical_bars']==2
            else:assert r['series']==s and r['new_canonical_bars']==0
        decision=(946684800000+123000)*1000;view=call(CORE,'catalog-observe',db,s,decision)
        assert view['visible_bar_count']==2 and len(view['rows'][0]['available_observations'])==2;checks.append('catalog_canonical_two_sources')
        tasks={
           'integer':call(CORE,'task-submit',db,INTEGER_FIXTURE)['task_key'],
           'native':call(CORE,'native-submit',db,'integrated','native','A',s,decision)['task_key'],
           'virtual':call(CORE,'virtual-submit',db,'integrated','virtual','B')['task_key'],
           'fast':call(CORE,'fast-submit',db,'integrated','fast','A')['task_key']}
        batch=[]
        for cli,name in [(CORE,'core'),(NATIVE,'native'),(FAST,'fast')]:
            r=call(cli,'worker-batch',db,name);assert r['next_cursor'] is None
            counts={status:sum(x['status']==status for x in r['outcomes']) for status in ('COMMITTED','BLOCKED_DEPENDENCY')};batch.append(counts)
        assert batch==[{'COMMITTED':1,'BLOCKED_DEPENDENCY':3},{'COMMITTED':2,'BLOCKED_DEPENDENCY':1},{'COMMITTED':1,'BLOCKED_DEPENDENCY':0}]
        assert call(CORE,'worker-batch',db,'core')['attempted']==0;checks.append('three_env_independent_batch_drain')
        receipts={kind:call(CORE,'task-status',db,key)['receipt'] for kind,key in tasks.items()}
        for kind,r in receipts.items():assert r['real_orders']==0 and r['qualification']=='NOT_EVALUATED'
        assert receipts['native']['result']['callback_count']==2 and receipts['native']['result']['orders']==0
        assert receipts['virtual']['result']['metrics']['fill_count']==8 and len(receipts['virtual']['result']['oracle'])==120
        assert receipts['fast']['result']['max_absolute_numeric_error']<1e-9
        for kind,key in tasks.items():
            a=call(CORE,'registry-register',db,'integration-'+kind,1,key,2,1,5);assert a['asset']['qualification']=='RESEARCH_ONLY'
            assert call(CORE,'registry-match',db,'integration-'+kind,1,3,'esa')['status']=='REFUSED_NO_EXECUTABLE_ESA'
        checks.append('all_four_receipts_verified_dependency_free_core_and_esa_refused')
        proj=call(CORE,'runtime-status',db);assert len(proj['domains'])==7 and len(proj['task_history'])==4
        detail=call(CORE,'virtual-ledger',db,tasks['virtual'],'--limit',3);count=len(detail['orders']);cursor=detail['next_offset']
        while cursor is not None:
            page=call(CORE,'virtual-ledger',db,tasks['virtual'],'--limit',3,'--offset',cursor);assert page['receipt_sha256']==detail['receipt_sha256'];count+=len(page['orders']);cursor=page['next_offset']
        assert count==10;checks.append('seven_domains_and_virtual_ledger_pagination')
        bundle=p/'bundle';dest=p/'verification.sqlite';m=call(CORE,'snapshot-create',db,bundle)['manifest'];assert call(CORE,'snapshot-verify',bundle)['manifest']==m;assert call(CORE,'snapshot-restore',bundle,dest)['manifest']==m
        for kind,key in tasks.items():assert call(CORE,'task-status',dest,key)['receipt']==receipts[kind]
        refuse(CORE,'SNAPSHOT_READ_ONLY','worker-claim',dest,tasks['integer'],'blocked');checks.append('verification_copy_all_four_receipts_no_writes')
        with sqlite3.connect(db) as d:
            summary={t:d.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in ['tasks','receipts','research_assets','fixture_sources','fixture_bars','fixture_observations','fixture_worker_claims']}
        assert summary=={'tasks':4,'receipts':4,'research_assets':4,'fixture_sources':2,'fixture_bars':2,'fixture_observations':4,'fixture_worker_claims':4}
        result={'status':'PASS_SCOPED_W0_W4_SYNTHETIC_INTEGRATED_WORKFLOW','checks':checks,'batch_counts':batch,'store_counts':summary,'receipt_sha256':{k:dig(v) for k,v in receipts.items()},'virtual_metrics':receipts['virtual']['result']['metrics'],'fast_max_abs_error':receipts['fast']['result']['max_absolute_numeric_error'],'native_callback_count':receipts['native']['result']['callback_count'],'snapshot_manifest_counts':m['table_counts'],'real_orders':0,'real_market_requests':0,'qualified_strategies':0,'no_OOS_read':True,'no_strategy_search':True,'elapsed_seconds':time.perf_counter()-start,'formal_stage_A':'HOLD','formal_stage_B':'NOT_RUN','formal_stage_C':'NOT_AUTHORIZED'}
        print(json.dumps(result,sort_keys=True,indent=2))
if __name__=='__main__':main()
