"""Synthetic directed ordinary-product semantics tests; no network."""
import sys,copy,json
from pathlib import Path
import product_semantics as M
import verify as V
sys.addaudithook(V.block_network)
n=0
def ck(v):
 global n
 assert v;n+=1
def reject(f):
 try:f()
 except (ValueError,KeyError,TypeError):ck(True)
 else:raise AssertionError('EXPECTED_HOLD')
ps=V.catalog()
for p in ps.values():
 if not p.eligible or p.inst_type=='OPTION':
  reject(lambda p=p:M.economic_metadata(p,V.NOW));continue
 x=M.economic_metadata(p,V.NOW);ck(x['status']=='SYNTHETIC_ORDINARY_METADATA_ONLY' and x['economic_admission'].startswith('HOLD_'))
 if p.inst_type!='SPOT':
  ck(x['base']=='SYNA' and x['raw_face_currency']==('SYNA' if p.contract_type=='linear' else 'USD'))
  ck(x['settle']==('QX' if p.contract_type=='linear' else 'SYNA') and x['effective_face_multiplier'].startswith('UNKNOWN'))
# Reproduce both R1 independent negative controls, and prove source discovery
# remains distinct: source catalog accepts, strict economic metadata refuses.
for idx,patch in ((0,{'ctValCcy':'UNRELATED'}),(1,{'settleCcy':'UNRELATED'}),(0,{'settleCcy':'UNRELATED'}),(0,{'ctMult':''}),(0,{'uly':'OTHER-QX'})):
 bad=V.batch();bad['SWAP','']['data'][idx].update(patch);p=V.catalog(bad)[V.LINEAR if idx==0 else V.INVERSE];reject(lambda p=p:M.economic_metadata(p,V.NOW))
for p in ps.values():
 if p.eligible:reject(lambda p=p:M.economic_metadata(p,p.start_ms-1))
# Futures/swap class and ID must not silently substitute another maturity.
bad=V.batch();bad['SWAP','']['data'][0]['instId']='SYNA-QX-OTHER';p=V.catalog(bad)['SYNA-QX-OTHER'];reject(lambda:M.economic_metadata(p,V.NOW))
bad=V.batch();bad['FUTURES','']['data'][0]['instId']='SYNA-QX-OTHER';p=V.catalog(bad)['SYNA-QX-OTHER'];reject(lambda:M.economic_metadata(p,V.NOW))
bad=V.batch();bad['FUTURES','']['data'][0]['instId']='SYNA-QX-270327';p=V.catalog(bad)['SYNA-QX-270327'];reject(lambda:M.economic_metadata(p,V.NOW))
ck(len(ps)==7 and len([p for p in ps.values() if p.eligible])==6)
print(json.dumps({'status':'PASS_SYNTHETIC_OKX_ORDINARY_PRODUCT_SEMANTICS_ONLY','checks':n,'source_discovery_classes':6,'ordinary_metadata_classes':5,'option_economics':'HOLD','actual_product_economics':'HOLD','actual_exchange_requests':0,'real_orders':0},sort_keys=True))
