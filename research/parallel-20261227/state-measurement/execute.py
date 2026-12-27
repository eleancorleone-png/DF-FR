"""One fixed historical description entry; no network, external outputs or orders."""
import argparse,hashlib,importlib.util,json,os,sys,time
from pathlib import Path
import numpy as np
import summarize
LOADER='45bfcaabc61294373a21dd83666d79edf73899d40c5f3c25d0942381a9113723'
ARCHIVE='55fbdfd727db75861681a9a6bb6ed72c818651fd28c02f89faa6c8a3fe702acf'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--loader',type=Path);p.add_argument('--archive',type=Path);p.add_argument('--freeze',type=Path);p.add_argument('--freeze-sha256');a=p.parse_args()
 if not a.execute:
  summarize.need((summarize.HI-summarize.LO)//summarize.M==129600 and (summarize.MAR-summarize.FEB)//summarize.H==672 and (summarize.HI-summarize.MAR)//summarize.H==744 and (summarize.FEB-summarize.LO)//summarize.H-2==742,'CLOCK_SCOPE')
  print(json.dumps({'status':'CONTRACT_ONLY_NOT_RUN'}));return
 summarize.need(a.loader is not None and a.archive is not None and a.freeze is not None and a.freeze_sha256 is not None,'EXPLICIT_INPUTS_REQUIRED')
 summarize.need(sha(a.freeze)==a.freeze_sha256,'FREEZE_PIN');f=json.loads(a.freeze.read_text())
 summarize.need(f['schema']=='DF_FR_X02A_STATE_DESCRIPTION_FREEZE_V1' and f['status']=='FROZEN_BEFORE_EXECUTION' and f['summary_sha256']==sha(summarize.__file__) and f['entry_sha256']==sha(__file__) and f['loader_sha256']==sha(a.loader)==LOADER and f['archive_sha256']==ARCHIVE and f['numpy_version']==np.__version__,'SCOPE_PIN')
 # Old approved reader exclusively verifies six fixed price members, dates and complete aligned minutes.
 spec=importlib.util.spec_from_file_location('pinned_x01a_loader',a.loader);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
 summarize.need(old.OUTER==ARCHIVE and old.LO==summarize.LO and old.HI==summarize.HI,'LOADER_SCOPE')
 start=time.perf_counter();times,panel,source=old.load(a.archive);r=summarize.summarize(times,panel)
 r.update({'source':'Binance Vision historical development closes, CC BY-NC-SA 4.0, modified aggregate only','source_members':source,'archive_sha256':ARCHIVE,'loader_sha256':LOADER,'summary_sha256':f['summary_sha256'],'entry_sha256':f['entry_sha256'],'freeze_sha256':a.freeze_sha256,'seconds':time.perf_counter()-start})
 print(json.dumps(r,sort_keys=True,indent=2,allow_nan=False))
if __name__=='__main__':
 try:main()
 except Exception as ex:print(json.dumps({'status':'REFUSED','error_type':type(ex).__name__}));sys.exit(2)
