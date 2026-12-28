"""W3-1 seven-domain local synthetic runtime read projection.
Adapts existing Owner read-model domain/row shape (same seven domains), not a
new site or an authentication/control plane. Uses actual current SQLite reads,
not old receipt constants. No raw observation payloads or financial results.
"""
from datetime import datetime,timezone
import re
from . import __version__
from .task_store import _open,_load,TaskError
from .native_contract import NativeSpec
from .virtual_contract import VirtualSpec
from .fast_contract import FastSpec
from .research_evidence import EvidenceSpec,SCOPE as EVIDENCE_SCOPE
from .research_experiment import ExperimentSpec,SCOPE as EXPERIMENT_SCOPE
from .research_catalog import CatalogSpec,SCOPE as CATALOG_SCOPE,MINI_SCOPE
from . import research_projection

class ProjectionError(ValueError):pass

DOMAIN_KEYS=('overview','arena','market','research','resources','attention','controls')

def row(key,label,value,source,unit='',status='OBSERVED_SCOPED'):
    return {'key':key,'label':label,'value':value,'unit':unit,'status':status,'source':source}

def _feature(db,all_tables,required,meta=None):
    found=all_tables&set(required)
    if not found:return 'NOT_INITIALIZED'
    if found!=set(required):return 'INCONSISTENT'
    if meta is not None and db.execute(f'SELECT version FROM {meta}').fetchall()!=[(1,)]:return 'INCONSISTENT'
    return 'PRESENT'

def _count(db,table,where='',params=()):
    return db.execute('SELECT COUNT(*) FROM '+table+(' WHERE '+where if where else ''),params).fetchone()[0]

def _merge_reference(domains,source_types,reference):
    """Merge only the fixed reference overlay; source or row collision fails closed."""
    if set(reference['sources']) & set(source_types):
        raise ProjectionError('REFERENCE_SOURCE_KEY_CONFLICT')
    old_keys={r['key'] for rows in domains.values() for r in rows}
    new_rows=[r for rows in reference['domains'].values() for r in rows]
    new_keys=[r['key'] for r in new_rows]
    if old_keys & set(new_keys) or len(new_keys)!=len(set(new_keys)):
        raise ProjectionError('REFERENCE_ROW_KEY_CONFLICT')
    if (not set(reference['domains'])<=set(domains) or
        any(r['source'] not in reference['sources'] for r in new_rows)):
        raise ProjectionError('REFERENCE_OVERLAY_INVALID')
    source_types.update(reference['sources'])
    for domain,rows in reference['domains'].items():domains[domain].extend(rows)

def project(path,limit=20,after=None,historical_path=None,historical_pin=None,ura_root=None,ura_pin=None,ecb_reference_root=None,ecb_reference_result_pin=None,capture_progress_index=None,capture_progress_directory=None,capture_progress_pin=None,ura_topic_catalog_pin=None):
    if sum(x is not None for x in (capture_progress_index,capture_progress_directory,capture_progress_pin)) not in (0,3):raise ProjectionError("CAPTURE_PROGRESS_ALL_ARGUMENTS_REQUIRED")
    if (ecb_reference_root is None)!=(ecb_reference_result_pin is None):raise ProjectionError('REFERENCE_RESULT_PIN_REQUIRED')
    if ura_topic_catalog_pin is not None and ura_root is None:raise ProjectionError('URA_CATALOG_REQUIRES_REFERENCE')
    if (ura_root is None)!=(ura_pin is None):raise ProjectionError('URA_MANIFEST_PIN_REQUIRED')
    if (historical_path is None)!=(historical_pin is None):raise ProjectionError('HISTORICAL_CATALOG_PIN_REQUIRED')
    if type(limit) is not int or not 1<=limit<=100:raise ProjectionError('INVALID_PAGE_LIMIT')
    if after is not None and (type(after) is not str or re.fullmatch('[a-f0-9]{64}',after) is None):raise ProjectionError('INVALID_CURSOR')
    with _open(path,'ro') as db:
        db.execute('BEGIN')
        tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {'tasks','receipts'}<=tables:raise ProjectionError('TASK_STORE_INCOMPLETE')
        errors=db.execute('''SELECT COUNT(*) FROM tasks t LEFT JOIN receipts r ON r.task_key=t.task_key
           WHERE (t.state='PENDING' AND r.task_key IS NOT NULL) OR (t.state='COMPLETED' AND r.task_key IS NULL)''').fetchone()[0]
        orphans=db.execute('SELECT COUNT(*) FROM receipts r LEFT JOIN tasks t ON r.task_key=t.task_key WHERE t.task_key IS NULL').fetchone()[0]
        if errors or orphans:raise ProjectionError('TASK_RECEIPT_CONFLICT')
        tasks=_count(db,'tasks');pending=_count(db,'tasks',"state='PENDING'");completed=_count(db,'tasks',"state='COMPLETED'");receipts=_count(db,'receipts')
        if tasks!=pending+completed or completed!=receipts:raise ProjectionError('TASK_RECEIPT_CONFLICT')
        feedback_child_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/fixed-catalog-mature-feedback-child-spec/v0.1'").fetchone()[0]
        feedback_child_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='FIXED_DECLARATIVE_MATURE_FEEDBACK_CHILD_ENGINEERING_CHECK'").fetchone()[0]
        feedback_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/fixed-catalog-mature-feedback-spec/v0.1'").fetchone()[0]
        feedback_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='FIXED_DECLARATIVE_MATURE_FEEDBACK_ENGINEERING_CHECK'").fetchone()[0]
        mini_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/fixed-catalog-scale-family-spec/v0.1'").fetchone()[0]
        mini_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='FIXED_DECLARATIVE_SCALE_PRIOR_ENGINEERING_CHECK'").fetchone()[0]
        catalog_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/fixed-catalog-contract-fixture-spec/v0.1'").fetchone()[0]
        catalog_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='FIXED_DECLARATIVE_RESEARCH_CONTRACT_FIXTURE'").fetchone()[0]
        experiment_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/fixed-synthetic-research-experiment-spec/v0.1'").fetchone()[0]
        experiment_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='FIXED_SYNTHETIC_RESEARCH_EXPERIMENT_ONLY'").fetchone()[0]
        probe_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/fixed-active-mechanism-probe-spec/v0.1'").fetchone()[0]
        probe_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='FIXED_SYNTHETIC_ACTIVE_MECHANISM_PROBE_RESEARCH_ONLY'").fetchone()[0]
        f01_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/f01-fixed-pit25-transfer-spec/v0.1'").fetchone()[0]
        f01_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope') IN ('FIXED_EXPOSED_F01_PIT25_ENGINEERING_REPLAY_ONLY','SYNTHETIC_F01_PIT25_TRANSFER_FIXTURE_ONLY')").fetchone()[0]
        portfolio_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/synthetic-portfolio-target-expression/v0.1'").fetchone()[0]
        portfolio_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='SYNTHETIC_PORTFOLIO_TARGET_EXPRESSION_RESEARCH_ONLY'").fetchone()[0]
        faber_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/fixed-faber-transfer-spec/v0.1'").fetchone()[0]
        faber_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope') IN ('FIXED_EXPOSED_FABER_TRANSFER_RESEARCH_ONLY','SYNTHETIC_FABER_WORKER_FIXTURE_ONLY')").fetchone()[0]
        faber_actual=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.scope')='FIXED_EXPOSED_FABER_TRANSFER_RESEARCH_ONLY'").fetchone()[0]
        ebr05_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/fixed-ebr05-reference-state-spec/v0.1'").fetchone()[0]
        ebr05_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='FIXED_EXPOSED_EBR05_REFERENCE_STATE_RESEARCH_ONLY'").fetchone()[0]
        donor_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/fixed-reference-donor-selection-spec/v0.1'").fetchone()[0]
        donor_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='FIXED_EXPOSED_REFERENCE_DONOR_SELECTION_RESEARCH_ONLY'").fetchone()[0]
        evidence_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/fixed-research-evidence-spec/v0.1'").fetchone()[0]
        evidence_checks=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='FIXED_RESEARCH_EVIDENCE_CHECK_ONLY'").fetchone()[0]
        virtual_controls=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='SYNTHETIC_VIRTUAL_CONTROL'").fetchone()[0]
        reg=_feature(db,tables,{'research_registry_meta','research_assets','research_revocations'},'research_registry_meta')
        cat=_feature(db,tables,{'fixture_catalog_meta','fixture_sources','fixture_bars','fixture_observations'},'fixture_catalog_meta')
        worker=_feature(db,tables,{'fixture_worker_claims'})
        regs=_count(db,'research_assets') if reg=='PRESENT' else None
        revs=_count(db,'research_revocations') if reg=='PRESENT' else None
        bars=_count(db,'fixture_bars') if cat=='PRESENT' else None
        sources=_count(db,'fixture_sources') if cat=='PRESENT' else None
        observations=_count(db,'fixture_observations') if cat=='PRESENT' else None
        claimed=_count(db,'fixture_worker_claims',"claim_state='CLAIMED'") if worker=='PRESENT' else None
        fenced=_count(db,'fixture_worker_claims',"claim_state='FENCED'") if worker=='PRESENT' else None
        managed=_count(db,'fixture_worker_claims',"claim_state='COMMITTED'") if worker=='PRESENT' else None
        if worker=='PRESENT':
            inconsistent=db.execute('''SELECT COUNT(*) FROM fixture_worker_claims c LEFT JOIN tasks t ON t.task_key=c.task_key
               WHERE t.task_key IS NULL OR (c.claim_state='COMMITTED' AND t.state!='COMPLETED') OR
               (c.claim_state IN ('CLAIMED','FENCED') AND t.state!='PENDING')''').fetchone()[0]
            if inconsistent:raise ProjectionError('CLAIM_STATE_CONFLICT')
        selected=db.execute('SELECT task_key FROM tasks WHERE task_key>? ORDER BY task_key LIMIT ?', (after or '',limit+1)).fetchall()
        history=[];research_details=[]
        for (key,) in selected[:limit]:
            spec,state,result=_load(db,key)
            history.append({'task_key':key,'experiment_id':spec.experiment_id,'run_id':spec.run_id,
                  'branch':spec.branch,'state':state,'spec_sha256':spec.spec_sha256,
                  'result_sha256':None if result is None else result['result_sha256'],
                  'scope':spec.plan()['scope'] if isinstance(spec,(CatalogSpec,ExperimentSpec)) else EVIDENCE_SCOPE if isinstance(spec,EvidenceSpec) else 'SYNTHETIC_FAST_PROXY_CONTROL' if isinstance(spec,FastSpec) else 'SYNTHETIC_VIRTUAL_CONTROL' if isinstance(spec,VirtualSpec) else 'SYNTHETIC_NATIVE_OBSERVATION' if isinstance(spec,NativeSpec) else 'SYNTHETIC_FIXTURE'})
            if research_projection.is_research(spec):
                research_details.append(research_projection.detail(db,key,spec,state,result,worker))
        stamp=datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
    source_types={
       'tasks':{'source_type':'LOCAL_SQLITE_RUNTIME','logical_table':'tasks/receipts','read_at':stamp},
       'registry':{'source_type':'LOCAL_SQLITE_RUNTIME','logical_table':'research_assets/research_revocations','read_at':stamp,'state':reg},
       'catalog':{'source_type':'LOCAL_SQLITE_RUNTIME','logical_table':'fixture_sources/fixture_bars/fixture_observations','read_at':stamp,'state':cat},
       'worker':{'source_type':'LOCAL_SQLITE_RUNTIME','logical_table':'fixture_worker_claims','read_at':stamp,'state':worker},
       'scope':{'source_type':'RUNTIME_CAPABILITY','runtime_version':__version__,'read_at':stamp}}
    def scoped_status(state):return 'OBSERVED_SCOPED' if state=='PRESENT' else state
    domains={
      'overview':[row('run-scope','当前运行范围','SYNTHETIC_ENGINEERING_ONLY','scope',status='SCOPED'),row('task-count','任务数量',tasks,'tasks','项'),row('completed','已提交合成结果',completed,'tasks','项'),row('pending','等待任务',pending,'tasks','项')],
      'arena':[row('qualified','合格策略',0,'scope','项',status='NOT_ENABLED'),row('arena-status','金融竞技','NOT_ENABLED','scope',status='NOT_ENABLED')],
      'market':[row('bars','规范化合成行情',bars,'catalog','条',scoped_status(cat)),row('observation-count','合成来源观测',observations,'catalog','条',scoped_status(cat)),row('real-orders','真实订单',0,'scope','项',status='NOT_ENABLED'),row('virtual-control-receipts','合成虚拟执行结果凭证',virtual_controls,'tasks','项'),row('virtual-ledger','正式市场虚拟账本','NOT_INTEGRATED','scope',status='NOT_INTEGRATED')],
      'research':[row('rka','合成研究资产引用',regs,'registry','项',scoped_status(reg)),row('revocations','合成撤销记录',revs,'registry','项',scoped_status(reg)),row('receipt-count','任务结果凭证',receipts,'tasks','项')],
      'resources':[row('source-count','合成来源',sources,'catalog','项',scoped_status(cat)),row('cpu','实际计算资源',None,'scope',status='UNKNOWN'),row('fees','实际账单',None,'scope',status='UNKNOWN')],
      'attention':[row('authorization','本运行包真实执行','NOT_AUTHORIZED','scope',status='NOT_ENABLED'),row('registry-state','登记表状态',reg,'registry',status=scoped_status(reg)),row('catalog-state','行情目录状态',cat,'catalog',status=scoped_status(cat)),row('worker-state','计算领取状态表',worker,'worker',status=scoped_status(worker))],
      'controls':[row('claimed','已领取合成任务',claimed,'worker','项',scoped_status(worker)),row('fenced','已隔离领取',fenced,'worker','项',scoped_status(worker)),row('committed','领取后提交',managed,'worker','项',scoped_status(worker)),row('control-interface','本投影控制权限','READ_ONLY','scope',status='READ_ONLY')]}
    scope='LOCAL_SYNTHETIC_RUNTIME_READ_MODEL'
    if feedback_child_tasks:
        scope += '_PLUS_FIXED_CATALOG_MATURE_FEEDBACK_CHILD_ENGINEERING_CHECK'
        domains['overview'][0]['value']='ENGINEERING_FIXED_MATURE_FEEDBACK_CHILD_CHECK_ONLY'
        domains['overview'][2]['label']='已提交任务结果'
        domains['controls'][0]['label']='已领取任务'
        domains['research'].append(row('catalog-mature-feedback-child-engineering-receipts','跨任务成熟反馈工程凭证',feedback_child_receipts,'tasks','项'))
    if feedback_tasks:
        scope += '_PLUS_FIXED_CATALOG_MATURE_FEEDBACK_ENGINEERING_CHECK'
        domains['overview'][0]['value']='ENGINEERING_FIXED_MATURE_FEEDBACK_CHECK_ONLY'
        domains['overview'][2]['label']='已提交任务结果'
        domains['controls'][0]['label']='已领取任务'
        domains['research'].append(row('catalog-mature-feedback-engineering-receipts','成熟反馈工程凭证',feedback_receipts,'tasks','项'))
    if mini_tasks:
        scope += "_PLUS_FIXED_CATALOG_SCALE_PRIOR_ENGINEERING_CHECK"
        domains["overview"][0]["value"]="ENGINEERING_FIXED_CATALOG_SCALE_PRIOR_CHECK_ONLY"
        domains["overview"][2]["label"]="已提交任务结果"
        domains["controls"][0]["label"]="已领取任务"
        domains["research"].append(row("catalog-scale-family-engineering-receipts","固定尺度族工程验证凭证",mini_receipts,"tasks","项"))
    if catalog_tasks:
        scope += "_PLUS_FIXED_CATALOG_CONTRACT_FIXTURE"
        domains["overview"][0]["value"]="ENGINEERING_FIXED_CATALOG_FIXTURE_AND_SCALE_CHECK_ONLY" if mini_tasks else "ENGINEERING_FIXED_CATALOG_CONTRACT_FIXTURE_ONLY"
        domains["overview"][2]["label"]="已提交任务结果"
        domains["controls"][0]["label"]="已领取任务"
        domains["research"].append(row("catalog-contract-fixture-receipts","固定目录工程契约凭证",catalog_receipts,"tasks","项"))
    if experiment_tasks:
        scope += "_PLUS_FIXED_SYNTHETIC_RESEARCH_EXPERIMENT"
        domains["overview"][0]["value"]="ENGINEERING_AND_FIXED_SYNTHETIC_RESEARCH_EXPERIMENT_ONLY"
        domains["research"].append(row("fixed-research-experiment-receipts","固定合成科研实验凭证",experiment_receipts,"tasks","项"))
    if evidence_tasks:
        scope += '_PLUS_FIXED_RESEARCH_EVIDENCE'
        domains['overview'][0]['value']='ENGINEERING_AND_FIXED_RESEARCH_EXPERIMENT_AND_EVIDENCE_ONLY' if experiment_tasks else 'ENGINEERING_AND_FIXED_RESEARCH_EVIDENCE_ONLY'
        domains['overview'][2]['label']='已提交任务结果'
        domains['controls'][0]['label']='已领取任务'
        domains['research'].append(row('fixed-research-evidence-checks','固定研究证据核对凭证',evidence_checks,'tasks','项'))
    if probe_tasks:
        scope += "_PLUS_FIXED_SYNTHETIC_ACTIVE_MECHANISM_PROBE"
        domains["overview"][0]["value"]="FIXED_SYNTHETIC_ACTIVE_MECHANISM_PROBE_RESEARCH_ONLY"
        domains["research"].append(row("fixed-active-probe-receipts","固定合成机制探测凭证",probe_receipts,"tasks","项"))
    if donor_tasks:
        scope += "_PLUS_FIXED_EXPOSED_REFERENCE_DONOR_PANEL"
        domains["overview"][0]["value"]="FIXED_EXPOSED_REFERENCE_DONOR_PANEL_RESEARCH_ONLY"
        domains["overview"][2]["label"]="已提交任务结果"
        domains["controls"][0]["label"]="已领取任务"
        domains["research"].append(row("fixed-reference-donor-receipts","固定参考面板科研凭证",donor_receipts,"tasks","项"))
    if ebr05_tasks:
        scope += "_PLUS_FIXED_EXPOSED_EBR05_REFERENCE_STATE"
        domains["overview"][0]["value"]="FIXED_EXPOSED_EBR05_REFERENCE_STATE_RESEARCH_ONLY"
        domains["overview"][2]["label"]="已提交任务结果"
        domains["controls"][0]["label"]="已领取任务"
        domains["research"].append(row("fixed-ebr05-reference-state-receipts","固定参考状态科研凭证",ebr05_receipts,"tasks","项"))
    if faber_tasks:
        scope += "_PLUS_FIXED_FABER_RESEARCH"
        domains["overview"][0]["value"]="FIXED_FABER_RESEARCH_MIXED_FIXTURE_AND_HISTORY" if 0<faber_actual<faber_tasks else ("FIXED_EXPOSED_FABER_TRANSFER_RESEARCH_ONLY" if faber_actual else "SYNTHETIC_FABER_WORKER_FIXTURE_ONLY")
        domains["overview"][2]["label"]="已提交任务结果"
        domains["controls"][0]["label"]="已领取任务"
        domains["research"].append(row("fixed-faber-research-receipts","固定Faber科研凭证",faber_receipts,"tasks","项"))
    if portfolio_tasks:
        scope += "_PLUS_SYNTHETIC_PORTFOLIO_TARGET_EXPRESSION"
        domains["overview"][0]["value"]="SYNTHETIC_PORTFOLIO_TARGET_EXPRESSION_RESEARCH_ONLY"
        domains["research"].append(row("portfolio-target-expression-receipts","固定合成组合目标表达凭证",portfolio_receipts,"tasks","项"))
    if f01_tasks:
        scope += "_PLUS_FIXED_F01_PIT25_TRANSFER"
        domains["overview"][0]["value"]="FIXED_F01_PIT25_ENGINEERING_REPLAY_OR_FIXTURE_ONLY"
        domains["research"].append(row("f01-pit25-transfer-receipts","固定F01科研工程迁移凭证",f01_receipts,"tasks","项"))
    research_count=mini_tasks+catalog_tasks+experiment_tasks+evidence_tasks+feedback_tasks+feedback_child_tasks+probe_tasks+donor_tasks+ebr05_tasks+faber_tasks+portfolio_tasks+f01_tasks
    if sum(x>0 for x in (mini_tasks,catalog_tasks,experiment_tasks,evidence_tasks,feedback_tasks,feedback_child_tasks,probe_tasks,donor_tasks,ebr05_tasks,faber_tasks,portfolio_tasks,f01_tasks))>1:
        domains['overview'][0]['value']='MIXED_LOCAL_RESEARCH_AND_ENGINEERING_SCOPES'
    if historical_path is not None:
        from .historical_archive import read_status
        historic=read_status(historical_path,historical_pin)
        t={r['kind']:r for r in historic['sources']}
        source_types['historical-development']={'source_type':'PRIVATE_HISTORICAL_DEVELOPMENT_ARCHIVE','schema_version':'1','scope':historic['scope'],'database_sha256':historic['database_sha256'],'source_receipt':historic['source_receipt'],'read_at':historic['read_at'],'availability':'UNKNOWN','decision_eligible':False}
        domains['resources'] += [row('historical-trade-candles','真实开发期交易K线',t['TRADE_KLINES']['rows'],'historical-development','条','OBSERVED_HISTORICAL_SCOPED'),row('historical-mark-candles','真实开发期标记价格K线',t['MARK_PRICE_KLINES']['rows'],'historical-development','条','OBSERVED_HISTORICAL_SCOPED')]
        domains['market'] += [row('historical-window','实际归档范围',historic['window_utc'],'historical-development',status='HISTORICAL_ONLY'),row('historical-live-availability','历史逐条可得时间','UNKNOWN','historical-development',status='UNKNOWN')]
        domains['attention'] += [row('historical-decision','历史归档策略资格','REFUSED_UNKNOWN_AVAILABILITY','historical-development',status='HOLD')]
        scope = scope+'_PLUS_SEPARATE_HISTORICAL_ARCHIVE_STATUS' if research_count else 'LOCAL_SYNTHETIC_RUNTIME_PLUS_SEPARATE_HISTORICAL_ARCHIVE_STATUS'
    ura_updates=None
    if ura_root is not None:
        from .ura_reference import load,_summary
        m,a,_,p,_,_,d,ura_updates=load(ura_root,ura_pin,ura_topic_catalog_pin)
        ura=_summary(m,a,p,d,ura_pin)
        source_types['ura-reference']={'source_type':'FIXED_PUBLIC_URA_RESEARCH_REFERENCE','manifest_sha256':ura['manifest_sha256'],'delivery_commit':ura['delivery_commit'],'read_at':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),'scope':ura['scope'],'esa_granted':False,'registry_admission':False}
        if ura_topic_catalog_pin is not None:source_types['ura-reference']['topic_catalog_sha256']=ura_topic_catalog_pin
        domains['research'] += [row('ura-base-assets','URA固定科研引用',ura['base_asset_count'],'ura-reference','项','READ_ONLY'),row('ura-additive-assets','URA增量科研引用',ura['additive_asset_count'],'ura-reference','项','READ_ONLY'),row('ura-experiments','URA固定实验条目',ura['experiment_count'],'ura-reference','项','READ_ONLY')]
        domains['attention'] += [row('ura-execution','URA执行资格','RESEARCH_ONLY_NO_ESA','ura-reference',status='NOT_ENABLED')]
        scope += '_PLUS_SEPARATE_URA_REFERENCE_STATUS'
    if research_count:
        for info in research_details:
            # A separate, bounded current-page reference; not a pinned-Git source or actual trading authority.
            source_id="rt-"+info["task_key"][:32]
            if source_id in source_types:raise ProjectionError("RESEARCH_SOURCE_KEY_CONFLICT")
            info["source"]=source_id
            info["ura_binding"]=research_projection.bind_ura(info,ura_updates,ura_pin)
            source_types[source_id]={"source_type":"LOCAL_SQLITE_RESEARCH_TASK","logical_table":"tasks/receipts/fixture_worker_claims",
                "read_at":stamp,"task_key":info["task_key"],"spec_sha256":info["spec_sha256"],
                "source_sha256":info["source_sha256"],"result_sha256":info["result_sha256"],"scope":info["scope"],
                "classification":info["classification"],"receipt_status":info["receipt_status"],
                "real_execution_authorized":False}
            if info["ura_binding"]["status"]=="EXACT_RESEARCH_ONLY_EVIDENCE_REFERENCE":
                info["ura_binding"]["source"]="ura-reference"
        domains["research"] += [row("current-page-research-details","本页科研/工程任务详情",len(research_details),"tasks","项","READ_ONLY"),
            row("current-page-exact-ura-links","本页精确科研资产引用",sum(x["ura_binding"]["status"]=="EXACT_RESEARCH_ONLY_EVIDENCE_REFERENCE" for x in research_details),
                "ura-reference" if ura_root is not None else "tasks","项","READ_ONLY" if ura_root is not None else "NOT_INITIALIZED")]
        domains["attention"].append(row("research-receipt-qualification","科研凭证不构成执行资格","RESEARCH_ONLY_NO_ESA","scope",status="NOT_ENABLED"))
    if ecb_reference_root is not None:
        from .reference_status import inventory,ReferenceError
        try:
            reference=inventory(ecb_reference_root,ecb_reference_result_pin)
        except ReferenceError as exc:raise ProjectionError(str(exc)) from None
        except (OSError,ValueError,TypeError,KeyError):raise ProjectionError('REFERENCE_METADATA_REJECTED') from None
        _merge_reference(domains,source_types,reference)
        scope += '_PLUS_SEPARATE_ECB_REFERENCE_METADATA_STATUS'
    if capture_progress_index is not None:
        from .capture_progress import inventory
        try:progress=inventory(capture_progress_index,capture_progress_directory,capture_progress_pin)
        except Exception:raise ProjectionError('CAPTURE_PROGRESS_METADATA_REJECTED') from None
        _merge_reference(domains,source_types,progress)
        scope += '_PLUS_SEPARATE_CAPTURE_ARCHIVE_PROGRESS_STATUS'
    model={'version':'df-fr/runtime-seven-domain/v0.1','runtime_version':__version__,
            'read_at':stamp,'scope':scope, 'domains':domains,'sources':source_types,
            'task_history':history,'next_cursor':history[-1]['task_key'] if len(selected)>limit else None}
    if research_count:model["research_task_details"]=research_details
    return model
