import json,hashlib,subprocess,os,sys,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('g2_recover_cutover',R/'recover-service.py');G=importlib.util.module_from_spec(spec);spec.loader.exec_module(G)
os.umask(0o077);mode=sys.argv[1];need=G.need;p=G.root(mode)
name='df-fr-usdm-source.service' if mode=='sol' else 'df-fr-usdm-source@.service'
inst=name if mode=='sol' else 'df-fr-usdm-source@lane-002.service'
oldhash='45798c57d05547111ef174beea769817ea8a84cb1d10b3f9bae7d994f1b6f6e7' if mode=='sol' else '726ce404c424585e1b37a7409689234af61780ab08d9d1a0c2108a684432fb55'
newhash='68d86d5e9e5492dc0dfa99b89fa079ecb68361e2bf2c2dc67dbb8ad25db8c238' if mode=='sol' else 'c6f3ac7eed4dd215679a61efe44603419f1aaa2f38d36d8694badba8c0874f3e'
lockhash='886eac1bb91f44172260a3468d6a63e59dbc8e95597b1533b34608e0ecfcbd8d' if mode=='sol' else 'b50dd4494a50368e03fc0fedb5eaf8901d83d8f6c28fcaedffb5b7998c181980'
need(os.getuid()!=0);need(G.sha(R/'recover-service.py')=='6f4beecb8a6761150abf01ac7461cbb54f55d280865d25a8ef03100bd12f824f')
need(G.sha(p/'prelock.json')==lockhash and G.sha(R/name)==newhash)
need(not any((p/x).exists() for x in ('live.sqlite','cutover-authorized.json','source-service.lock','permanent-hold.json')))
old=G.old(mode);G.old_hold(mode)
S,T=G.bind(mode,p)
state=dict(x.split('=',1) for x in subprocess.check_output(['systemctl','--user','show',inst,'-p','MainPID','-p','ActiveState'],text=True).splitlines())
need(state=={'MainPID':'0','ActiveState':'inactive'},'OLD_ACTIVE')
oldunit=Path.home()/'.config/systemd/user'/name
backup=oldunit.with_name(oldunit.name+'.g1-preserved')
need(oldunit.exists() and G.sha(oldunit)==oldhash and not backup.exists() and not backup.is_symlink(),'UNIT_BINDING')
os.rename(oldunit,backup)
try:
 subprocess.run(['systemctl','--user','link',str(R/name)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 subprocess.run(['systemctl','--user','daemon-reload'],check=True)
 need(oldunit.is_symlink() and oldunit.resolve()==(R/name).resolve() and G.sha(backup)==oldhash,'LINK_VERIFY')
except Exception:
 if not oldunit.exists() and not oldunit.is_symlink():os.rename(backup,oldunit)
 raise
S.marker(p,'cutover-authorized.json',{'status':'OWNER_AUTHORIZED_USDM_G2_SOURCE_ONLY','mode':mode,'service_code_sha256':G.sha(R/'recover-service.py'),'old_generation_stopped':True})
out={'status':'G2_UNIT_LINKED_AUTHORIZED_NOT_STARTED','mode':mode,'unit':inst,'old_inactive_verified':True,'old_unit_preserved':True,'old_unknown_hold_preserved':True,'prior_binding_validated':True,'raw_market_values_output':0,'data_hashes_output':0,'market_requests':0,'network_connections':0,'economic_calculations':0,'real_orders':0}
S.marker(p,'cutover-technical.json',out);print(json.dumps(out))

