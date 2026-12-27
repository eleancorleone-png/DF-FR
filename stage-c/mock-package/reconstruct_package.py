"""Reconstruct the fixed mock package from exact already archived source inputs."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess

BASE={
 'mock_contract.py':'3c2fd7bc7daff9433052d0eac07c876fcf4d07f8bda07fe55d4b9c2e25489af0',
 'ledger_mock.py':'9e88537649792af8b210432e23c29a23bc62a803d20102b6e4c1b5492ca5992d',
 'ledger_oracle.py':'dff91a1b398769d66a5a10044ae548fdaf97b9d2bbf1cf880d85623e98b623c1',
 'bound_ledger.py':'2aaf1bb57db7d82322ea7a941d4e6f2f20e544c104687eedba37fbddd3340ee7'}
PROFILE={
 'mock-contract.patch':'67d419b8c712faf53a5c6795bc773c147c38db2093e2901aa6784d4022d64337',
 'ledger-kernel.patch':'37e420b13eeda61d4184d2d92ab260b2fb84f1402855761d58dfca8aa12c6a47',
 'effect_oracle.py':'df7f154879039cb4922dd20e3715cfc33f73dc485e547a08fa3124658db01ca7',
 'effect_profile.py':'0ad5914de6dc90acbb18359e1f984064a28950bb1813d3dadfbfaabb738c527f'}
PATCHED={**BASE,'mock_contract.py':'96b4ee9ef9b5a284a20591924aaf6415f7ef8457633220974cf50f347b2db436',
         'ledger_mock.py':'3fa2c2be9ede69bb165e4bc222388eb6590f17aa1ed4f7d71e06c171056cf0ad'}
PATCHED.update({n:PROFILE[n] for n in ('effect_oracle.py','effect_profile.py')})
RELATIVE={
 'ledger_mock.py': [('from mock_contract import','from .mock_contract import'),('from ledger_oracle import','from .ledger_oracle import')],
 'bound_ledger.py':[('from mock_contract import','from .mock_contract import'),('import ledger_mock as ledger','from . import ledger_mock as ledger')],
 'effect_profile.py':[('from mock_contract import','from .mock_contract import'),('import ledger_mock as ledger','from . import ledger_mock as ledger'),
                      ('from effect_oracle import','from .effect_oracle import')],
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pin(root,files):
    if any(not (root/n).is_file() or sha(root/n)!=h for n,h in files.items()):
        raise ValueError('FIXED_SOURCE_PIN_MISMATCH')
def main():
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('profile',type=Path);p.add_argument('destination',type=Path)
    a=p.parse_args();base=a.base.resolve();profile=a.profile.resolve();dest=a.destination.resolve();here=Path(__file__).resolve().parent
    pin(base,BASE);pin(profile,PROFILE)
    dest.mkdir(exist_ok=False)
    shutil.copyfile(here/'pyproject.toml',dest/'pyproject.toml')
    pkg=dest/'src'/'df_fr_c';pkg.mkdir(parents=True)
    for n in BASE:shutil.copyfile(base/n,pkg/n)
    for patch,target in [('mock-contract.patch','mock_contract.py'),('ledger-kernel.patch','ledger_mock.py')]:
        subprocess.run(['patch','--batch','--forward','--fuzz=0',target,str(profile/patch)],cwd=pkg,check=True,capture_output=True)
    for n in ('effect_oracle.py','effect_profile.py'):shutil.copyfile(profile/n,pkg/n)
    pin(pkg,PATCHED)
    for n,pairs in RELATIVE.items():
        raw=(pkg/n).read_text()
        for old,new in pairs:
            if raw.count(old)!=1:raise ValueError('IMPORT_SHAPE_MISMATCH')
            raw=raw.replace(old,new)
        (pkg/n).write_text(raw)
    shutil.copyfile(here/'__init__.py',pkg/'__init__.py')
    pin(base,BASE);pin(profile,PROFILE)
    out={'status':'FIXED_RECONSTRUCTION_PACKAGE_IMPORTS_ONLY','base_sha256':BASE,'profile_sha256':PROFILE,
         'before_package_import_sha256':PATCHED,'package_sha256':{x.name:sha(x) for x in sorted(pkg.iterdir())},
         'pyproject_sha256':sha(dest/'pyproject.toml'),'relative_import_only':RELATIVE}
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=='__main__':main()
