"""Install-time read-only qualification of existing fixed artificial databases."""
import argparse
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    for n in ('wheel','python','entry','reconstruction','effect-db','old-bound','old-standalone','prior-receipt','prior-actual'):
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    checks=[];calls=[]
    def check(name,ok):
        assert ok,name
        checks.append(name)
    rec=json.loads(a.reconstruction.read_text());prior=json.loads(a.prior_receipt.read_text());actual=json.loads(a.prior_actual.read_text())
    before={k:sha(v) for k,v in [('effect',a.effect_db),('old_bound',a.old_bound),('old_standalone',a.old_standalone)]}
    check('existing private effect DB pinned',before['effect']==prior['private_synthetic_new_db_sha256'])
    # Prior receipt includes old database hashes in named source records.
    for k,n in [('old_bound','bound-demo.sqlite:1'),('old_standalone','artificial-ledger-demo.sqlite:0')]:
        check(k+' matches earlier completed fixture',actual['source_and_old_db_sha256'][n]==before[k])
    with zipfile.ZipFile(a.wheel) as z:
        names=z.namelist()
        files={n:z.read(n) for n in names}
        pkg={n.split('/')[-1]:sha_bytes(b) for n,b in files.items() if n.startswith('df_fr_c/') and n.endswith('.py')}
        check('wheel package source exactly reconstructed',pkg==rec['package_sha256'])
        prefix='df_fr_c_mock-0.1.0.dist-info/'
        check('wheel exact expected member allowlist',set(names)=={f'df_fr_c/{n}' for n in pkg}|{prefix+x for x in ('METADATA','WHEEL','entry_points.txt','top_level.txt','RECORD')})
        meta=files[prefix+'METADATA'].decode()
        check('zero runtime dependencies and Python bound','Requires-Dist:' not in meta and 'Requires-Python: <3.14,>=3.12' in meta)
        check('exact existing entrypoint',files[prefix+'entry_points.txt'].decode().strip()=='[console_scripts]\ndf-fr-c = df_fr_c.effect_profile:main')
        check('wheel pure Python tag',b'Root-Is-Purelib: true' in files[prefix+'WHEEL'] and b'Tag: py3-none-any' in files[prefix+'WHEEL'])
        rows=list(csv.reader(io.StringIO(files[prefix+'RECORD'].decode())))
        check('wheel RECORD covers and verifies all members',len(rows)==len(names) and {r[0] for r in rows}==set(names) and
              all((name==prefix+'RECORD' and h==size=='') or
                  (h=='sha256='+base64.urlsafe_b64encode(hashlib.sha256(files[name]).digest()).decode().rstrip('=') and size==str(len(files[name])))
                  for name,h,size in rows))
    def call(label,cmd,code=0,parse=True):
        r=subprocess.run(list(map(str,cmd)),capture_output=True,timeout=30)
        check(label+' exit',r.returncode==code and not r.stderr)
        value=json.loads(r.stdout) if parse else r.stdout.decode()
        calls.append({'label':label,'exit':r.returncode,'stdout_sha256':sha_bytes(r.stdout),'result':value})
        return value
    inspect_code="""import hashlib,importlib.metadata as m,json,pathlib,sys,df_fr_c
root=pathlib.Path(df_fr_c.__file__).parent
p=m.distribution('df-fr-c-mock')
print(json.dumps({'version':p.version,'requires':p.requires or [],'site_packages':root.parent.name=='site-packages','in_venv':sys.prefix!=sys.base_prefix,'sha256':{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in root.glob('*.py')},'entry_points':[(ep.name,ep.value) for ep in p.entry_points]},sort_keys=True))"""
    installed=call('installed-package-identity',[a.python,'-I','-c',inspect_code])
    check('actual installed package and source hashes',installed=={'version':'0.1.0','requires':[],'site_packages':True,'in_venv':True,'sha256':pkg,'entry_points':[['df-fr-c','df_fr_c.effect_profile:main']]})
    result=call('installed-existing-effect-reconcile',[a.entry,'reconcile',a.effect_db])
    check('new installed actual existing DB result exact','final' in actual and result==actual['final'])
    wrong=call('installed-wrong-old-app',[a.entry,'reconcile',a.old_bound],code=2)
    check('wrong app refused',wrong=={'status':'REFUSED','reason':'MOCK_DATABASE_IDENTITY_MISMATCH','real_orders':0})
    with tempfile.TemporaryDirectory() as temp:
        missing=Path(temp)/'missing.sqlite'
        absent=call('installed-absent-db',[a.entry,'reconcile',missing],code=2)
        check('missing DB refused, not created',absent=={'status':'REFUSED','reason':'MOCK_DATABASE_UNAVAILABLE','real_orders':0} and not missing.exists())
    bound=call('installed-bound-old-readonly',[a.python,'-I','-m','df_fr_c.bound_ledger','reconcile',a.old_bound])
    expr="import json,sys;from pathlib import Path;from df_fr_c import ledger_mock;print(json.dumps(ledger_mock.reconcile(Path(sys.argv[1])),sort_keys=True))"
    standalone=call('installed-standalone-old-readonly',[a.python,'-I','-c',expr,a.old_standalone])
    for label,prior_label in [('installed-bound-old-readonly','old-bound-candidate-readonly'),('installed-standalone-old-readonly','old-standalone-candidate-readonly')]:
        h=next(c['stdout_sha256'] for c in calls if c['label']==label)
        old=next(c['stdout_sha256'] for c in actual['calls'] if c['label']==prior_label)
        check(label+' old stdout byte-identical',h==old)
    check('all existing DB hashes unchanged',before=={k:sha(v) for k,v in [('effect',a.effect_db),('old_bound',a.old_bound),('old_standalone',a.old_standalone)]})
    print(json.dumps({'status':'PASS_SCOPED_INSTALLED_C_MOCK_PACKAGE_READONLY','checks':checks,'assertions':len(checks),'calls':calls,'wheel_sha256':sha(a.wheel),
                      'wheel_bytes':a.wheel.stat().st_size,'wheel_members':names,'package_sha256':pkg,'existing_db_sha256':before,
                      'new_lifecycle_runs':0,'real_orders':0,'real_funds':False,'network_market_requests':0,'new_costs':False},sort_keys=True,indent=2))
if __name__=='__main__':main()
