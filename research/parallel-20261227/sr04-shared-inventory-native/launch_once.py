"""Outer measurement only. No experiment import. Run once after source pins."""
import json,subprocess,time,resource,sys
from pathlib import Path
assert len(sys.argv)==1
for n in ('main.stdout.jsonl','main.stderr.txt','main.resource.json'):
 if Path(n).exists():raise SystemExit('OUTPUT_ALREADY_EXISTS')
start=time.perf_counter()
with open('main.stdout.jsonl','xb') as out,open('main.stderr.txt','xb') as err:
 p=subprocess.run(['taskset','-c','0',sys.executable,'native_pair.py'],stdout=out,stderr=err,check=False)
r=resource.getrusage(resource.RUSAGE_CHILDREN)
with open('main.resource.json','x') as f:
 json.dump({'exit':p.returncode,'wall_seconds':time.perf_counter()-start,'peak_child_rss_kib':r.ru_maxrss,'user_seconds':r.ru_utime,'system_seconds':r.ru_stime},f,sort_keys=True)
 f.write('\n')
raise SystemExit(p.returncode)
