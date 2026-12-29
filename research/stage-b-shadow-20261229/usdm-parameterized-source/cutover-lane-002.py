import json,hashlib,subprocess,os,time,stat
from pathlib import Path
import service as G
os.umask(0o077)
R=Path(__file__).resolve().parent;lane='lane-002';p=G.root(lane)
unit='df-fr-usdm-source@lane-002.service';template=R/'df-fr-usdm-source@.service'
need=G.need
need(os.getuid()!=0)
need(G.sha(R/'service.py')=='8155ec6a327086561ad52043747905c8bb1983f804e108404cbdd60ffe4b1c38' and G.sha(template)=='726ce404c424585e1b37a7409689234af61780ab08d9d1a0c2108a684432fb55')
need(not any((p/x).exists() for x in ('live.sqlite','cutover-authorized.json','source-service.lock','permanent-hold.json','foreground-usdm-host.lock')))
S=G.load('cutover_validation_usdm',G.OLD);G.verified_config(S,p,lane)
target=Path.home()/'.config/systemd/user'/template.name
need(not target.exists() and not target.is_symlink())
subprocess.run(['systemctl','--user','link',str(template)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
subprocess.run(['systemctl','--user','daemon-reload'],check=True)
S.marker(p,'cutover-authorized.json',{'status':'OWNER_AUTHORIZED_PARAMETERIZED_USDM_SOURCE_ONLY','lane':lane,'service_code_sha256':G.sha(R/'service.py'),'prior_source_unconnected':True})
subprocess.run(['systemctl','--user','start',unit],check=True)
time.sleep(2)
q=subprocess.check_output(['systemctl','--user','show',unit,'-p','LoadState','-p','ActiveState','-p','SubState','-p','MainPID','-p','Result','-p','NRestarts','-p','UnitFileState'],text=True)
o={'status':'CUTOVER_STARTED_ONCE','unit':unit,'systemd':dict(x.split('=',1) for x in q.splitlines()),'private_identity_binding_verified':True,'live_db_created':(p/'live.sqlite').exists(),'permanent_hold_present':(p/'permanent-hold.json').exists(),'metadata_requests':0,'market_values_output':0,'source_time_values_output':0,'data_hashes_output':0,'economic_calculations':0,'real_orders':0}
S.marker(p,'cutover-technical.json',o);print(json.dumps(o))

