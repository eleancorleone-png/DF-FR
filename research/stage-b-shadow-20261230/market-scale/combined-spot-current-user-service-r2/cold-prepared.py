import sys,json,os,pathlib,subprocess,stat
sys.path.insert(0,'/home/northstarlab/df-fr-market-scale-combined-spot-service-r2-20261230-private')
import persistent as p
D=pathlib.Path(__file__).resolve().parent;n=0
def ck(v):
 global n
 assert v
 n+=1
c,mods,binding=p.config(True);P,T,S,J,B,M=mods
ck(c.private(p.R/'binding.private.json')==binding)
ck(binding['service_code_sha']==p.sha(p.R/'persistent.py')=='9543684f8059681914a0a7708b2e521e715f318438e88fce49e16e1edc0789d6')
ck(binding['unit_sha']==p.sha(p.R/'df-fr-spot-combined-r1.service')=='e3b414f23bfe3e8903a4299cb2278c9795bd3ba7eca14f3181477eec7eb6ac5b')
ck(binding['boot']==c.boot() and p.enough_epoch(c,binding))
ck(len(binding['symbols'])==len(set(binding['symbols']))==30)
ck(p.bounded_fences_released(P,binding['symbols']))
ck(p.identity_census(c,P,{q[:-4] for q in binding['symbols']})==binding['source_identity_pins_private'] and len(binding['source_identity_pins_private'])==9)
ck(len(binding['transitive_sources'])==8)
ck(not any((p.R/x).exists() for x in ('start-authorized.json','epochs','lanes','service.writerlock')))
ck(not c.urllib.request.getproxies() and P.websocket.__version__=='1.9.2')
prep=c.private(p.R/'prepare-technical.json')
ck(prep=={'status':'PASS_PERSISTENT_PRELOCK_ONLY','selected':30,'bounded_closed_proof':True,'bounded_fence_release_verified':True,'source_identity_path_count':9,'transitive_pin_count':8,'new_connection_requests':0,'actual_activation':False,'market_values_output':0,'data_hashes_output':0,'real_orders':0})
u=p.R/'df-fr-spot-combined-r1.service'
ck(u.is_file() and not u.is_symlink() and stat.S_IMODE(u.stat().st_mode)==0o600)
unit=u.read_text()
ck('WorkingDirectory='+str(p.R) in unit and str(p.R/'persistent.py')+' run' in unit and 'RestartForceExitStatus=75' in unit and 'RestartPreventExitStatus=78' in unit and 'RuntimeMaxSec=540s' in unit and '[Install]' not in unit)
r=subprocess.run(['systemctl','--user','show','df-fr-spot-combined-r1.service','-p','LoadState','-p','ActiveState','-p','FragmentPath','--no-pager'],capture_output=True,text=True)
data=dict(line.split('=',1) for line in r.stdout.splitlines() if '=' in line)
ck(data=={'LoadState':'not-found','ActiveState':'inactive','FragmentPath':''})
ck(not (pathlib.Path.home()/'.config/systemd/user/df-fr-spot-combined-r1.service').exists())
out={'status':'GO_CURRENT_USER_BOUNDED_START','checks':n,'prepared_config_equal':True,'selected':30,'same_boot':True,'fresh_full_epoch':True,'identity_path_count':9,'transitive_pin_count':8,'old_fences_released':True,'unit_unlinked_inactive':True,'activation_marker_absent':True,'actual_start':False,'network_requests':0,'source_values_output':0,'data_hashes_output':0,'real_orders':0}
print(json.dumps(out,sort_keys=True))
with (D/'prepared-cold-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())

