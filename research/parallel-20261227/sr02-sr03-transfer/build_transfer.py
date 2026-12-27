"""Add two research-only references; never execute or copy original experiment results."""
import datetime as dt
import hashlib,json,shutil,sys
from pathlib import Path
def enc(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf8')
def sha(b): return hashlib.sha256(b).hexdigest()
def pretty(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode('utf8')
PARENT_PIN='0d90f6684abae8ee4f8e2ecf83ae703c6b0790cdfe81bc1f41bea922490a30f8'
BASE_COMMIT='e9d8e498b9ec8b475939133625c984c5f768c303'
DATA={
 'sr02':{
   'id':'URA-X06-SR02-TRANSFER-20261227-1',
   'title':'SR02：知识先验、表达能力与负迁移的探索性证据接管',
   'summary':'原作者探索性纯合成，5世界×384链×18任务，10臂，6或12候选同预算，主种子6,220,800次候选评分。预算6，匹配adaptive相对flat_adapt精确恢复+3.40个百分点；稳定错配则−2.05个百分点，尽管相对uniform仍+4.59个百分点；错配Brier相对中性初始化+0.000752（更差）。空模型均匀预算6→12，激活率32.86%→54.90%，Brier .26066→.26793。删真族不能用同空间增加预算弥补；机制回归时不重置也有保留价值。分清表达能力、抽样权重、同类算法中性初始化和选择失败；不主张真实市场有效性。',
   'tags':['X06','SR02','negative-transfer','knowledge-prior','neutral-initialization','exploratory','synthetic'],
   'limits':['原作者探索性、非预注册，配置解释器替换和附加两种子对照属于原作者事后探索；无多重择优校正，不能认作正式检验。',
             '合成四个独立公平输入、已知噪声和外生任务机制；ID不同不代表经济行为不同。实际相似候选、共同冲击、真实漂移、交易成本/容量均未验证。',
             '固定目标、已知偏好诊断并非实际可提前识别真机制；预算评分次数相同并非真实计算资源等价。',
             '研究席只读核查1457项聚合关系零差异；原作者同实现重复种子并非独立复现，接管没有新实验、未安装原作者计算族。',
             '未取得CEA/ESA或正式资格，Stage A冻结、交易权限保持原状。'],
   'gaps':['真实可得时间、机制漂移和相关候选下的中性更新器对照','独立任务簇验证负迁移和停用/再激活，避免把本次阈值直接作为工程规则','真实费用、风险和独立资格；新计算族未接入worker'],
   'base':['URA-R12-1','URA-R40-1','URA-ER07-1','URA-BSR07-3','URA-MSC05-1'],
   'checks':1457,
   'files':[('results.json','raw_result','固定原作者汇总，未独立重跑'),('contrasts.json','source','附加探索性对照及第二种子原结果'),('run.py','source','原作者最终计算源码'),('profile.json','source','原作者受限算子配置，五个URA来源'),('verify.py','source','原作者复查源码，未执行'),('README.md','source','原作者报告，非预注册和限制')],
   'config':'profile.json'
 },
 'sr03':{
   'id':'URA-X06-SR03-TRANSFER-20261227-1',
   'title':'SR03：生成器—评价器联合更新、代理偏差与成熟反馈的探索性证据接管',
   'summary':'原作者探索性人工机制，两种子、5世界、14臂、384链、32轮，共1,720,320臂轮；每轮28人工成本单位，另同量独立审计。互补世界固定交互主种子+.25616区间[.24393,.26840]、第二+.24916[.23722,.26111]；joint−separate仅+.00794[−.00671,.02260]及+.00136[−.01051,.01323]，固定交互并不证明联合学习收益。代理反馈−成熟反馈−.23292和−.23109，动态资源相对同更新固定分配区间均跨零；错配和切换双更新落后仅更新评价器。后加动态四格与主实验共享端点并非独立证据；成熟时钟隔离仅人工测试。保留单边、固定组合及独立审计对照。',
   'tags':['X06','SR03','generator-evaluator-interaction','proxy-error','mature-feedback','exploratory','synthetic'],
   'limits':['35efbc917595fac856c435e8a0a6d04f2dcda822仅计算前部分设计，未冻结全部参数，非完整预注册；动态四格为原作者看主结果之后追加，共用端点，不算独立复现。',
             '人工环形效用、已知陷阱及可见修正恰等于注入偏差是有利构造；共享随机面板和固定目标，无真实市场/内生反馈或真实费用。',
             '每轮28为人工观测成本单位，不代表相同算力、数据或时间；区间按384链、单种子四项Bonferroni近似，跨环境、种子及后加对照不保证覆盖。',
             '研究席只读校核1016项聚合关系零差异；无原始逐链轨迹、无独立DGP重跑；原作者时序扰动不等于真实可得时间。',
             '未取得CEA/ESA或正式资格，Stage A冻结、交易权限保持原状。'],
   'gaps':['跨批成熟反馈归因、失败/缺失/未成熟区分和代理误差随机抽查','新任务族独立配对四格，成本、外生依赖、真实状态变化','真实独立资格；新增计算族与实际持久Worker未验证'],
   'base':['URA-R12-1','URA-R40-1','URA-ER07-1','URA-BSR07-3','URA-MSC05-1'],
   'checks':1016,
   'files':[('results.json','raw_result','固定原作者汇总，未独立重跑'),('checks.json','source','原作者后加动态因子及隔离结果'),('run.py','source','原作者最终源码'),('profile.json','source','原作者实际人工参数'),('DESIGN.md','source','计算前部分设计，不是完整预注册'),('check.py','source','原作者后加复核源码，未执行'),('README.md','source','原作者报告，后加探索及限制')],
   'config':'profile.json'
 }
}
here=Path(__file__).resolve().parent
def main(source):
    source=Path(source).resolve()
    prior=source/'URA-LIVE-REFERENCE.json'
    assert sha(prior.read_bytes())==PARENT_PIN
    before={f.relative_to(source).as_posix():sha(f.read_bytes()) for f in source.rglob('*') if f.is_file()}
    target=here/'ura-reference'
    shutil.copytree(source,target)
    m=json.loads(prior.read_bytes()); assert len(m['additive_deltas'])==10
    pool=next(x for x in json.loads((source/'URA-EXPERIMENT-POOL.json').read_bytes()) if x['id']=='X06')
    metas=json.loads((here/'fixed-source-metadata.json').read_bytes())
    assert all(f['blob']==f['fixed_blob'] for v in metas.values() for f in v['files'].values())
    for s,a in DATA.items():
        meta=metas[s]
        assert set(a['base'])<=set(pool['assets'])
        ref=lambda n:'git:blob:'+meta['files'][n]['blob']
        refs=[{'ref':ref(n),'role':role,'scope_note':note,'sha256':meta['files'][n]['sha256']} for n,role,note in a['files']]
        activity=s.upper()+'-transfer'
        item={'asset_id':a['id'],'asset_type':'experiment_result','asset_version':'1','created_at':dt.datetime.now(dt.timezone.utc).isoformat(),
              'epistemic_status':'observation','lifecycle_status':'evidenced','project_scope':'DF-FR','reuse_scope':['research'],'schema_version':'0.1',
              'real_execution_authorized':False,'title':a['title'],'summary':a['summary'],'tags':a['tags'],'limitations':a['limits'],'evidence_refs':refs,
              'provenance':{'activities':[{'activity_type':'existing_exploratory_synthetic_result_readback','id':activity,'code_ref':ref('run.py'),'config_ref':ref(a['config'])}],
                'agents':[{'agent_type':'model','id':'original-external-research'},{'agent_type':'model','id':'Dot'}],
                'entities':[{'id':f'{activity}-{i}','immutable_ref':r['ref'],'kind':r['role'],'sha256':r['sha256']} for i,r in enumerate(refs)],
                'relations':[{'evidence_ref':r['ref'],'from':activity,'to':f'{activity}-{i}','type':'used'} for i,r in enumerate(refs)]}}
        item['content_hash']=sha(enc(item))
        ev={'schema':'DF_FR_URA_EVIDENCE_DELTA_V1','status':f'SCOPED_EXPLORATORY_SYNTHETIC_{s.upper()}_TRANSFER','parent_ura_commit':BASE_COMMIT,
            'freeze_commit':None,'experiment_id':'X06','base_assets':a['base'],'new_asset_id':a['id'],'new_asset_content_hash':item['content_hash'],
            'new_source_result_ref':ref('results.json'),'raw_result_sha256':meta['files']['results.json']['sha256'],
            'new_evidence_role':'external_existing_exploratory_synthetic_research_only','disposition':a['summary'],'retained_gaps':a['gaps'],
            'prior_assets_preserved':True,'prior_experiment_pool_preserved':True,'real_execution_authorized':False,'esa_granted':False,'no_OOS_read':True,'no_new_search':True,'no_new_fees':True,
            'review':f'Fixed original source and result Git blob/SHA256 readback at {meta["commit"]}; separate research seat independently checked {a["checks"]} aggregate relationships, zero differences; no independent simulator replication or experiment reexecution. Original exploratory/post-added constraints preserved.'}
        base=f'experiments/x06-{s}-exploratory-transfer-20261227'
        folder=target/base;folder.mkdir()
        asset=folder/'asset-delta.jsonl';evidence=folder/'evidence-delta.json'
        asset.write_bytes(enc(item)+b'\n'); evidence.write_bytes(pretty(ev))
        m['additive_deltas'].append({'asset_file':base+'/asset-delta.jsonl','asset_sha256':sha(asset.read_bytes()),'evidence_file':base+'/evidence-delta.json','evidence_sha256':sha(evidence.read_bytes()),'result_commit':meta['commit']})
    manifest=target/'URA-LIVE-REFERENCE.json';manifest.write_bytes(pretty(m))
    assert len(m['additive_deltas'])==12
    after={f.relative_to(source).as_posix():sha(f.read_bytes()) for f in source.rglob('*') if f.is_file()}
    assert before==after
    assert all(sha((target/n).read_bytes())==h for n,h in before.items() if n!='URA-LIVE-REFERENCE.json')
    print(json.dumps({'prior_tree_files_unchanged':len(before),'copied_prior_nonmanifest_files_exact':len(before)-1,'parent_manifest_sha256':PARENT_PIN,'new_manifest_sha256':sha(manifest.read_bytes()),'new_entries':m['additive_deltas'][-2:]},ensure_ascii=False,indent=2))
if __name__=='__main__':main(sys.argv[1])
