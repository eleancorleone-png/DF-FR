import sys,pathlib,json,os,time,collections
sys.path.insert(0,'/home/northstarlab/df-fr-market-scale-um-directory-r1-20261230-private')
import directory as d
D=pathlib.Path(__file__).resolve().parent
u,p,s,S,sp,c,P,snap=d.modules()
r=d.private(d.R/'technical.json');assert r['status']=='HOLD_ACTUAL_DUAL_DIRECTORY_NO_RETRY' and r['requests']==1
assert d.private(d.R/'directory-attempt.json')=={'scope':d.SCOPE,'request_budget':2,'no_retry':True}
assert not any((d.R/x).exists() for x in ('CM-raw.private.json','CM-receipt.private.json','batch-prelock.private.json'))
raw=(d.R/'UM-raw.private.json').read_bytes();receipt=d.private(d.R/'UM-receipt.private.json')
stamp=d.stamp_valid(receipt,'UM',d.UM_GET,receipt['epoch'],receipt['boot'],raw)
obj=u.full_raw(raw)
assert type(obj)is dict and type(obj.get('symbols'))is list
rows=obj['symbols'];bad=collections.Counter();seen=set();badrow=0;nontrading_bad=0;emptyct_nontrading=0;emptyct_trading=0
for row in rows:
 fail=[]
 if type(row)is not dict:fail.append('row_not_dict')
 else:
  x=row.get('symbol')
  if type(x)is not str or not S.SYM.fullmatch(x):fail.append('symbol_type_or_encoding')
  elif x in seen:fail.append('duplicate_symbol')
  else:seen.add(x)
  for k in ('baseAsset','quoteAsset','marginAsset','contractType'):
   if k not in row:fail.append(k+'_missing')
   elif type(row[k])is not str:fail.append(k+'_wrong_type')
   elif not row[k]:fail.append(k+'_empty')
  if type(row.get('status'))is not str:fail.append('status_not_str')
  if 'contractStatus' in row:fail.append('unexpected_contractStatus')
  if row.get('contractType')=='':
   if row.get('status')=='TRADING':emptyct_trading+=1
   else:emptyct_nontrading+=1
 if fail:
  bad.update(fail);badrow+=1
  nontrading_bad+=int(type(row)is dict and row.get('status')!='TRADING')
try:u.all_symbols(obj,'UM',S);gate='PASS_UNEXPECTED'
except ValueError as e:
 gate=str(e) if str(e) in ('FULL_DIRECTORY','FULL_DIRECTORY_SYMBOL','FULL_DIRECTORY_METADATA','UM_DIRECTORY_ROLE','CM_DIRECTORY_ROLE') else 'LOCAL_SCHEMA_UNKNOWN'
out={'status':'FORENSIC_LOCAL_ONLY_HOLD_PRESERVED','request_count':1,'complete_http_receipt_valid':stamp,'raw_json_parse':True,'directory_rows':len(rows),'bad_rows':badrow,'nontrading_bad_rows':nontrading_bad,'empty_contractType_nontrading':emptyct_nontrading,'empty_contractType_trading':emptyct_trading,'category_counts':dict(bad),'first_fixed_gate':gate,'second_request':False,'prelock_created':False,'raw_market_values_output':0,'data_hashes_output':0,'network_requests_this_check':0}
print(json.dumps(out,sort_keys=True))
with (D/'forensic-technical.json').open('x') as f:json.dump(out,f,sort_keys=True);f.flush();os.fsync(f.fileno())

