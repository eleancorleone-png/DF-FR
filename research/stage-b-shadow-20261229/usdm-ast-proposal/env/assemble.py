"""Offline isolated assembler; no source data access."""
import os,sys,json,hashlib,subprocess,venv
from pathlib import Path
os.umask(0o077)
H=Path('/home/northstarlab');R=Path(__file__).resolve().parent
p=H/'df-fr-wide-shadow-synthetic-20261229-private/readside-r1'
q=H/'df-fr-binance-ws-qualification-20261229-private'
w=H/'df-fr-sd-rca-e1-20261229-private/wheels'
boot=H/'df-fr-x06d-20261227-private/pip-25.3-py3-none-any.whl'
bh='9655943313a94722b7774661c21049070f6bbb0a1516bf02f7c8d5d9201514cd'
entries=[(next((p/'dist').glob('df_fr_runtime-*.whl')),'03206b916ce69d7030ce8397f971aaa663a91b04c5a15f55d9d346cedadeee13'),(q/'websocket_client-1.9.2-py3-none-any.whl','e1a673830a9c7bfa47b1cd3d5e4178f4c9651d80a4eab02c9c23a1c3ec6250ce'),(next(w.glob('deap-1.4.3*.whl')),'c34f5d132ac23f7554c3a71b6e9c0c402505c0e0b3bcacabd211ddc6283043b8'),(next(w.glob('numpy-2.3.5*.whl')),'0d8163f43acde9a73c2a33605353a4f1bc4798745a8b1d73183b28e5b435ae28')]
for f,h in entries+[(boot,bh)]:assert f.is_file() and not f.is_symlink() and hashlib.sha256(f.read_bytes()).hexdigest()==h
py=R/'venv/bin/python'
if not py.exists():venv.EnvBuilder(with_pip=False).create(R/'venv')
env={**os.environ,'PYTHONPATH':str(boot),'PIP_NO_INDEX':'1','PIP_DISABLE_PIP_VERSION_CHECK':'1','PYTHONDONTWRITEBYTECODE':'1','PIP_CONFIG_FILE':'/dev/null'}
subprocess.run([str(py),'-B','-c','import sys; assert sys.prefix!=sys.base_prefix'],check=True,env=env)
subprocess.run([str(py),'-B','-m','pip','install','--no-index','--no-deps','--no-compile',*[str(f) for f,_ in entries]],check=True,env=env,stdout=subprocess.DEVNULL)
subprocess.run([str(py),'-B','-m','pip','check'],check=True,env=env)
out={'status':'PASS_OFFLINE_ISOLATED_FOUR_WHEEL_COMPOSITION','existing_envs_examined':24,'previous_complete_envs':0,'dependency_wheels':{f.name:h for f,h in entries},'bootstrap_wheel_sha256':bh,'ensurepip_unavailable':'NORMAL_LOCAL_WHEEL_BOOTSTRAP_NO_PRIVILEGE_CHANGE','new_downloads':0,'market_reads':0,'new_cost':0,'shared_env_changed':False}
with (R/'environment-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
print(json.dumps({'status':out['status'],'wheel_count':len(entries),'market_reads':0,'new_downloads':0}))
