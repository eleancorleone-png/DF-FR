import json,hashlib,runpy,sys
from pathlib import Path
r=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((r/'fast.py').read_bytes())=='9fc4fa6323b68107b3f6843309183bfb8e4657f1395808e8bd2da8923e08b9d3'
F=runpy.run_path(str(r/'fast.py'));panel=(r/'panel.json').read_bytes();fast=(r/'fast-ledger.json').read_bytes()
assert sha(panel)=='9841f1557144bf194761cc4d2a4b1fc4b53029c623cf781ff938ae0b5ae6d85f'
assert sha(fast)=='d7817694b8275942411a3fd1fcfeccc801cf6014329a46ee4796bc7bfd5ef0a5'
nraw=Path(sys.argv[1]).read_bytes();n=json.loads(nraw);p=json.loads(panel)['cases'];f=json.loads(fast)['cases']
assert len(n)==len(p)==len(f)==8
mismatch=[];tot={'submitted_orders':0,'fill_count':0,'partial_count':0,'all_cancels':0,'zero_fill_cancels':0};noorder=0
for nc,pc,fc in zip(n,p,f):
 a=nc['fresh_result'];assert nc['case_id']==pc['case_id']==fc['case_id']==a['case_id']
 assert a['status']=='PASS_SCOPED' and all(a[k]==pc[k] for k in ('candidate','rows_sha','signal_sha','scene'))
 assert len(a['oracle'])==len(fc['ledger'])==120
 for i,(x,o) in enumerate(zip(fc['ledger'],a['oracle'])):
  y=[{'WARMUP':-1,'FLAT':0,'LONG':1}[o['signal']],F['REASONS'].index(o['reason']),{'NONE':0,'BUY':1,'SELL':-1}[o['action']],o['cash_before8'],o['base_before_lot'],o['requested_lot'],o['filled_lot'],o['price_cents'],o['fee8'],o['remaining_lot'],o.get('consumed_before_lot',0),o.get('available_lot',0),o['cash_after8'],o['base_after_lot']]
  if x!=y:mismatch.append({'case_id':pc['case_id'],'row':i,'fast':x,'native_oracle':y})
 for k in tot:tot[k]+=a['metrics'][k]
 noorder+=int(a['metrics']['submitted_orders']==0)
res={'status':'PASS_SCOPED_NEW_SYNTHETIC_PAIRED_EXECUTION' if not mismatch else 'HOLD_DIFFERENTIAL','cases':8,'rows':960,'compared_integer_fields':13440,'mismatch_count':len(mismatch),'mismatches':mismatch,'panel_sha':sha(panel),'fast_ledger_sha':sha(fast),'native_actual_sha':sha(nraw),'synthetic_metrics':tot,'no_order_cases':noorder,'real_data':False,'real_orders':0,'formal_acceptance':'HOLD'}
print(json.dumps(res,sort_keys=True))
if mismatch:sys.exit(2)
