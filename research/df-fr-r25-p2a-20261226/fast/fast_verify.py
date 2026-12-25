"""Fixed synthetic five-case fast arm, independent of fresh native arm."""
import json,gzip,base64,hashlib,runpy,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
repo=Path(sys.argv[1]);p=repo/'research/financial-lab'
IDS=['055ee08e76c0c7cabca961b58f1da292825840e93afa83035de452f4ccb5c712','02c513c0a5de8bd98ad93f025234ff377b00f38f8348d3791038405beb4c71e2','0c3617a651185cab789a8b98f7be59e61564284ae59d74251770bc11f4adfdb0','06fe1589f792766e258da8a8f507d1a68981655a7d8ec0aaa1f014ce50d24714','ab1f8700ee2668e5cef4f3e6ba91bb763cf2b735eeb6dd36bd5d39e2a9b242c2']
def sh(b):return hashlib.sha256(b).hexdigest()
assert sh((ROOT/'fast.py').read_bytes())=='9fc4fa6323b68107b3f6843309183bfb8e4657f1395808e8bd2da8923e08b9d3'
F=runpy.run_path(str(ROOT/'fast.py'));assert np.__version__=='2.3.5'
d=json.loads((p/'DF-FR-030-source-and-partial-evidence.json').read_bytes())['manifest.json'];raw=gzip.decompress(base64.b64decode(d['gzip_base64'],validate=True));assert sh(raw)=='75248976aa2033313fb90c036683a36835464eb6c70f74b1e39e88fbdbb56501';m=json.loads(raw)
g=[json.loads((p/f'DF-FR-032-actual-evidence-part-{i}.json').read_bytes()) for i in (1,2)];raw=gzip.decompress(base64.b64decode(''.join(x['gzip_base64_fragment'] for x in g),validate=True));assert sh(raw)=='e802c9048e6bf0278ab81420dbbb9226ce04f6edce4a25b17af0df0567c7f33a';a=json.loads(raw)
assert a['manifest_sha']==d['sha256'] and a['native_sha']=='c338bef0edba1f0881dca99188b373892e0bbf011765d19ba08a005ade88da61'
allr=a['parallel_pair' if a['remaining_workers']==4 else 'serial_pair']['cases']+a['remaining']['cases']
rs={x['case_id']:x for x in allr};cs={x['case_id']:x for x in m['cases']};assert len(rs)==len(cs)==124
notes=[];out=[]
for cid in IDS:
 c=cs[cid];item=rs[cid];r=item['result'];z=m['scenes'][c['scene']];rows=z['rows'];assert item['status']=='PASS' and r['status']=='PASS_SCOPED' and F['digest'](r)==item['result_sha']
 assert all(r[k]==c[k] for k in ('case_id','scene','candidate','rows_sha','signal_sha'))
 assert F['digest'](rows)==c['rows_sha']==z['rows_sha'] and F['digest'](c['signals'])==c['signal_sha'] and F['astid'](c['ast'])==c['candidate']
 assert len(rows)==120 and all(row[:3]==[F['START']+i*60000,F['START']+(i+1)*60000-1,F['START']+(i+1)*60000] for i,row in enumerate(rows))
 close=np.array([[int(y[6]) for y in rows]],np.int64);op=np.array([[int(y[3]) for y in rows]],np.int64)
 sig=F['signals'](c['ast'],close,op)[0];assert sig.tolist()==[-1 if v is None else int(v) for v in c['signals']]
 st=F['state'](1);ledger=[]
 for i in range(120):
  x=F['step'](st,close[:,i],sig[i:i+1])[0];o=r['oracle'][i]
  ref=[{'WARMUP':-1,'FLAT':0,'LONG':1}[o['signal']],F['REASONS'].index(o['reason']),{'NONE':0,'BUY':1,'SELL':-1}[o['action']],o['cash_before8'],o['base_before_lot'],o['requested_lot'],o['filled_lot'],o['price_cents'],o['fee8'],o['remaining_lot'],o.get('consumed_before_lot',0),o.get('available_lot',0),o['cash_after8'],o['base_after_lot']]
  assert x.tolist()==ref,(cid,i)
  ledger.append(x.tobytes(order='C'))
 data=b''.join(ledger);out.append(data)
 notes.append({'case_id':cid,'scene':c['scene'],'rows_sha':c['rows_sha'],'signal_sha':c['signal_sha'],'bars':120,'ledger_sha':sh(data),'historical_oracle_sha':F['digest'](r['oracle']),'metrics':r['metrics']})
print(json.dumps({'status':'PASS_SCOPED_FAST_FRESH_FIXED_CASES_HISTORICAL_ORACLE','cases':notes,'valid_rows':600,'exact_14_fields':8400,'ledger_sha':sh(b''.join(out)),'real_orders':0,'native_fresh_in_this_arm':False},sort_keys=True))
