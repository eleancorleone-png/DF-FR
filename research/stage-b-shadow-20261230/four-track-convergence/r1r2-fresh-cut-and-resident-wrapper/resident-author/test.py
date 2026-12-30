import hashlib,json,subprocess,time
from pathlib import Path
R=Path(__file__).resolve().parent
PY=Path('/home/northstarlab/df-fr-online-durable-20261230-private/venv/bin/python')
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def invoke(r):
 p=r/'manifest.json'
 return subprocess.run([str(PY),'-B',str(R/'wrapper.py'),'launch',str(p),h(p)],capture_output=True,timeout=25).returncode
results={}
for m in ('ok','bad','signal','timeout','crash'):
 r=R/m;r.mkdir(mode=0o700);c=R/'fixture.py'
 a={'kind':'SYNTHETIC','unit':'df-fr-resident-observer-r1r2-fixture-'+m,'candidate':str(c),'pins':{str(c):h(c)},'runtime_s':2,'fixture_mode':m,'wrapper_sha256':h(R/'wrapper.py')}
 (r/'manifest.json').write_text(json.dumps(a))
 assert invoke(r)==0
 deadline=time.monotonic()+12
 while not (r/'terminal.json').is_file() and time.monotonic()<deadline:time.sleep(.1)
 d=json.loads((r/'terminal.json').read_text());assert d['started']
 assert d['service_result'] in ({'signal':('signal','success')}.get(m,({'ok':'success','bad':'exit-code','timeout':'timeout','crash':'exit-code'}[m],)) if m!='signal' else ('signal','success'))
 if m in ('ok','bad','crash'):assert d['exit_status']=={'ok':'0','bad':'17','crash':'23'}[m]
 old=h(r/'terminal.json');assert invoke(r)!=0 and h(r/'terminal.json')==old
 results[m]={k:d[k] for k in ('service_result','exit_code_kind','exit_status','started')}
print(json.dumps({'status':'PASS_SYSTEMD_RESIDENT_SYNTHETIC_ONLY','cases':results,'no_restart_replay':True,'actual_market_runs':0,'actual_unit_installs':0,'new_market_requests':0},sort_keys=True))
