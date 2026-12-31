# NORMALIZED SOURCE TRANSCRIPTION: actual private invocation identifier replaced; original independently executed source retained locally. This public copy is not byte-identical and is not a runnable actual authorization.
import json,subprocess
from pathlib import Path
unit='df-fr-pfr-spot-dual30-r2-20270101.service'
entries=[json.loads(x) for x in subprocess.check_output(['journalctl','--user','-u',unit,'--since','2027-01-01 01:00:00','--output=json','--no-pager'],text=True).splitlines()]
expected={'status':'PAIR_CHILDREN_TERMINAL_SEE_INDEPENDENT_SHARD_RECEIPTS','shards':2,'exit_codes':[0,0]}
matches=[]
for e in entries:
 try:v=json.loads(e.get('MESSAGE',''))
 except (ValueError,TypeError):continue
 if v==expected:matches.append(e)
assert len(matches)==1 and matches[0]['_SYSTEMD_INVOCATION_ID']=='<PRIVATE_EXACT_INVOCATION_ID_RETAINED_LOCALLY>'
fields=dict(x.split('=',1) for x in subprocess.check_output(['systemctl','--user','show',unit,'-p','ActiveState','-p','SubState','-p','Result','-p','NRestarts','-p','MainPID'],text=True).splitlines())
assert fields=={'ActiveState':'inactive','SubState':'dead','Result':'success','NRestarts':'0','MainPID':'0'}
print('PASS_EXACT_PRIOR_SERVICE_INVOCATION_AND_NO_RESTART')
