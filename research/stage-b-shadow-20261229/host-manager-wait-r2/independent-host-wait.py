import tempfile,subprocess,os,json,hashlib
from pathlib import Path
R=Path(__file__).parent
SCRIPT=(R/'foreground-host-recovery.sh').read_text()
ORIG='/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/spot-parameterized-r1/lane-01'
N=0
def check(b):
 global N
 assert b
 N+=1
def trial(seq,expected,starts):
 with tempfile.TemporaryDirectory(dir=R) as td:
  p=Path(td);(p/'pos').write_text('0');(p/'script.json').write_text(json.dumps(seq));bn=p/'bin';bn.mkdir()
  m=bn/'systemctl';m.write_text("""#!/usr/bin/env python3
import os,sys,json
from pathlib import Path
r=Path(os.environ['MOCK_ROOT']);p=r/'pos';i=int(p.read_text());a=json.loads((r/'script.json').read_text());x=a[min(i,len(a)-1)]
if 'start' in sys.argv:
 with (r/'starts').open('a') as f:f.write('start\\n')
 sys.exit(0)
if 'UserspaceTimestampMonotonic' in sys.argv:
 if x[0]=='FAIL':
  p.write_text(str(i+1));sys.exit(1)
 print(x[0])
else:
 p.write_text(str(i+1));print(x[1])
""");m.chmod(0o700)
  sl=bn/'sleep';sl.write_text('#!/bin/sh\nexit 0\n');sl.chmod(0o700)
  host=p/'host.sh';host.write_text(SCRIPT.replace(ORIG,str(p)))
  env=dict(os.environ,MOCK_ROOT=str(p),PATH=str(bn)+':'+os.environ['PATH'])
  res=subprocess.run(['/bin/sh',str(host)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
  check(res.returncode==expected);check((p/'starts').read_text().count('start')==starts if (p/'starts').exists() else starts==0)
trial([['101','active'],['FAIL',''],['101','activating'],['101','deactivating'],['101','inactive'],['101','inactive']],0,1)
trial([['101','active'],['FAIL',''],['101','failed']],78,1)
trial([['101','active'],['101','deactivating'],['FAIL','']],78,1)
trial([['101','active'],['102','active']],78,1)
trial([['0','active']],78,0)
out=dict(status='PASS_SAME_EPOCH_CONSERVATIVE_HOST_WAIT_ONLY',checks=N,actual_service_changes=0,external_network_connections=0,manager_restart_recovery='NOT_ESTABLISHED',windows_logon_recovery='NOT_ESTABLISHED',persistent_explicit_stop_across_relaunch='NOT_ESTABLISHED')
(R/'independent-host-wait-receipt.json').write_text(json.dumps(out,sort_keys=True)+'\n')
print(json.dumps(out,sort_keys=True))
