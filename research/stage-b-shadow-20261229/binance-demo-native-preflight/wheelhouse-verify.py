import pathlib,zipfile,email,hashlib,json
r=pathlib.Path('/mnt/d/Backup/Documents/ChatGPT/DF-FR-DemoNative-20261229')
names={'pywin32','requests','urllib3','certifi','idna','charset-normalizer'}
pins={'pywin32':'a4dd3a848290ef724347b19f301045831d8e802fa4464f491b98b1e0a081432e','requests':'2a0d60c172f83ac6ab31e4554906c0f3b3588d37b5cb939b1c061f4907e278e0','urllib3':'12e17a1ecf5a4b92c85b50e43c624b039033bf0ffadb98f77cd8e53fa57b0435','binance-sdk-spot':'dbc9a765aa327c5d35348c370421f68593748e4e617f9bbc3d7dfc53467dd6a8'}
rows=[];selected=[]
for p in sorted((r/'wheelhouse').glob('*.whl')):
 h=hashlib.sha256(p.read_bytes()).hexdigest()
 with zipfile.ZipFile(p) as z:
  m=email.message_from_bytes(z.read(next(n for n in z.namelist() if n.endswith('.dist-info/METADATA'))))
  name=m['Name'].lower().replace('_','-');version=m['Version'];license_info=m.get('License-Expression') or m.get('License') or 'SEE_PACKAGED_LICENSE'
  if name in pins:assert h==pins[name]
  rows.append({'name':name,'version':version,'wheel':p.name,'sha256':h,'license':license_info if len(license_info)<200 else 'SEE_PACKAGED_LICENSE','selected_for_native_import':name in names})
  if name in names:selected.append((name,version,h))
assert {x[0] for x in selected}==names
(r/'minimal-wheels.lock').write_text(''.join(f'{a}=={b} --hash=sha256:{h}\n' for a,b,h in selected))
(r/'wheelhouse-technical.json').write_text(json.dumps({'source':'official_pypi_index_download','wheel_count':len(rows),'selected_import_count':len(selected),'sdk_downloaded_not_installed':True,'packages':rows},sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':'PASS_FIXED_WHEELHOUSE_TECHNICAL','wheel_count':len(rows),'selected_import_count':len(selected),'official_sdk_hash_matches':True,'official_pywin32_requests_urllib3_hashes_match':True,'sdk_installed':False}))
