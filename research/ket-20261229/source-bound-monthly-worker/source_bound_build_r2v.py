import argparse,hashlib,json,os,shutil,difflib
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--source-map',type=Path,required=True);p.add_argument('--module',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
os.umask(0o077);a.out.mkdir(mode=0o700,exist_ok=False)
old=json.loads(a.source_map.read_bytes())['new_candidate']['source_map'];assert len(old)==73 and sha(enc(old))=='8b01ea8956dab46aa1ee812d7c23bb3974e7afc85cc6b920ab6056449103950c'
assert all(sha((a.base/n).read_bytes())==h for n,h in old.items())
target=a.out/'candidate';target.mkdir()
for name,h in old.items():
 s=a.base/name;d=target/name;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(s,d)
pkg=target/'src/df_fr_runtime';src=a.module.read_bytes();h=sha(src)
assert h=='7e31b662af4d5fbeedfbee973f8a88f963eee6277b12bab944861a386035dd2d'
(pkg/'source_bound_portfolio.py').write_bytes(src)
def replace(path,old,new):
 f=target/path;t=f.read_text(encoding='utf8');assert t.count(old)==1,(path,old,t.count(old));f.write_text(t.replace(old,new),encoding='utf8',newline='\n')
def r(name,old,new):replace('src/df_fr_runtime/'+name,old,new)
r('contract.py',"    if type(obj) is dict and obj.get('schema')=='df-fr/f01-fixed-pit25-transfer-spec/v0.1':",'''    if type(obj) is dict and obj.get('schema')=='df-fr/source-bound-monthly-full-risk-research-spec/v0.1':
        from .research_experiment import _verify_fixed_added_family
        _verify_fixed_added_family('source_bound_portfolio.py')
        from .source_bound_portfolio import parse_obj
        return parse_obj(obj)
    if type(obj) is dict and obj.get('schema')=='df-fr/f01-fixed-pit25-transfer-spec/v0.1':''')
r('research_experiment.py','_FIXED_ADDED_FAMILIES = {','_FIXED_ADDED_FAMILIES = {"source_bound_portfolio.py":"'+h+'",\n                         ')
r('research_experiment.py','def run(spec):\n','''def run(spec):
    if type(spec).__module__==__package__+".source_bound_portfolio":
        _verify_fixed_added_family("source_bound_portfolio.py")
        from .source_bound_portfolio import SourceBoundPortfolioSpec,run as run_source_bound
        need(type(spec) is SourceBoundPortfolioSpec,"ADDED_FAMILY_SPEC")
        return run_source_bound(spec)
''')
r('research_experiment.py','def verified_receipt(spec,receipt):\n','''def verified_receipt(spec,receipt):
    if type(spec).__module__==__package__+".source_bound_portfolio":
        try:
            _verify_fixed_added_family("source_bound_portfolio.py")
            from .source_bound_portfolio import SourceBoundPortfolioSpec,verified_receipt as verify_source_bound
            return type(spec) is SourceBoundPortfolioSpec and verify_source_bound(spec,receipt)
        except (ValueError,OSError):return False
''')
r('batch_worker.py','def dependency(spec):\n','''def dependency(spec):
    if type(spec).__module__==__package__+".source_bound_portfolio":
        try:
            from .research_experiment import _verify_fixed_added_family
            _verify_fixed_added_family("source_bound_portfolio.py")
            from .source_bound_portfolio import SourceBoundPortfolioSpec,pin
            pin()
            if type(spec) is SourceBoundPortfolioSpec:return None
        except (ValueError,OSError):return "FIXED_RESEARCH_FAMILY_PIN_MISMATCH"
''')
r('research_projection.py','def kind(spec):\n','''def kind(spec):
    from .source_bound_portfolio import SourceBoundPortfolioSpec,SCOPE as SOURCE_BOUND_SCOPE
    if type(spec) is SourceBoundPortfolioSpec:return SOURCE_BOUND_SCOPE
''')
r('research_projection.py','    r=receipt["result"]\n','''    r=receipt["result"]
    from .source_bound_portfolio import SourceBoundPortfolioSpec
    if type(spec) is SourceBoundPortfolioSpec:
        return {"status":r["status"],"scientific_result":False,"new_scientific_result":False,"months":r["months"],"cost_bp":r["cost_bp"],"metrics":r["metrics"],"decision_eligible":False,"real_orders":0}
''')
r('research_projection.py','    if classification in ("FIXED_EXPOSED_F01_PIT25_ENGINEERING_REPLAY_ONLY","SYNTHETIC_F01_PIT25_TRANSFER_FIXTURE_ONLY"):','''    if classification=="EXPOSED_HISTORICAL_FULL_RISK_ENGINEERING_ONLY":
        info["limits"]+=["fixed reviewed source/panel/target identity, monthly full-risk total-return engineering only, historical availability UNKNOWN, no independent OOS, no execution or ESA"]
        for k in ("panel_sha256","target_expression_sha256","target_file_sha256","profile_sha256","kernel_sha256","cost_bp","cost_unit"):info[k]=p[k]
    if classification in ("FIXED_EXPOSED_F01_PIT25_ENGINEERING_REPLAY_ONLY","SYNTHETIC_F01_PIT25_TRANSFER_FIXTURE_ONLY"):''')
r('projection.py','        f01_tasks=db.execute(','''        source_bound_tasks=db.execute("SELECT COUNT(*) FROM tasks WHERE json_extract(CAST(payload AS TEXT),'$.schema')='df-fr/source-bound-monthly-full-risk-research-spec/v0.1'").fetchone()[0]
        source_bound_receipts=db.execute("SELECT COUNT(*) FROM receipts WHERE json_extract(CAST(result AS TEXT),'$.scope')='EXPOSED_HISTORICAL_FULL_RISK_ENGINEERING_ONLY'").fetchone()[0]
        f01_tasks=db.execute(''')
r('projection.py','    research_count=mini_tasks+catalog_tasks+experiment_tasks+evidence_tasks+feedback_tasks+feedback_child_tasks+probe_tasks+donor_tasks+ebr05_tasks+faber_tasks+portfolio_tasks+f01_tasks','''    if source_bound_tasks:
        scope += "_PLUS_EXPOSED_HISTORICAL_FULL_RISK_ENGINEERING"
        domains["overview"][0]["value"]="EXPOSED_HISTORICAL_FULL_RISK_ENGINEERING_ONLY"
        domains["overview"][2]["label"]="已提交任务结果"
        domains["controls"][0]["label"]="已领取任务"
        domains["research"].append(row("source-bound-full-risk-receipts","历史组合工程迁移凭证",source_bound_receipts,"tasks","项"))
    research_count=mini_tasks+catalog_tasks+experiment_tasks+evidence_tasks+feedback_tasks+feedback_child_tasks+probe_tasks+donor_tasks+ebr05_tasks+faber_tasks+portfolio_tasks+f01_tasks+source_bound_tasks''')
r('projection.py','portfolio_tasks,f01_tasks))>1:','portfolio_tasks,f01_tasks,source_bound_tasks))>1:')
for name in ('pyproject.toml','src/df_fr_runtime/__init__.py'):
 replace(name,'0.5.14.post3+ura170.1.ebr05.faber1.ket01','0.5.14.post3+ura170.1.ebr05.faber1.ket01.sourcebound2')
new={str(x.relative_to(target)):sha(x.read_bytes()) for x in target.rglob('*') if x.is_file()}
changed={n for n in old if old[n]!=new[n]};assert changed=={'pyproject.toml','src/df_fr_runtime/__init__.py','src/df_fr_runtime/contract.py','src/df_fr_runtime/research_experiment.py','src/df_fr_runtime/batch_worker.py','src/df_fr_runtime/research_projection.py','src/df_fr_runtime/projection.py'}
assert set(new)-set(old)=={'src/df_fr_runtime/source_bound_portfolio.py'}
for n in changed|{'src/df_fr_runtime/source_bound_portfolio.py'}:
 if n.endswith('.py'):compile((target/n).read_bytes(),n,'exec')
patch=''.join(''.join(difflib.unified_diff((a.base/n).read_text(encoding='utf8').splitlines(True),(target/n).read_text(encoding='utf8').splitlines(True),'a/'+n,'b/'+n)) for n in sorted(changed))
(a.out/'dispatch.patch').write_text(patch,encoding='utf8',newline='\n')
(a.out/'source-map.json').write_bytes(enc({'old_map_sha256':sha(enc(old)),'new_map_sha256':sha(enc(new)),'old':old,'new':new,'changed':sorted(changed),'added':['src/df_fr_runtime/source_bound_portfolio.py'],'scope':'Source-only isolated candidate, no install or production replacement'}))
print(json.dumps({'old':len(old),'new':len(new),'changed':sorted(changed),'module_sha256':h,'dispatch_patch_sha256':sha((a.out/'dispatch.patch').read_bytes()),'map_sha256':sha((a.out/'source-map.json').read_bytes())}))
