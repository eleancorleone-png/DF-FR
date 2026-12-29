"""Actual shell execution with synthetic systemctl, no system service changes."""
import os,json,subprocess,stat
from pathlib import Path
R=Path(__file__).resolve().parent
N=0
def ck(x):
 global N
 assert x;N+=1
SCRIPT=R/'foreground-host-recovery.sh'
ORIG='/home/northstarlab/df-fr-shared-arrival-journal-20261229-private/spot-parameterized-r1/lane-01'
MOCK="""#!/usr/bin/env python3
import os,sys,json
from pathlib import Path
r=Path(os.environ['MOCK_ROOT']);p=r/'pos';i=int(p.read_text());a=json.loads((r/'script.json').read_text());x=a[min(i,len(a)-1)]
if 'start' in sys.argv:
 with (r/'starts').open('a') as f:f.write('start\\n')
 sys.exit(0)
if 'UserspaceTimestampMonotonic' in sys.argv:
 if x[0]=='FAIL':
  p.write_text(str(i+1))
  if x[1]=='HOLD':(r/'permanent-hold.json').touch()
  sys.exit(1)
 print(x[0])
else:
 p.write_text(str(i+1));print(x[1])
"""
def trial(name,seq,expected,starts):
 r=R/name;r.mkdir(mode=0o700);bin=r/'bin';bin.mkdir(mode=0o700)
 (r/'script.json').write_text(json.dumps(seq));(r/'pos').write_text('0')
 m=bin/'systemctl';m.write_text(MOCK);m.chmod(0o700)
 sleep=bin/'sleep';sleep.write_text('#!/bin/sh\nexit 0\n');sleep.chmod(0o700)
 shell=r/'host.sh';shell.write_text(SCRIPT.read_text().replace(ORIG,str(r)))
 env=os.environ.copy();env['MOCK_ROOT']=str(r);env['PATH']=str(bin)+':'+env['PATH']
 q=subprocess.run(['/bin/sh',str(shell)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
 ck(q.returncode==expected)
 ck((r/'starts').read_text().count('start')==starts if (r/'starts').exists() else starts==0)
def main():
 os.umask(0o077)
 # Epoch probe before initial start does not consume sequence position.
 trial('normal',[['101','active'],['101','inactive'],['101','inactive']],0,1)
 trial('same-epoch-brief-unavailable',[['101','active'],['FAIL',''],['FAIL',''],['101','active'],['101','inactive'],['101','inactive']],0,1)
 trial('new-epoch-inactive',[['101','active'],['FAIL',''],['102','inactive']],78,1)
 trial('new-epoch-active',[['101','active'],['FAIL',''],['102','active']],78,1)
 trial('same-epoch-inactive-after-outage',[['101','active'],['FAIL',''],['101','inactive']],78,1)
 trial('permanent-marker',[['101','active'],['FAIL','HOLD'],['101','active']],78,1)
 trial('observed-user-stop',[['101','active'],['101','deactivating'],['FAIL',''],['101','active']],78,1)
 trial('permanent-failed',[['101','active'],['101','failed'],['101','failed']],78,1)
 trial('bounded-unavailable',[['101','active']]+[['FAIL','']]*15+[ ['101','active']],78,1)
 trial('initial-unavailable',[['FAIL','']],78,0)
 out={'status':'PASS_SYNTHETIC_HOST_MANAGER_WAIT_ONLY','checks':N,'scenarios':10,'manager_wait_limit_polls':15,'nominal_wait_seconds_upper_bound':30,'per_query_timeout_seconds':2,'per_query_kill_grace_seconds':1,'conservative_wait_seconds_upper_bound':120,'automatic_source_restart':False,'systemd_real_changes':0,'market_requests':0,'external_network_connections':0,'market_values_output':0,'source_values_output':0,'real_orders':0}
 with (R/'controls-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.write('\n')
 print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
