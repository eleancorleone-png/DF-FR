from pathlib import Path
import os,sys,hashlib,json,subprocess
root=Path('/home/northstarlab/df-fr-market-scale-um-directory-r2-20261230-private')
sys.path.insert(0,str(root));os.chdir(root);os.umask(0o077)
def ck(x):
 if not x:raise RuntimeError('PRECHECK')
try:
 import directory as d
 ck(d.R==root and root.resolve()==root)
 for name,h in [('directory.py','f4a47c68a60a29ebe28f66fb68eeea4d6b950355ee8d367c3e8ddf54cef5c5ab'),('delta-controls.py','91aace7d86f4547a179fd778a41d0231c42eddbb655d66a99fbf8a027e244909'),('delta-technical.json','c0650bb0793a3782420f0968ccc44ebbec7cd9051935e0ad97ecb3fc29e37427')]:ck(hashlib.sha256((root/name).read_bytes()).hexdigest()==h)
 ck(not any((root/f).exists() or (root/f).is_symlink() for f in ('directory-authorized.json','directory-attempt.json','technical.json','UM-raw.private.json','UM-receipt.private.json','CM-raw.private.json','CM-receipt.private.json','batch-prelock.private.json')))
 ck(not d.urllib.request.getproxies());u,p,s,S,sp,c,P,snap=d.modules();pins,excluded=d.collect_exclusions(sp,c,P)
 ck(len(excluded)>=41 and len(pins)>=9)
 old=Path('/home/northstarlab/df-fr-market-scale-um-directory-r1-20261230-private');ck((old/'directory-attempt.json').is_file() and not (old/'CM-raw.private.json').exists() and not (old/'batch-prelock.private.json').exists())
 ck(json.loads((old/'technical.json').read_text())['status']=='HOLD_ACTUAL_DUAL_DIRECTORY_NO_RETRY')
 d.save(root/'directory-authorized.json',d.auth())
except Exception:
 print('HOLD_DUAL_DIRECTORY_PRECONDITION_NO_RETRY');sys.exit(1)
r=subprocess.run(['timeout','--kill-after=5s','65s',sys.executable,'-B',str(root/'directory.py'),'directory'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
o={'exit_code':r.returncode,'process_ended':True,'attempt':(root/'directory-attempt.json').is_file(),'prelock':(root/'batch-prelock.private.json').is_file(),'status':'HOLD_UNCONFIRMED_NO_RETRY'}
try:
 q=json.loads((root/'technical.json').read_text());ck(q['status'] in ('PASS_ACTUAL_DUAL_FULL_DIRECTORY_PRELOCK_METADATA_ONLY','HOLD_ACTUAL_DUAL_DIRECTORY_NO_RETRY') and q['requests'] in (1,2) and all(q[k]==0 for k in ('local_raw_values_output','market_identity_values_output','data_hashes_output','actual_connections','real_orders')))
 o.update({'status':q['status'],'requests':q['requests']})
 if q['status'].startswith('PASS'):
  ck(q['requests']==2 and o['prelock'] and 1<=q['selected']<=10 and q['rank']=='UNKNOWN')
  for k in ('um_directory_symbols','cm_directory_symbols','cross_product_symbol_overlap','unsupported_non_ascii_or_encoding_um','unsupported_non_ascii_or_encoding_cm','eligible_um_symbols','selected'):ck(type(q[k]) is int and q[k]>=0);o[k]=q[k]
  o['rank']='UNKNOWN'
 else:ck(q['reason'] in ('HTTP_403','HTTP_451','HTTP_429','HTTP_418','HTTP_REJECTED','TIMEOUT','ENDPOINT','CONFIGURED_PROXY_NOT_USED','HTTP_OR_REDIRECT','CONTENT_TYPE_OR_ENCODING','RESPONSE_SIZE','RESPONSE_SIZE_OR_TRUNCATION','DIRECTORY_RECEIPT','BOOT_CHANGED','DIRECTORY_PAIR','SOURCE_EXCLUSIONS_CHANGED','NO_COMPATIBLE_BATCH','LOCAL_SCHEMA_OR_PUBLIC_NETWORK_TLS_HOLD'));o['reason']=q['reason']
except Exception:o['status']='HOLD_UNCONFIRMED_NO_RETRY'
print(json.dumps(o,sort_keys=True));sys.exit(0 if o['status'].startswith('PASS') else 1)
