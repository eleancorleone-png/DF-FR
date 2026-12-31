import sys,hashlib,json
from pathlib import Path
base=Path('/home/northstarlab/df-fr-okx-adapter-semantic-r2-20270101-synthetic')
for n,h in [('product_semantics.py','bdae227c35e389eee5e383322dd8f9d0ab5f9e94c3d505fc58bcd09616a270e2'),('controls.py','96b1d1addb4e65d45d5bddb129ddda5dd8558389ba04147595afd41523b7e881')]:
 assert hashlib.sha256((base/n).read_bytes()).hexdigest()==h
sys.path.insert(0,str(base))
import controls as C
M=C.M;V=C.V;n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,TypeError,KeyError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
products=V.catalog();ordinary=[]
for p in products.values():
 if not p.eligible:continue
 if p.inst_type=='OPTION':
  reject(lambda p=p:M.economic_metadata(p,V.NOW));continue
 x=M.economic_metadata(p,V.NOW);ordinary.append(x['product'])
 ck(x['economic_admission'].startswith('HOLD'))
 if p.inst_type=='SPOT':ck(x['quantity_unit']=='BASE' and x['base']==p.base and x['quote']==p.quote)
 else:
  ck(x['quantity_unit']=='CONTRACTS' and x['effective_face_multiplier']=='UNKNOWN_NOT_DOUBLE_MULTIPLIED')
  ck(x['raw_face_value']==p.contract_value and x['raw_contract_multiplier']==p.contract_multiplier)
  ck(x['raw_face_currency']==('USD' if p.contract_type=='inverse' else x['base']))
  ck(x['settle']==(x['base'] if p.contract_type=='inverse' else x['quote']))
 reject(lambda p=p:M.economic_metadata(p,p.stop_ms))
ck(set(ordinary)=={'SPOT','LINEAR_SWAP','INVERSE_SWAP','LINEAR_FUTURES','INVERSE_FUTURES'})
for idx,patch in [(0,{'ctValCcy':'OTHER'}),(1,{'settleCcy':'OTHER'}),(0,{'settleCcy':'OTHER'}),(0,{'ctMult':''}),(0,{'uly':'OTHER-QX'}),(0,{'uly':'SYNA-QX-EXTRA','instFamily':'SYNA-QX-EXTRA'})]:
 b=V.batch();b['SWAP','']['data'][idx].update(patch)
 p=V.catalog(b)[V.LINEAR if idx==0 else V.INVERSE];ck(p.eligible)
 reject(lambda p=p:M.economic_metadata(p,V.NOW))
b=V.batch();b['SWAP','']['data'][0]['ctMult']='2';p=V.catalog(b)[V.LINEAR];x=M.economic_metadata(p,V.NOW)
ck(x['raw_contract_multiplier']=='2' and x['effective_face_multiplier'].startswith('UNKNOWN'))
b=V.batch();b['FUTURES','']['data'][0]['instId']='SYNA-QX-270327';p=V.catalog(b)['SYNA-QX-270327'];ck(p.eligible);reject(lambda:M.economic_metadata(p,V.NOW))
status={'status':'GO_SYNTHETIC_ORDINARY_METADATA_ONLY','author_checks':30,'independent_checks':n,'source_discovery_classes':6,'ordinary_metadata_classes':5,'actual_economics':'HOLD','actual_exchange_requests':0,'real_orders':0}
print(json.dumps(status,sort_keys=True));(Path(__file__).parent/'cold-technical.json').write_text(json.dumps(status,sort_keys=True)+'\n')
